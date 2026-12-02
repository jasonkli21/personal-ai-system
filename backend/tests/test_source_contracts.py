"""Current source identity coverage and immutable experiment-lock regressions."""

import importlib.util
import json
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from personal_ai.evaluation import planning, source_contracts
from personal_ai.evaluation.offline_information_contracts import PROTOCOL_MANIFEST

ROOT = Path(__file__).resolve().parents[2]
SOURCE_CHECK_SPEC = importlib.util.spec_from_file_location(
    "source_contract_check", ROOT / "backend/scripts/source_contract_check.py"
)
source_contract_check = importlib.util.module_from_spec(SOURCE_CHECK_SPEC)
SOURCE_CHECK_SPEC.loader.exec_module(source_contract_check)

ADAPTIVE_CHECK_SPEC = importlib.util.spec_from_file_location(
    "replay_adaptive_history", ROOT / "backend/scripts/replay_adaptive_history.py"
)
replay_adaptive_history = importlib.util.module_from_spec(ADAPTIVE_CHECK_SPEC)
ADAPTIVE_CHECK_SPEC.loader.exec_module(replay_adaptive_history)


@pytest.fixture
def adaptive_conformance_copy(tmp_path):
    seals = replay_adaptive_history.CONFORMANCE_SEALS
    path = None
    for generation in range(1, len(seals) + 1):
        relative = Path(f"backend/evaluation/adaptive-development-conformance-v{generation}.json")
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, path)
    manifest = json.loads(path.read_bytes())
    for relative in manifest["sources"]:
        destination = tmp_path / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, destination)
    assert replay_adaptive_history.validate_conformance(tmp_path, seals) == manifest
    return path, manifest, seals


@pytest.mark.parametrize("field", ["supersedes_sha256", "protocol", "custody", "promotion", "sources"])
def test_adaptive_conformance_rejects_changed_migration(adaptive_conformance_copy, field):
    path, manifest, seals = adaptive_conformance_copy
    manifest[field] = {} if field == "sources" else "invalid"
    payload = json.dumps(manifest).encode()
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="adaptive_conformance_migration_invalid"):
        replay_adaptive_history.validate_conformance(
            path.parents[2], (*seals[:-1], source_contracts.sha(payload))
        )


def test_adaptive_conformance_checks_seals_and_bound_source(adaptive_conformance_copy):
    path, manifest, seals = adaptive_conformance_copy
    root = path.parents[2]
    source = root / next(iter(manifest["sources"]))
    source.write_bytes(b"changed")
    with pytest.raises(ValueError, match="adaptive_conformance_source_changed"):
        replay_adaptive_history.validate_conformance(root, seals)
    predecessor = path.with_name(f"adaptive-development-conformance-v{len(seals) - 1}.json")
    predecessor.write_bytes(predecessor.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="adaptive_conformance_manifest_changed"):
        replay_adaptive_history.validate_conformance(root, seals)


def test_planning_source_closure_is_sorted_broad_and_excludes_only_versioned_locks():
    paths = source_contracts.planning_source_paths(ROOT)
    assert paths == tuple(sorted(paths))
    assert "backend/src/personal_ai/evaluation/source_contracts.py" in paths
    assert "backend/src/personal_ai/evaluation/planning.py" in paths
    assert not any(Path(path).name.startswith("planning-baseline-") for path in paths)
    assert not any(
        path.endswith(f"/source-manifest-v2-generation-{generation}.json")
        for path in paths
        for generation in range(2, 18)
    )
    assert f"backend/src/personal_ai/evaluation/fixtures/offline_information_handling/{PROTOCOL_MANIFEST}" not in paths


def test_planning_lock_exclusion_matches_only_versioned_json_paths():
    assert source_contracts._planning_excluded(
        "backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-v42.json"
    )
    assert not source_contracts._planning_excluded(
        "backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-notes.json"
    )
    assert not source_contracts._planning_excluded(
        "backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-v38.txt"
    )


