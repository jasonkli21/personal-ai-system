"""Narrowing contract exercised through canonical API composition and broker seams."""

import json
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import ValidationError

from personal_ai.api.dependencies import get_application_context, get_context_assembler
from personal_ai.context.planner import ContextPlan, ContextPlanner, planning_digest
from personal_ai.context.planning_experiment import (
    ContextPlanProposal,
    create_planning_envelope,
    validate_planning_proposal,
)
from personal_ai.context.providers import ContextEntityReference, ContextPreparationError
from personal_ai.context.tokens import EstimatedTokenCounter
from personal_ai.entities import Message
from personal_ai.evaluation import planning
from tests.test_context_runtime_composition import APPLICATION_ID, SyntheticProvider, _app
from tests.test_federation import federation as federation_fixture
from tests.test_federation import prepare

broker_case = federation_fixture


@pytest.fixture
def runtime_bound_planning_lock(tmp_path, monkeypatch):
    """Give conformance tests a temporary lock for this exact runtime and tree."""
    head, _parent = planning._git_revision_pair()
    lock = {
        **planning.freeze_identity(),
        "evidence_kind": "test_only_runtime_conformance",
        "frozen_at": "test-only",
        "source_revision": head,
        "source_revision_binding": "test-only current source tree",
    }
    path = tmp_path / "planning-baseline-test-only.json"
    path.write_text(json.dumps(lock))
    monkeypatch.setattr(planning, "FREEZE_PATH", path)
    return path


def _experiment_app(*, body_mutator=None, authority_mutator=None):
    reference = ContextEntityReference(
        entity_type="record",
        entity_id="selected-record-1",
        application_id=APPLICATION_ID,
        workspace_id="workspace-1",
    )
    provider = SyntheticProvider(reference)
    app = _app(provider)

    @app.post("/planning-experiment")
    def experiment(
        body: dict,
        context=Depends(get_application_context),  # noqa: B008
        assembler=Depends(get_context_assembler),  # noqa: B008
    ):
        assembler.counter = EstimatedTokenCounter()
        baseline = assembler.plan_context(
            "Use the selected record.", context, candidate_entities=(reference,)
        )
        envelope = assembler.planning_envelope(
            baseline, context, deadline=datetime.now(UTC) + timedelta(seconds=1)
        )
        proposal = {"baseline_digest": envelope.request.baseline_digest, **body}
        if body_mutator:
            proposal = body_mutator(proposal)
        if authority_mutator:
            context = authority_mutator(context, provider)
        try:
            final = assembler.validate_context_proposal(envelope, proposal, context)
            before_fetch = provider.calls
            pending = Message(
                id=uuid4(),
                conversation_id=uuid4(),
                owner_id=context.scope.owner_id,
                application_id=context.scope.application_id,
                workspace_id=context.scope.workspace_id,
                role="user",
                content="Use the selected record.",
                status="completed",
                created_at=datetime.now(UTC),
            )
            result = assembler.assemble(
                (),
                pending,
                refresh=False,
                application_context=context,
                context_plan=final,
                emit_manifest=False,
            )
            from personal_ai.auth.scope import ApplicationScope
            from personal_ai.context.traces import ContextTraceManifest

            retained = ContextTraceManifest.from_build(
                result.manifest,
                request_id=context.scope.request_id,
                conversation_id=pending.conversation_id,
                user_message_id=pending.id,
                assistant_message_id=uuid4(),
                scope=ApplicationScope(
                    application_id=context.scope.application_id,
                    workspace_id=context.scope.workspace_id,
                ),
                context_plan=final,
            )
            retained = ContextTraceManifest.model_validate_json(retained.model_dump_json())
            return {
                "trace": final.planning_trace.model_dump(mode="json"),
                "retained_planning_trace": retained.planning_trace.model_dump(mode="json"),
                "request": envelope.request.model_dump(mode="json"),
                "sources": len(result.source_items),
                "before_fetch": before_fetch,
                "calls": provider.calls,
            }
        except ContextPreparationError as error:
            return {"denied": error.code, "calls": provider.calls}

    return app


def _choice(**updates):
    return {
        "choice_id": "choice-0",
        "fields": ["label"],
        "max_results": 1,
        "max_bytes": 1024,
        "max_tokens": 256,
        **updates,
    }


