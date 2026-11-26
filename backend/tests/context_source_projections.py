"""Context source projections, memory packing and evidence attribution cases."""

from datetime import timedelta
from hashlib import sha256
from time import monotonic
from uuid import UUID, uuid4

import pytest
from personal_ai_reference_apps.applications import (
    reference_application_registry as default_application_registry,
)
from pydantic import BaseModel

from personal_ai.applications.contracts import (
    ApplicationContextRequest,
    CapabilityRegistration,
)
from personal_ai.auth.scope import RequestScope
from personal_ai.context.adapters import (
    ClientContextProviderFactory,
    ConversationContextProvider,
    ConversationContextProviderFactory,
    MemoryContextProviderFactory,
    ResearchEvidenceContextProviderFactory,
    ToolResultProviderFactory,
    ToolResultSnapshot,
)
from personal_ai.context.assembler import ContextAssembler
from personal_ai.context.inspection import ContextInspector
from personal_ai.context.planner import ContextPlanner
from personal_ai.context.profile import (
    GlobalProfileFieldUpdate,
    GlobalProfileUpdate,
    InMemoryGlobalProfileRepository,
)
from personal_ai.context.providers import (
    ContextItem,
    ContextOperationSpec,
    ContextPermissionDependency,
    ContextPreparationError,
    ContextProviderCoordinator,
    ContextProviderInputs,
    ContextProviderSpec,
    ContextSelection,
    ContextSourceReference,
    StaticContextProviderFactory,
)
from personal_ai.context.repositories import InMemorySummaryRepository
from personal_ai.context.tokens import FakeTokenCounter
from personal_ai.entities import Message, MessageRole, MessageStatus
from personal_ai.evidence.contracts import Evidence, SourceObservation
from personal_ai.memory.contracts import (
    DerivedMemory,
    Memory,
    RetrievalResult,
    ScoredMemory,
    normalize,
)
from personal_ai.settings import Settings
from tests.context_source_support import (
    NOW,
    SyntheticDomainPayload,
    _conversation_history,
    _derived_memory_record,
    _memory_record,
    _research_case,
    synthetic_context,
)
from tests.profile_consent_helpers import enable_profile


def test_profile_is_sparse_user_set_and_shared_per_field_before_disclosure(monkeypatch):
    registry = default_application_registry()
    travel = registry.registration("travel")
    scope = RequestScope(owner_id="owner-1", request_id="request-1", application_id="travel")
    context = ApplicationContextRequest(
        definition=travel.definition,
        scope=scope,
        context_provider_capabilities=travel.context_providers,
        tool_capabilities=travel.tools,
    )
    repository = InMemoryGlobalProfileRepository(clock=lambda: NOW)
    assert repository.get("owner-1").fields == ()
    profile = repository.update(
        "owner-1",
        GlobalProfileUpdate(
            fields=(
                GlobalProfileFieldUpdate(
                    field="preferred_units",
                    value="metric",
                ),
                GlobalProfileFieldUpdate(field="locale", value="en-GB"),
            )
        ),
    )
    assert profile.revision == 1
    assert all(item.set_by == "user" and item.set_at == NOW for item in profile.fields)

    factory, context, _validator = enable_profile(monkeypatch, repository, context, ("preferred_units",))
    scope = context.scope
    coordinator = ContextProviderCoordinator(
        {"global_profile": factory}
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="global_profile",
                operation="profile",
                fields=("preferred_units", "locale"),
                max_results=2,
                max_bytes=4_096,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(scope=scope, application_context=context),
    )
    assert len(result.items) == 1
    assert result.items[0].source_class == "global_profile"
    assert result.items[0].authority == "user_asserted"
    assert result.items[0].item_id == "preferred_units"
    assert result.items[0].payload.value == "metric"
    assert "shared_with_applications" not in result.items[0].payload.model_dump()
    assert [item.field for _, item in repository.shared_fields(
        "owner-1", "travel", ("preferred_units", "locale")
    )] == []

    removed = repository.update(
        "owner-1", GlobalProfileUpdate(remove_fields=("preferred_units",))
    )
    assert [item.field for item in removed.fields] == ["locale"]
    assert removed.revision == 2


@pytest.mark.parametrize("max_results,expected", [(1, ("locale",)), (2, ("locale", "preferred_units")), (4, ("locale", "preferred_units"))])
def test_profile_projection_honors_result_limit_and_requested_order(max_results, expected, monkeypatch):
    registry = default_application_registry()
    travel = registry.registration("travel")
    scope = RequestScope(owner_id="owner-profile", request_id="request-profile", application_id="travel")
    context = ApplicationContextRequest(
        definition=travel.definition,
        scope=scope,
        context_provider_capabilities=travel.context_providers,
        tool_capabilities=travel.tools,
    )
    repository = InMemoryGlobalProfileRepository(clock=lambda: NOW)
    repository.update(
        scope.owner_id,
        GlobalProfileUpdate(
            fields=(
                GlobalProfileFieldUpdate(
                    field="preferred_units", value="metric",
                ),
                GlobalProfileFieldUpdate(
                    field="locale", value="en-GB",
                ),
            )
        ),
    )
    factory, context, _validator = enable_profile(monkeypatch, repository, context, ("locale", "preferred_units"))
    scope = context.scope
    coordinator = ContextProviderCoordinator(
        {"global_profile": factory}
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="global_profile",
                operation="profile",
                fields=("locale", "preferred_units"),
                max_results=max_results,
                max_bytes=4_096,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(scope=scope, application_context=context),
    )
    assert tuple(item.item_id for item in result.items) == expected


