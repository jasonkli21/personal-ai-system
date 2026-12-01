"""Durable chat-turn orchestration over neutral turn events."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import nullcontext
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from time import monotonic
from typing import Protocol
from uuid import UUID, uuid4, uuid5

import anyio

from personal_ai.applications.contracts import ApplicationContextRequest, ContextSensitivity
from personal_ai.auth.application_clients import (
    external_conversation_namespace,
    is_external_client_request,
    require_current_client_authority,
)
from personal_ai.auth.scope import ApplicationScope
from personal_ai.context import ContextAssembler
from personal_ai.context.authority import (
    source_snapshot_is_application_plan,
    source_snapshots_current,
)
from personal_ai.context.authorization import authorize_base_disclosure, make_inference_context
from personal_ai.context.contracts import (
    AssembledContext,
    ContextError,
    ContextErrorCode,
    complete_turns,
    fingerprint,
)
from personal_ai.context.deadline import remaining
from personal_ai.context.history import (
    conversation_context_messages,
    manual_import_is_reusable,
    source_snapshots_for_message,
    summary_authority_snapshot,
)
from personal_ai.context.providers import ContextPreparationCode, ContextPreparationError
from personal_ai.context.traces import ContextTraceManifest, ContextTraceRepository
from personal_ai.contracts.context_references import ContextEntityReference, ContextSourceSnapshot
from personal_ai.contracts.execution import ContinuationRequest, continuation_message_id
from personal_ai.entities import MAX_MESSAGE_CONTENT_CHARS, Message, MessageRole, MessageStatus
from personal_ai.entities.turn_execution import TurnAttribution
from personal_ai.llm import (
    ChatMessage,
    GenerationClient,
    InferenceContext,
    LLMError,
    LLMInvalidRequestError,
    LLMInvalidResponseError,
    LLMTimeoutError,
)
from personal_ai.llm.client import GenerationEvent, GenerationMetadata, GenerationResult
from personal_ai.llm.disclosure import bind_disclosure_guard
from personal_ai.llm.errors import LLMIncompleteGenerationError
from personal_ai.llm.preparation import require_matching_endpoint
from personal_ai.llm.workflow_fixture import fixture_attempt
from personal_ai.reasoning.policy import (
    Observation,
    ReasoningDenied,
    TurnObservation,
    deny,
    has_generation_receipt,
)
from personal_ai.services.chat.events import (
    TurnCompleted,
    TurnDelta,
    TurnEvent,
    TurnFailed,
    TurnMessageCreated,
)
from personal_ai.services.chat.streaming import (
    ManagedStream as _ManagedStream,
)
from personal_ai.services.chat.streaming import (
    cancel_provider_task as _cancel_provider_task,
)
from personal_ai.services.chat.streaming import (
    next_provider_event as _next_provider_event,
)
from personal_ai.services.chat.streaming import (
    produce_deltas as _produce_deltas,
)
from personal_ai.services.chat.streaming import (
    unfinished_continuation_user as _unfinished_continuation_user,
)
from personal_ai.services.conversations import authorized_conversation
from personal_ai.storage import ConversationConflictError, ResourceNotFoundError
from personal_ai.storage.async_io import io_call
from personal_ai.storage.errors import ConversationConflictReason
from personal_ai.storage.repositories import ConversationRepository, MessageRepository
from personal_ai.usage.context import bind_usage_task
from personal_ai.usage.trace import Event, Reason, State, emit, observe_usage

logger = logging.getLogger(__name__)


def _reasoning_result(
    observation: TurnObservation, *, generation_metadata: GenerationMetadata | None = None, **facts,
) -> Observation:
    if generation_metadata is not None:
        facts["generation_metadata"] = generation_metadata
    result = observation.result(**facts)
    with bind_usage_task("chat_generation", request_id=observation.request_id):
        emit(
            Event.REASONING, State.OK if result.status == "complete" else State.FAILED,
            observation=result,
        )
    return result


class InvalidRetryTargetError(Exception):
    """A regenerate or edit-and-retry target is not in a retryable state."""


@dataclass(frozen=True, slots=True, repr=False)
class BoundChatContext:
    """Transient assembly against one exact active branch."""

    assembled: AssembledContext
    branch_digest: str
    inference: InferenceContext


class BoundGeneration(Protocol):
    def stream_events(
        self, messages: Sequence[ChatMessage], *, max_output_tokens: int, timeout_seconds: float,
        inference_context: InferenceContext | None,
    ) -> AsyncIterator[GenerationEvent]: ...


@dataclass(frozen=True, slots=True, repr=False)
class ConfirmedLocalTurn:
    context: BoundChatContext
    intent_digest: str
    generation: BoundGeneration
    connection_id: UUID
    connection_revision: int
    package_fingerprint: str


@dataclass(frozen=True, slots=True, repr=False)
class _TurnBranch:
    active: Sequence[Message]
    user: Message
    created_users: tuple[Message, ...]
    supersede_from: UUID | None = None
    assistant_supersedes: UUID | None = None


@dataclass(frozen=True, slots=True)
class _PreparedTurn:
    created: tuple[Message, ...]
    assistant: Message
    history: tuple[ChatMessage, ...]
    request_id: str
    deadline: float
    selected_memory_ids: tuple[UUID, ...] = ()
    selected_message_ids: tuple[UUID, ...] = ()
    source_snapshots: tuple[ContextSourceSnapshot, ...] = ()
    effective_context_sensitivity: ContextSensitivity | None = None
    inference_context: InferenceContext | None = None
    reasoning: TurnObservation | None = None
    local: ConfirmedLocalTurn | None = None


class ChatTurnService:
    """Create append-only turns, stream model output, and finalize state."""

    def __init__(
        self,
        conversations: ConversationRepository,
        messages: MessageRepository,
        llm: GenerationClient,
        *,
        owner_id: str,
        application_context: ApplicationContextRequest | None = None,
        model: str,
        stale_stream_after_seconds: float = 360,
        context_assembler: ContextAssembler,
        context_traces: ContextTraceRepository | None = None,
        memory_retriever=None,
        memory_extraction=None,
        memory_lifecycle=None,
    ) -> None:
        self._conversations = conversations
        self._messages = messages
        self._llm = llm
        self._owner_id = owner_id
        self._application_context = application_context
        self._context = context_assembler
        self._context_traces = context_traces
        self._memory_retriever = memory_retriever
        self._memory_extraction = memory_extraction
        self._memory_lifecycle = memory_lifecycle
        self._post_completion_tasks: set[asyncio.Task[None]] = set()
        self._model = model
        self._stale_stream_after_seconds = stale_stream_after_seconds

    def _active(self, conversation_id: UUID) -> list[Message]:
        authorized_conversation(
            self._conversations, owner_id=self._owner_id, conversation_id=conversation_id
        )
        if external_conversation_namespace():
            self._require_prepared_authority(self._messages.list_active(
                owner_id=self._owner_id, conversation_id=conversation_id
            ))
        self._recover_stale_turn(conversation_id)
        active = self._messages.list_active(
            owner_id=self._owner_id, conversation_id=conversation_id
        )
        self._ensure_no_streaming_turn(active)
        return active

    def require_context(self, context: ApplicationContextRequest) -> None:
        if self._owner_id != context.scope.owner_id or self._application_context != context:
            raise ContextPreparationError("turn_context_scope_mismatch")

    def get_message(self, conversation_id: UUID, message_id: UUID) -> Message:
        return self._messages.get(
            owner_id=self._owner_id, conversation_id=conversation_id, message_id=message_id
        )

    def validate_manual_import_candidates(
        self, conversation_id: UUID, candidate_message_ids
    ) -> None:
        """Reject an explicit target that the current reuse policy categorically excludes."""
        if candidate_message_ids is None or self._application_context is None:
            return
        from personal_ai.context.contracts import complete_turns

        requested = set(candidate_message_ids)
        active = self._messages.list_active(
            owner_id=self._owner_id, conversation_id=conversation_id
        )
        policy = self._application_context.definition.context_policy.sidecar.manual_import_reuse
        for _user, assistant in complete_turns(active):
            if ({_user.id, assistant.id} & requested) and not manual_import_is_reusable(
                assistant, policy
            ):
                raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_POLICY_DENIED)

    def transition(self, current: Message, replacement: Message) -> Message:
        result = self._messages.update_status(
            owner_id=self._owner_id,
            conversation_id=current.conversation_id,
            message_id=current.id,
            status=replacement.status,
            updated_at=datetime.now(UTC),
            expected_message=current,
            replacement=replacement,
            expected_branch_digest=current.execution.branch_digest if current.execution else None,
        )
        if result is None:
            raise ConversationConflictError("turn changed; inspect canonical state")
        return result

    def external_context_assembler(
        self, override, model_context_tokens=None, *, input_ceiling=None, output_reserve=None,
    ):
        assembler = override or self._context
        if model_context_tokens is not None:
            # The local reserve leaves the external wire unchanged.
            assembler = assembler.with_input_ceiling(
                context_tokens=model_context_tokens,
                output_reserve=(
                    assembler.settings.max_response_tokens if output_reserve is None
                    else output_reserve
                ),
                input_ceiling=input_ceiling,
            )
        return assembler

    def prepare_external(
        self,
        conversation_id: UUID,
        content: str,
        *,
        request_id: str,
        assistant_id: UUID,
        user_id: UUID,
        preparation_hook,
        candidate_message_ids=None,
        candidate_entities: Sequence[ContextEntityReference] = (),
        explicit_context_selections=(),
        history_authorizer=None,
        continuation_digest: str,
        context_assembler: ContextAssembler | None = None,
        model_context_tokens: int | None = None,
        input_ceiling: int | None = None,
        output_reserve: int | None = None,
        excluded_source_classes=frozenset(),
        maximum_context_sensitivity: ContextSensitivity | None = None,
    ) -> _PreparedTurn:
        # External assembly must not disclose context to an unrelated count/summary provider.
        from personal_ai.context.tokens import EstimatedTokenCounter

        preparation_context = self.external_context_assembler(
            context_assembler, model_context_tokens,
            input_ceiling=input_ceiling, output_reserve=output_reserve,
        )
        if (
            not isinstance(preparation_context.counter, EstimatedTokenCounter)
            or preparation_context.summarizer is not None
        ):
            raise ContextPreparationError("external_context_requires_local_preparation")
        if self._application_context is None:
            raise ContextPreparationError("application_context_required")
        active = self._active(conversation_id)
        try:
            user = self.get_message(conversation_id, user_id)
        except ResourceNotFoundError:
            abandoned_user = _unfinished_continuation_user(active)
            user = self._new_message(
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=content,
                status=MessageStatus.COMPLETED,
                now=datetime.now(UTC),
                parent_message_id=(
                    abandoned_user.parent_message_id
                    if abandoned_user is not None
                    else (active[-1].id if active else None)
                ),
                message_id=user_id,
                continuation_digest=continuation_digest,
                supersedes_message_id=abandoned_user.id if abandoned_user else None,
            )
            already_persisted = False
            supersede_from = abandoned_user.id if abandoned_user else None
        else:
            if (
                user.role is not MessageRole.USER
                or user.content != content
                or user.continuation_digest != continuation_digest
                or user.status is not MessageStatus.COMPLETED
                or not active
                or active[-1].id != user.id
            ):
                raise ConversationConflictError("idempotency_input_changed_or_turn_not_resumable")
            already_persisted = True
            supersede_from = None
        return self._prepare_context_turn(
            _TurnBranch(active, user, () if already_persisted else (user,), supersede_from),
            request_id,
            assistant_id=assistant_id,
            preparation_hook=preparation_hook,
            external=True,
            candidate_message_ids=candidate_message_ids,
            candidate_entities=candidate_entities,
            explicit_context_selections=explicit_context_selections,
            history_authorizer=history_authorizer,
            continuation_digest=continuation_digest,
            user_already_persisted=already_persisted,
            context_assembler=preparation_context,
            excluded_source_classes=frozenset(excluded_source_classes) | {"ai_memory"},
            maximum_context_sensitivity=maximum_context_sensitivity,
        )

    def preview_external_context(
        self,
        conversation_id: UUID,
        content: str,
        *,
        candidate_message_ids=None,
        candidate_entities: Sequence[ContextEntityReference] = (),
        explicit_context_selections=(),
        history_authorizer=None,
        excluded_source_classes=frozenset(),
        maximum_context_sensitivity: ContextSensitivity | None = None,
        context_assembler: ContextAssembler | None = None,
    ):
        """Return a read-only planner projection without reservation or provider work."""
        return self._preview_context(
            conversation_id,
            content,
            candidate_message_ids=candidate_message_ids,
            candidate_entities=candidate_entities,
            explicit_context_selections=explicit_context_selections,
            history_authorizer=history_authorizer,
            excluded_source_classes=excluded_source_classes,
            maximum_context_sensitivity=maximum_context_sensitivity,
            context_assembler=context_assembler,
            external_lane=True,
        )

    def preview_context(
        self,
        conversation_id: UUID,
        content: str,
        *,
        candidate_message_ids=None,
        candidate_entities: Sequence[ContextEntityReference] = (),
        explicit_context_selections=(),
        history_authorizer=None,
        excluded_source_classes=frozenset(),
        maximum_context_sensitivity: ContextSensitivity | None = None,
        context_assembler: ContextAssembler | None = None,
    ):
        """Return the automatic lane's planner projection without provider reads."""
        return self._preview_context(
            conversation_id,
            content,
            candidate_message_ids=candidate_message_ids,
            candidate_entities=candidate_entities,
            explicit_context_selections=explicit_context_selections,
            history_authorizer=history_authorizer,
            excluded_source_classes=excluded_source_classes,
            maximum_context_sensitivity=maximum_context_sensitivity,
            context_assembler=context_assembler,
            external_lane=False,
        )

    def current_bound_branch(self, conversation_id, *, expected_branch, expected_policy):
        """Reauthorize the conversation and compare its entire active path."""
        if not external_conversation_namespace() or self._application_context is None:
            return False
        conversation = authorized_conversation(
            self._conversations, owner_id=self._owner_id, conversation_id=conversation_id,
        )
        scope = self._application_context.scope
        if (
            (conversation.application_id, conversation.workspace_id)
            != (scope.application_id, scope.workspace_id)
            or self._application_context.definition.context_policy.version != expected_policy
        ):
            return False
        active = self._active(conversation_id)
        self._require_prepared_authority(active)
        authorize_base_disclosure(self._application_context)
        return fingerprint(active, include_state=True) == expected_branch

    def preview_bound_context(
        self, conversation_id, content, *, assembler, prepare_sources, user_id,
        plan_source_selections=(),
    ):
        from personal_ai.context.tokens import EstimatedTokenCounter

        if (
            not external_conversation_namespace()
            or type(assembler.counter) is not EstimatedTokenCounter
            or assembler.summarizer is not None
        ):
            raise ContextPreparationError("external_context_requires_local_preparation")
        return self._preview_context(
            conversation_id, content, context_assembler=assembler,
            explicit_context_selections=plan_source_selections,
            external_lane=False, bound_preview=(prepare_sources, user_id),
        )

    def _preview_context(
        self,
        conversation_id: UUID,
        content: str,
        *,
        candidate_message_ids=None,
        candidate_entities: Sequence[ContextEntityReference] = (),
        explicit_context_selections=(),
        history_authorizer=None,
        excluded_source_classes=frozenset(),
        maximum_context_sensitivity: ContextSensitivity | None = None,
        context_assembler: ContextAssembler | None = None,
        external_lane: bool,
        bound_preview=None,
    ):
        """Share history policy and planner projection across execution lanes."""
        if self._application_context is None:
            raise ContextPreparationError("application_context_required")
        context = context_assembler or self._context
        conversation = authorized_conversation(
            self._conversations, owner_id=self._owner_id, conversation_id=conversation_id
        )
        scope = self._application_context.scope
        if (
            bound_preview is not None and explicit_context_selections
            and (conversation.id, conversation.owner_id, conversation.application_id,
                 conversation.workspace_id)
            != (conversation_id, scope.owner_id, scope.application_id, scope.workspace_id)
        ):
            raise ContextPreparationError("context_source_scope_mismatch")
        active = self._messages.list_active(
            owner_id=self._owner_id, conversation_id=conversation_id
        )
        history = self._history_for_new_recipient(active, include_all_sourced=bound_preview is not None)
        self._require_prepared_authority(history)
        if candidate_message_ids is not None:
            requested = set(candidate_message_ids)
            eligible = complete_turns(history)
            if requested - {message.id for turn in eligible for message in turn}:
                raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_NOT_ACTIVE_COMPLETED)
            history = [
                message
                for turn in eligible
                if any(message.id in requested for message in turn)
                for message in turn
            ]
        authorize_base_disclosure(self._application_context)
        plan = context.plan_context(
            content,
            self._application_context,
            candidate_entities=candidate_entities,
            explicit_context_selections=explicit_context_selections,
            excluded_source_classes=(
                frozenset(excluded_source_classes) | ({"ai_memory"} if external_lane else set())
            ),
            maximum_sensitivity=maximum_context_sensitivity,
        )
        history_exclusions = {}
        reuse_policy = (
            self._application_context.definition.context_policy.sidecar.manual_import_reuse
        )
        history = conversation_context_messages(
            history,
            manual_import_reuse=reuse_policy,
            exclusions=history_exclusions,
        )
        if candidate_message_ids is not None and set(candidate_message_ids) - {
            message.id for message in history
        }:
            raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_POLICY_DENIED)
        if history_authorizer is not None:
            history_authorizer(tuple(message.id for message in history))
        history = conversation_context_messages(
            history,
            manual_import_reuse=reuse_policy,
            permission_revalidator=context.permission_revalidator,
            check_source_permissions=True,
            exclusions=history_exclusions,
        )
        if candidate_message_ids is not None and set(candidate_message_ids) - {
            message.id for message in history
        }:
            raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_POLICY_DENIED)
        if external_conversation_namespace():
            deadline = monotonic() + context.settings.request_timeout_seconds
            retrieval = None
            if bound_preview is not None:
                prepare_sources, user_id = bound_preview
                retrieval = prepare_sources(plan, self._application_context, deadline)
            preview = self._new_message(
                conversation_id=conversation_id, role=MessageRole.USER, content=content,
                status=MessageStatus.COMPLETED, now=datetime.now(UTC),
                parent_message_id=history[-1].id if history else None,
                message_id=user_id if bound_preview is not None else None,
            )
            assembled = context.assemble(
                history, preview, refresh=False, application_context=self._application_context,
                context_plan=plan, deadline=deadline, retrieval=retrieval,
            )
            self._require_prepared_authority(history)
            if not source_snapshots_current(
                (item.authority_snapshot() for item in assembled.source_items),
                context.permission_revalidator, now=datetime.now(UTC),
            ):
                raise ContextPreparationError("context_source_authority_changed")
            require_current_client_authority()
            if bound_preview is not None:
                if assembled.summary is not None or assembled.manifest is None:
                    raise ContextPreparationError("context_source_authority_changed")
                return BoundChatContext(
                    assembled, fingerprint(active, include_state=True),
                    make_inference_context(
                        self._application_context, assembled.manifest.effective_sensitivity,
                    ),
                )
        return plan, len(history)

    def _require_prepared_authority(self, messages: Sequence[Message]) -> None:
        if external_conversation_namespace() and not source_snapshots_current(
            (snapshot for message in messages for snapshot in source_snapshots_for_message(message)),
            self._context.permission_revalidator, now=datetime.now(UTC),
        ):
            raise ContextPreparationError("context_source_authority_changed")

    @staticmethod
    def _history_for_new_recipient(
        messages: Sequence[Message], *, include_all_sourced: bool = False,
    ) -> list[Message]:
        """Keep plan-derived turns out of destinations without their own grant.

        Plan history is removed before it can affect counting, summary selection,
        or assembly. Its inherited permission dependencies are checked as well as
        the source version so a derived summary cannot make it appear ordinary.
        The confirmed plan lane keeps its existing rule of excluding every sourced
        pair; original-key replay bypasses new-context preparation entirely.
        """
        excluded: set[UUID] = set()
        for user, assistant in complete_turns(messages):
            snapshots = tuple(
                snapshot
                for message in (user, assistant)
                for snapshot in source_snapshots_for_message(message)
            )
            if include_all_sourced:
                derived = bool(snapshots)
            else:
                derived = any(
                    source_snapshot_is_application_plan(snapshot)
                    or snapshot.source_version == "application-plan-memory:v1"
                    or snapshot.source_version.startswith("shared-source:application-plan:")
                    or any(
                        dependency.permission_id.startswith(
                            ("application-plan-memory:", "shared-source:application-plan:")
                        )
                        for dependency in snapshot.permission_dependencies
                    )
                    for snapshot in snapshots
                )
            if derived:
                excluded.update((user.id, assistant.id))
        return [message for message in messages if message.id not in excluded]

    def replay_bound_turn(self, conversation_id, request, *, intent_digest):
        if not external_conversation_namespace() or self._application_context is None:
            raise ContextPreparationError("external_context_requires_local_preparation")
        authorized_conversation(
            self._conversations, owner_id=self._owner_id, conversation_id=conversation_id,
        )
        identity = continuation_message_id(
            conversation_id, self._owner_id, self._application_context.scope, request.idempotency_key,
        )
        try:
            assistant = self.get_message(conversation_id, identity)
        except ResourceNotFoundError:
            return None
        self._require_prepared_authority((assistant,))
        if assistant.continuation_digest != intent_digest:
            raise ConversationConflictError(ConversationConflictReason.IDEMPOTENCY_INPUT_CHANGED)
        if assistant.status is not MessageStatus.COMPLETED:
            raise ConversationConflictError("continuation_exists_inspect_canonical_state")
        return self._replay_completed_continuation(conversation_id, assistant)

    def continue_turn(
        self, conversation_id: UUID, request: ContinuationRequest, *, _fixture_selection=None,
        confirmed_local: ConfirmedLocalTurn | None = None,
    ) -> AsyncIterator[TurnEvent]:
        """An automatic continuation uses the configured generation lane and shared assembly."""
        started = monotonic()
        reasoning = request.reasoning
        if _fixture_selection is not None and (
            reasoning is None or fixture_attempt.get() is None
            or fixture_attempt.get().respond is None
            or self._context.settings.inference_profile != "offline_fake"
            or self._context.settings.inference_cost_mode != "offline_fake"
            or not self._context.settings.retrieval_context_enabled
            or self._context.context_provider_coordinator is None
        ):
            raise ContextPreparationError("fixture_context_unavailable")
        if reasoning is not None:
            if (
                not self._context.settings.reasoning_enabled
                or self._context.settings.app_environment not in {"local", "test"}
            ):
                deny(reasoning, "policy_denied", "policy")
            if (
                request.choice.mode != "automatic"
                or request.federation_context or request.retrieval_context
                or request.candidate_message_ids or request.entity_refs
            ):
                deny(reasoning, "unsupported", "source", unsupported=True)
            if self._application_context is None or self._application_context.scope.owner_id != self._owner_id:
                deny(reasoning, "policy_denied", "policy")
            require_current_client_authority()
        if request.choice.mode != "automatic":
            raise ContextPreparationError("external_choice_requires_preparation")
        if request.launch_context is not None:
            if self._application_context is None:
                raise ContextPreparationError("application_context_required")
            try:
                request.launch_context.validate_for(
                    self._application_context.scope, conversation_id
                )
            except ValueError as error:
                raise ContextPreparationError(ContextPreparationCode.APPLICATION_LAUNCH_SCOPE_MISMATCH) from error
        scope = self._application_context.scope if self._application_context else ApplicationScope()
        identity = continuation_message_id(
            conversation_id, self._owner_id, scope, request.idempotency_key
        )
        if confirmed_local is not None and (
            not external_conversation_namespace() or reasoning is not None
        ):
            raise ContextPreparationError("external_context_requires_local_preparation")
        intent_digest = confirmed_local.intent_digest if confirmed_local else request.intent_digest
        request_id = str(request.idempotency_key)
        if reasoning is not None:
            conversation = authorized_conversation(
                self._conversations, owner_id=self._owner_id, conversation_id=conversation_id,
            )
            if (conversation.application_id, conversation.workspace_id) != (
                scope.application_id, scope.workspace_id,
            ):
                raise ResourceNotFoundError("conversation not found")
        active = self._active(conversation_id) if reasoning is None else None
        try:
            existing_assistant = self.get_message(conversation_id, identity)
        except ResourceNotFoundError:
            existing_assistant = None
        if existing_assistant is not None:
            self._require_prepared_authority((existing_assistant,))
            if existing_assistant.continuation_digest != intent_digest:
                raise ConversationConflictError(ConversationConflictReason.IDEMPOTENCY_INPUT_CHANGED)
            if existing_assistant.status is MessageStatus.COMPLETED:
                replay = None
                if reasoning is not None:
                    replay = Observation(
                        requested_effort=reasoning.effort, status="complete",
                        stop_reason="sufficient", replayed=True,
                    )
                return self._replay_completed_continuation(conversation_id, existing_assistant, replay)
            raise ConversationConflictError("continuation_exists_inspect_canonical_state")

        observation = None
        if reasoning is not None:
            resolve = getattr(self._llm, "reasoning_policy", None)
            if resolve is None:
                deny(reasoning, "unsupported", "capability", unsupported=True)
            observation = TurnObservation(resolve(reasoning), started, request_id)
        if active is None:
            active = self._active(conversation_id)
        if confirmed_local and (
            fingerprint(active, include_state=True) != confirmed_local.context.branch_digest
        ):
            raise ConversationConflictError("continuation_branch_changed")
        self._require_prepared_authority(active)
        user_id = uuid5(identity, "user")
        try:
            user = self.get_message(conversation_id, user_id)
        except ResourceNotFoundError:
            abandoned_user = _unfinished_continuation_user(active)
            user = self._new_message(
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=request.content,
                status=MessageStatus.COMPLETED,
                now=datetime.now(UTC),
                parent_message_id=(
                    abandoned_user.parent_message_id
                    if abandoned_user is not None
                    else (active[-1].id if active else None)
                ),
                message_id=user_id,
                continuation_digest=intent_digest,
                supersedes_message_id=abandoned_user.id if abandoned_user else None,
            )
            already_persisted = False
            supersede_from = abandoned_user.id if abandoned_user else None
        else:
            if (
                user.role is not MessageRole.USER
                or user.content != request.content
                or user.continuation_digest != intent_digest
                or user.status is not MessageStatus.COMPLETED
                or not active
                or active[-1].id != user.id
            ):
                raise ConversationConflictError("idempotency_input_changed_or_turn_not_resumable")
            if reasoning is not None or external_conversation_namespace():
                raise ConversationConflictError("continuation_exists_inspect_canonical_state")
            already_persisted = True
            supersede_from = None
        return self._prepare_context_stream(
            _TurnBranch(active, user, () if already_persisted else (user,), supersede_from),
            request_id=request_id,
            candidate_message_ids=request.candidate_message_ids,
            candidate_entities=request.entity_refs,
            explicit_context_selections=(
                (_fixture_selection,) if _fixture_selection is not None else request.explicit_context_selections
            ),
            assistant_id=identity,
            continuation_digest=intent_digest,
            user_already_persisted=already_persisted,
            reasoning=observation,
            excluded_source_classes=frozenset(request.excluded_source_classes),
            confirmed_local=confirmed_local,
        )

    def send(
        self, conversation_id: UUID, content: str, *, request_id: str
    ) -> AsyncIterator[TurnEvent]:
        active = self._active(conversation_id)
        user = self._new_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
            now=datetime.now(UTC),
            parent_message_id=active[-1].id if active else None,
        )
        return self._prepare_context_stream(_TurnBranch(active, user, (user,)), request_id)

    def regenerate(
        self,
        conversation_id: UUID,
        message_id: UUID,
        *,
        request_id: str,
    ) -> AsyncIterator[TurnEvent]:
        active = self._active(conversation_id)
        target = self._messages.get(
            owner_id=self._owner_id,
            conversation_id=conversation_id,
            message_id=message_id,
        )
        index = next((i for i, m in enumerate(active) if m.id == message_id), -1)
        if (
            target.role is not MessageRole.ASSISTANT
            or target.status is not MessageStatus.COMPLETED
            or index < 1
        ):
            raise InvalidRetryTargetError("Only active completed assistants can be regenerated.")
        user = active[index - 1]
        if user.role is not MessageRole.USER or target.parent_message_id != user.id:
            raise InvalidRetryTargetError("Assistant has no active user parent.")
        return self._prepare_context_stream(_TurnBranch(active, user, (), target.id, target.id), request_id)

    def edit_and_retry(
        self,
        conversation_id: UUID,
        message_id: UUID,
        content: str,
        *,
        request_id: str,
    ) -> AsyncIterator[TurnEvent]:
        active = self._active(conversation_id)
        target = self._messages.get(
            owner_id=self._owner_id,
            conversation_id=conversation_id,
            message_id=message_id,
        )
        if (
            target.role is not MessageRole.USER
            or target.status is not MessageStatus.COMPLETED
            or not any(m.id == target.id for m in active)
        ):
            raise InvalidRetryTargetError("Only active completed user messages can be retried.")
        user = self._new_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=content,
            status=MessageStatus.COMPLETED,
            now=datetime.now(UTC),
            parent_message_id=target.parent_message_id,
            supersedes_message_id=target.id,
        )
        return self._prepare_context_stream(_TurnBranch(active, user, (user,), target.id), request_id)

    def _prepare_context_stream(
        self, branch: _TurnBranch, request_id: str, *,
        reasoning: TurnObservation | None = None, **kwargs,
    ) -> AsyncIterator[TurnEvent]:
        if reasoning is None:
            return self._stream(self._prepare_context_turn(branch, request_id, **kwargs))
        with observe_usage(reasoning.record):
            try:
                turn = self._prepare_context_turn(branch, request_id, reasoning=reasoning, **kwargs)
            except LLMTimeoutError:
                raise ReasoningDenied(_reasoning_result(reasoning, stop="budget_exhausted")) from None
            except ContextError as error:
                if error.code in {ContextErrorCode.MESSAGE_TOO_LARGE, ContextErrorCode.BUDGET_INVALID}:
                    raise ReasoningDenied(_reasoning_result(reasoning, stop="budget_exhausted")) from None
                raise
            except ContextPreparationError:
                raise ReasoningDenied(_reasoning_result(reasoning, stop="policy_denied")) from None
            except LLMError:
                raise ReasoningDenied(_reasoning_result(reasoning, stop="provider_unavailable")) from None
        return self._stream(turn)

    def _reasoning_context(
        self,
        context: ContextAssembler,
        reasoning: TurnObservation,
        user: Message,
        *,
        with_sources: bool,
    ) -> tuple[ContextAssembler, float]:
        budget = reasoning.policy.budget
        margin = context.settings.context_safety_margin_tokens
        context = ContextAssembler(
            context.settings.model_copy(update={
                "max_context_tokens": min(
                    context.settings.max_context_tokens,
                    budget.max_input_tokens + budget.max_output_tokens + margin,
                ),
                "max_response_tokens": budget.max_output_tokens,
            }),
            context.counter,
            context_provider_coordinator=(
                context.context_provider_coordinator if with_sources else None
            ),
            permission_revalidator=context.permission_revalidator if with_sources else None,
        )
        deadline = reasoning.started + budget.max_elapsed_seconds
        context.input_budget()
        remaining(deadline)
        sensitivity = authorize_base_disclosure(self._application_context)
        counter = context.counter
        identity = getattr(counter, "identity", None)
        if identity is not None and identity.provider_id == "offline_fake":
            # This counter is local and deterministic. Reject an impossible
            # current-message budget before the durable idempotency key is used.
            current_message = (ChatMessage(MessageRole.USER, user.content),)
            inference_context = make_inference_context(self._application_context, sensitivity)
            count = counter.count(current_message, inference_context=inference_context)
            if count.tokens > budget.max_input_tokens:
                raise ContextError(ContextErrorCode.MESSAGE_TOO_LARGE)
        return context, deadline

    def _prepare_context_turn(
        self,
        branch: _TurnBranch,
        request_id: str,
        *,
        assistant_id: UUID | None = None,
        preparation_hook=None,
        external: bool = False,
        candidate_message_ids=None,
        candidate_entities: Sequence[ContextEntityReference] = (),
        explicit_context_selections=(),
        history_authorizer=None,
        continuation_digest: str | None = None,
        user_already_persisted: bool = False,
        context_assembler: ContextAssembler | None = None,
        excluded_source_classes=frozenset(),
        maximum_context_sensitivity: ContextSensitivity | None = None,
        reasoning: TurnObservation | None = None,
        confirmed_local: ConfirmedLocalTurn | None = None,
    ) -> _PreparedTurn:
        user = branch.user
        context = context_assembler or self._context
        requires_context = False
        if external or confirmed_local is not None:
            # These paths use a separately authorized recipient. External
            # preparation can run with no automatic generator configured.
            if self._application_context is None:
                raise ContextPreparationError("application_context_required")
        else:
            requires_context = getattr(self._llm, "requires_inference_context", None)
            if self._application_context is None and requires_context is not False:
                raise ContextPreparationError("application_context_required")
            if requires_context is not True and requires_context is not False:
                raise ContextPreparationError("generation_counter_endpoint_mismatch")
            if requires_context:
                try:
                    require_matching_endpoint(self._llm, context.counter)
                except LLMInvalidRequestError as error:
                    raise ContextPreparationError("generation_counter_endpoint_mismatch") from error
        reservation = uuid4()
        deadline = monotonic() + context.settings.request_timeout_seconds
        if reasoning is not None:
            context, deadline = self._reasoning_context(
                context, reasoning, user, with_sources=bool(explicit_context_selections)
            )
        appended_users = self._messages.prepare_message_turn(
            owner_id=self._owner_id,
            conversation_id=user.conversation_id,
            expected_active_ids=[m.id for m in branch.active],
            supersede_from_message_id=branch.supersede_from,
            messages=branch.created_users,
            updated_at=datetime.now(UTC),
            preparation_id=reservation,
        )
        persisted_users = (user,) if user_already_persisted else tuple(appended_users)
        try:
            post_active = self._messages.list_active(
                owner_id=self._owner_id,
                conversation_id=user.conversation_id,
            )
            history_for_context = post_active[:-1] if reasoning is None else ()
            if confirmed_local is None:
                history_for_context = self._history_for_new_recipient(history_for_context)
            if reasoning is None and candidate_message_ids is not None:
                requested = set(candidate_message_ids)
                eligible = complete_turns(history_for_context)
                if requested - {m.id for pair in eligible for m in pair}:
                    emit(Event.SOURCE, State.DENIED, reason=Reason.SOURCE_SCOPE)
                    raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_NOT_ACTIVE_COMPLETED)
                history_for_context = [
                    m for pair in eligible if any(m.id in requested for m in pair) for m in pair
                ]
            context_plan = None
            use_planned_memory = False
            history_exclusions = {}
            if reasoning is None and self._application_context is not None:
                authorize_base_disclosure(self._application_context)
                if confirmed_local:
                    context_plan = confirmed_local.context.assembled.context_plan
                else:
                    context_plan = context.plan_context(
                        user.content,
                        self._application_context,
                        candidate_entities=candidate_entities,
                        explicit_context_selections=explicit_context_selections,
                        excluded_source_classes=excluded_source_classes,
                        maximum_sensitivity=maximum_context_sensitivity,
                    )
                reuse_policy = (
                    self._application_context.definition.context_policy.sidecar.manual_import_reuse
                )
                history_for_context = list(
                    conversation_context_messages(
                        history_for_context,
                        manual_import_reuse=reuse_policy,
                        exclusions=history_exclusions,
                    )
                )
                if candidate_message_ids is not None and set(candidate_message_ids) - {
                    message.id for message in history_for_context
                }:
                    raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_POLICY_DENIED)
            if history_authorizer is not None:
                history_authorizer(tuple(m.id for m in history_for_context))
            if reasoning is None and self._application_context is not None:
                history_for_context = list(
                    conversation_context_messages(
                        history_for_context,
                        manual_import_reuse=reuse_policy,
                        permission_revalidator=context.permission_revalidator,
                        check_source_permissions=True,
                        now=datetime.now(UTC),
                        exclusions=history_exclusions,
                    )
                )
                if candidate_message_ids is not None and set(candidate_message_ids) - {
                    message.id for message in history_for_context
                }:
                    raise ContextPreparationError(ContextPreparationCode.CONTINUATION_SOURCE_POLICY_DENIED)
                use_planned_memory = context_plan is not None and any(
                    selection.provider_id == "ai_memory" and selection.operation == "search"
                    for selection in context_plan.selections
                )
            retrieval = None
            if confirmed_local is None and self._memory_retriever is not None and use_planned_memory:
                memory_selection_timeout = next(
                    (
                        selection.timeout_seconds
                        for selection in (context_plan.selections if context_plan else ())
                        if selection.provider_id == "ai_memory" and selection.operation == "search"
                    ),
                    self._context.settings.memory_timeout_seconds,
                )
                retrieval = self._memory_retriever.retrieve(
                    self._owner_id,
                    user.content,
                    [*history_for_context, post_active[-1]],
                    timeout=min(
                        memory_selection_timeout,
                        self._context.settings.memory_timeout_seconds,
                        remaining(deadline),
                    ),
                    application_context=self._application_context,
                )
            # Keep the request's source authority bound throughout every remote
            # count and optional summary call made by the assembler. At this
            # stage the exact selected set is not known, so fence the complete
            # candidate history conservatively; the selected snapshots are
            # checked again after assembly and during generation.
            preparation_ids = {message.id for message in history_for_context}
            preparation_snapshots = tuple(
                snapshot
                for message in history_for_context
                for snapshot in source_snapshots_for_message(message)
            )

            def revalidate_preparation():
                if reasoning is not None and not self._context.settings.reasoning_enabled:
                    raise ContextPreparationError("reasoning_disabled")
                if self._application_context is not None:
                    require_current_client_authority()
                    authorize_base_disclosure(self._application_context)
                if not source_snapshots_current(
                    preparation_snapshots,
                    context.permission_revalidator,
                    now=datetime.now(UTC),
                ):
                    raise ContextPreparationError("context_source_authority_changed")
                current_active = self._messages.list_active(
                    owner_id=self._owner_id, conversation_id=user.conversation_id
                )
                if not preparation_ids.issubset({message.id for message in current_active}):
                    raise ContextPreparationError("context_source_authority_changed")

            with (
                bind_disclosure_guard(revalidate_preparation),
                bind_usage_task("chat_generation", request_id=request_id) if reasoning else nullcontext(),
            ):
                assembled = confirmed_local.context.assembled if confirmed_local else context.assemble(
                    history_for_context,
                    post_active[-1],
                    deadline=deadline,
                    retrieval=retrieval,
                    refresh=not external and reasoning is None,
                    application_context=self._application_context,
                    context_plan=context_plan,
                    context_selections=explicit_context_selections if reasoning is not None else (),
                    history_exclusions=history_exclusions,
                    expected_counter_identity=(
                        self._llm.identity
                        if requires_context and not external
                        else None
                    ),
                )
                revalidate_preparation()
                emit(
                    Event.CONTEXT, State.OK, input_tokens=assembled.budget.selected_total,
                    units="selected_budget",
                    source_count=len(assembled.source_items),
                    source_refs=() if external_conversation_namespace() else (
                        tuple(item.item_id for item in assembled.source_items[:32])
                        + assembled.selected_message_ids[:32]
                    ),
                )
            remaining(deadline)
            assistant_id = assistant_id or uuid4()
            if reasoning is None and self._context_traces is not None:
                if assembled.manifest is None:
                    raise ContextError(ContextErrorCode.ACTUAL_MANIFEST_UNAVAILABLE)
                trace = ContextTraceManifest.from_build(
                    assembled.manifest,
                    request_id=request_id,
                    conversation_id=user.conversation_id,
                    user_message_id=user.id,
                    assistant_message_id=assistant_id,
                    scope=(
                        self._application_context.scope
                        if self._application_context is not None
                        else ApplicationScope(
                            application_id=user.application_id,
                            workspace_id=user.workspace_id,
                        )
                    ),
                    context_plan=context_plan,
                    memory_retrieval=retrieval,
                )
                try:
                    self._context_traces.put(
                        owner_id=self._owner_id, trace=trace, deadline=deadline
                    )
                except TimeoutError as error:
                    raise LLMTimeoutError("context preparation timed out") from error
                remaining(deadline)
            if assembled.manifest is None:
                raise ContextError(ContextErrorCode.ACTUAL_MANIFEST_UNAVAILABLE)
            injected_source_keys = {
                (item.provider_id, item.source_id, item.item_id)
                for item in assembled.manifest.items
                if item.injected
            }
            context_snapshots = [
                item.authority_snapshot()
                for item in assembled.source_items
                if (item.provider_id, item.source_id, item.item_id) in injected_source_keys
            ]
            history_by_id = {message.id: message for message in history_for_context}
            if assembled.summary is not None:
                summary_snapshot = summary_authority_snapshot(
                    assembled.summary, history_for_context
                )
                if summary_snapshot is not None:
                    context_snapshots.append(summary_snapshot)
            for message_id in assembled.selected_message_ids:
                message = history_by_id.get(message_id)
                if message is not None and message.role is MessageRole.ASSISTANT:
                    context_snapshots.extend(source_snapshots_for_message(message))
            unique_snapshots = tuple(
                {snapshot.model_dump_json(): snapshot for snapshot in context_snapshots}.values()
            )
            if (
                len(unique_snapshots) > 512
                or sum(
                    len(snapshot.model_dump_json().encode("utf-8")) for snapshot in unique_snapshots
                )
                > 56_000
            ):
                raise ContextPreparationError("context_authority_exceeds_bound")
            inference_context = (
                make_inference_context(
                    self._application_context, assembled.manifest.effective_sensitivity
                )
                if self._application_context is not None
                else None
            )
            assistant = self._new_message(
                conversation_id=user.conversation_id,
                role=MessageRole.ASSISTANT,
                content="",
                status=MessageStatus.STREAMING,
                now=datetime.now(UTC),
                parent_message_id=user.id,
                supersedes_message_id=branch.assistant_supersedes,
                message_id=assistant_id,
                continuation_digest=continuation_digest,
            )
            if external_conversation_namespace():
                assistant = assistant.model_copy(update={"prepared_source_snapshots": unique_snapshots})
            if preparation_hook is not None:
                assistant = preparation_hook(assistant, assembled, inference_context, post_active)
            persisted_assistant = self._messages.prepare_message_turn(
                owner_id=self._owner_id,
                conversation_id=user.conversation_id,
                expected_active_ids=[m.id for m in post_active],
                supersede_from_message_id=None,
                messages=(assistant,),
                updated_at=datetime.now(UTC),
                preparation_id=reservation,
                complete_preparation=True,
            )
        except BaseException:
            # Release only our lease. Recovery handles unavailable storage/process death;
            # an expired request must never release a newer request's reservation.
            try:
                self._messages.release_preparation(
                    owner_id=self._owner_id,
                    conversation_id=user.conversation_id,
                    preparation_id=reservation,
                )
            except Exception as error:  # noqa: BLE001 - preserve the original safe failure
                logger.error(
                    "Context reservation cleanup failed request_id=%s error_class=%s",
                    request_id,
                    type(error).__name__,
                )
            raise
        logger.info(
            "Context prepared request_id=%s counter_kind=%s tokens=%s selected_count=%s",
            request_id,
            assembled.budget.counter_kind,
            assembled.budget.selected_total,
            len(assembled.selected_message_ids),
        )
        return _PreparedTurn(
            (*persisted_users, persisted_assistant[0]),
            persisted_assistant[0],
            assembled.messages,
            request_id,
            deadline,
            assembled.selected_memory_ids,
            inference_context=inference_context,
            selected_message_ids=assembled.selected_message_ids,
            source_snapshots=unique_snapshots,
            effective_context_sensitivity=assembled.manifest.effective_sensitivity,
            reasoning=reasoning,
            local=confirmed_local,
        )

    def _stream(self, turn: _PreparedTurn) -> AsyncIterator[TurnEvent]:
        completed: list[Message] = []
        return _ManagedStream(
            self._stream_events(turn, completed), lambda: self._abandon_before_start(turn)
        )

    def schedule_post_completion(
        self, message: Message, selected_memory_ids: Sequence[UUID], *, request_id: str
    ) -> None:
        """Run the same optional lifecycle after any canonical assistant completion."""
        if self._application_context is not None and not manual_import_is_reusable(
            message,
            self._application_context.definition.context_policy.sidecar.manual_import_reuse,
        ):
            return
        if self._memory_extraction is None and self._memory_lifecycle is None:
            return

        async def run() -> None:
            try:
                if self._memory_lifecycle is not None:
                    await anyio.to_thread.run_sync(
                        lambda: self._memory_lifecycle.after_completed(
                            message,
                            tuple(selected_memory_ids),
                            application_context=self._application_context,
                        )
                    )
                elif self._memory_extraction is not None:
                    await anyio.to_thread.run_sync(
                        lambda: self._memory_extraction.run(
                            message, application_context=self._application_context
                        )
                    )
            except Exception as error:  # noqa: BLE001 - optional post-completion work
                logger.info(
                    "Memory post-turn failed request_id=%s error_class=%s",
                    request_id,
                    type(error).__name__,
                )

        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            asyncio.run(run())
            return
        task = loop.create_task(run(), name="post-completion-memory-extraction")
        self._post_completion_tasks.add(task)
        task.add_done_callback(self._post_completion_tasks.discard)

    async def _abandon_before_start(self, turn: _PreparedTurn) -> None:
        await self._fail(turn.assistant, "client_cancelled", "")
        logger.info("Chat stream abandoned before start request_id=%s", turn.request_id)

    def _recover_stale_turn(self, conversation_id: UUID) -> None:
        now = datetime.now(UTC)
        self._messages.recover_stale_turn(
            owner_id=self._owner_id,
            conversation_id=conversation_id,
            stale_before=now - timedelta(seconds=self._stale_stream_after_seconds),
            updated_at=now,
        )

    async def _stream_events(
        self, turn: _PreparedTurn, completed_turn: list[Message]
    ) -> AsyncIterator[TurnEvent]:
        started_at = monotonic()
        parts: list[str] = []
        content_length = 0
        terminal = False
        reasoning = turn.reasoning
        generation_metadata: GenerationMetadata | None = None

        def require_current_source_authority():
            require_current_client_authority()
            if not source_snapshots_current(
                turn.source_snapshots,
                self._context.permission_revalidator,
                now=datetime.now(UTC),
            ):
                raise ContextPreparationError("context_source_authority_changed")

        try:
            # Keep creation events inside the protected lifecycle. A disconnect
            # while sending either event must fail the already-persisted turn.
            for message in turn.created:
                await self._require_output_authority(turn.source_snapshots)
                yield TurnMessageCreated(message)

            def revalidate_send():
                require_current_source_authority()
                if external_conversation_namespace():
                    authorize_base_disclosure(self._application_context)
                    remaining(turn.deadline)
                if reasoning is not None:
                    if not self._context.settings.reasoning_enabled:
                        raise ContextPreparationError("reasoning_disabled")
                    authorize_base_disclosure(self._application_context)
                    remaining(turn.deadline)
                if turn.local:
                    active = self._messages.list_active(
                        owner_id=self._owner_id, conversation_id=turn.assistant.conversation_id,
                    )
                    if not active or active[-1] != turn.assistant:
                        raise ContextPreparationError("context_source_authority_changed")

            await io_call(require_current_source_authority)
            events: asyncio.Queue[GenerationEvent | Exception | None] = asyncio.Queue(maxsize=1)
            demand = asyncio.Semaphore(0)
            output_limit = self._context.settings.max_response_tokens
            extra = {}
            if reasoning is not None:
                output_limit = reasoning.policy.budget.max_output_tokens
                extra["reasoning"] = reasoning
            with (
                bind_usage_task(
                    "chat_generation",
                    request_id=(str(turn.assistant.id) if external_conversation_namespace()
                                else turn.request_id if reasoning else None),
                ),
                bind_disclosure_guard(
                    revalidate_send,
                    source_references=tuple(sorted({
                        sha256(snapshot.model_dump_json().encode()).hexdigest()
                        for snapshot in turn.source_snapshots
                    })) if external_conversation_namespace() else (),
                ),
                observe_usage(reasoning.record if reasoning else None),
            ):
                generation = turn.local.generation if turn.local else self._llm
                provider_iterator = generation.stream_events(
                    turn.history,
                    max_output_tokens=output_limit,
                    timeout_seconds=remaining(turn.deadline),
                    inference_context=turn.inference_context,
                    **extra,
                ).__aiter__()
                # One task owns the entire iterator: SDK timeout scopes and cleanup
                # may depend on task identity remaining stable across every yield.
                provider_task = asyncio.create_task(
                    _produce_deltas(provider_iterator, events, demand, request_id=turn.request_id)
                )
            try:
                while True:
                    demand.release()
                    event = await _next_provider_event(events, turn.deadline)
                    if event is None:
                        break
                    if isinstance(event, Exception):
                        raise event
                    if event.kind == "terminal":
                        generation_metadata = event.metadata
                        # Ask the producer to advance once more so terminal success
                        # is accepted only after the adapter reaches normal exhaustion.
                        demand.release()
                        tail = await _next_provider_event(events, turn.deadline)
                        if isinstance(tail, Exception):
                            raise tail
                        if tail is not None:
                            raise LLMInvalidResponseError(
                                "language model emitted data after its terminal event"
                            )
                        GenerationResult("", generation_metadata).require_success()
                        break
                    delta = event.delta
                    if not delta:
                        continue
                    if content_length + len(delta) > MAX_MESSAGE_CONTENT_CHARS:
                        raise LLMInvalidResponseError(
                            "language model response exceeded the size limit"
                        )
                    parts.append(delta)
                    content_length += len(delta)
                    await self._require_output_authority(turn.source_snapshots)
                    yield TurnDelta(message_id=turn.assistant.id, delta=delta)
            finally:
                await _cancel_provider_task(provider_task, request_id=turn.request_id)

            content = "".join(parts)
            if generation_metadata is None:
                raise LLMIncompleteGenerationError("language model ended without a terminal result")
            if not content.strip():
                raise LLMInvalidResponseError("language model response was empty")
            if reasoning is not None and not has_generation_receipt(generation_metadata):
                raise LLMIncompleteGenerationError("generation receipt was incomplete")
            fixture = fixture_attempt.get()
            if fixture is not None:
                fixture.accept(generation_metadata, turn.request_id)
            await io_call(require_current_source_authority)
            completed = await io_call(
                self._messages.update_status,
                owner_id=self._owner_id,
                conversation_id=turn.assistant.conversation_id,
                message_id=turn.assistant.id,
                status=MessageStatus.COMPLETED,
                content=content,
                model=generation_metadata.identity.model_id,
                replacement=turn.assistant.model_copy(
                    update={
                        "status": MessageStatus.COMPLETED,
                        "content": content,
                        "prepared_source_snapshots": (),
                        "model": generation_metadata.identity.model_id,
                        "attribution": TurnAttribution(
                            fact_source="server_observed",
                            execution_origin="connected_local" if turn.local else "automatic_managed",
                            connection_id=turn.local.connection_id if turn.local else None,
                            connection_revision=turn.local.connection_revision if turn.local else None,
                            package_fingerprint=turn.local.package_fingerprint if turn.local else None,
                            provider_id=generation_metadata.identity.provider_id,
                            model_id=generation_metadata.identity.model_id,
                            recorded_at=datetime.now(UTC),
                            effective_context_sensitivity=turn.effective_context_sensitivity,
                            source_message_ids=turn.selected_message_ids,
                            source_snapshots=turn.source_snapshots,
                            latency_ms=int((monotonic() - started_at) * 1000),
                            usage_source=generation_metadata.usage.source
                            if generation_metadata.usage
                            else None,
                            usage_confidence=generation_metadata.usage.confidence
                            if generation_metadata.usage
                            else None,
                            input_tokens=generation_metadata.usage.input_tokens
                            if generation_metadata.usage
                            else None,
                            output_tokens=generation_metadata.usage.output_tokens
                            if generation_metadata.usage
                            else None,
                        ),
                    }
                ),
                expected_status=MessageStatus.STREAMING,
                updated_at=datetime.now(UTC),
            )
            if completed is None:
                terminal = True
                event = self._stale_turn_event(turn.assistant)
                yield replace(event, reasoning=_reasoning_result(reasoning)) if reasoning else event
                return
            terminal = True
            completed_turn.append(completed)
            if reasoning is None and turn.local is None:
                self.schedule_post_completion(
                    completed, turn.selected_memory_ids, request_id=turn.request_id
                )
            usage = generation_metadata.usage
            logger.info(
                "Chat generation completed request_id=%s provider=%s model=%s "
                "input_tokens=%s output_tokens=%s usage_confidence=%s",
                turn.request_id,
                generation_metadata.identity.provider_id,
                generation_metadata.identity.model_id,
                usage.input_tokens if usage else None,
                usage.output_tokens if usage else None,
                usage.confidence if usage else "unavailable",
            )
            await self._require_output_authority(turn.source_snapshots)
            yield TurnCompleted(
                message=completed,
                reasoning=_reasoning_result(
                    reasoning, complete=True, usage=usage, generation_metadata=generation_metadata,
                ) if reasoning else None,
            )
        except asyncio.CancelledError:
            if not terminal:
                await self._fail(turn.assistant, "client_cancelled", "" if turn.source_snapshots else "".join(parts))
            if reasoning:
                _reasoning_result(
                    reasoning, stop="cancelled", partial=bool(parts),
                    generation_metadata=generation_metadata,
                )
            logger.info(
                "Chat stream cancelled request_id=%s error_class=CancelledError", turn.request_id
            )
            raise
        except GeneratorExit:
            if not terminal:
                await self._fail(turn.assistant, "client_cancelled", "" if turn.source_snapshots else "".join(parts))
                logger.info("Chat stream closed request_id=%s", turn.request_id)
            if reasoning and not terminal:
                _reasoning_result(
                    reasoning, stop="cancelled", partial=bool(parts),
                    generation_metadata=generation_metadata,
                )
            raise
        except ContextPreparationError as error:
            event = await self._stream_error(turn, error.code, "")
            terminal = True
            if event is not None:
                yield replace(event, reasoning=_reasoning_result(reasoning, stop="policy_denied")) if reasoning else event
        except LLMError as error:
            logger.warning(
                "Chat stream failed request_id=%s error_class=%s",
                turn.request_id,
                type(error).__name__,
            )
            event = await self._stream_error(turn, error.code, "" if turn.source_snapshots else "".join(parts))
            terminal = True
            if event is None:
                return
            if reasoning:
                usage = generation_metadata.usage if generation_metadata else None
                stop = None
                if isinstance(error, LLMTimeoutError) and not reasoning.count("streaming", "dispatch") or (
                    isinstance(error, LLMIncompleteGenerationError) and usage
                    and usage.output_tokens == reasoning.policy.budget.max_output_tokens
                ):
                    stop = "budget_exhausted"
                observation = _reasoning_result(
                    reasoning, partial=bool(parts), stop=stop, usage=usage,
                    generation_metadata=generation_metadata,
                )
                event = replace(event, reasoning=observation)
            yield event
        except Exception:  # noqa: BLE001
            logger.error(
                "Chat stream failed request_id=%s error_class=UnexpectedError", turn.request_id
            )
            event = await self._stream_error(turn, "llm_unavailable", "" if turn.source_snapshots else "".join(parts))
            terminal = True
            if event is not None:
                yield replace(event, reasoning=_reasoning_result(
                    reasoning, stop="internal_failure", generation_metadata=generation_metadata,
                )) if reasoning else event

    async def _stream_error(self, turn: _PreparedTurn, code: str, content: str) -> TurnFailed | None:
        event = await self._error_event(turn.assistant, code, content)
        if external_conversation_namespace():
            try:
                await self._require_output_authority(turn.source_snapshots)
            except ContextPreparationError:
                return None
        return event

    async def _error_event(self, assistant: Message, code: str, content: str) -> TurnFailed:
        failed = await self._fail(assistant, code, content)
        if failed is None:
            return self._stale_turn_event(assistant)
        return TurnFailed(
            message_id=failed.id,
            code=code,
            message="The response could not be completed. Please retry.",
        )

    async def _fail(self, assistant: Message, code: str, content: str) -> Message | None:
        # Persist the terminal state even inside an ASGI disconnect scope. Join
        # the write before returning so a late thread cannot race a retry.
        with anyio.CancelScope(shield=True):
            return await io_call(
                self._messages.update_status,
                owner_id=self._owner_id,
                conversation_id=assistant.conversation_id,
                message_id=assistant.id,
                status=MessageStatus.FAILED,
                content=content,
                error_code=code,
                expected_status=MessageStatus.STREAMING,
                updated_at=datetime.now(UTC),
            )

    @staticmethod
    def _stale_turn_event(assistant: Message) -> TurnFailed:
        return TurnFailed(
            message_id=assistant.id,
            code="turn_interrupted",
            message="The response was interrupted. Please refresh and retry.",
        )

    @staticmethod
    def _ensure_no_streaming_turn(active: Sequence[Message]) -> None:
        if any(
            message.status in {MessageStatus.STREAMING, MessageStatus.PENDING} for message in active
        ):
            raise ConversationConflictError("a response is already in progress")

    def _new_message(
        self,
        *,
        conversation_id: UUID,
        role: MessageRole,
        content: str,
        status: MessageStatus,
        now: datetime,
        parent_message_id: UUID | None = None,
        supersedes_message_id: UUID | None = None,
        message_id: UUID | None = None,
        continuation_digest: str | None = None,
    ) -> Message:
        return Message(
            id=message_id or uuid4(),
            conversation_id=conversation_id,
            owner_id=self._owner_id,
            application_id=(
                self._application_context.scope.application_id
                if self._application_context is not None
                else "personal_ai"
            ),
            workspace_id=(
                self._application_context.scope.workspace_id
                if self._application_context is not None
                else None
            ),
            role=role,
            content=content,
            status=status,
            created_at=now,
            parent_message_id=parent_message_id,
            supersedes_message_id=supersedes_message_id,
            continuation_digest=continuation_digest,
        )

    def _replay_completed_continuation(
        self, conversation_id: UUID, assistant: Message, reasoning: Observation | None = None,
    ) -> AsyncIterator[TurnEvent]:
        async def replay():
            snapshots = source_snapshots_for_message(assistant)
            user = self.get_message(conversation_id, uuid5(assistant.id, "user"))
            try:
                for message in (user, assistant):
                    await self._require_output_authority(snapshots, message=assistant)
                    yield TurnMessageCreated(message)
                await self._require_output_authority(snapshots, message=assistant)
                yield TurnDelta(message_id=assistant.id, delta=assistant.content)
                await self._require_output_authority(snapshots, message=assistant)
                yield TurnCompleted(message=assistant, reasoning=reasoning)
            except ContextPreparationError as error:
                if not external_conversation_namespace():
                    yield TurnFailed(
                        message_id=assistant.id,
                        code=error.code,
                        message="The response could not be completed. Please retry.",
                    )

        return replay()

    async def _require_output_authority(self, snapshots, *, message: Message | None = None) -> None:
        """Recheck external identity and source rights immediately before disclosure."""
        if (
            is_external_client_request()
            and message is not None
            and message.role is MessageRole.ASSISTANT
            and message.content
            and message.attribution is None
            and message.execution is None
        ):
            raise ContextPreparationError("context_source_authority_changed")
        if not is_external_client_request() and not any(
            source_snapshot_is_application_plan(snapshot)
            or snapshot.provider_id in {"global_profile", "retrieval_context"}
            or "global_profile" in snapshot.source_classes
            or any(dep.permission_id.startswith("retrieval_context:")
                   for dep in snapshot.permission_dependencies)
            for snapshot in snapshots
        ):
            return

        def current():
            require_current_client_authority()
            if not source_snapshots_current(
                snapshots,
                self._context.permission_revalidator,
                now=datetime.now(UTC),
            ):
                raise ContextPreparationError("context_source_authority_changed")

        await io_call(current)