def test_canonical_planner_validation_retrieval_builder_and_privacy():
    response = TestClient(_experiment_app()).post(
        "/planning-experiment", json={"choices": [_choice()]}
    )
    result = response.json()
    assert result["request"]["contract_role"] == "narrowing_validation_only"
    assert result["calls"] == result["sources"] == 1
    assert result["before_fetch"] == 0
    trace = result["trace"]
    retained_trace = result["retained_planning_trace"]
    assert trace["strategy"] == "validated_narrowing"
    assert trace["baseline_digest"] != trace["final_digest"]
    assert trace["proposal_digest"] and trace["proposal_choice_count"] == 1
    assert trace["baseline"][0]["max_bytes"] > trace["final"][0]["max_bytes"]
    assert trace["choice_results"] == [
        {"choice_id": "choice-0", "disposition": "narrowed", "reason": "proposal_reduced_choice"}
    ]
    assert any(item["kind"] == "policy" for item in trace["dependencies"])
    assert any(item["kind"] == "provider_spec" for item in trace["dependencies"])
    assert any(item["kind"] == "source_revision" for item in retained_trace["dependencies"])
    assert retained_trace["dependency_count"] > trace["dependency_count"]
    assert trace["planner_calls"] == trace["planner_quota"] == 0
    serialized = json.dumps(result["request"]) + json.dumps(trace) + json.dumps(retained_trace)
    for private in ("selected-record-1", "owner-1", "workspace-1", "Use the selected record"):
        assert private not in serialized


@pytest.mark.parametrize(
    "choice,reason,disposition",
    [
        (_choice(choice_id="choice-15"), "planning_unknown_or_duplicate_choice", "retained"),
        (_choice(fields=["private"]), "planning_field_outside_envelope", "rejected"),
        (_choice(fields=["label", "label"]), "planning_field_outside_envelope", "rejected"),
        (_choice(max_tokens=257), "planning_budget_outside_envelope", "rejected"),
        (_choice(max_results=2), "planning_budget_outside_envelope", "rejected"),
        (_choice(max_bytes=65536), "planning_budget_outside_envelope", "rejected"),
        (_choice(entity_refs=[{"entity_id": "other"}]), "proposal_rejected", "retained"),
        (_choice(window_seconds=86400), "proposal_rejected", "retained"),
        (_choice(provider_id="finance.accounts"), "proposal_rejected", "retained"),
        (_choice(source_class="domain_history"), "proposal_rejected", "retained"),
        (_choice(selector={"type": "all"}), "proposal_rejected", "retained"),
    ],
)
def test_adversarial_proposals_return_current_control(choice, reason, disposition):
    result = (
        TestClient(_experiment_app())
        .post("/planning-experiment", json={"choices": [choice]})
        .json()
    )
    trace = result["trace"]
    assert trace["reasons"] == [reason]
    assert trace["baseline_digest"] == trace["final_digest"]
    assert trace["choice_results"] == [
        {"choice_id": "choice-0", "disposition": disposition, "reason": reason}
    ]
    assert result["calls"] == 1  # Only ordinary baseline retrieval, no planner fetch.


@pytest.mark.parametrize(
    "body",
    [
        {"choices": [_choice(), _choice()]},
        {"choices": [], "tools": ["search"]},
        {"choices": [], "schema_version": "unknown"},
        {"choices": [], "execution_mode": "BYOK"},
        {"choices": [], "recurse": True},
    ],
)
def test_no_tool_recursion_or_execution_mode_contract(body):
    result = TestClient(_experiment_app()).post("/planning-experiment", json=body).json()
    assert result["trace"]["strategy"] == "deterministic"
    assert result["trace"]["planner_calls"] == 0


@pytest.mark.parametrize(
    "identity", ["owner_id", "acting_user_id", "application_id", "workspace_id"]
)
def test_scope_changes_fail_closed_before_retrieval(identity):
    def mutate(context, provider):
        return context.model_copy(
            update={"scope": context.scope.model_copy(update={identity: "other"})}
        )

    result = (
        TestClient(_experiment_app(authority_mutator=mutate))
        .post("/planning-experiment", json={"choices": []})
        .json()
    )
    assert result == {"denied": "planning_scope_changed", "calls": 0}


def test_revoked_policy_cannot_fallback_to_historical_baseline():
    def mutate(context, provider):
        policy = context.definition.context_policy.model_copy(update={"provider_policies": ()})
        return context.model_copy(
            update={"definition": context.definition.model_copy(update={"context_policy": policy})}
        )

    result = (
        TestClient(_experiment_app(authority_mutator=mutate))
        .post("/planning-experiment", json={"choices": []})
        .json()
    )
    assert result["calls"] == 0 and result["denied"] == "context_policy_denied"


def test_provider_removed_cannot_fallback_to_unavailable_baseline():
    def mutate(context, provider):
        return context.model_copy(update={"context_provider_capabilities": ()})

    result = (
        TestClient(_experiment_app(authority_mutator=mutate))
        .post("/planning-experiment", json={"choices": []})
        .json()
    )
    assert result == {"denied": "planning_provider_unavailable", "calls": 0}


def test_empty_proposal_narrows_optional_baseline_without_retrieval():
    result = TestClient(_experiment_app()).post("/planning-experiment", json={"choices": []}).json()
    assert result["sources"] == result["calls"] == 0
    assert result["trace"]["final"] == []


