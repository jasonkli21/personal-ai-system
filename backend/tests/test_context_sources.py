"""profile policy typed source admission and synthetic provider fixtures."""

from datetime import timedelta
from time import monotonic
from uuid import uuid4

import pytest
from personal_ai_reference_apps.applications import (
    reference_application_registry as default_application_registry,
)
from pydantic import BaseModel, ValidationError

from personal_ai.applications.contracts import (
    ApplicationContextRequest,
)
from personal_ai.auth.scope import ApplicationScope, RequestScope
from personal_ai.context.assembler import ContextAssembler
from personal_ai.context.contracts import ContextError
from personal_ai.context.profile import (
    GlobalProfileContextProviderFactory,
    GlobalProfileFieldUpdate,
    GlobalProfileUpdate,
    InMemoryGlobalProfileRepository,
)
from personal_ai.context.providers import (
    ContextEntityReference,
    ContextFieldSensitivity,
    ContextItem,
    ContextOperationSpec,
    ContextPermissionDependency,
    ContextPreparationError,
    ContextProviderCoordinator,
    ContextProviderError,
    ContextProviderFailure,
    ContextProviderInputs,
    ContextProviderResult,
    ContextProviderSpec,
    ContextSelection,
    ContextSourceReference,
    StaticContextProviderFactory,
)
from personal_ai.context.tokens import FakeTokenCounter
from personal_ai.entities import Message, MessageRole, MessageStatus
from personal_ai.settings import Settings

# Keep existing pytest node IDs and fixture selectors for the split cases.
from tests.context_source_projections import (  # noqa: F401
    test_client_context_is_non_authoritative_and_only_selected_fields_are_disclosed,
    test_client_context_projection_honors_result_limit_in_requested_order,
    test_context_inspection_keeps_existing_verified_knowledge_wire_label,
    test_conversation_summary_keeps_exact_bounded_provenance_and_recent_history,
    test_conversation_wrapper_bounds_history_without_summary,
    test_conversation_wrapper_projects_only_requested_fields_from_active_branch,
    test_failed_assistant_content_cannot_be_reinjected_by_conversation_provider,
    test_inspector_logs_manifest_as_an_estimated_view,
    test_memory_context_uses_assembler_eligibility_and_does_not_restore_excluded_records,
    test_memory_limit_applies_after_derived_fit_and_backup_fallback,
    test_memory_wrapper_preserves_source_refs_without_disclosing_embeddings,
    test_optional_memory_count_forwards_its_short_deadline_through_assembler,
    test_planned_memory_preserves_authority_and_derived_suppression_with_fallback,
    test_profile_is_sparse_user_set_and_shared_per_field_before_disclosure,
    test_profile_projection_honors_result_limit_and_requested_order,
    test_research_wrapper_keeps_expiry_and_exact_source_attribution,
    test_research_wrapper_preserves_valid_multi_source_attribution_in_order,
    test_research_wrapper_rejects_foreign_or_unaccepted_observations,
    test_research_wrapper_rejects_incomplete_or_ambiguous_observation_ids,
    test_summary_manifest_log_keeps_summary_identity_after_preparation,
    test_summary_projection_failure_preserves_messages_and_reports_bounded_reason,
    test_summary_projection_omission_and_incompatible_branch_keep_history,
    test_tool_results_require_registered_bounded_read_only_capability_and_typed_projection,
)
from tests.context_source_support import (
    NOW,
    SyntheticContextProvider,
    SyntheticDomainPayload,
    selection,
    synthetic_context,
)


def test_registered_synthetic_application_uses_shared_preparation_without_app_branching():
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider()
    coordinator = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(provider)}
    )
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=context.scope.owner_id,
        role=MessageRole.USER,
        content="Find me a stay.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id="synthetic",
    )

    assembled = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        FakeTokenCounter(),
        context_provider_coordinator=coordinator,
    ).assemble(
        (),
        pending,
        refresh=False,
        application_context=context,
        context_selections=(selection(),),
    )

    item = assembled.source_items[0]
    assert item.source_class == "domain_current"
    assert item.authority == "authoritative"
    assert item.sensitivity == "sensitive"
    assert item.expires_at == NOW + timedelta(days=1)
    assert item.source_refs[0].reference_id == "stay-1-v7"
    assert item.permission_dependencies[0].permission_id == "synthetic.read_stays"
    assert isinstance(item.payload, SyntheticDomainPayload)
    assert provider.calls == [(('name', 'availability'), 1, 4_096)]
    source_report = next(
        row for row in assembled.manifest.items if row.item_id == "stay-1"
    )
    assert not source_report.injected
    assert source_report.omission_reason == "permission_unverified"
    assert "Juniper House (synthetic)" not in "\n".join(
        message.content for message in assembled.messages
    )


def test_assembler_rechecks_grants_and_injects_typed_source_with_actual_manifest(caplog):
    caplog.set_level("DEBUG", logger="personal_ai.context.assembler")
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider()
    coordinator = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(provider)}
    )

    class CurrentPermission:
        def is_current(self, dependency):
            return dependency.permission_id == "synthetic.read_stays" and dependency.version == "v1"

    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=context.scope.owner_id,
        role=MessageRole.USER,
        content="Find me a stay.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id="synthetic",
    )
    assembled = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        FakeTokenCounter(),
        context_provider_coordinator=coordinator,
        permission_revalidator=CurrentPermission(),
    ).assemble(
        (),
        pending,
        refresh=False,
        application_context=context,
        context_selections=(selection(),),
    )

    assert any("Juniper House (synthetic)" in message.content for message in assembled.messages)
    assert assembled.manifest.actual_build
    assert assembled.manifest.effective_sensitivity == "sensitive"
    injected = [item for item in assembled.manifest.items if item.injected]
    assert [item.item_id for item in injected] == ["stay-1"]
    assert injected[0].authority == "authoritative"
    assert injected[0].source_reference_count == 1
    assert injected[0].source_version == "fixture-7"
    assert assembled.manifest.selected_message_ids == (str(pending.id),)
    assert str(pending.id) in caplog.text
    assert '"source_version":"fixture-7"' in "\n".join(
        message.content for message in assembled.messages
    )
    assert "Juniper House (synthetic)" not in caplog.text


