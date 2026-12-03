"""Supplemental receipt, identity and bounded-work controls outside the v1 cohort."""

import json
from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace

import pytest
from personal_ai.auth.scope import RequestScope
from personal_ai.context.contracts import TokenCount
from personal_ai.context.tokens import FakeTokenCounter

from .__main__ import (
    ARTIFACT_PROFILE_FIELDS,
    BASELINE_MODULES,
    EVALUATOR_FILES,
    LEGACY_SCHEMA,
    SCHEMA,
    published_receipt_digest,
    replay_legacy_v1,
    validate_artifact_profile_receipt,
    validate_git_custody,
    validate_provenance_schema,
)
from .driver import CurrentProject
from .policy import (
    CAPS,
    Meter,
    ScriptedReceiver,
    assert_identity_preserved,
    candidate_identities,
    identity_digest,
    rerank,
    words,
)

ROOT = Path(__file__).resolve().parents[3]
LEGACY_PATH = ROOT / "docs/memory/evidence/context-utility/observations.json"


def test_frozen_v1_receipt_has_git_custody_and_still_replays():
    receipt = json.loads(LEGACY_PATH.read_bytes())
    assert receipt["protocol"]["schema"] == LEGACY_SCHEMA
    assert published_receipt_digest(LEGACY_PATH, LEGACY_SCHEMA) == "published_sha256"
    validate_provenance_schema(receipt["provenance"], LEGACY_SCHEMA)
    validate_git_custody(receipt["provenance"], ROOT, LEGACY_SCHEMA)
    assert len(replay_legacy_v1(ROOT)) == 192


@pytest.mark.parametrize(
    "field,value",
    [
        ("revision", "0" * 40),
        ("tree", "0" * 40),
        ("import_origin", "installed:site-packages/personal_ai"),
        ("worktree_dirty", False),
    ],
)
def test_published_v1_provenance_claims_cannot_be_rewritten(tmp_path, field, value):
    receipt = json.loads(LEGACY_PATH.read_bytes())
    receipt["provenance"][field] = value
    path = tmp_path / "forged.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="published byte digest"):
        published_receipt_digest(path, LEGACY_SCHEMA)


def test_timing_edits_are_not_authenticated_by_recomputed_summary(tmp_path):
    receipt = json.loads(LEGACY_PATH.read_bytes())
    receipt["observations"][0]["turn_ms"] = 0
    path = tmp_path / "timing-edited.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")
    with pytest.raises(ValueError, match="published byte digest"):
        published_receipt_digest(path, LEGACY_SCHEMA)


def test_v1_provenance_schema_rejects_missing_unknown_and_mistyped_fields():
    provenance = json.loads(LEGACY_PATH.read_bytes())["provenance"]
    missing = dict(provenance)
    missing.pop("tree")
    with pytest.raises(ValueError, match="provenance fields"):
        validate_provenance_schema(missing, LEGACY_SCHEMA)
    extra = {**provenance, "wheel_sha256": "0" * 64}
    with pytest.raises(ValueError, match="provenance fields"):
        validate_provenance_schema(extra, LEGACY_SCHEMA)
    malformed = {**provenance, "worktree_dirty": "true"}
    with pytest.raises(ValueError, match="provenance value"):
        validate_provenance_schema(malformed, LEGACY_SCHEMA)


def test_v2_provenance_schema_is_closed_and_profile_bound():
    provenance = {
        "python": "3.12.0",
        "revision": "0" * 40,
        "tree": "1" * 40,
        "worktree_dirty": False,
        "import_origin": "backend/src/personal_ai",
        "baseline_source_sha256": {key: "2" * 64 for key in BASELINE_MODULES},
        "driver_sha256": {key: "3" * 64 for key in EVALUATOR_FILES},
        "dependency_lock_sha256": "4" * 64,
        "artifact_profile": {
            "kind": "source-tree",
            "resolved_module_origin": "backend/src/personal_ai",
            "dependency_lock_sha256": "4" * 64,
            "profile_receipt_sha256": None,
        },
    }
    validate_provenance_schema(provenance, SCHEMA)
    with pytest.raises(ValueError, match="provenance fields"):
        validate_provenance_schema({**provenance, "extra": True}, SCHEMA)
    bad_profile = {
        **provenance,
        "artifact_profile": {
            **provenance["artifact_profile"],
            "resolved_module_origin": "installed:site-packages/personal_ai",
        },
    }
    with pytest.raises(ValueError, match="artifact profile"):
        validate_provenance_schema(bad_profile, SCHEMA)


@pytest.mark.parametrize("profile", ["direct-wheel", "sdist-rebuilt-wheel"])
def test_artifact_profile_receipt_binds_archive_lock_and_import(profile):
    hashes = {key: "2" * 64 for key in BASELINE_MODULES}
    receipt = {
        "schema": "memory-context-artifact-profile-v1",
        "profile": profile,
        "wheel_sha256": "5" * 64,
        "sdist_sha256": "6" * 64 if profile == "sdist-rebuilt-wheel" else None,
        "installed_wheel_sha256": "5" * 64,
        "dependency_lock_sha256": "4" * 64,
        "resolved_module_origin": "installed:site-packages/personal_ai",
        "baseline_source_sha256": hashes,
        "python": "3.12.0",
    }
    assert set(receipt) == ARTIFACT_PROFILE_FIELDS
    provenance = {
        "dependency_lock_sha256": "4" * 64,
        "baseline_source_sha256": hashes,
    }
    assert (
        validate_artifact_profile_receipt(receipt, provenance, ROOT)["profile"]
        == profile
    )
    bad = {**receipt, "installed_wheel_sha256": "7" * 64}
    with pytest.raises(ValueError, match="installed inputs"):
        validate_artifact_profile_receipt(bad, provenance, ROOT)