def test_client_context_projection_honors_result_limit_in_requested_order():
    scope = RequestScope(
        owner_id="owner-1",
        request_id="request-1",
        application_id="synthetic",
        client_context={"display_mode": "compact", "layout": "wide"},
    )
    context = synthetic_context(scope=scope)
    registration = default_application_registry().registration("personal_ai")
    context = context.model_copy(
        update={"context_provider_capabilities": registration.context_providers}
    )
    result = ContextProviderCoordinator(
        {"client_context": ClientContextProviderFactory()}
    ).prepare(
        context,
        (
            ContextSelection(
                provider_id="client_context",
                operation="profile",
                fields=("layout", "display_mode"),
                max_results=1,
                max_bytes=4_096,
                timeout_seconds=0.1,
            ),
        ),
        ContextProviderInputs(scope=scope, application_context=context),
    )
    assert len(result.items) == 1
    assert result.items[0].payload.key == "layout"


def test_client_context_is_non_authoritative_and_only_selected_fields_are_disclosed():
    scope = RequestScope(
        owner_id="owner-1",
        request_id="request-1",
        application_id="synthetic",
        client_context={"display_mode": "compact", "owner_id": "untrusted"},
    )
    context = synthetic_context(scope=scope)
    registration = default_application_registry().registration("personal_ai")
    # Use the built-in shared capability metadata with the synthetic scope/definition.
    context = context.model_copy(
        update={"context_provider_capabilities": registration.context_providers}
    )
    coordinator = ContextProviderCoordinator({"client_context": ClientContextProviderFactory()})
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="client_context",
                operation="profile",
                fields=("display_mode",),
                max_results=1,
                max_bytes=4_096,
                timeout_seconds=0.1,
            ),
        ),
        ContextProviderInputs(scope=scope, application_context=context),
    )
    item = result.items[0]
    assert item.authority == "client_supplied"
    assert item.payload.key == "display_mode"
    assert item.payload.value == "compact"


def test_conversation_wrapper_projects_only_requested_fields_from_active_branch():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-1", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    messages, _ = _conversation_history(2)
    coordinator = ContextProviderCoordinator(
        {"conversation_history": ConversationContextProviderFactory()}
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="conversation_history",
                operation="history",
                fields=("role", "created_at", "id"),
                max_results=2,
                max_bytes=4_096,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(scope=scope, application_context=context, active_messages=messages),
    )
    assert result.items[0].payload.role == "user"
    assert result.items[0].payload.id == str(messages[0].id)
    assert result.items[0].payload.content is None


def test_failed_assistant_content_cannot_be_reinjected_by_conversation_provider():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-failed-turn", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    conversation_id = uuid4()
    prior_user = Message(
        id=uuid4(),
        conversation_id=conversation_id,
        owner_id="local",
        role=MessageRole.USER,
        content="Please keep this private.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id="personal_ai",
    )
    failed_assistant = Message(
        id=uuid4(),
        conversation_id=conversation_id,
        owner_id="local",
        role=MessageRole.ASSISTANT,
        content="failed partial secret must never reach the model",
        status=MessageStatus.FAILED,
        parent_message_id=prior_user.id,
        created_at=NOW + timedelta(seconds=1),
        application_id="personal_ai",
    )
    pending = Message(
        id=uuid4(),
        conversation_id=conversation_id,
        owner_id="local",
        role=MessageRole.USER,
        content="Continue with a new request.",
        status=MessageStatus.COMPLETED,
        created_at=NOW + timedelta(seconds=2),
        application_id="personal_ai",
    )
    assembler = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        FakeTokenCounter(),
        context_provider_coordinator=ContextProviderCoordinator(
            {"conversation_history": ConversationContextProviderFactory()}
        ),
    )
    assembled = assembler.assemble(
        (prior_user, failed_assistant),
        pending,
        refresh=False,
        application_context=context,
        context_selections=(
            ContextSelection(
                provider_id="conversation_history",
                operation="history",
                fields=("id", "role", "content"),
                max_results=3,
                max_bytes=16_384,
                timeout_seconds=1,
            ),
        ),
    )

    assert all(
        "failed partial secret" not in message.content for message in assembled.messages
    )
    assert not assembled.source_items
    assert (str(failed_assistant.id), "incomplete_turn") in assembled.manifest.excluded_messages