def test_typed_source_expiring_during_counting_is_removed_or_rejected():
    context = synthetic_context("synthetic.context")
    expiry = NOW + timedelta(seconds=1)

    class ExpiringProvider(SyntheticContextProvider):
        def fetch(self, request, scope, *, deadline):
            del deadline
            return (
                ContextItem(
                    source_class="domain_current",
                    provider_id=self.spec.provider_id,
                    source_id="expiring-source",
                    source_version="expiring-v1",
                    item_id="typed-expires-during-count",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    authority="authoritative",
                    observed_at=NOW,
                    expires_at=expiry,
                    sensitivity="personal",
                    source_refs=(ContextSourceReference(kind="record", reference_id="expiring-source"),),
                    payload=SyntheticDomainPayload(name="typed expires during count"),
                ),
            )

    class AdvancingCounter(FakeTokenCounter):
        def __init__(self, clock_value):
            self.clock_value = clock_value

        def count(self, messages):
            result = super().count(messages)
            if any("typed expires during count" in message.content for message in messages):
                self.clock_value[0] = NOW + timedelta(seconds=2)
            return result

    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=context.scope.owner_id,
        role=MessageRole.USER,
        content="Use current context.",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id="synthetic",
    )
    coordinator = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(ExpiringProvider())}
    )
    clock_value = [NOW]
    assembled = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        AdvancingCounter(clock_value),
        context_provider_coordinator=coordinator,
    ).assemble(
        (),
        pending,
        refresh=False,
        application_context=context,
        context_selections=(selection(),),
        clock=lambda: clock_value[0],
    )
    report = assembled.manifest.items[0]
    assert not report.injected
    assert report.omission_reason == "expired"
    assert all("typed expires during count" not in message.content for message in assembled.messages)

    clock_value[0] = NOW
    with pytest.raises(ContextError, match="context_source_unavailable"):
        ContextAssembler(
            Settings(ai_provider="fake", ai_model="fake-model"),
            AdvancingCounter(clock_value),
            context_provider_coordinator=coordinator,
        ).assemble(
            (),
            pending,
            refresh=False,
            application_context=context,
            context_selections=(selection(required=True),),
            clock=lambda: clock_value[0],
        )


def test_unknown_authority_and_timestamps_remain_explicit():
    class UnknownProvider(SyntheticContextProvider):
        spec = SyntheticContextProvider.spec.model_copy(
            update={"provider_id": "synthetic.unknown"}
        )

        def fetch(self, selection, scope, *, deadline):
            self.calls.append((selection.fields, selection.max_results, selection.max_bytes))
            return (
                ContextItem(
                    source_class="domain_current",
                    provider_id=self.spec.provider_id,
                    source_id="unknown-source",
                    source_version="v1",
                    item_id="unknown-1",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    source_refs=(
                        ContextSourceReference(kind="record", reference_id="unknown-source-v1"),
                    ),
                    sensitivity="personal",
                    payload=SyntheticDomainPayload(name="Unknown", availability="unknown"),
                ),
            )

    context = synthetic_context("synthetic.unknown")
    provider = UnknownProvider()
    coordinator = ContextProviderCoordinator(
        {"synthetic.unknown": StaticContextProviderFactory(provider)}
    )
    result = coordinator.prepare(
        context,
        (selection(provider_id="synthetic.unknown"),),
        ContextProviderInputs(scope=context.scope, application_context=context),
    )
    assert result.items[0].authority == "unknown"
    assert result.items[0].observed_at is None
    assert result.items[0].effective_at is None
    assert result.items[0].expires_at is None


def test_context_payload_requires_a_typed_model_at_construction_and_normalization():
    context = synthetic_context("synthetic.context")
    with pytest.raises(TypeError, match="context_payload_must_be_typed"):
        ContextItem(
            source_class="domain_current",
            provider_id="synthetic.context",
            source_id="source-1",
            source_version="v1",
            item_id="item-1",
            owner_id=context.scope.owner_id,
            application_id=context.scope.application_id,
            payload={"untyped": "data"},
        )

    class ForgedProvider(SyntheticContextProvider):
        def fetch(self, selection, scope, *, deadline):
            del selection, deadline
            item = ContextItem.model_construct(
                source_class="domain_current",
                provider_id=self.spec.provider_id,
                source_id="source-1",
                source_version="v1",
                item_id="item-1",
                owner_id=scope.owner_id,
                application_id=scope.application_id,
                workspace_id=scope.workspace_id,
                entity_refs=(),
                authority="unknown",
                observed_at=None,
                effective_at=None,
                expires_at=None,
                sensitivity="unknown",
                source_refs=(),
                permission_dependencies=(),
                field_sensitivity=(),
                payload={"untyped": "data"},
            )
            return (item,)

    provider = ForgedProvider()
    with pytest.raises(ContextPreparationError, match="context_provider_item_invalid"):
        ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(provider)}
        ).prepare(
            context,
            (selection(),),
            ContextProviderInputs(scope=context.scope),
        )