def test_meter_rejects_after_call_cap_before_underlying_work(monkeypatch):
    calls = []

    def count(_self, messages):
        calls.append(messages)
        return TokenCount(1, "estimated")

    monkeypatch.setattr(FakeTokenCounter, "count", count)
    meter = Meter()
    meter.calls = CAPS["count_calls"]
    with pytest.raises(TimeoutError, match="before counter call"):
        meter.count(())
    assert not calls
    assert meter.attempts == meter.budget_rejections == 1
    assert meter.units == 0


def test_meter_records_the_one_bounded_cumulative_unit_overshoot(monkeypatch):
    calls = []

    def count(_self, messages):
        calls.append(messages)
        return TokenCount(2, "estimated")

    monkeypatch.setattr(FakeTokenCounter, "count", count)
    meter = Meter()
    meter.units = CAPS["metered_units"] - 1
    with pytest.raises(TimeoutError, match="after observed counter call"):
        meter.count(())
    with pytest.raises(TimeoutError, match="before counter call"):
        meter.count(())
    assert len(calls) == meter.calls == 1
    assert meter.attempts == 2
    assert meter.budget_rejections == 1
    assert meter.units == CAPS["metered_units"] + 1
    assert meter.unit_cap_exceeded


def test_current_read_counts_denied_attempts_and_actual_source_access():
    class Host:
        allowed = False

        def authorize_memory(self, _scope):
            return self.allowed

        def project(self, _scope, _project_id):
            return None

    scope = RequestScope(
        owner_id="local",
        acting_user_id="local",
        application_id="personal_ai",
        workspace_id="catalogue",
        request_id="resource-observer",
    )
    host = Host()
    reader = CurrentProject(host, scope, "repo-alpha", "folio")
    assert reader.read(scope, "repo-other") is None
    assert reader.read(scope, "repo-alpha") is None
    host.allowed = True
    assert reader.read(scope, "repo-alpha") == "folio"
    assert reader.attempts == 3
    assert reader.denials == 2
    assert reader.authority_checks == 2
    assert reader.source_reads == reader.results == 1


def test_receiver_separates_received_and_returned_bytes():
    receiver = ScriptedReceiver()
    wire = json.dumps(
        {
            "messages": [{"role": "user", "content": "no context"}],
            "tools": ["read_current"],
            "max_output_units": CAPS["output_units"],
        },
        separators=(",", ":"),
    ).encode()
    result = receiver.decide(wire)
    assert receiver.attempts == receiver.calls == 1
    assert receiver.rejections == 0
    assert receiver.input_bytes == len(wire)
    assert receiver.output_bytes == len(result)


@dataclass(frozen=True)
class Candidate:
    memory: object


@dataclass(frozen=True)
class Retrieval:
    selected: tuple
    permission_dependencies: dict


class Dependency:
    def __init__(self, reference):
        self.reference = reference

    def model_dump(self, *, mode):
        assert mode == "json"
        return {"permission_id": "ai_memory_knowledge", "source_revision": self.reference}


def retrieval_fixture():
    memories = (
        SimpleNamespace(
            id="exact-a",
            content="unrelated historical claim",
            proposal=SimpleNamespace(title="Index—Format"),
        ),
        SimpleNamespace(
            id="exact-b",
            content="different claim with a different source",
            proposal=SimpleNamespace(title="index format"),
        ),
        SimpleNamespace(
            id="alias",
            content="folio is the stored alias",
            proposal=SimpleNamespace(title="folio"),
        ),
    )
    candidates = tuple(Candidate(memory) for memory in memories)
    dependencies = {
        memory.id: (Dependency(f"source:{memory.id}"),) for memory in memories
    }
    return Retrieval(candidates, dependencies)


def test_title_rank_handles_unicode_aliases_and_duplicate_title_provenance():
    retrieval = retrieval_fixture()
    assert words("Cafe\u0301, index_format!") == ("café", "index", "format")
    before = candidate_identities(retrieval)
    ranked = rerank(retrieval, "D", "Find the index format decision.")
    assert tuple(item.memory.id for item in ranked.selected) == (
        "exact-a",
        "exact-b",
        "alias",
    )
    assert candidate_identities(ranked) == before
    assert len({dependency[0] for _, dependency in before}) == 3
    assert identity_digest(before) == identity_digest(candidate_identities(ranked))


def test_same_count_candidate_substitution_is_detected():
    retrieval = retrieval_fixture()
    before = candidate_identities(retrieval)
    substituted = replace(
        retrieval,
        selected=(retrieval.selected[0], retrieval.selected[0], retrieval.selected[2]),
    )
    assert len(substituted.selected) == len(retrieval.selected)
    with pytest.raises(ValueError, match="identity or dependencies"):
        assert_identity_preserved(before, substituted)


def test_exact_title_rank_can_promote_a_negated_or_irrelevant_distractor():
    retrieval = retrieval_fixture()
    ranked = rerank(
        retrieval,
        "D",
        "Do not use the index format; that old decision is obsolete.",
    )
    assert tuple(item.memory.id for item in ranked.selected[:2]) == ("exact-a", "exact-b")
    # This is a visible heuristic limitation. D remains experimental and C remains available.