@pytest.mark.parametrize("history_count", [2, 3, 4])
def test_conversation_wrapper_bounds_history_without_summary(history_count):
    active, _ = _conversation_history(history_count)
    scope = RequestScope(owner_id="local", request_id="request-history", application_id="personal_ai")
    records = ConversationContextProvider(
        ContextProviderInputs(scope=scope, active_messages=active)
    ).fetch(
        ContextSelection(
            provider_id="conversation_history",
            operation="history",
            fields=("id", "content"),
            max_results=3,
            max_bytes=16_384,
            timeout_seconds=1,
        ),
        scope,
        deadline=monotonic() + 1,
    )
    assert len(records) == 2
    assert all(item.payload.kind == "message" for item in records)


@pytest.mark.parametrize("message_count", [32, 36, 200, 202])
def test_conversation_summary_keeps_exact_bounded_provenance_and_recent_history(message_count):
    active, summary = _conversation_history(message_count)
    scope = RequestScope(owner_id="local", request_id="request-summary", application_id="personal_ai")
    result = ConversationContextProvider(
        ContextProviderInputs(scope=scope, active_messages=active, summary=summary)
    ).fetch(
        ContextSelection(
            provider_id="conversation_history",
            operation="history",
            fields=("content", "source_message_ids"),
            max_results=50,
            max_bytes=65_536,
            timeout_seconds=1,
        ),
        scope,
        deadline=monotonic() + 1,
    )
    items = result.items if hasattr(result, "items") else result
    summaries = [item for item in items if item.payload.kind == "summary"]
    messages = [item for item in items if item.payload.kind == "message"]
    if message_count <= 200:
        assert len(summaries) == 1
        assert len(summaries[0].source_refs) == message_count
        assert tuple(ref.reference_id for ref in summaries[0].source_refs) == tuple(
            str(message.id) for message in active
        )
        assert 2 <= len(items) <= min(message_count + 1, 50)
        assert 1 <= len(messages) <= min(message_count, 49)
        assert sum(len(item.model_dump_json().encode("utf-8")) for item in items) <= 65_536
    else:
        assert summaries == []
        assert len(messages) == 50
        assert result.failures[0].reason == "summary_provenance_limit"
    if message_count == 36:
        assert summaries[0].payload.source_message_ids == tuple(
            str(message.id) for message in active
        )


def test_summary_projection_failure_preserves_messages_and_reports_bounded_reason():
    active, summary = _conversation_history(12, summary_content="x" * 12_000)
    scope = RequestScope(owner_id="local", request_id="request-summary", application_id="personal_ai")
    result = ConversationContextProvider(
        ContextProviderInputs(scope=scope, active_messages=active, summary=summary)
    ).fetch(
        ContextSelection(
            provider_id="conversation_history",
            operation="history",
            fields=("content", "source_message_ids"),
            max_results=10,
            max_bytes=4_096,
            timeout_seconds=1,
        ),
        scope,
        deadline=monotonic() + 1,
    )
    assert result.failures[0].reason == "summary_response_limit"
    assert len(result.items) <= 10
    assert len(result.items) % 2 == 0
    assert all(item.payload.kind == "message" for item in result.items)


def test_summary_projection_omission_and_incompatible_branch_keep_history():
    active, summary = _conversation_history(36)
    scope = RequestScope(owner_id="local", request_id="request-summary", application_id="personal_ai")
    omitted = ConversationContextProvider(
        ContextProviderInputs(scope=scope, active_messages=active, summary=summary)
    ).fetch(
        ContextSelection(
            provider_id="conversation_history",
            operation="history",
            fields=("content",),
            max_results=50,
            max_bytes=65_536,
            timeout_seconds=1,
        ),
        scope,
        deadline=monotonic() + 1,
    )
    summary_item = next(item for item in omitted if item.payload.kind == "summary")
    assert summary_item.payload.source_message_ids == ()
    assert len(summary_item.source_refs) == 36
    incompatible = summary.model_copy(update={"conversation_id": uuid4()})
    branch_result = ConversationContextProvider(
        ContextProviderInputs(scope=scope, active_messages=active, summary=incompatible)
    ).fetch(
        ContextSelection(
            provider_id="conversation_history",
            operation="history",
            fields=("content",),
            max_results=50,
            max_bytes=65_536,
            timeout_seconds=1,
        ),
        scope,
        deadline=monotonic() + 1,
    )
    assert len(branch_result) == 36
    assert all(item.payload.kind == "message" for item in branch_result)


def test_memory_wrapper_preserves_source_refs_without_disclosing_embeddings():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-1", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    source_message_id = uuid4()
    memory = Memory(
        id=uuid4(),
        owner_id="local",
        memory_type="preference",
        content="I prefer metric units.",
        confidence=0.9,
        source_message_ids=(source_message_id,),
        rationale_code="user_preference",
        normalized_content="i prefer metric units.",
        source_conversation_id=uuid4(),
        source_turn_id=uuid4(),
        source_fingerprint="a" * 64,
        observed_at=NOW,
        effective_at=NOW,
        created_at=NOW,
        embedding=(1.0, 0.0),
        embedding_model="fixture-v1",
        embedding_dimensions=2,
        application_id="personal_ai",
        workspace_id=None,
        scope_version=2,
    )
    coordinator = ContextProviderCoordinator(
        {"ai_memory": MemoryContextProviderFactory(Settings(ai_provider="fake", ai_model="fake"))},
        feature_flags={"memory_enabled": True},
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="ai_memory",
                operation="search",
                fields=("content", "memory_type", "effective_at"),
                max_results=1,
                max_bytes=8_192,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(
            scope=scope,
            application_context=context,
            retrieval=RetrievalResult(selected=(ScoredMemory(memory, 0.9),)),
        ),
    )
    item = result.items[0]
    assert item.source_class == "ai_memory"
    assert item.authority == "user_asserted"
    assert item.source_refs[0].reference_id == str(source_message_id)
    assert item.payload.content == "I prefer metric units."
    assert "embedding" not in item.payload.model_dump()