def test_context_items_require_real_provenance_at_construction_and_result_boundary():
    context = synthetic_context("synthetic.context")
    with pytest.raises(ValidationError, match="context_source_refs_required"):
        ContextItem(
            source_class="domain_current",
            provider_id="synthetic.context",
            source_id="source-1",
            source_version="v1",
            item_id="item-1",
            owner_id=context.scope.owner_id,
            application_id=context.scope.application_id,
            payload=SyntheticDomainPayload(name="fixture"),
        )

    class ForgedMissingProvenanceProvider(SyntheticContextProvider):
        def fetch(self, selection, scope, *, deadline):
            del selection, deadline
            return (
                ContextItem.model_construct(
                    source_class="domain_current",
                    provider_id=self.spec.provider_id,
                    source_id="source-1",
                    source_version="v1",
                    item_id="item-1",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    entity_refs=(),
                    authority="unknown",
                    observed_at=None,
                    effective_at=None,
                    expires_at=None,
                    sensitivity="unknown",
                    source_refs=(),
                    permission_dependencies=(),
                    field_sensitivity=(),
                    payload=SyntheticDomainPayload(name="fixture"),
                ),
            )

    with pytest.raises(ContextPreparationError, match="context_provider_provenance_missing"):
        ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(ForgedMissingProvenanceProvider())}
        ).prepare(
            context,
            (selection(),),
            ContextProviderInputs(scope=context.scope),
        )


def test_returned_entity_references_must_match_explicit_selection():
    context = synthetic_context("synthetic.context")
    requested = ContextEntityReference(
        entity_type="stay",
        entity_id="fixture-stay-1",
        application_id="synthetic",
    )
    additional_requested = ContextEntityReference(
        entity_type="stay",
        entity_id="fixture-stay-2",
        application_id="synthetic",
    )
    provider = SyntheticContextProvider()
    coordinator = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(provider)}
    )
    result = coordinator.prepare(
        context,
        (selection(entity_refs=(requested, additional_requested)),),
        ContextProviderInputs(scope=context.scope),
    )
    assert result.items[0].entity_refs == (requested,)

    unrelated = ContextEntityReference(
        entity_type="stay",
        entity_id="unrelated-stay",
        application_id="synthetic",
    )

    class UnrelatedEntityProvider(SyntheticContextProvider):
        def fetch(self, request, scope, *, deadline):
            item = super().fetch(request, scope, deadline=deadline)[0]
            return (item.model_copy(update={"entity_refs": (unrelated,)}),)

    with pytest.raises(
        ContextPreparationError,
        match="context_provider_entity_selection_violation",
    ):
        ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(UnrelatedEntityProvider())}
        ).prepare(
            context,
            (selection(entity_refs=(requested,), required=True),),
            ContextProviderInputs(scope=context.scope),
        )


@pytest.mark.parametrize(
    "source_class,capability_kind",
    [("domain_current", "tool"), ("tool_result", "context_provider")],
)
def test_provider_spec_rejects_contradictory_tool_source_class(
    source_class, capability_kind
):
    with pytest.raises(ValidationError, match="context_provider_tool_source_class_mismatch"):
        ContextProviderSpec(
            provider_id="synthetic.invalid",
            source_class=source_class,
            source_version="v1",
            capability_kind=capability_kind,
            operations=(ContextOperationSpec(operation="current", fields_required=False),),
        )


@pytest.mark.parametrize("source_class", ["external_research", "client_context"])
def test_untrusted_source_classes_cannot_claim_authoritative_state(source_class):
    provider_id = "synthetic.untrusted"
    context = synthetic_context(provider_id)
    spec = SyntheticContextProvider.spec.model_copy(
        update={"provider_id": provider_id, "source_class": source_class}
    )

    class ForgedAuthorityProvider(SyntheticContextProvider):
        def __init__(self):
            super().__init__()
            self.spec = spec

        def fetch(self, selection, scope, *, deadline):
            del selection, deadline
            return (
                ContextItem.model_construct(
                    source_class=source_class,
                    provider_id=provider_id,
                    source_id="source-1",
                    source_version="v1",
                    item_id="item-1",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    entity_refs=(),
                    authority="authoritative",
                    observed_at=None,
                    effective_at=None,
                    expires_at=None,
                    sensitivity="unknown",
                    source_refs=(ContextSourceReference(kind="record", reference_id="source-1"),),
                    permission_dependencies=(),
                    field_sensitivity=(),
                    payload=SyntheticDomainPayload(name="fixture"),
                ),
            )

    provider = ForgedAuthorityProvider()
    with pytest.raises(ContextPreparationError, match="context_provider_authority_violation"):
        ContextProviderCoordinator(
            {provider_id: StaticContextProviderFactory(provider)}
        ).prepare(
            context,
            (selection(provider_id=provider_id),),
            ContextProviderInputs(scope=context.scope),
        )