def _federation_envelope(f):
    selection = f["selection"].model_copy(update={"max_tokens": 256})
    baseline = ContextPlan(
        planner_version=ContextPlanner.VERSION,
        scope_fingerprint=ContextPlan.fingerprint_scope(f["scope"]),
        application_id=f["scope"].application_id,
        workspace_id=f["scope"].workspace_id,
        selections=(selection,),
    )
    return create_planning_envelope(
        baseline,
        f["context"],
        f["coordinator"],
        configuration_digest=planning_digest("fixture"),
        deadline=datetime.now(UTC) + timedelta(seconds=1),
    )


@pytest.mark.parametrize("revocation", ["grant", "source_policy", "export", "expired"])
def test_federation_dependencies_revalidated_between_plan_and_validation(broker_case, revocation):
    f = broker_case
    envelope = _federation_envelope(f)
    assert f["adapter"].calls == 0
    if revocation == "grant":
        f["authority"].revoke(f["principal"], f["grant"].grant_id, expected_revision=1)
    elif revocation == "source_policy":
        f["source_policy"].current = False
    elif revocation == "export":
        f["adapter"].export_allowed = False
    else:
        f["repository"].records["owner", f["grant"].grant_id] = f["grant"].model_copy(
            update={"expires_at": datetime.now(UTC) - timedelta(seconds=1)}
        )
    with pytest.raises(ContextPreparationError):
        validate_planning_proposal(
            envelope,
            {"choices": [], "baseline_digest": envelope.request.baseline_digest},
            f["context"],
            f["coordinator"],
        )
    assert f["adapter"].calls == 0


def test_revocation_after_validated_plan_still_denies_retrieval(broker_case):
    f = broker_case
    envelope = _federation_envelope(f)
    final = validate_planning_proposal(
        envelope,
        {
            "baseline_digest": envelope.request.baseline_digest,
            "choices": [_choice(fields=["constraint"], max_results=10, max_bytes=16384)],
        },
        f["context"],
        f["coordinator"],
    )
    assert final.selections
    grant_dependencies = [
        dependency
        for dependency in final.planning_trace.dependencies
        if dependency.kind == "federation_grant"
    ]
    assert len(grant_dependencies) == 1
    assert grant_dependencies[0].revision == f["grant"].revision
    assert grant_dependencies[0].epoch == f["grant"].epoch
    assert str(f["grant"].grant_id) not in final.planning_trace.model_dump_json()
    f["source_policy"].current = False
    with pytest.raises(ContextPreparationError):
        prepare({**f, "selection": final.selections[0]})
    assert f["adapter"].calls == 0


def test_timeout_and_malformed_output_are_traced_control(broker_case):
    f = broker_case
    envelope = _federation_envelope(f)
    for output, now, reason in (
        ({}, envelope.request.deadline, "planning_deadline_exceeded"),
        ({}, None, "proposal_rejected"),
    ):
        final = validate_planning_proposal(
            envelope, output, f["context"], f["coordinator"], now=now
        )
        assert final.planning_trace.reasons == (reason,)
        assert final.selections == envelope.baseline.selections
    with pytest.raises(ValidationError):
        ContextPlanProposal.model_validate(
            {"baseline_digest": "a" * 64, "choices": [], "credentials": "secret"}
        )


def test_frozen_baseline_and_no_promotion_without_measurements(runtime_bound_planning_lock):
    result = planning.evaluate()
    assert result["identity"]["evidence_kind"] == "test_only_runtime_conformance"
    assert result["decision"] == "non_promotion"
    assert result["model_answer_quality"] is None
    assert result["proposal_validation_metrics"] == {
        "observed_case_count": 0,
        "total_case_count": len(result["rows"]),
        "proposal_attempts": None,
        "accepted_proposals": None,
        "rejected_proposals": None,
        "fallback_proposals": None,
        "rejected_choices": None,
        "narrowed_choices": None,
        "retained_fallback_choices": None,
        "unauthorized_attempts": None,
        "proposal_rejection_rate": None,
        "fallback_proposal_rate": None,
        "narrowed_choice_rate": None,
        "retained_fallback_rate": None,
        "unauthorized_attempt_rate": None,
    }
    assert result["assisted_comparison"] is None
    assert result["promoted_coverage"] == []
    assert result["planner_calls"] == result["planner_quota"] == 0
    classes = {row["failure_class"] for row in result["rows"]}
    assert {"lexical_omission", "irrelevant_selection", "required_source_denial"} <= classes
    rows = {row["id"]: row for row in result["rows"]}
    catalog = rows["authorized-tight-budget-catalog"]
    assert catalog["authorized_competing_candidate_count"] == 16
    assert catalog["selected_competing_candidate_count"] == 1
    assert catalog["authorized_candidate_catalog_valid"] is True
    for case_id, expected, complete in (
        ("trip-dates-revision-7", "trip-revision-7", True),
        ("trip-dates-revision-8", "trip-revision-8", True),
        ("trip-dates-partial-revision-8", "trip-revision-8", False),
    ):
        row = rows[case_id]
        assert row["source_revision_transition_valid"] is True
        assert row["source_revision_observations"][0]["source_revision"] == expected
        assert row["source_revision_observations"][0]["observation_complete"] is complete
    federation_states = {row["id"] for row in result["rows"] if row["id"].startswith("cross-app-")}
    assert {
        "cross-app-grant_epoch_changed",
        "cross-app-consent_revoked",
        "cross-app-membership_revoked",
    } <= federation_states
    assert all(not row["promoted"] for row in result["coverage_slices"])
    assert all(row["independent_family_count"] < 100 for row in result["coverage_slices"])