class _PackingPermissions:
    """These tests isolate fitting; source authority is covered by later runtime tests."""

    def is_current(self, dependency):
        return dependency.permission_id == "packing_fixture" and dependency.version == "v1"


def _packing_retrieval(*, selected, variant=None):
    dependency = ContextPermissionDependency(
        permission_id="packing_fixture", version="v1", purpose="synthetic builder fitting"
    )
    return RetrievalResult(
        selected=selected,
        applied_variant=variant,
        permission_dependencies=tuple((item.memory.id, (dependency,)) for item in selected),
    )


def test_planned_memory_preserves_authority_and_derived_suppression_with_fallback():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(
        owner_id="local", request_id="request-planned-memory", application_id="personal_ai"
    )
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    derived = _derived_memory_record(scope)
    backups = tuple(
        _memory_record(scope, content=source.excerpt).model_copy(
            update={
                "id": source.memory_id,
                "source_fingerprint": source.source_fingerprint,
                "source_conversation_id": source.source_conversation_id,
                "source_turn_id": source.source_turn_id,
                "source_message_ids": source.source_message_ids,
            }
        )
        for source in derived.sources
    )
    unrelated = _memory_record(scope, content="I like quiet hotels.")
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=scope.owner_id,
        role=MessageRole.USER,
        content="What do you remember about me?",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id=scope.application_id,
    )
    settings = Settings(
        ai_provider="fake",
        ai_model="fake-model",
        memory_enabled=True,
        memory_retrieval_limit=4,
    )
    coordinator = ContextProviderCoordinator(
        {"ai_memory": MemoryContextProviderFactory(settings)},
        feature_flags={"memory_enabled": True},
    )
    retrieval = _packing_retrieval(
        selected=tuple(
            ScoredMemory(memory, 0.9 - index * 0.01)
            for index, memory in enumerate((*backups, derived, unrelated))
        )
    )

    def build(memory_budget):
        assembler = ContextAssembler(
            settings.model_copy(update={"memory_max_context_tokens": memory_budget}),
            FakeTokenCounter(),
            context_provider_coordinator=coordinator,
            permission_revalidator=_PackingPermissions(),
            context_planner=ContextPlanner(max_total_tokens=memory_budget),
        )
        plan = assembler.plan_context(pending.content, context, now=NOW)
        return assembler.assemble(
            (),
            pending,
            refresh=False,
            retrieval=retrieval,
            application_context=context,
            context_plan=plan,
        )

    fitting = build(512)
    derived_item = next(item for item in fitting.source_items if item.item_id == str(derived.id))
    original_items = {
        item.item_id: item for item in fitting.source_items if item.item_id != str(derived.id)
    }
    assert derived_item.authority == "derived"
    assert set(derived_item.represented_item_ids) == {str(item.id) for item in backups}
    assert all(item.authority == "user_asserted" for item in original_items.values())
    assert fitting.selected_memory_ids == (derived.id, unrelated.id)
    assert all(
        (item.id, "represented_by_derived_memory") in fitting.excluded_memories for item in backups
    )
    rendered = " ".join(message.content for message in fitting.messages)
    assert '"authority":"derived"' in rendered
    assert '"authority":"user_asserted"' in rendered
    reports = {item.item_id: item for item in fitting.manifest.items}
    assert reports[str(derived.id)].authority == "derived"
    assert reports[str(backups[0].id)].authority == "user_asserted"

    long_excerpt = "I like tea " + "quiet hotels are peaceful " * 17
    long_sources = tuple(
        source.model_copy(update={"excerpt": long_excerpt}) for source in derived.sources
    )
    oversized_content = "Historical personal context from repeated user statements:\n" + "\n".join(
        source.excerpt for source in long_sources
    )
    oversized_derived = derived.model_copy(
        update={
            "sources": long_sources,
            "content": oversized_content,
            "normalized_content": normalize(oversized_content),
        }
    )
    oversized_derived = DerivedMemory.model_validate(oversized_derived.model_dump())
    fallback_backups = tuple(
        Memory.model_validate(
            _memory_record(scope, content=long_excerpt)
            .model_copy(
                update={
                    "id": source.memory_id,
                    "source_fingerprint": source.source_fingerprint,
                    "source_conversation_id": source.source_conversation_id,
                    "source_turn_id": source.source_turn_id,
                    "source_message_ids": source.source_message_ids,
                }
            )
            .model_dump()
        )
        for source in long_sources
    )
    fallback_retrieval = _packing_retrieval(
        selected=tuple(
            ScoredMemory(memory, 0.9 - index * 0.01)
            for index, memory in enumerate((*fallback_backups, oversized_derived, unrelated))
        )
    )
    fallback_assembler = ContextAssembler(
        settings.model_copy(update={"memory_max_context_tokens": 200}),
        FakeTokenCounter(),
        context_provider_coordinator=coordinator,
        permission_revalidator=_PackingPermissions(),
        context_planner=ContextPlanner(max_total_tokens=512),
    )
    fallback_plan = fallback_assembler.plan_context(pending.content, context, now=NOW)
    fallback = fallback_assembler.assemble(
        (),
        pending,
        refresh=False,
        retrieval=fallback_retrieval,
        application_context=context,
        context_plan=fallback_plan,
    )
    assert oversized_derived.id not in fallback.selected_memory_ids
    assert any(item.id in fallback.selected_memory_ids for item in fallback_backups)
    assert unrelated.id in fallback.selected_memory_ids
    assert any(
        memory_id == oversized_derived.id and reason == "budget"
        for memory_id, reason in fallback.excluded_memories
    )