def test_field_sensitivity_tracks_the_disclosed_projection_and_unknowns_are_explicit():
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider()
    result = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(provider)}
    ).prepare(
        context,
        (selection(fields=("name",)),),
        ContextProviderInputs(scope=context.scope),
    )
    item = result.items[0]
    assert item.sensitivity == "personal"
    assert [(value.field, value.sensitivity) for value in item.field_sensitivity] == [
        ("name", "personal")
    ]
    assert item.payload.name == "Juniper House (synthetic)"
    assert item.payload.availability is None

    class MixedSensitivityPayload(BaseModel):
        public_summary: str | None = None
        personal_name: str | None = None
        restricted_value: str | None = None
        omitted_value: str | None = None

    mixed = ContextItem(
        source_class="domain_current",
        provider_id="synthetic.context",
        source_id="source-mixed",
        source_version="v1",
        item_id="item-mixed",
        owner_id=context.scope.owner_id,
        application_id=context.scope.application_id,
        sensitivity="restricted",
        source_refs=(ContextSourceReference(kind="record", reference_id="source-mixed"),),
        field_sensitivity=(
            ContextFieldSensitivity(field="public_summary", sensitivity="public"),
            ContextFieldSensitivity(field="personal_name", sensitivity="personal"),
            ContextFieldSensitivity(field="restricted_value", sensitivity="restricted"),
        ),
        payload=MixedSensitivityPayload(
            public_summary="synthetic",
            personal_name="owner",
            restricted_value="private fixture",
        ),
    )
    assert {item.field for item in mixed.field_sensitivity} == {
        "public_summary", "personal_name", "restricted_value"
    }
    assert "omitted_value" not in {item.field for item in mixed.field_sensitivity}

    unknown = ContextItem(
        source_class="domain_current",
        provider_id="synthetic.context",
        source_id="source-1",
        source_version="v1",
        item_id="item-1",
        owner_id=context.scope.owner_id,
        application_id=context.scope.application_id,
        sensitivity="unknown",
        source_refs=(ContextSourceReference(kind="record", reference_id="source-1"),),
        field_sensitivity=(ContextFieldSensitivity(field="name", sensitivity="unknown"),),
        payload=SyntheticDomainPayload(name="fixture"),
    )
    assert unknown.field_sensitivity[0].sensitivity == "unknown"
    with pytest.raises(ValidationError, match="context_field_sensitivity_outside_payload"):
        ContextItem(
            source_class="domain_current",
            provider_id="synthetic.context",
            source_id="source-1",
            source_version="v1",
            item_id="item-1",
            owner_id=context.scope.owner_id,
            application_id=context.scope.application_id,
            sensitivity="personal",
            source_refs=(ContextSourceReference(kind="record", reference_id="source-1"),),
            field_sensitivity=(ContextFieldSensitivity(field="secret", sensitivity="restricted"),),
            payload=SyntheticDomainPayload(name="fixture"),
        )
    with pytest.raises(ValidationError):
        ContextFieldSensitivity.model_validate({"field": "name", "sensitivity": "secret"})
    with pytest.raises(ValidationError, match="context_aggregate_sensitivity_understated"):
        ContextItem(
            source_class="domain_current",
            provider_id="synthetic.context",
            source_id="source-1",
            source_version="v1",
            item_id="item-1",
            owner_id=context.scope.owner_id,
            application_id=context.scope.application_id,
            sensitivity="personal",
            source_refs=(ContextSourceReference(kind="record", reference_id="source-1"),),
            field_sensitivity=(ContextFieldSensitivity(field="name", sensitivity="restricted"),),
            payload=SyntheticDomainPayload(name="fixture"),
        )


def test_invalid_cross_application_selection_denies_all_sources_before_any_call():
    context = synthetic_context("synthetic.context", "synthetic.second")
    provider = SyntheticContextProvider()
    second_calls = []
    second = SyntheticContextProvider()
    second.spec = second.spec.model_copy(update={"provider_id": "synthetic.second"})

    def second_fetch(request, scope, *, deadline):
        second_calls.append(True)
        return ()

    second.fetch = second_fetch
    coordinator = ContextProviderCoordinator(
        {
            "synthetic.context": StaticContextProviderFactory(provider),
            "synthetic.second": StaticContextProviderFactory(second),
        }
    )

    with pytest.raises(ContextPreparationError, match="context_cross_application_denied"):
        coordinator.prepare(
            context,
            (
                selection(provider_id="synthetic.second"),
                selection(
                    provider_id="synthetic.context",
                    target_scope=ApplicationScope(application_id="travel"),
                ),
            ),
            ContextProviderInputs(scope=context.scope),
        )

    assert provider.calls == []
    assert second_calls == []


@pytest.mark.parametrize("unavailable_kind", ["missing", "disabled", "unsupported"])
@pytest.mark.parametrize("foreign_scope", ["target", "entity"])
def test_universal_scope_denial_precedes_provider_availability(
    unavailable_kind, foreign_scope
):
    unavailable_id = f"synthetic.{unavailable_kind}"
    context = synthetic_context(unavailable_id, "synthetic.context")
    provider = SyntheticContextProvider()
    unavailable = SyntheticContextProvider()
    unavailable.spec = unavailable.spec.model_copy(update={"provider_id": unavailable_id})
    feature_flags = None
    if unavailable_kind == "disabled":
        capabilities = tuple(
            capability.model_copy(update={"feature_gate": "memory_enabled"})
            if capability.capability_id == unavailable_id
            else capability
            for capability in context.context_provider_capabilities
        )
        context = context.model_copy(update={"context_provider_capabilities": capabilities})
        feature_flags = {"memory_enabled": False}
    factories = {"synthetic.context": StaticContextProviderFactory(provider)}
    if unavailable_kind != "missing":
        factories[unavailable_id] = StaticContextProviderFactory(unavailable)
    coordinator = ContextProviderCoordinator(factories, feature_flags=feature_flags)
    foreign = ContextEntityReference(
        entity_type="stay", entity_id="foreign", application_id="travel"
    )
    unavailable_selection = ContextSelection(
        provider_id=unavailable_id,
        operation="history" if unavailable_kind == "unsupported" else "current",
        fields=("name", "availability"),
        entity_refs=(foreign,) if foreign_scope == "entity" else (),
        target_scope=(
            ApplicationScope(application_id="travel") if foreign_scope == "target" else None
        ),
        max_results=1,
        max_bytes=4_096,
        timeout_seconds=1,
    )
    with pytest.raises(ContextPreparationError, match="context_cross_application_denied"):
        coordinator.prepare(
            context,
            (unavailable_selection, selection(provider_id="synthetic.context")),
            ContextProviderInputs(scope=context.scope),
        )
    assert provider.calls == []
    assert unavailable.calls == []