def test_package_closure_reports_mutated_scorer_corpus_and_missing_source(tmp_path):
    package = tmp_path / "backend/src/personal_ai"
    fixture = package / "evaluation/fixtures/offline_information_handling"
    fixture.mkdir(parents=True)
    scorer = package / "evaluation/offline_information_scoring.py"
    cases = fixture / "cases-v2.json"
    historical = fixture / "source-manifest-v2-generation-9.json"
    scorer.write_text("score-v1")
    cases.write_text("cases-v1")
    historical.write_text("old-seal")

    expected = source_contracts.package_tree_entries(tmp_path, "backend/src/personal_ai")
    historical.write_text("tampered historical seal")
    unchanged = source_contracts.package_tree_entries(tmp_path, "backend/src/personal_ai")
    assert unchanged == expected

    scorer.write_text("score-v2")
    cases.write_text("cases-v2")
    changed = source_contracts.package_tree_entries(tmp_path, "backend/src/personal_ai")
    differences = source_contracts.source_file_differences(expected, changed)
    assert any("offline_information_scoring.py" in item for item in differences)
    assert any("cases-v2.json" in item for item in differences)

    scorer.unlink()
    missing = source_contracts.package_tree_entries(tmp_path, "backend/src/personal_ai")
    assert any("missing source evaluation/offline_information_scoring.py" in item for item in source_contracts.source_file_differences(changed, missing))


def test_planning_closure_fails_with_path_for_missing_required_input(tmp_path, monkeypatch):
    (tmp_path / "backend/src/personal_ai").mkdir(parents=True)
    monkeypatch.setattr(source_contracts, "PLANNING_REQUIRED_PATHS", ("backend/required.py",))
    with pytest.raises(source_contracts.SourceContractError, match="backend/required.py"):
        source_contracts.planning_source_entries(tmp_path)


def test_source_file_comparison_distinguishes_changed_missing_and_unexpected_paths():
    differences = source_contracts.source_file_differences(
        {"changed.py": "a", "missing.py": "b"},
        {"changed.py": "c", "unexpected.py": "d"},
    )
    assert differences == [
        "changed source changed.py: expected=a current=c",
        "missing source missing.py: expected=b",
        "unexpected source unexpected.py: current=d",
    ]


def test_planning_v35_and_offline_information_handling_generation_nine_are_immutable():
    planning_v35 = planning.HISTORICAL_V35_FREEZE_PATH.read_bytes()
    offline_information_handling_generation_nine = (
        ROOT / "backend/src/personal_ai/evaluation/fixtures/offline_information_handling/source-manifest-v2-generation-9.json"
    ).read_bytes()
    assert source_contracts.sha(planning_v35) == (
        "d344dbbe8c7a8dc5d53b8b61c12212a034451bd68cc2cc64f02b26c3f1104fe9"
    )
    assert source_contracts.sha(offline_information_handling_generation_nine) == (
        "a00a8faf9f8a8f7dc17efbc81e07a8053c80415a7735eae362ed43ad95bc6a3e"
    )
    assert json.loads(planning_v35)["promotion_decision"].startswith("non_promotion")

    planning_v36 = ROOT / "backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-v36.json"
    offline_generation_ten = (
        ROOT / "backend/src/personal_ai/evaluation/fixtures/offline_information_handling/source-manifest-v2-generation-10.json"
    )
    assert source_contracts.sha(planning_v36.read_bytes()) == (
        source_contract_check.PLANNING_V36_SHA256
    )
    assert source_contracts.sha(offline_generation_ten.read_bytes()) == (
        source_contract_check.OFFLINE_GENERATION_10_SHA256
    )