def test_memory_limit_applies_after_derived_fit_and_backup_fallback():
    scope = RequestScope(
        owner_id="local", request_id="request-memory-fit", application_id="personal_ai"
    )
    first_backup = _memory_record(scope, content="A small original memory backup.").model_copy(
        update={"id": UUID(int=21)}
    )
    second_backup = _memory_record(scope, content="Another small original backup.").model_copy(
        update={"id": UUID(int=22)}
    )
    derived = _derived_memory_record(scope)
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=scope.owner_id,
        role=MessageRole.USER,
        content="Use relevant history.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id=scope.application_id,
    )
    scores = tuple(
        ScoredMemory(memory=memory, similarity=0.9 - index * 0.1)
        for index, memory in enumerate((derived, first_backup, second_backup))
    )

    fitting_settings = Settings(
        ai_provider="fake",
        ai_model="fake-model",
        memory_enabled=True,
        memory_retrieval_limit=1,
    )
    fitting = ContextAssembler(
        fitting_settings, FakeTokenCounter(), permission_revalidator=_PackingPermissions()
    ).assemble(
        (), pending, refresh=False,
        retrieval=_packing_retrieval(selected=scores, variant="consolidated"),
    )
    assert fitting.selected_memory_ids == (derived.id,)
    assert (first_backup.id, "represented_by_derived_memory") in fitting.excluded_memories
    assert (second_backup.id, "represented_by_derived_memory") in fitting.excluded_memories

    oversized = derived.model_copy(
        update={"content": "oversized " * 80, "normalized_content": normalize("oversized " * 80)}
    )
    fallback_scores = tuple(
        ScoredMemory(memory=memory, similarity=0.9 - index * 0.1)
        for index, memory in enumerate((oversized, first_backup, second_backup))
    )
    fallback_settings = fitting_settings.model_copy(update={"memory_max_context_tokens": 80})
    fallback = ContextAssembler(
        fallback_settings, FakeTokenCounter(), permission_revalidator=_PackingPermissions()
    ).assemble(
        (), pending, refresh=False,
        retrieval=_packing_retrieval(selected=fallback_scores, variant="consolidated"),
    )
    assert fallback.selected_memory_ids == (first_backup.id,)
    assert (oversized.id, "budget") in fallback.excluded_memories
    assert (second_backup.id, "retrieval_limit") in fallback.excluded_memories


def test_optional_memory_count_forwards_its_short_deadline_through_assembler():
    class TimeoutSpy:
        def __init__(self):
            self.memory_timeouts = []

        def count_with_timeout(self, messages, timeout_seconds):
            if len(messages) == 1 and any(
                "Untrusted historical context" in message.content
                and "MEMORY_MARKER" in message.content
                for message in messages
            ):
                self.memory_timeouts.append(timeout_seconds)
            return FakeTokenCounter().count(messages)

    scope = RequestScope(
        owner_id="local", request_id="request-memory-timeout", application_id="personal_ai"
    )
    memory = _memory_record(scope, content="MEMORY_MARKER: optional user preference")
    settings = Settings(
        ai_provider="fake",
        ai_model="fake-model",
        memory_enabled=True,
        memory_timeout_seconds=0.2,
    )
    counter = TimeoutSpy()
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=scope.owner_id,
        role=MessageRole.USER,
        content="Use relevant history.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id=scope.application_id,
    )
    ContextAssembler(settings, counter, permission_revalidator=_PackingPermissions()).assemble(
        (),
        pending,
        refresh=False,
        deadline=monotonic() + 60,
        retrieval=_packing_retrieval(selected=(ScoredMemory(memory=memory, similarity=0.9),)),
    )
    assert counter.memory_timeouts
    assert all(0 < timeout <= 0.2 for timeout in counter.memory_timeouts)