@pytest.mark.parametrize(
    "changes,error_code",
    [
        ({"fields": ("unknown_field",)}, "context_fields_not_allowed"),
        ({"max_results": 3}, "context_result_limit_exceeded"),
        ({"max_bytes": 9_000}, "context_byte_limit_exceeded"),
        ({"timeout_seconds": 3}, "context_timeout_limit_exceeded"),
        (
            {
                "entity_refs": (
                    ContextEntityReference(
                        entity_type="stay",
                        entity_id="foreign",
                        application_id="travel",
                    ),
                )
            },
            "context_cross_application_denied",
        ),
        (
            {
                "window_start": NOW - timedelta(days=2),
                "window_end": NOW,
            },
            "context_time_window_exceeded",
        ),
    ],
)
def test_bounds_and_scope_are_rejected_before_source_call(changes, error_code):
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider()
    coordinator = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(provider)}
    )
    with pytest.raises(ContextPreparationError, match=error_code):
        coordinator.prepare(
            context,
            (selection(**changes),),
            ContextProviderInputs(scope=context.scope),
        )
    assert provider.calls == []


def test_optional_failures_are_bounded_and_required_failure_stops_later_sources():
    context = synthetic_context("synthetic.context", "synthetic.later")
    failing = SyntheticContextProvider(fail="synthetic timeout")
    later = SyntheticContextProvider()
    later.spec = later.spec.model_copy(update={"provider_id": "synthetic.later"})
    # Keep the provider implementation's emitted identity aligned with its registration.
    later.fetch = lambda request, scope, *, deadline: ()
    coordinator = ContextProviderCoordinator(
        {
            "synthetic.context": StaticContextProviderFactory(failing),
            "synthetic.later": StaticContextProviderFactory(later),
        }
    )
    optional = coordinator.prepare(
        context,
        (selection(required=False),),
        ContextProviderInputs(scope=context.scope),
    )
    assert optional.failures[0].reason == "timeout"
    assert optional.failures[0].operation == "current"
    assert "synthetic timeout" not in str(optional.failures[0])

    with pytest.raises(ContextPreparationError, match="required_context_source_unavailable"):
        coordinator.prepare(
            context,
            (
                selection(provider_id="synthetic.later", required=False),
                selection(required=True),
            ),
            ContextProviderInputs(scope=context.scope),
        )
    assert later.calls == []


def test_provider_failure_identifies_the_operation_that_failed():
    context = synthetic_context("synthetic.context")
    current = SyntheticContextProvider.spec.operation("current")
    assert current is not None
    history = ContextOperationSpec(
        operation="history",
        allowed_fields=("name", "availability"),
        maximum_results=2,
        maximum_bytes=8_192,
        maximum_timeout_seconds=2,
    )
    spec = SyntheticContextProvider.spec.model_copy(
        update={"operations": (current, history)}
    )

    class MultiOperationProvider(SyntheticContextProvider):
        def __init__(self):
            super().__init__()
            self.spec = spec

        def validate_selection(self, request, inputs):
            del inputs
            assert request.operation in {"current", "history"}

        def fetch(self, request, scope, *, deadline):
            if request.operation == "history":
                return ContextProviderResult(
                    failures=(
                        ContextProviderFailure(
                            provider_id=self.spec.provider_id,
                            operation="history",
                            reason="source_failed",
                        ),
                    )
                )
            return SyntheticContextProvider.fetch(self, request, scope, deadline=deadline)

    result = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(MultiOperationProvider())}
    ).prepare(
        context,
        (selection(), selection(operation="history")),
        ContextProviderInputs(scope=context.scope),
    )
    assert len(result.items) == 1
    assert len(result.failures) == 1
    assert result.failures[0].provider_id == "synthetic.context"
    assert result.failures[0].operation == "history"
    assert result.failures[0].reason == "source_failed"