def test_additive_current_identities_bind_the_final_source_and_preserve_history():
    planning_lock = json.loads(planning.FREEZE_PATH.read_bytes())
    planning_v44 = json.loads(
        (ROOT / "backend/src/personal_ai/evaluation/fixtures/context/planning-baseline-v44.json").read_bytes()
    )
    planning_entries = source_contracts.planning_source_entries(ROOT)
    assert planning_lock["baseline_lock_version"] == "planning-baseline-lock-v45"
    assert planning_lock["supersedes"] == planning_v44["baseline_lock_version"]
    assert planning_lock["source_contract_version"] == "planning-source-closure-v1"
    assert planning_lock["source_identity_files"] == planning_entries
    assert planning_lock["source_identity_digest"] == source_contracts.planning_source_digest(
        planning_entries, planning.PLANNING_EVALUATOR_VERSION
    )
    assert planning_lock["promotion_decision"].startswith("non_promotion")

    manifest_path = (
        ROOT
        / "backend/src/personal_ai/evaluation/fixtures/offline_information_handling"
        / PROTOCOL_MANIFEST
    )
    manifest = json.loads(manifest_path.read_bytes())
    previous = json.loads(
        (manifest_path.parent / "source-manifest-v2-generation-18.json").read_bytes()
    )
    hashes, files = source_contracts.offline_benchmark_source_identity(ROOT)
    assert manifest["source_generation"] == 19
    assert manifest["supersedes"] == "source-manifest-v2-generation-18"
    assert manifest["source_files"] == files
    assert manifest["hashes"] == hashes
    assert manifest["legacy_corpus_identity"] == {
        key: json.loads((manifest_path.parent / "cases-v2.json").read_bytes())[key]
        for key in ("suite", "rubric")
    }
    assert manifest["hashes"]["cases"] == previous["hashes"]["cases"]
    assert manifest["changed_protocols"] == sorted(
        key for key, digest in hashes.items() if previous["hashes"].get(key) != digest
    )
    assert "earlier measurements do not validate this generation" in manifest["preregistration"].casefold()


@pytest.mark.parametrize(
    ("surface", "field", "mutated_value", "expected_error"),
    [
        ("planning", "promotion_decision", "PROMOTED", "promotion_decision"),
        ("planning", "configuration_digest", "0" * 64, "configuration_digest"),
        ("planning", "corpus_digest", "0" * 64, "corpus_digest"),
        ("planning", "fixture_dependency_digest", "0" * 64, "fixture_dependency_digest"),
        ("planning", "python_runtime", "0.0", "python_runtime"),
        ("planning", "python_abi", "forged-abi", "python_abi"),
        ("planning", "platform_runtime", "forged-platform", "platform_runtime"),
        ("planning", "runtime_dependency_digest", "0" * 64, "runtime_dependency_digest"),
        ("planning", "pydantic_runtime", "0.0", "pydantic_runtime"),
        ("planning", "evidence_kind", "provider_validated", "evidence_kind"),
        ("planning", "preserved_corpus", "changed cases", "preserved_corpus"),
        ("planning", "runtime_profile", "all providers", "runtime_profile"),
        ("planning", "frozen_at", "2026-11-06", "frozen_at"),
        ("planning", "evaluator_version", "forged-evaluator", "evaluator_version"),
        ("planning", "runtime_identity_scope", "portable replay only", "runtime_identity_scope"),
        ("planning", "source_revision_binding", "no ancestry check", "source_revision_binding"),
        ("planning", "source_change_summary", "promoted", "source_change_summary"),
        ("planning", "source_identity_digest", "0" * 64, "source_identity_digest"),
        ("planning", "source_identity_files", "unknown-map-key", "unknown-map-key"),
        ("planning", "supersedes", "planning-baseline-lock-v34", "supersedes"),
        ("planning", "source_revision", None, "source_revision"),
        ("offline", "preregistration", "production validated", "preregistration"),
        ("offline", "schema_version", 4, "schema_version"),
        ("offline", "source_generation", 10, "source_generation"),
        ("offline", "supersedes", "source-manifest-v2-generation-9", "supersedes"),
        ("offline", "frozen_before_measurement", False, "frozen_before_measurement"),
        ("offline", "suite", "arbitrary-suite", "suite"),
        ("offline", "source_revision_binding", "unverified revision", "source_revision_binding"),
        ("offline", "legacy_corpus_identity", {"suite": "x", "rubric": "y"}, "legacy_corpus_identity"),
        ("offline", "hashes", "unknown-map-key", "offline information handling manifest hash keys"),
        ("offline", "source_files", "unknown-map-key", "source_files"),
        ("offline", "changed_protocols", [], "changed_protocols"),
    ],
)
def test_source_contract_rejects_current_metadata_tampering(
    surface, field, mutated_value, expected_error, monkeypatch
):
    original_read = source_contract_check._read_json

    def injected_read(path, label):
        value = original_read(path, label)
        is_planning = path.name == source_contracts.PLANNING_LOCK_FILENAME
        is_offline = path.name == PROTOCOL_MANIFEST
        if (surface == "planning" and is_planning) or (surface == "offline" and is_offline):
            value = json.loads(json.dumps(value))
            if field == "source_identity_files":
                value[field][mutated_value] = "0" * 64
            elif field == "source_files":
                value[field][mutated_value] = {}
            elif field == "hashes":
                value[field][mutated_value] = "0" * 64
            else:
                value[field] = mutated_value
        return value

    if field == "source_revision":
        def inject_both_anchors(path, label):
            value = original_read(path, label)
            if path.name in {
                source_contracts.PLANNING_LOCK_FILENAME,
                PROTOCOL_MANIFEST,
            }:
                value = json.loads(json.dumps(value))
                value["source_revision"] = "f" * 40
            return value

        monkeypatch.setattr(source_contract_check, "_read_json", inject_both_anchors)
    else:
        monkeypatch.setattr(source_contract_check, "_read_json", injected_read)
    monkeypatch.setattr(source_contract_check, "_verify_clean_identity_files", lambda *args: None)

    try:
        errors = source_contract_check.check(ROOT)
    except source_contract_check.VerificationError as error:
        errors = [str(error)]
    assert any(expected_error in error for error in errors), errors