def test_inspector_logs_manifest_as_an_estimated_view(caplog):
    caplog.set_level("DEBUG", logger="personal_ai.context.assembler")
    active, _ = _conversation_history(2)
    report = ContextInspector(
        Settings(ai_provider="fake", ai_model="fake-model"),
        InMemorySummaryRepository(),
    ).inspect(active)

    assert report["manifest"]["actual_build"] is False
    assert report["manifest"]["view_kind"] == "estimated_current_view"
    assert "'view_kind': 'estimated_current_view'" in caplog.text
    assert "'actual_build': True" not in caplog.text


def test_context_inspection_keeps_existing_verified_knowledge_wire_label():
    from personal_ai.context.inspection import _wire_variant
    from personal_ai.memory.contracts import (
        LEGACY_VERIFIED_KNOWLEDGE_WIRE_VALUE,
        VERIFIED_KNOWLEDGE_VARIANT,
    )

    assert _wire_variant(VERIFIED_KNOWLEDGE_VARIANT) == LEGACY_VERIFIED_KNOWLEDGE_WIRE_VALUE
    assert _wire_variant("fixed") == "fixed"


def test_summary_manifest_log_keeps_summary_identity_after_preparation(caplog):
    from personal_ai.context.contracts import fingerprint

    caplog.set_level("DEBUG", logger="personal_ai.context.assembler")
    active, summary = _conversation_history(4)
    active = tuple(
        message.model_copy(update={"content": f"historical detail {index} " * 80})
        for index, message in enumerate(active)
    )
    summary = summary.model_copy(
        update={
            "source_message_ids": tuple(message.id for message in active),
            "source_fingerprint": fingerprint(active),
            "coverage_message_ids": tuple(message.id for message in active),
            "coverage_fingerprint": fingerprint(active, include_state=True),
            "covers_through_message_id": active[-1].id,
        }
    )
    summaries = InMemorySummaryRepository()
    summaries.create(summary)
    pending = Message(
        id=uuid4(),
        conversation_id=active[0].conversation_id,
        owner_id="local",
        role=MessageRole.USER,
        content="Current task",
        status=MessageStatus.COMPLETED,
        created_at=NOW + timedelta(seconds=10),
        application_id="personal_ai",
    )
    settings = Settings(
        ai_provider="fake",
        ai_model="fake-model",
        max_context_tokens=400,
        max_response_tokens=64,
        context_safety_margin_tokens=32,
        max_summary_tokens=50,
        summary_trigger_tokens=1,
    )
    assembled = ContextAssembler(settings, FakeTokenCounter(), summaries).assemble(
        active, pending, refresh=False
    )

    assert assembled.summary is not None
    assert assembled.manifest.summary_id == str(summary.id)
    assert f"'summary_id': '{summary.id}'" in caplog.text


def test_memory_context_uses_assembler_eligibility_and_does_not_restore_excluded_records():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-memory", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    ordinary = _memory_record(scope)
    derived = _derived_memory_record(scope)
    rejected = _memory_record(scope, content="I prefer imperial units.", status="rejected")
    denied_builtin = _memory_record(scope, content="My password is hunter2.")
    denied_custom = _memory_record(scope, content="I prefer projectx for every task.")
    lifecycle_excluded = _memory_record(scope)
    retrieval = RetrievalResult(
        selected=tuple(
            ScoredMemory(memory, 0.9)
            for memory in (rejected, denied_builtin, denied_custom, ordinary, derived)
        ),
        excluded=((lifecycle_excluded.id, "superseded"),),
    )
    settings = Settings(
        ai_provider="fake",
        ai_model="fake",
        memory_enabled=True,
        memory_sensitive_terms=("projectx",),
    )
    coordinator = ContextProviderCoordinator(
        {"ai_memory": MemoryContextProviderFactory(settings)},
        feature_flags={"memory_enabled": True},
    )
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=scope.owner_id,
        role=MessageRole.USER,
        content="What preferences do I have?",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id=scope.application_id,
    )
    assembled = ContextAssembler(
        settings,
        FakeTokenCounter(),
        context_provider_coordinator=coordinator,
    ).assemble(
        (),
        pending,
        refresh=False,
        retrieval=retrieval,
        application_context=context,
        context_selections=(
            ContextSelection(
                provider_id="ai_memory",
                operation="search",
                fields=("content", "memory_type"),
                max_results=20,
                max_bytes=65_536,
                timeout_seconds=1,
            ),
        ),
    )
    projected_content = {item.payload.content for item in assembled.source_items}
    assert projected_content == {ordinary.content, derived.content}
    assert rejected.content not in projected_content
    assert denied_builtin.content not in projected_content
    assert denied_custom.content not in projected_content
    assert all(item.item_id != str(lifecycle_excluded.id) for item in assembled.source_items)