@pytest.mark.parametrize(
    "optional_issue,expected_reason",
    [
        ("expired", "expired"),
        ("permission", "permission_unverified"),
        ("budget", "source_budget"),
    ],
)
def test_required_operation_does_not_make_sibling_provider_operations_required(
    optional_issue, expected_reason
):
    context = synthetic_context("synthetic.context")
    current_spec = SyntheticContextProvider.spec.operation("current")
    assert current_spec is not None
    history_spec = ContextOperationSpec(
        operation="history",
        allowed_fields=("name",),
        maximum_results=2,
        maximum_bytes=8_192,
        maximum_timeout_seconds=2,
    )
    spec = SyntheticContextProvider.spec.model_copy(
        update={"operations": (current_spec, history_spec), "maximum_items_per_call": 2}
    )

    class MultiOperationProvider:
        def __init__(self):
            self.spec = spec

        def validate_selection(self, request, inputs):
            del inputs
            assert request.operation in {"current", "history"}

        def fetch(self, request, scope, *, deadline):
            del deadline
            if request.operation == "current":
                values = (("current-1", "required current value", NOW + timedelta(days=1)),)
            else:
                expiry = (
                    NOW - timedelta(days=1)
                    if optional_issue == "expired"
                    else NOW + timedelta(days=1)
                )
                name = (
                    "oversized " * 100 if optional_issue == "budget" else "optional history value"
                )
                values = (("history-1", name, expiry),)
            rows = []
            for item_id, name, expires_at in values:
                dependencies = (
                    (
                        ContextPermissionDependency(
                            permission_id="synthetic.optional_history",
                            version="v1",
                            purpose="read optional history",
                        ),
                    )
                    if optional_issue == "permission" and request.operation == "history"
                    else ()
                )
                rows.append(
                    ContextItem(
                        source_class="domain_current",
                        provider_id=self.spec.provider_id,
                        source_id=request.operation,
                        source_version="multi-operation-v1",
                        item_id=item_id,
                        owner_id=scope.owner_id,
                        application_id=scope.application_id,
                        workspace_id=scope.workspace_id,
                        authority="authoritative",
                        observed_at=NOW - timedelta(days=2) if expires_at < NOW else NOW,
                        expires_at=expires_at,
                        sensitivity="personal",
                        source_refs=(ContextSourceReference(kind="record", reference_id=item_id),),
                        permission_dependencies=dependencies,
                        payload=SyntheticDomainPayload(name=name),
                    )
                )
            return tuple(rows)

    settings = Settings(
        ai_provider="fake",
        ai_model="fake-model",
        context_domain_max_tokens=80,
    )
    result = ContextAssembler(
        settings,
        FakeTokenCounter(),
        context_provider_coordinator=ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(MultiOperationProvider())}
        ),
    ).assemble(
        (),
        Message(
            id=uuid4(),
            conversation_id=uuid4(),
            owner_id=context.scope.owner_id,
            role=MessageRole.USER,
            content="Use the current value.",
            status=MessageStatus.COMPLETED,
            created_at=NOW,
            application_id="synthetic",
        ),
        refresh=False,
        application_context=context,
        context_selections=(
            ContextSelection(
                provider_id="synthetic.context",
                operation="current",
                fields=("name",),
                max_results=2,
                max_bytes=4_096,
                timeout_seconds=1,
                required=True,
            ),
            ContextSelection(
                provider_id="synthetic.context",
                operation="history",
                fields=("name",),
                max_results=1,
                max_bytes=4_096,
                timeout_seconds=1,
                required=False,
            ),
        ),
        clock=lambda: NOW,
    )

    reports = {item.item_id: item for item in result.manifest.items}
    assert reports["current-1"].injected
    assert reports["current-1"].selected_operation == "current"
    assert not reports["history-1"].injected
    assert reports["history-1"].selected_operation == "history"
    assert reports["history-1"].omission_reason == expected_reason


def test_multiple_items_from_a_required_provider_operation_remain_required():
    context = synthetic_context("synthetic.context")
    current_spec = SyntheticContextProvider.spec.operation("current")
    assert current_spec is not None
    spec = SyntheticContextProvider.spec.model_copy(
        update={"operations": (current_spec,), "maximum_items_per_call": 2}
    )

    class TwoCurrentItems:
        def __init__(self):
            self.spec = spec

        def validate_selection(self, request, inputs):
            del request, inputs

        def fetch(self, request, scope, *, deadline):
            del request, deadline
            return tuple(
                ContextItem(
                    source_class="domain_current",
                    provider_id=self.spec.provider_id,
                    source_id="current",
                    source_version="multi-operation-v1",
                    item_id=f"current-{index}",
                    owner_id=scope.owner_id,
                    application_id=scope.application_id,
                    workspace_id=scope.workspace_id,
                    authority="authoritative",
                    observed_at=NOW,
                    expires_at=NOW + timedelta(days=1),
                    sensitivity="personal",
                    source_refs=(ContextSourceReference(kind="record", reference_id=f"current-{index}"),),
                    payload=SyntheticDomainPayload(name=f"required current {index}"),
                )
                for index in (1, 2)
            )

    result = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        FakeTokenCounter(),
        context_provider_coordinator=ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(TwoCurrentItems())}
        ),
    ).assemble(
        (),
        Message(
            id=uuid4(),
            conversation_id=uuid4(),
            owner_id=context.scope.owner_id,
            role=MessageRole.USER,
            content="Use the required values.",
            status=MessageStatus.COMPLETED,
            created_at=NOW,
            application_id="synthetic",
        ),
        refresh=False,
        application_context=context,
        context_selections=(
            ContextSelection(
                provider_id="synthetic.context",
                operation="current",
                fields=("name",),
                max_results=2,
                max_bytes=4_096,
                timeout_seconds=1,
                required=True,
            ),
        ),
        clock=lambda: NOW,
    )
    assert {item.item_id for item in result.manifest.items if item.injected} == {
        "current-1",
        "current-2",
    }