def test_source_contract_rejects_real_stale_ancestor(monkeypatch):
    stale_revision = "053fcbb7e580f31faf339c810c6259b95979e994"
    original_read = source_contract_check._read_json

    def inject_stale_anchor(path, label):
        value = original_read(path, label)
        if path.name in {source_contracts.PLANNING_LOCK_FILENAME, PROTOCOL_MANIFEST}:
            value["source_revision"] = stale_revision
        return value

    monkeypatch.setattr(source_contract_check, "_read_json", inject_stale_anchor)
    errors = source_contract_check.check(ROOT)
    assert any("source_revision" in error and "api/chat_stream.py" in error for error in errors), errors


def test_source_contract_rejects_dirty_bound_checkout(monkeypatch):
    bound_path = source_contracts.planning_source_paths(ROOT)[0]
    monkeypatch.setattr(source_contract_check, "_changed_paths", lambda _root: {bound_path})

    with pytest.raises(
        source_contract_check.VerificationError, match="bound source or active lock"
    ):
        source_contract_check.check(ROOT)


def test_source_contract_rejects_mutated_pinned_predecessor_bytes(tmp_path):
    pins = dict(source_contract_check._HISTORICAL)
    for index, target in enumerate(pins):
        fixture_root = tmp_path / f"case-{index}"
        for relative in pins:
            source = ROOT / relative
            path = fixture_root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
        path = fixture_root / target
        path.write_bytes(path.read_bytes() + b" ")
        with pytest.raises(source_contract_check.VerificationError, match="SHA-256"):
            source_contract_check._verify_historical_bytes(fixture_root)


def test_portable_source_contract_ignores_host_runtime_fingerprint(monkeypatch):
    monkeypatch.setattr(planning.platform, "python_version", lambda: "3.12.14")
    monkeypatch.setattr(planning.platform, "python_implementation", lambda: "CPython")
    monkeypatch.setattr(planning.platform, "platform", lambda: "Linux-6.12-x86_64")
    monkeypatch.setattr(source_contract_check, "_verify_clean_identity_files", lambda *args: None)

    assert source_contract_check.check(ROOT) == []


