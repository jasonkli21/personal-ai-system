"""Shared synthetic fixtures for context sources tests."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel, ConfigDict

from personal_ai.applications.contracts import (
    ApplicationContextPolicy,
    ApplicationContextRequest,
    ApplicationDefinition,
    CapabilityRegistration,
    ContextFieldPolicy,
    ContextOperationPolicy,
    ContextProviderPolicy,
)
from personal_ai.applications.registry import ApplicationRegistry
from personal_ai.auth.scope import RequestScope
from personal_ai.context.providers import (
    ContextEntityReference,
    ContextFieldSensitivity,
    ContextItem,
    ContextOperationSpec,
    ContextPermissionDependency,
    ContextProviderError,
    ContextProviderSpec,
    ContextSelection,
    ContextSourceReference,
)
from personal_ai.entities import Message, MessageRole, MessageStatus
from personal_ai.evidence.contracts import Evidence, SourceObservation
from personal_ai.memory.contracts import (
    DerivedMemory,
    DerivedMemorySource,
    Memory,
    normalize,
)

NOW = datetime.now(UTC)


class SyntheticDomainPayload(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str | None = None
    availability: str | None = None


class SyntheticContextProvider:
    spec = ContextProviderSpec(
        provider_id="synthetic.context",
        source_class="domain_current",
        source_version="synthetic-domain-v1",
        operations=(
            ContextOperationSpec(
                operation="current",
                allowed_fields=("name", "availability"),
                accepts_entity_refs=True,
                maximum_window_seconds=86_400,
                maximum_results=2,
                maximum_bytes=8_192,
                maximum_timeout_seconds=2,
            ),
        ),
        maximum_items_per_call=2,
    )

    def __init__(self, *, fail: str | None = None) -> None:
        self.fail = fail
        self.calls: list[tuple[tuple[str, ...], int, int]] = []

    def validate_selection(self, selection, inputs):
        assert inputs.scope.application_id == "synthetic"
        assert selection.operation == "current"

    def fetch(self, selection, scope, *, deadline):
        self.calls.append((selection.fields, selection.max_results, selection.max_bytes))
        if self.fail:
            raise ContextProviderError(self.fail)
        reference = ContextEntityReference(
            entity_type="stay",
            entity_id="fixture-stay-1",
            application_id=scope.application_id,
            workspace_id=scope.workspace_id,
        )
        return (
            ContextItem(
                source_class="domain_current",
                provider_id=self.spec.provider_id,
                source_id="synthetic-stays",
                source_version="fixture-7",
                item_id="stay-1",
                owner_id=scope.owner_id,
                application_id=scope.application_id,
                workspace_id=scope.workspace_id,
                entity_refs=(reference,),
                authority="authoritative",
                observed_at=NOW,
                effective_at=NOW,
                expires_at=NOW + timedelta(days=1),
                sensitivity=("sensitive" if "availability" in selection.fields else "personal"),
                field_sensitivity=tuple(
                    ContextFieldSensitivity(field=field, sensitivity=sensitivity)
                    for field, sensitivity in (
                        ("name", "personal"),
                        ("availability", "sensitive"),
                    )
                    if field in selection.fields
                ),
                source_refs=(
                    ContextSourceReference(kind="record", reference_id="stay-1-v7"),
                ),
                permission_dependencies=(
                    ContextPermissionDependency(
                        permission_id="synthetic.read_stays",
                        version="v1",
                        purpose="read the selected synthetic stay",
                    ),
                ),
                payload=SyntheticDomainPayload(
                    name="Juniper House (synthetic)" if "name" in selection.fields else None,
                    availability="available" if "availability" in selection.fields else None,
                ),
            ),
        )


def synthetic_context(*provider_ids: str, tools=(), scope=None):
    policy_provider_ids = (*provider_ids, *(item.capability_id for item in tools))
    synthetic_policies = tuple(
        ContextProviderPolicy(
            provider_id=provider_id,
            operations=(
                ContextOperationPolicy(
                    operation="current",
                    fields=(
                        ContextFieldPolicy(field="name", sensitivity="personal"),
                        ContextFieldPolicy(field="availability", sensitivity="sensitive"),
                    ),
                    allow_dynamic_fields=True,
                    dynamic_sensitivity="sensitive",
                    allow_empty_fields=True,
                    sensitivity="personal",
                ),
                ContextOperationPolicy(
                    operation="history",
                    fields=(
                        ContextFieldPolicy(field="name", sensitivity="personal"),
                        ContextFieldPolicy(field="availability", sensitivity="sensitive"),
                    ),
                    allow_dynamic_fields=True,
                    dynamic_sensitivity="sensitive",
                    allow_empty_fields=True,
                    sensitivity="personal",
                ),
            ) if provider_id == "synthetic.context" else tuple(
                ContextOperationPolicy(
                    operation=operation,
                    allow_dynamic_fields=True,
                    dynamic_sensitivity="sensitive",
                    allow_empty_fields=True,
                    sensitivity="sensitive",
                )
                for operation in ("profile", "current", "entity", "history", "search")
            ),
        )
        for provider_id in policy_provider_ids
    )
    base_policy = ApplicationContextPolicy()
    definition = ApplicationDefinition(
        application_id="synthetic",
        display_name="Synthetic",
        memory_namespace="synthetic",
        context_provider_ids=provider_ids,
        tool_ids=tuple(item.capability_id for item in tools),
        context_policy=ApplicationContextPolicy(
            version="synthetic-test-context-policy-v1",
            provider_policies=(*base_policy.provider_policies, *synthetic_policies),
        ),
    )
    provider_capabilities = tuple(
        CapabilityRegistration(
            capability_id=provider_id,
            kind="context_provider",
            available=True,
        )
        for provider_id in provider_ids
    )
    registry = ApplicationRegistry((definition,), (*provider_capabilities, *tools))
    request_scope = scope or RequestScope(
        owner_id="owner-1", request_id="request-1", application_id="synthetic"
    )
    registration = registry.registration("synthetic")
    return ApplicationContextRequest(
        definition=definition,
        scope=request_scope,
        context_provider_capabilities=registration.context_providers,
        tool_capabilities=registration.tools,
    )


def selection(**updates):
    values = {
        "provider_id": "synthetic.context",
        "operation": "current",
        "fields": ("name", "availability"),
        "max_results": 1,
        "max_bytes": 4_096,
        "timeout_seconds": 1,
    }
    values.update(updates)
    return ContextSelection(**values)


def _memory_record(scope, *, content="I prefer metric units.", status="active"):
    source_message_id = uuid4()
    return Memory(
        id=uuid4(),
        owner_id=scope.owner_id,
        memory_type="preference",
        content=content,
        confidence=0.9,
        source_message_ids=(source_message_id,),
        rationale_code="user_preference",
        normalized_content=normalize(content),
        status=status,
        source_conversation_id=uuid4(),
        source_turn_id=uuid4(),
        source_fingerprint=sha256(str(source_message_id).encode()).hexdigest(),
        observed_at=NOW,
        effective_at=NOW,
        created_at=NOW,
        embedding=(1.0, 0.0),
        embedding_model="fixture-v1",
        embedding_dimensions=2,
        application_id=scope.application_id,
        workspace_id=scope.workspace_id,
        scope_version=2,
    )


def _derived_memory_record(scope):
    memory_ids = (UUID(int=21), UUID(int=22))
    sources = tuple(
        DerivedMemorySource(
            memory_id=identifier,
            source_fingerprint=f"{index:x}" * 64,
            source_conversation_id=UUID(int=31 + index),
            source_turn_id=UUID(int=41 + index),
            source_message_ids=(UUID(int=51 + index),),
            excerpt="I like tea",
        )
        for index, identifier in enumerate(memory_ids, start=1)
    )
    namespace = [] if scope.application_id == "personal_ai" and scope.workspace_id is None else [
        scope.application_id,
        scope.workspace_id or "",
    ]
    identity_key = sha256(
        "\0".join(
            [scope.owner_id, *namespace, "extractive-v1"]
            + [f"{item.memory_id}:{item.source_fingerprint}" for item in sources]
        ).encode()
    ).hexdigest()
    content = "Historical personal context from repeated user statements:\nI like tea\nI like tea"
    return DerivedMemory(
        id=uuid5(NAMESPACE_URL, "personal-ai-derived-memory:" + identity_key),
        owner_id=scope.owner_id,
        application_id=scope.application_id,
        workspace_id=scope.workspace_id,
        memory_type="preference",
        content=content,
        normalized_content=normalize(content),
        confidence=0.8,
        importance=0.7,
        effective_at=NOW,
        created_at=NOW,
        embedding=(1.0, 0.0),
        embedding_model="fixture-v1",
        embedding_dimensions=2,
        source_memory_ids=memory_ids,
        sources=sources,
        source_set_identity=identity_key,
        derivation_policy_version="extractive-v1",
        rationale_code="repeated_explicit_preference",
    )


def _conversation_history(count: int, *, summary_content="Historical summary"):
    conversation_id = uuid4()
    messages = []
    for index in range(count // 2):
        user = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            owner_id="local",
            role=MessageRole.USER,
            content=f"question {index}",
            status=MessageStatus.COMPLETED,
            created_at=NOW + timedelta(seconds=index * 2),
            application_id="personal_ai",
        )
        assistant = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            owner_id="local",
            role=MessageRole.ASSISTANT,
            content=f"answer {index}",
            status=MessageStatus.COMPLETED,
            parent_message_id=user.id,
            created_at=NOW + timedelta(seconds=index * 2 + 1),
            application_id="personal_ai",
        )
        messages.extend((user, assistant))
    if count % 2:
        messages.append(
            Message(
                id=uuid4(),
                conversation_id=conversation_id,
                owner_id="local",
                role=MessageRole.USER,
                content="one more question",
                status=MessageStatus.COMPLETED,
                created_at=NOW + timedelta(seconds=count),
                application_id="personal_ai",
            )
        )
    from personal_ai.context.contracts import ConversationSummary, fingerprint

    active = tuple(messages)
    ids = tuple(message.id for message in active)
    summary = ConversationSummary(
        id=uuid4(),
        conversation_id=conversation_id,
        owner_id="local",
        application_id="personal_ai",
        workspace_id=None,
        content=summary_content,
        source_message_ids=ids,
        source_fingerprint=fingerprint(active),
        coverage_message_ids=ids,
        coverage_fingerprint=fingerprint(active, include_state=True),
        covers_through_message_id=ids[-1],
        source_token_count=100,
        summary_token_count=10,
        model="fixture",
        created_at=NOW,
    )
    return active, summary


def _research_case(scope, *, observation_overrides=(), source_ids_override=None):
    session_id = uuid4()
    passage = "A bounded synthetic evidence passage."
    fingerprint = sha256(" ".join(passage.split()).encode()).hexdigest()
    observations = []
    for index in range(len(observation_overrides) or 1):
        overrides = dict(observation_overrides[index]) if observation_overrides else {}
        observations.append(
            SourceObservation(
                id=overrides.pop("id", uuid4()),
                session_id=overrides.pop("session_id", session_id),
                query_id=uuid4(),
                owner_id=overrides.pop("owner_id", scope.owner_id),
                application_id=overrides.pop("application_id", scope.application_id),
                workspace_id=overrides.pop("workspace_id", scope.workspace_id),
                canonical_url=overrides.pop("canonical_url", f"https://example.org/source-{index}"),
                title="Synthetic source",
                provider="fake",
                observed_at=NOW,
                content_fingerprint=overrides.pop("content_fingerprint", fingerprint),
                status=overrides.pop("status", "accepted"),
                attempt_id=uuid4(),
                **overrides,
            )
        )
    observation_ids = tuple(item.id for item in observations)
    evidence_ids = (
        tuple(source_ids_override)
        if source_ids_override is not None
        else observation_ids
    )
    evidence = Evidence(
        id=uuid4(),
        session_id=session_id,
        owner_id=scope.owner_id,
        application_id=scope.application_id,
        workspace_id=scope.workspace_id,
        source_observation_ids=evidence_ids,
        passage=passage,
        content_fingerprint=fingerprint,
        observed_at=NOW - timedelta(minutes=1),
        expires_at=NOW + timedelta(days=1),
        expiry_policy="current",
    )
    return evidence, tuple(observations)