def test_optional_provider_failure_is_in_final_manifest_and_log(caplog):
    caplog.set_level("DEBUG", logger="personal_ai.context.assembler")
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider(fail="private provider text")
    result = ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake-model"),
        FakeTokenCounter(),
        context_provider_coordinator=ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(provider)}
        ),
    ).assemble(
        (),
        Message(
            id=uuid4(),
            conversation_id=uuid4(),
            owner_id=context.scope.owner_id,
            role=MessageRole.USER,
            content="Use available context.",
            status=MessageStatus.COMPLETED,
            created_at=NOW,
            application_id="synthetic",
        ),
        refresh=False,
        application_context=context,
        context_selections=(selection(required=False),),
    )

    assert result.manifest.source_failures[0].provider_id == "synthetic.context"
    assert result.manifest.source_failures[0].reason == "unavailable"
    assert "source_failures" in caplog.text
    assert "private provider text" not in caplog.text


def test_empty_required_source_stops_later_optional_sources():
    context = synthetic_context("synthetic.context", "synthetic.later")
    empty = SyntheticContextProvider()
    later_calls = []
    later = SyntheticContextProvider()
    later.spec = later.spec.model_copy(update={"provider_id": "synthetic.later"})
    empty.fetch = lambda request, scope, *, deadline: ()
    later.fetch = lambda request, scope, *, deadline: later_calls.append(True) or ()
    coordinator = ContextProviderCoordinator(
        {
            "synthetic.context": StaticContextProviderFactory(empty),
            "synthetic.later": StaticContextProviderFactory(later),
        }
    )
    with pytest.raises(ContextPreparationError, match="required_context_source_empty"):
        coordinator.prepare(
            context,
            (selection(required=True), selection(provider_id="synthetic.later")),
            ContextProviderInputs(scope=context.scope),
        )
    assert later_calls == []


def test_required_profile_with_no_shared_requested_fields_is_empty_failure():
    registry = default_application_registry()
    travel = registry.registration("travel")
    scope = RequestScope(owner_id="owner-empty-profile", request_id="request-1", application_id="travel")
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
            fields=(GlobalProfileFieldUpdate(field="locale", value="en-GB"),)
        ),
    )
    with pytest.raises(ContextPreparationError, match="required_context_source_empty"):
        ContextProviderCoordinator(
            {"global_profile": GlobalProfileContextProviderFactory(repository)}
        ).prepare(
            context,
            (
                ContextSelection(
                    provider_id="global_profile",
                    operation="profile",
                    fields=("locale", "preferred_units"),
                    max_results=1,
                    max_bytes=4_096,
                    timeout_seconds=1,
                    required=True,
                ),
            ),
            ContextProviderInputs(scope=scope, application_context=context),
        )


@pytest.mark.parametrize(
    "kind,exception,optional_reason,required_code",
    [
        ("factory", TimeoutError("private timeout"), "timeout", "required_context_source_timeout"),
        ("factory", ContextProviderError("context_provider_unavailable"), "unavailable", "required_context_source_unavailable"),
        ("factory", RuntimeError("private database message"), "source_failed", "required_context_source_failed"),
        ("validator", TimeoutError("private timeout"), "timeout", "required_context_source_timeout"),
        ("validator", ContextProviderError("context_provider_unavailable"), "unavailable", "required_context_source_unavailable"),
        ("validator", RuntimeError("private database message"), "source_failed", "required_context_source_failed"),
    ],
)
def test_optional_preflight_exceptions_are_mapped_to_safe_failures(
    kind, exception, optional_reason, required_code
):
    context = synthetic_context("synthetic.context")
    spec = SyntheticContextProvider.spec

    class RaisingFactory:
        def __init__(self):
            self.spec = spec

        def create(self, inputs):
            raise exception

    class RaisingValidator(SyntheticContextProvider):
        def validate_selection(self, request, inputs):
            raise exception

    provider = RaisingValidator()
    factory = (
        RaisingFactory()
        if kind == "factory"
        else StaticContextProviderFactory(provider)
    )
    coordinator = ContextProviderCoordinator({"synthetic.context": factory})
    optional = coordinator.prepare(
        context,
        (selection(required=False),),
        ContextProviderInputs(scope=context.scope),
    )
    assert optional.failures[0].reason == optional_reason
    assert "private" not in str(optional.failures[0])
    with pytest.raises(ContextPreparationError, match=required_code):
        coordinator.prepare(
            context,
            (selection(required=True),),
            ContextProviderInputs(scope=context.scope),
        )


def test_preflight_does_not_swallow_explicit_admission_denial():
    context = synthetic_context("synthetic.context")

    class DeniedProvider(SyntheticContextProvider):
        def validate_selection(self, request, inputs):
            raise ContextPreparationError("context_fields_not_allowed")

    provider = DeniedProvider()
    with pytest.raises(ContextPreparationError, match="context_fields_not_allowed"):
        ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(provider)}
        ).prepare(
            context,
            (selection(required=False),),
            ContextProviderInputs(scope=context.scope),
        )


def test_shared_deadline_is_checked_before_each_source(monkeypatch):
    import personal_ai.context.providers as providers_module

    context = synthetic_context("synthetic.context", "synthetic.later")
    first = SyntheticContextProvider()
    later_calls = []
    later = SyntheticContextProvider()
    later.spec = later.spec.model_copy(update={"provider_id": "synthetic.later"})
    first.fetch = lambda request, scope, *, deadline: ()
    later.fetch = lambda request, scope, *, deadline: later_calls.append(True) or ()
    readings = iter((0.0, 0.0, 0.3, 0.3, 0.4, 0.5))
    monkeypatch.setattr(providers_module, "monotonic", lambda: next(readings))
    coordinator = ContextProviderCoordinator(
        {
            "synthetic.context": StaticContextProviderFactory(first),
            "synthetic.later": StaticContextProviderFactory(later),
        }
    )
    with pytest.raises(ContextPreparationError, match="context_preparation_timeout"):
        coordinator.prepare(
            context,
            (selection(), selection(provider_id="synthetic.later")),
            ContextProviderInputs(scope=context.scope),
            deadline=0.5,
        )
    assert later_calls == []