def test_propose_planning_requires_explicit_reviewed_provenance(tmp_path, capsys):
    target = tmp_path / "planning-proposal.json"
    with pytest.raises(source_contract_check.VerificationError, match="explicit reviewer"):
        source_contract_check.propose_planning(ROOT, target)

    with pytest.raises(source_contract_check.VerificationError, match="stale"):
        source_contract_check.propose_planning(
            ROOT,
            target,
            source_change_summary=source_contract_check.LEGACY_PLANNING_SOURCE_CHANGE_SUMMARY,
            frozen_at="2026-11-08",
        )

    with pytest.raises(source_contract_check.VerificationError, match="must advance beyond the previous or legacy W0 freeze date"):
        source_contract_check.propose_planning(
            ROOT,
            target,
            source_change_summary="New valid change summary",
            frozen_at=source_contract_check.LEGACY_PLANNING_FROZEN_AT,
        )

    with pytest.raises(source_contract_check.VerificationError, match="must advance beyond the previous or legacy W0 freeze date"):
        source_contract_check.propose_planning(
            ROOT,
            target,
            source_change_summary="New valid change summary",
            frozen_at="2020-01-01",
        )

    with pytest.raises(source_contract_check.VerificationError, match="YYYY-MM-DD"):
        source_contract_check.propose_planning(
            ROOT,
            target,
            source_change_summary="New valid change summary",
            frozen_at="not-a-date",
        )

    current_day = date.fromisoformat(source_contract_check.PLANNING_FROZEN_AT.split("T")[0])
    candidate_date = (current_day + timedelta(days=1)).isoformat()
    source_contract_check.propose_planning(
        ROOT,
        None,
        source_change_summary="Reviewed deterministic verification changes",
        frozen_at=candidate_date,
    )
    output = capsys.readouterr().out
    assert "Reviewed deterministic verification changes" in output
    assert f'"frozen_at": "{candidate_date}"' in output


def test_propose_offline_benchmark_requires_explicit_reviewed_preregistration(tmp_path, capsys):
    target = tmp_path / "offline-proposal.json"
    with pytest.raises(source_contract_check.VerificationError, match="explicit reviewer"):
        source_contract_check.propose_offline_benchmark(ROOT, target)

    with pytest.raises(source_contract_check.VerificationError, match="stale or recycles the W0"):
        source_contract_check.propose_offline_benchmark(
            ROOT,
            target,
            preregistration=source_contract_check.LEGACY_OFFLINE_PREREGISTRATION,
        )

    source_contract_check.propose_offline_benchmark(
        ROOT,
        None,
        preregistration="Source generation 14 binds reviewed verification changes; no new measurements are claimed.",
    )
    assert "Source generation 14 binds reviewed verification changes" in capsys.readouterr().out


def test_readonly_proposals_emit_unresolved_placeholders(capsys):
    source_contract_check.propose_planning(ROOT, None)
    out = capsys.readouterr().out
    assert source_contract_check.UNRESOLVED_SOURCE_CHANGE_SUMMARY in out
    assert source_contract_check.UNRESOLVED_FROZEN_AT in out

    source_contract_check.propose_offline_benchmark(ROOT, None)
    out = capsys.readouterr().out
    assert source_contract_check.UNRESOLVED_PREREGISTRATION in out


def test_same_day_planning_freeze_uses_commit_time_for_date_only_predecessor(tmp_path, monkeypatch):
    from datetime import UTC, datetime

    prior_day = "2026-11-26"
    committed = datetime(2026, 11, 26, 12, tzinfo=UTC)
    monkeypatch.setattr(
        source_contract_check.subprocess, "check_output",
        lambda *_args, **_kwargs: str(int(committed.timestamp())),
    )
    prior_lock = tmp_path / "prior.json"
    with pytest.raises(source_contract_check.VerificationError, match="must advance"):
        source_contract_check._require_newer_freeze(
            tmp_path, prior_lock, prior_day, "2026-11-26T11:59:59Z"
        )
    with pytest.raises(source_contract_check.VerificationError, match="must advance"):
        source_contract_check._require_newer_freeze(tmp_path, prior_lock, prior_day, prior_day)
    source_contract_check._require_newer_freeze(
        tmp_path, prior_lock, prior_day, "2026-11-26T12:00:01Z"
    )