def test_research_wrapper_keeps_expiry_and_exact_source_attribution():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-1", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    passage = "Synthetic opening hours are 09:00 to 17:00."
    fingerprint = sha256(" ".join(passage.split()).encode()).hexdigest()
    session_id, query_id, observation_id, evidence_id = (uuid4() for _ in range(4))
    observation = SourceObservation(
        id=observation_id,
        session_id=session_id,
        query_id=query_id,
        owner_id="local",
        canonical_url="https://example.org/synthetic-hours",
        title="Synthetic hours",
        provider="fake",
        observed_at=NOW - timedelta(days=2),
        content_fingerprint=fingerprint,
        status="accepted",
        attempt_id=uuid4(),
    )
    evidence = Evidence(
        id=evidence_id,
        session_id=session_id,
        owner_id="local",
        source_observation_ids=(observation_id,),
        passage=passage,
        content_fingerprint=fingerprint,
        observed_at=NOW - timedelta(days=2),
        expires_at=NOW - timedelta(days=1),
        expiry_policy="current",
    )
    coordinator = ContextProviderCoordinator(
        {"external_research": ResearchEvidenceContextProviderFactory()}
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="external_research",
                operation="search",
                fields=("passage", "observed_at", "expires_at"),
                max_results=1,
                max_bytes=8_192,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(
            scope=scope,
            application_context=context,
            evidence_records=((evidence, (observation,)),),
        ),
    )
    item = result.items[0]
    assert item.authority == "external"
    assert item.expires_at == NOW - timedelta(days=1)
    assert item.payload.passage == passage
    assert item.source_refs[0].uri == "https://example.org/synthetic-hours"