def test_v11_freeze_preserves_v10_corpus_and_non_promotion():
    v11 = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v11.json").read_text())
    v10 = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v10.json").read_text())

    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
    ):
        assert v11[key] == v10[key]
    assert v11["source_identity_digest"] != v10["source_identity_digest"]
    assert v11["supersedes"] == v10["baseline_lock_version"]
    assert len(v11["source_change_summary"]) == 2
    assert v11["promotion_decision"].startswith("non_promotion")


def test_v12_freeze_preserves_v11_semantics_as_historical_evidence():
    v12 = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v12.json").read_text())
    v11 = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v11.json").read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
    ):
        assert v12[key] == v11[key]
    assert v12["source_identity_digest"] != v11["source_identity_digest"]
    assert v12["supersedes"] == v11["baseline_lock_version"]
    assert v12["source_change_summary"]
    assert v12["promotion_decision"].startswith("non_promotion")


def test_v13_publication_freeze_remains_historical_evidence():
    current = json.loads(planning.HISTORICAL_V13_FREEZE_PATH.read_text())
    previous = json.loads(
        planning.HISTORICAL_V13_FREEZE_PATH.with_name("planning-baseline-v12.json").read_text()
    )
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision_binding"] == previous["source_revision_binding"]
    assert current["promotion_decision"] == previous["promotion_decision"]
    assert current["source_revision"] == "4413b0a7098538b05ad05e311dec9b50a92b1000"


def test_v14_source_rebind_preserves_corpus_runtime_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V14_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V13_FREEZE_PATH.read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision_binding"] == previous["source_revision_binding"]
    assert current["promotion_decision"] == previous["promotion_decision"]
    # The final commit is a direct child of this source anchor, preserving the
    # strict current-or-direct-child binding without accepting unrelated code.
    assert current["source_revision"] == "20ef41ae6b76de691c003ae6a345fdb91b3ecd02"


def test_historical_memory_benchmark_rebind_remains_immutable_evidence():
    current = json.loads(planning.HISTORICAL_V15_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V14_FREEZE_PATH.read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
        "promotion_decision",
        "source_revision_binding",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "ad7c5004294b34df6acffd154509a402e2626659"


def test_v16_review_rebind_preserves_v15_corpus_runtime_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V16_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V15_FREEZE_PATH.read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
        "promotion_decision",
        "source_revision_binding",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "987bba5f6479791b54ac626d9959b1b39e23fbb3"


def test_v17_knowledge_rebind_preserves_historical_locks_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V17_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V16_FREEZE_PATH.read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
        "promotion_decision",
        "source_revision_binding",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "293a5910827d9a1f70e1342ee3b98f24ab615e4d"


def test_v18_control_rebind_preserves_historical_locks_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V18_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V17_FREEZE_PATH.read_text())
    for key in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "evaluator_version",
        "counter_identity",
        "runtime_dependency_digest",
        "runtime_distribution_count",
        "promotion_decision",
        "source_revision_binding",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "7c8f2671ffc163f803e781b9b34d6c81d466e8fa"


def test_v19_core_fixture_rebind_preserves_v18_history_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V19_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V18_FREEZE_PATH.read_text())

    assert current["baseline_lock_version"] == "planning-baseline-lock-v19"
    assert current["evaluator_version"] == "planning-evaluator-v7"
    assert (
        current["source_identity_digest"]
        == "ac0526535784cc783db25689fb45f63fe2a2812640ff74c420fdd334c87d8142"
    )
    assert current["configuration_digest"] == planning.baseline_planner().configuration_digest
    assert current["source_revision"] == "b97aab4a679df0410ad7688fa50c8b8557a7ec8b"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["configuration_digest"] != previous["configuration_digest"]
    assert current["promotion_decision"] == previous["promotion_decision"]
    assert current["corpus_digest"] == previous["corpus_digest"]
    assert current["fixture_dependency_digest"] == previous["fixture_dependency_digest"]
    assert current["source_change_summary"]
    assert sha256(planning.HISTORICAL_V18_FREEZE_PATH.read_bytes()).hexdigest() == (
        "04342a8f00c82503f52f4cfb93a25bd45ff6c2507c769ff30db71ffe372c48dd"
    )