def test_shared_deadline_exhausted_during_source_is_a_bounded_failure(monkeypatch):
    import personal_ai.context.providers as providers_module

    context = synthetic_context("synthetic.context", "synthetic.later")
    first = SyntheticContextProvider()
    later_calls = []
    later = SyntheticContextProvider()
    later.spec = later.spec.model_copy(update={"provider_id": "synthetic.later"})
    readings = iter((0.0, 0.0, 0.0, 0.0, 0.6))
    monkeypatch.setattr(providers_module, "monotonic", lambda: next(readings))

    def slow_fetch(request, scope, *, deadline):
        assert deadline == 0.5
        return ()

    first.fetch = slow_fetch
    later.fetch = lambda request, scope, *, deadline: later_calls.append(True) or ()
    coordinator = ContextProviderCoordinator(
        {
            "synthetic.context": StaticContextProviderFactory(first),
            "synthetic.later": StaticContextProviderFactory(later),
        }
    )
    with pytest.raises(ContextPreparationError, match="context_preparation_timeout"):
        coordinator.prepare(
            context,
            (selection(), selection(provider_id="synthetic.later")),
            ContextProviderInputs(scope=context.scope),
            deadline=0.5,
        )
    assert later_calls == []


def test_provider_timeout_is_cooperative_and_overrun_detection_happens_after_return(
    monkeypatch,
):
    import personal_ai.context.providers as providers_module

    context = synthetic_context("synthetic.context")
    cooperative = SyntheticContextProvider()
    propagated = []

    def dependency_call(*, deadline):
        propagated.append(deadline)
        raise TimeoutError("dependency deadline reached")

    cooperative.fetch = lambda request, scope, *, deadline: dependency_call(deadline=deadline)
    result = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(cooperative)}
    ).prepare(
        context,
        (selection(timeout_seconds=0.1),),
        ContextProviderInputs(scope=context.scope),
    )
    assert len(propagated) == 1
    assert result.failures[0].reason == "timeout"

    non_cooperative = SyntheticContextProvider()
    # The provider ignores its deadline and returns only after the source limit.
    # The synchronous coordinator reports the overrun after return; it cannot
    # interrupt that provider while it is running.
    readings = iter((0.0, 0.2))
    monkeypatch.setattr(providers_module, "monotonic", lambda: next(readings))
    non_cooperative.fetch = lambda request, scope, *, deadline: ()
    overrun = ContextProviderCoordinator(
        {"synthetic.context": StaticContextProviderFactory(non_cooperative)}
    ).prepare(
        context,
        (selection(timeout_seconds=0.1),),
        ContextProviderInputs(scope=context.scope),
    )
    assert overrun.failures[0].reason == "timeout"


def test_assembler_passes_overall_deadline_to_source_and_profile_caps_sql_deadline():
    context = synthetic_context("synthetic.context")
    provider = SyntheticContextProvider()
    received = []
    provider.fetch = lambda request, scope, *, deadline: received.append(deadline) or ()
    overall_deadline = monotonic() + 1
    pending = Message(
        id=uuid4(),
        conversation_id=uuid4(),
        owner_id=context.scope.owner_id,
        role=MessageRole.USER,
        content="request",
        status=MessageStatus.COMPLETED,
        created_at=NOW,
        application_id=context.scope.application_id,
    )
    ContextAssembler(
        Settings(ai_provider="fake", ai_model="fake"),
        FakeTokenCounter(),
        context_provider_coordinator=ContextProviderCoordinator(
            {"synthetic.context": StaticContextProviderFactory(provider)}
        ),
    ).assemble(
        (),
        pending,
        refresh=False,
        deadline=overall_deadline,
        application_context=context,
        context_selections=(selection(timeout_seconds=2),),
    )
    assert len(received) == 1
    assert received[0] <= overall_deadline
    assert received[0] > overall_deadline - 0.1

    class RecordingProfileRepository:
        def __init__(self):
            self.deadline = None

        def shared_fields(self, owner_id, application_id, fields, *, deadline=None):
            self.deadline = deadline
            return ()

    registry = default_application_registry()
    travel = registry.registration("travel")
    profile_scope = RequestScope(
        owner_id="owner-profile-deadline",
        request_id="profile-deadline",
        application_id="travel",
    )
    profile_context = ApplicationContextRequest(
        definition=travel.definition,
        scope=profile_scope,
        context_provider_capabilities=travel.context_providers,
        tool_capabilities=travel.tools,
    )
    repository = RecordingProfileRepository()
    cap = monotonic() + 0.1
    # Use the request-bound provider through its registered factory protocol.
    from personal_ai.context.profile import GlobalProfileContextProviderFactory

    result = ContextProviderCoordinator(
        {"global_profile": GlobalProfileContextProviderFactory(repository)}
    ).prepare(
        profile_context,
        (
            ContextSelection(
                provider_id="global_profile",
                operation="profile",
                fields=("locale",),
                max_results=1,
                max_bytes=4_096,
                timeout_seconds=0.2,
            ),
        ),
        ContextProviderInputs(scope=profile_scope, application_context=profile_context),
        deadline=cap,
    )
    assert result.failures[0].reason == "empty"
    assert repository.deadline is None  # profile consent gate denies before even reading storage.