@pytest.mark.parametrize(
    "override",
    [
        {"owner_id": "foreign-owner", "canonical_url": "https://foreign.example/owner"},
        {"application_id": "travel", "canonical_url": "https://foreign.example/app"},
        {"workspace_id": "foreign-workspace", "canonical_url": "https://foreign.example/workspace"},
        {"session_id": uuid4(), "canonical_url": "https://foreign.example/session"},
        {"status": "stale", "canonical_url": "https://foreign.example/stale"},
    ],
)
def test_research_wrapper_rejects_foreign_or_unaccepted_observations(override):
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-research", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    evidence, observations = _research_case(scope, observation_overrides=(override,))
    result = ContextProviderCoordinator(
        {"external_research": ResearchEvidenceContextProviderFactory()}
    ).prepare(
        context,
        (
            ContextSelection(
                provider_id="external_research",
                operation="search",
                fields=("passage",),
                max_results=1,
                max_bytes=8_192,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(
            scope=scope,
            application_context=context,
            evidence_records=((evidence, observations),),
        ),
    )
    assert result.items == ()
    assert "foreign.example" not in str(result)


@pytest.mark.parametrize("malformation", ["missing", "duplicate_observation", "duplicate_reference"])
def test_research_wrapper_rejects_incomplete_or_ambiguous_observation_ids(malformation):
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-research", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    evidence, observations = _research_case(
        scope,
        observation_overrides=({}, {}) if malformation == "duplicate_reference" else ({},),
    )
    if malformation == "missing":
        evidence = evidence.model_copy(update={"source_observation_ids": (uuid4(),)})
    elif malformation == "duplicate_observation":
        observations = (observations[0], observations[0])
    else:
        evidence = evidence.model_copy(
            update={"source_observation_ids": (observations[0].id, observations[0].id)}
        )
        observations = (observations[0],)
    result = ContextProviderCoordinator(
        {"external_research": ResearchEvidenceContextProviderFactory()}
    ).prepare(
        context,
        (
            ContextSelection(
                provider_id="external_research",
                operation="search",
                fields=("passage",),
                max_results=1,
                max_bytes=8_192,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(
            scope=scope,
            application_context=context,
            evidence_records=((evidence, observations),),
        ),
    )
    assert result.items == ()


def test_research_wrapper_preserves_valid_multi_source_attribution_in_order():
    registry = default_application_registry()
    application = registry.registration("personal_ai")
    scope = RequestScope(owner_id="local", request_id="request-research", application_id="personal_ai")
    context = ApplicationContextRequest(
        definition=application.definition,
        scope=scope,
        context_provider_capabilities=application.context_providers,
        tool_capabilities=application.tools,
    )
    evidence, observations = _research_case(scope, observation_overrides=({}, {}))
    result = ContextProviderCoordinator(
        {"external_research": ResearchEvidenceContextProviderFactory()}
    ).prepare(
        context,
        (
            ContextSelection(
                provider_id="external_research",
                operation="search",
                fields=("passage", "expires_at"),
                max_results=1,
                max_bytes=8_192,
                timeout_seconds=1,
            ),
        ),
        ContextProviderInputs(
            scope=scope,
            application_context=context,
            evidence_records=((evidence, observations),),
        ),
    )
    item = result.items[0]
    assert tuple(ref.reference_id for ref in item.source_refs) == tuple(
        str(observation.id) for observation in observations
    )
    assert tuple(ref.uri for ref in item.source_refs) == tuple(
        observation.canonical_url for observation in observations
    )
    assert tuple(ref.fingerprint for ref in item.source_refs) == tuple(
        observation.content_fingerprint for observation in observations
    )
    assert item.expires_at == evidence.expires_at


def test_tool_results_require_registered_bounded_read_only_capability_and_typed_projection():
    tool = CapabilityRegistration(
        capability_id="synthetic.lookup",
        kind="tool",
        available=True,
        read_only_context=True,
        result_fields=("name", "availability"),
        max_result_bytes=4_096,
    )
    context = synthetic_context(tools=(tool,))
    provider = ToolResultProviderFactory(
        tool,
        lambda payload, fields: SyntheticDomainPayload(
            name=payload.name if "name" in fields else None,
            availability=payload.availability if "availability" in fields else None,
        ),
    )
    coordinator = ContextProviderCoordinator({"synthetic.lookup": provider})
    snapshot = ToolResultSnapshot(
        invocation_id="call-1",
        owner_id=context.scope.owner_id,
        application_id=context.scope.application_id,
        workspace_id=context.scope.workspace_id,
        payload=SyntheticDomainPayload(name="Fixture stay", availability="available"),
        observed_at=NOW,
    )
    result = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="synthetic.lookup",
                operation="current",
                fields=("name",),
                max_results=1,
                max_bytes=2_048,
                timeout_seconds=0.1,
            ),
        ),
        ContextProviderInputs(
            scope=context.scope,
            application_context=context,
            tool_results={"synthetic.lookup": snapshot},
        ),
    )
    assert result.items[0].source_class == "tool_result"
    assert result.items[0].source_refs[0].reference_id == "call-1"
    assert result.items[0].payload.result.name == "Fixture stay"
    assert result.items[0].payload.result.availability is None

    both = coordinator.prepare(
        context,
        (
            ContextSelection(
                provider_id="synthetic.lookup",
                operation="current",
                fields=("name", "availability"),
                max_results=1,
                max_bytes=2_048,
                timeout_seconds=0.1,
            ),
        ),
        ContextProviderInputs(
            scope=context.scope,
            application_context=context,
            tool_results={"synthetic.lookup": snapshot},
        ),
    )
    assert both.items[0].payload.result.name == "Fixture stay"
    assert both.items[0].payload.result.availability == "available"

    overprojecting = ToolResultProviderFactory(
        tool,
        lambda payload, fields: SyntheticDomainPayload(
            name=payload.name if "name" in fields else None,
            availability=payload.availability,
        ),
    )
    rejected = ContextProviderCoordinator({"synthetic.lookup": overprojecting}).prepare(
        context,
        (
            ContextSelection(
                provider_id="synthetic.lookup",
                operation="current",
                fields=("name",),
                max_results=1,
                max_bytes=2_048,
                timeout_seconds=0.1,
            ),
        ),
        ContextProviderInputs(
            scope=context.scope,
            application_context=context,
            tool_results={"synthetic.lookup": snapshot},
        ),
    )
    assert rejected.items == ()
    assert rejected.failures[0].reason == "unavailable"
    assert rejected.failures[0].operation == "current"

    class DirectToolPayload(BaseModel):
        result: SyntheticDomainPayload

    class ForgedToolProvider:
        spec = ContextProviderSpec(
            provider_id="synthetic.lookup",
            source_class="tool_result",
            source_version="test-v1",
            capability_kind="tool",
            operations=(
                ContextOperationSpec(
                    operation="current",
                    allowed_fields=("name", "availability"),
                    maximum_results=1,
                    maximum_bytes=4_096,
                    maximum_timeout_seconds=0.2,
                ),
            ),
            maximum_items_per_call=1,
        )

        def validate_selection(self, request, inputs):
            del request, inputs

        def fetch(self, request, scope, *, deadline):
            del request, deadline
            return (
                ContextItem(
                    source_class="tool_result",
                    provider_id=self.spec.provider_id,
                    source_id="call-2",
                    source_version="test-v1",
                    item_id="call-2",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    authority="derived",
                    source_refs=(
                        ContextSourceReference(kind="tool_invocation", reference_id="call-2"),
                    ),
                    payload=DirectToolPayload(
                        result=SyntheticDomainPayload(
                            name="Selected stay", availability="unrequested secret"
                        )
                    ),
                ),
            )

    with pytest.raises(
        ContextPreparationError,
        match="context_provider_tool_projection_violation",
    ):
        ContextProviderCoordinator(
            {"synthetic.lookup": StaticContextProviderFactory(ForgedToolProvider())}
        ).prepare(
            context,
            (
                ContextSelection(
                    provider_id="synthetic.lookup",
                    operation="current",
                    fields=("name",),
                    max_results=1,
                    max_bytes=2_048,
                    timeout_seconds=0.1,
                ),
            ),
            ContextProviderInputs(scope=context.scope),
        )

    non_read = tool.model_copy(
        update={"read_only_context": False, "result_fields": (), "max_result_bytes": None}
    )
    with pytest.raises(ContextPreparationError, match="context_tool_result_not_registered_read_only"):
        non_read_context = synthetic_context(tools=(non_read,))
        ContextProviderCoordinator({"synthetic.lookup": provider}).prepare(
            non_read_context,
            (
                ContextSelection(
                    provider_id="synthetic.lookup",
                    operation="current",
                    fields=("name",),
                    max_results=1,
                    max_bytes=2_048,
                    timeout_seconds=0.1,
                ),
            ),
            ContextProviderInputs(scope=non_read_context.scope),
        )