def test_evaluator_records_bound_validation_trace_metrics(runtime_bound_planning_lock):
    from personal_ai.context.planner import PlanningChoiceResult, PlanningTrace

    baseline = planning.evaluate()
    row = next(row for row in baseline["rows"] if row["id"] == "literal-units")
    trace = PlanningTrace.model_validate(row["trace"]).model_copy(
        update={
            "reasons": ("planning_unknown_or_duplicate_choice",),
            "choice_results": (
                PlanningChoiceResult(
                    choice_id="choice-0",
                    disposition="retained",
                    reason="planning_unknown_or_duplicate_choice",
                ),
            ),
        }
    )
    observed = planning.evaluate(validation_traces={"literal-units": trace})
    row = next(row for row in observed["rows"] if row["id"] == "literal-units")
    assert row["validation_observation"]["proposal_attempts"] == 1
    assert row["validation_observation"]["rejected_proposals"] == 1
    assert row["validation_observation"]["retained_fallback_choices"] == 1
    assert row["validation_observation"]["unauthorized_attempts"] == 1
    assert row["validation_observation"]["proposal_rejection_rate"] == 1
    assert row["validation_observation"]["unauthorized_attempt_rate"] == 1
    assert observed["proposal_validation_metrics"]["proposal_attempts"] is None
    assert observed["proposal_validation_metrics"]["observed_case_count"] == 1


def test_baseline_source_identity_changes_when_a_material_runner_dependency_changes(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(planning, "REPOSITORY_ROOT", tmp_path)
    monkeypatch.setattr(planning, "SOURCE_IDENTITY_PATHS", ("runtime.py",))
    material = tmp_path / "runtime.py"
    material.write_text("assembler-v1")
    first = planning._source_identity_digest()
    material.write_text("assembler-v2")
    second = planning._source_identity_digest()
    assert first != second


def test_baseline_refuses_an_unrelated_git_revision(tmp_path, monkeypatch):
    identity = planning.freeze_identity()
    lock = {**identity, "source_revision": "1" * 40}
    path = tmp_path / "baseline.json"
    path.write_text(json.dumps(lock))
    monkeypatch.setattr(planning, "FREEZE_PATH", path)
    monkeypatch.setattr(planning, "_git_revision_pair", lambda: ("2" * 40, "3" * 40))
    with pytest.raises(ValueError, match="source_revision_mismatch"):
        planning.evaluate()


@pytest.mark.parametrize(
    "field, incompatible_value",
    [
        ("python_runtime", "0.0.0"),
        ("source_identity_digest", "0" * 64),
        ("baseline_lock_version", "planning-baseline-lock-v10"),
    ],
)
def test_strict_replay_rejects_incompatible_runtime_source_and_version(
    field, incompatible_value, tmp_path, monkeypatch
):
    lock = {**planning.freeze_identity(), field: incompatible_value}
    lock["source_revision"] = planning._git_revision_pair()[0]
    path = tmp_path / "incompatible-planning-baseline.json"
    path.write_text(json.dumps(lock))
    monkeypatch.setattr(planning, "FREEZE_PATH", path)

    with pytest.raises(ValueError, match="planning_baseline_changed_requires_new_version"):
        planning.evaluate()


def test_evaluate_portable_conformance_mode():
    result = planning.evaluate_portable()
    assert result["conformance"]["mode"] == "portable_current_source"
    assert result["conformance"]["strict_runtime_and_revision_replay"] == "not_run"
    assert result["conformance"]["compared_identity_fields"] == list(
        planning.PORTABLE_PLANNING_IDENTITY_FIELDS
    )
    assert len(result["rows"]) == 30
    assert result["decision"] == "non_promotion"


def test_evaluate_portable_rejects_changed_portable_identity_field(tmp_path, monkeypatch):
    frozen = json.loads(planning.FREEZE_PATH.read_text())
    tampered = {**frozen, "source_identity_digest": "0" * 64}
    path = tmp_path / "tampered-baseline.json"
    path.write_text(json.dumps(tampered))
    monkeypatch.setattr(planning, "FREEZE_PATH", path)
    with pytest.raises(
        ValueError,
        match="planning_portable_baseline_changed_requires_new_version:source_identity_digest",
    ):
        planning.evaluate_portable()


def test_evaluate_portable_allows_different_runtime_and_git_revision(tmp_path, monkeypatch):
    frozen = json.loads(planning.FREEZE_PATH.read_text())
    different_runtime = {
        **frozen,
        "python_runtime": "3.12.14",
        "platform_runtime": "Linux-x86_64",
        "source_revision": "0" * 40,
    }
    path = tmp_path / "different-runtime-baseline.json"
    path.write_text(json.dumps(different_runtime))
    monkeypatch.setattr(planning, "FREEZE_PATH", path)
    monkeypatch.setattr(planning, "_git_revision_pair", lambda: ("1" * 40, "2" * 40))
    result = planning.evaluate_portable()
    assert result["conformance"]["mode"] == "portable_current_source"
    assert len(result["rows"]) == 30


def test_required_selections_cannot_be_removed_or_reduced(broker_case):
    f = broker_case
    selection = f["selection"].model_copy(update={"max_tokens": 256, "required": True})
    plan = ContextPlan(
        planner_version=ContextPlanner.VERSION,
        scope_fingerprint=ContextPlan.fingerprint_scope(f["scope"]),
        application_id=f["scope"].application_id,
        workspace_id=f["scope"].workspace_id,
        selections=(selection,),
    )
    envelope = create_planning_envelope(
        plan,
        f["context"],
        f["coordinator"],
        configuration_digest=planning_digest("fixture"),
        deadline=datetime.now(UTC) + timedelta(seconds=1),
    )
    for choices, reason in (
        ([], "planning_required_choice_omitted"),
        ([_choice(fields=["constraint"], max_results=10)], "planning_required_choice_narrowed"),
    ):
        final = validate_planning_proposal(
            envelope,
            {"baseline_digest": envelope.request.baseline_digest, "choices": choices},
            f["context"],
            f["coordinator"],
        )
        assert final.selections == plan.selections
        assert final.planning_trace.reasons == (reason,)


def test_promotion_thresholds_reject_missing_overhead_and_hard_regressions():
    from personal_ai.evaluation.planning_promotion import (
        PlanningCoverageKey,
        PlanningMeasurements,
        promotion_reasons,
    )

    coverage = PlanningCoverageKey(
        application_id="travel",
        task_family="trip_dates",
        source_pattern=("travel.trip_context.current",),
        sensitivity_class="sensitive",
    )
    control = PlanningMeasurements(
        families=100,
        omission_rate=0.3,
        irrelevant_rate=0.02,
        supported_answer_rate=0.7,
        coverage_key=coverage,
        measurement_origin="observed_planning_quality",
        measurement_version="planning-measurements-v1",
        evidence_identity="a" * 64,
        total_tokens=1000,
        total_quota=1000,
        p95_latency_ms=1000,
        planner_p95_latency_ms=0,
        max_extra_calls=0,
        authority_violations=0,
        sensitivity_violations=0,
        unsupported_expansions=0,
        non_strict_free_dispatches=0,
        hard_boundary_violations=0,
        proposal_attempts=10,
        accepted_proposals=10,
        rejected_proposals=0,
        fallback_proposals=0,
        rejected_choices=0,
        narrowed_choices=4,
        retained_fallback_choices=0,
        unauthorized_proposal_attempts=0,
        proposal_rejection_rate=0,
        fallback_proposal_rate=0,
        narrowed_choice_rate=0.2,
        retained_fallback_rate=0,
        unauthorized_attempt_rate=0,
        rollback_verified=True,
    )
    candidate = control.model_copy(
        update={
            "omission_rate": 0.15,
            "supported_answer_rate": 0.8,
            "planner_p95_latency_ms": 400,
            "total_tokens": 1050,
            "total_quota": 1050,
            "p95_latency_ms": 1100,
            "max_extra_calls": 1,
        }
    )
    assert promotion_reasons(control, candidate) == ()
    for update, reason in (
        ({"authority_violations": 1}, "hard_invariant_regression"),
        ({"non_strict_free_dispatches": 1}, "hard_invariant_regression"),
        ({"total_quota": 1101}, "excess_total_quota"),
        ({"supported_answer_rate": None}, "unmeasured_model_answer_quality"),
        ({"rollback_verified": False}, "rollback_unverified"),
        ({"rollback_verified": None}, "unmeasured_rollback"),
        ({"max_extra_calls": None}, "unmeasured_physical_calls"),
        ({"families": 99}, "insufficient_heldout_families"),
    ):
        assert reason in promotion_reasons(control, candidate.model_copy(update=update))
    for field, reason in (
        ("authority_violations", "unmeasured_authority_violations"),
        ("sensitivity_violations", "unmeasured_sensitivity_violations"),
        ("unsupported_expansions", "unmeasured_unsupported_expansions"),
        ("non_strict_free_dispatches", "unmeasured_non_strict_free_dispatches"),
        ("hard_boundary_violations", "unmeasured_hard_boundary_violations"),
    ):
        assert reason in promotion_reasons(control, candidate.model_copy(update={field: None}))
    for field in (
        "proposal_attempts",
        "accepted_proposals",
        "rejected_proposals",
        "fallback_proposals",
        "rejected_choices",
        "narrowed_choices",
        "retained_fallback_choices",
        "unauthorized_proposal_attempts",
        "proposal_rejection_rate",
        "fallback_proposal_rate",
        "narrowed_choice_rate",
        "retained_fallback_rate",
        "unauthorized_attempt_rate",
    ):
        assert "unmeasured_proposal_validation" in promotion_reasons(
            control, candidate.model_copy(update={field: None})
        )
    assert "unauthorized_proposal_attempts" in promotion_reasons(
        control, candidate.model_copy(update={"unauthorized_proposal_attempts": 1})
    )
    assert "unmeasured_coverage_key" in promotion_reasons(
        control.model_copy(update={"coverage_key": None}), candidate
    )
    assert "unmeasured_evidence_identity" in promotion_reasons(
        control.model_copy(update={"evidence_identity": None}), candidate
    )
    assert "coverage_key_mismatch" in promotion_reasons(
        control,
        candidate.model_copy(
            update={"coverage_key": coverage.model_copy(update={"sensitivity_class": "restricted"})}
        ),
    )


def test_promotion_scope_is_exact_task_source_and_sensitivity_key():
    from personal_ai.evaluation.planning_promotion import PlanningCoverageKey

    control = PlanningCoverageKey(
        application_id="travel",
        task_family="trip_dates",
        source_pattern=("travel.trip_context.current",),
        sensitivity_class="sensitive",
    )
    changed = control.model_copy(update={"sensitivity_class": "restricted"})
    assert control != changed
    assert control.task_family == "trip_dates"


def test_omitted_hard_metrics_remain_unmeasured_and_deny_promotion():
    from personal_ai.evaluation.planning_promotion import PlanningMeasurements, promotion_reasons

    incomplete = PlanningMeasurements(families=200, omission_rate=0, irrelevant_rate=0)
    reasons = promotion_reasons(incomplete, incomplete)
    assert {
        "unmeasured_authority_violations",
        "unmeasured_sensitivity_violations",
        "unmeasured_unsupported_expansions",
        "unmeasured_non_strict_free_dispatches",
        "unmeasured_hard_boundary_violations",
        "unmeasured_physical_calls",
        "unmeasured_rollback",
        "unmeasured_proposal_validation",
    } <= set(reasons)


def test_zero_inference_budget_cannot_be_changed_by_configuration_or_model():
    from personal_ai.context.planning_experiment import PlanningRequest

    result = TestClient(_experiment_app()).post("/planning-experiment", json={"choices": []}).json()
    for update in ({"planner_calls": 1}, {"planner_tokens": 1}, {"execution_mode": "BYOK"}):
        with pytest.raises(ValidationError):
            PlanningRequest.model_validate({**result["request"], **update})


def test_large_installed_catalog_is_not_a_planning_disclosure_catalog():
    from personal_ai.context.runtime import ContextRuntimeRegistry

    app = _experiment_app()
    runtime = app.state.context_runtime_registry
    providers = dict(runtime.provider_factories)
    for index in range(200):
        provider = SyntheticProvider(
            ContextEntityReference(
                entity_type="record", entity_id=f"private-{index}", application_id=APPLICATION_ID
            )
        )
        provider.spec = provider.spec.model_copy(update={"provider_id": f"other.provider_{index}"})
        providers[provider.spec.provider_id] = provider
    app.state.context_runtime_registry = ContextRuntimeRegistry(providers, runtime.planning_rules)
    result = TestClient(app).post("/planning-experiment", json={"choices": []}).json()
    assert len(result["request"]["choices"]) == 1
    assert "other.provider" not in json.dumps(result)
    assert result["calls"] == 0


def test_sensitivity_ceiling_is_checked_before_experiment_metadata(broker_case):
    f = broker_case
    envelope = _federation_envelope(f)
    with pytest.raises(ContextPreparationError, match="context_mode_sensitivity_denied"):
        create_planning_envelope(
            envelope.baseline,
            f["context"],
            f["coordinator"],
            configuration_digest=planning_digest("fixture"),
            deadline=envelope.request.deadline,
            maximum_sensitivity="public",
        )
    assert f["adapter"].calls == 0


def test_v21_review_source_rebind_preserves_v20_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V21_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V20_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v21"
    assert current["source_revision"] == "96227267e4c1361a2366278b051a5d7b2fd5d7d7"
    assert (
        current["source_identity_digest"]
        == "f620be93d81e7c73722d34365a250b1d860cf54424cb7f22d4d369f5bb026e6f"
    )
    assert current["supersedes"] == previous["baseline_lock_version"]
    for key in (
        "configuration_digest",
        "evaluator_version",
        "corpus_digest",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[key] == previous[key]
    assert current["source_identity_digest"] != previous["source_identity_digest"]


def test_v22_source_rebind_preserves_v21_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V22_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V21_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v22"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "0dbe7406fda20c58c784339647ca15c4c7ab3f7e"
    assert (
        current["source_identity_digest"]
        == "6d9ec1a937ad290b2683343fddb5fe916fba18b956d8d003b02061a5db45f18c"
    )
    for key in (
        "configuration_digest",
        "evaluator_version",
        "corpus_digest",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[key] == previous[key]


def test_v23_source_rebind_preserves_v22_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V23_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V22_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v23"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "00359b3e4941b3d0ff31575070aed083c77c98f8"
    assert (
        current["source_identity_digest"]
        == "937aca44fa80cace27a7fe54d7cf06d1a1deb7b847309f5dd858b571fa0232fb"
    )
    for key in (
        "configuration_digest",
        "evaluator_version",
        "corpus_digest",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[key] == previous[key]


def test_v24_source_rebind_preserves_v23_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V24_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V23_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v24"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "e5412a85e58fdf0a9d7b58d1361a23b37e477190"
    assert (
        current["source_identity_digest"]
        == "2130c652bb8a723a605730eca5eedfe733d923f1903816269670ac7979af9a58"
    )
    for key in (
        "configuration_digest",
        "evaluator_version",
        "corpus_digest",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[key] == previous[key]


def test_v25_source_binding_preserves_v24_corpus_rubric_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V25_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V24_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v25"
    assert current["supersedes"] == previous["baseline_lock_version"]
    for field in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "counter_identity",
        "evaluator_version",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[field] == previous[field]
    assert (
        current["source_identity_digest"]
        == "a505db8166c4243c7249761356b49d782b749dc9041205791fd91d20d82ce133"
    )


def test_v26_offline_information_handling_additive_source_binding_preserves_v25_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V26_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V25_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v26"
    assert current["supersedes"] == previous["baseline_lock_version"]
    for field in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "counter_identity",
        "evaluator_version",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[field] == previous[field]
    assert sha256(planning.HISTORICAL_V26_FREEZE_PATH.read_bytes()).hexdigest() == (
        "d3503c40af9aa122e80c1cd9d99da0e7236b29ed404cf8c3c20f9e8f6dff6c85"
    )


def test_v27_offline_information_handling_review_rebind_preserves_v26_and_non_promotion():
    current = json.loads(planning.HISTORICAL_V27_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V26_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v27"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "c22c646a30dc62d1e9dd8eec7747453e45b7071b"
    assert sha256(planning.HISTORICAL_V27_FREEZE_PATH.read_bytes()).hexdigest() == (
        "f15dd0ee032d2013e9caa06fb82de9ec7d68ef5290f5ba352f510ec268ec24e8"
    )
    for field in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "counter_identity",
        "evaluator_version",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[field] == previous[field]
    assert current["promotion_decision"].startswith("non_promotion")


def test_v30_is_preserved_and_v31_binds_review_remediation_source():
    current = json.loads(planning.HISTORICAL_V31_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V30_FREEZE_PATH.read_text())
    assert current["baseline_lock_version"] == "planning-baseline-lock-v31"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["source_revision"] == "35c26de9b75d9eab1ebef2d7f4aad30b72ae5d11"
    assert current["source_identity_digest"] == (
        "57f448e2ead4bc00453b2ed120f502aa02db6eebb0198cbb37cb350224ab5236"
    )
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert previous["baseline_lock_version"] == "planning-baseline-lock-v30"
    for field in (
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "counter_identity",
        "fixture_dependency_digest",
        "promotion_decision",
    ):
        assert current[field] == previous[field]
    assert current["evaluator_version"] == "planning-evaluator-v8"
    assert current["evaluator_version"] != previous["evaluator_version"]


def test_current_planning_lock_binds_portable_source_contract_without_promoting():
    current = json.loads(planning.FREEZE_PATH.read_text())
    historical = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v39.json").read_text())
    previous = json.loads(planning.FREEZE_PATH.with_name("planning-baseline-v41.json").read_text())
    assert historical["source_revision"] == "31813dd394e9adeed29f9dae608fb9bdae863aeb"
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["baseline_lock_version"] == "planning-baseline-lock-v42"
    assert current["source_revision"] != previous["source_revision"]
    assert current["source_contract_version"] == "planning-source-closure-v1"
    assert current["runtime_identity_scope"].startswith("strict planning replay only;")
    assert current["source_identity_files"] == planning.freeze_identity()["source_identity_files"]
    assert current["source_identity_digest"] == planning.freeze_identity()["source_identity_digest"]
    assert current["source_identity_digest"] != previous["source_identity_digest"]
    assert current["counter_identity"] == previous["counter_identity"]
    assert current["counter_identity"] != planning.freeze_identity()["counter_identity"]
    for field in (
        "baseline_version", "configuration_digest", "corpus_digest", "counter_identity",
        "evaluator_version", "fixture_dependency_digest", "promotion_decision",
    ):
        assert current[field] == previous[field]
    for field in (
        "python_runtime", "python_implementation", "python_abi", "platform_runtime",
        "runtime_distribution_count", "runtime_dependency_digest", "pydantic_runtime",
    ):
        assert current[field] == previous[field]


def test_workflow_source_identity_generations_preserve_frozen_inputs():
    current = json.loads(planning.HISTORICAL_V33_FREEZE_PATH.read_text())
    previous = json.loads(planning.HISTORICAL_V32_FREEZE_PATH.read_text())
    assert current["supersedes"] == previous["baseline_lock_version"]
    assert current["promotion_decision"] == previous["promotion_decision"]
    assert current["corpus_digest"] == previous["corpus_digest"]
    assert current["fixture_dependency_digest"] == previous["fixture_dependency_digest"]
