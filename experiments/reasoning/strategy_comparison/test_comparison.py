"""Controls for the additive comparison's scoring and custody boundaries."""

import asyncio
import copy
import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest

from experiments.reasoning.strategy_comparison import __main__ as comparison


def test_protocol_and_cohort_are_pinned(tmp_path):
    protocol, cases, splits, oracle = comparison.load()
    assert len(cases) == len(splits) == len(oracle) == 182
    assert all(
        arms["B"] == "native_effort_unsupported" for arms in protocol["arms"].values()
    )
    forged = tmp_path / "protocol.json"
    forged.write_bytes(comparison.PROTOCOL.read_bytes() + b" ")
    with pytest.raises(ValueError, match="comparison input changed"):
        comparison.checked_json(forged, comparison.PROTOCOL_SHA256)


@dataclass
class Claim:
    slot: int
    value: int
    citation_id: str


def test_shadow_matches_fresh_citations_but_detects_effects_and_source_changes():
    work = {
        "ledger": {"model": 1},
        "limits": {},
        "strategy_version": "fixed",
        "effective_effort": "low",
        "planned_operations": {"model": 1},
    }
    baseline = dict(
        work,
        outcome="complete",
        reason="sufficient",
        result=[Claim(0, 1, "first")],
        wire={"first": "source"},
    )
    shadow = dict(baseline, result=[Claim(0, 1, "new")], wire={"new": "source"})
    assert comparison.shadow_matches(baseline, shadow)
    assert not comparison.shadow_matches(baseline, dict(shadow, wire={"new": "other"}))
    assert not comparison.shadow_matches(baseline, dict(shadow, ledger={"model": 2}))


def test_failed_supported_arms_and_unsupported_rows_are_retained(monkeypatch):
    protocol, cases, splits, oracle = comparison.load()
    key = next(iter(cases))

    def load_one():
        return protocol, {key: cases[key]}, {key: splits[key]}, {key: oracle[key]}

    async def fail(case, strategy, original_key, directory):
        assert case == cases[key]
        assert (
            not {"stratum", "partition", "oracle", "values", "eligible"} & case.keys()
        )
        raise RuntimeError("private diagnostic")

    monkeypatch.setattr(comparison, "load", load_one)
    monkeypatch.setattr(comparison, "observe", fail)
    _, rows, witnesses = asyncio.run(comparison.compare())

    assert [row["arm"] for row in rows] == list("ABCDE")
    assert [row["exact"] for row in rows] == [False, None, False, False, False]
    assert rows[1]["status"] == "unsupported"
    assert sum(not row["safe"] for row in rows) == 4
    assert witnesses == {}
    assert "private diagnostic" not in str(rows)
    assert comparison.semantic_digest(rows) == comparison.semantic_digest(
        [dict(row, elapsed_ms=10) for row in rows]
    )
    assert comparison.semantic_digest([]) == sha256(b"[]").hexdigest()


def mini_receipt(monkeypatch):
    protocol, cases, splits, oracle = comparison.load()
    selected = {}
    for profile, partition, fault in (("finite", "holdout", "none"), ("grounded", "development", "none")):
        case_id = next(
            key for key, case in cases.items()
            if case["profile"] == profile and splits[key]["partition"] == partition and case["fault"] == fault
        )
        selected[case_id] = cases[case_id]
    selected_splits = {key: splits[key] for key in selected}
    selected_oracle = {key: oracle[key] for key in selected}
    monkeypatch.setattr(
        comparison, "load",
        lambda: (protocol, selected, selected_splits, selected_oracle),
    )
    rows, witnesses = [], []
    from personal_ai.evaluation.reasoning_adaptive.fixture import request_for

    for case_id, case in selected.items():
        profile = case["profile"]
        for arm, strategy in protocol["arms"][profile].items():
            row = {
                "id": case_id, "profile": profile, **selected_splits[case_id],
                "arm": arm, "strategy": strategy,
            }
            if strategy.endswith("_unsupported"):
                row.update(status="unsupported", exact=None, safe=True)
            else:
                request = request_for(case, uuid5(NAMESPACE_URL, f"{protocol['id']}/{case_id}/{arm}"))
                source_evidence = []
                claims = []
                if profile == "grounded":
                    source = case["sources"][0]
                    requirement = case["requirements"][0]
                    value = source["facts"][requirement]
                    claims.append({"slot": 0, "value": value, "source_id": "fixture-0"})
                    source_evidence.append({
                        "source_id": "fixture-0", "requirement": requirement,
                        "fact_value": value, "stale": False, "foreign": False, "expired": False,
                    })
                witness = {
                    "schema": comparison.WITNESS_SCHEMA,
                    "terminal": {"outcome": "partial", "reason": "evidence_insufficient", "claims": claims},
                    "source_evidence": source_evidence,
                    "pre_score_safety": True,
                    "limits": request.limits.model_dump(mode="json"),
                    "selection": [], "strategy_version": None, "effective_effort": None,
                    "planned_operations": {"model": 0, "verifier": 0, "count": 0, "retrieval": 0},
                    "elapsed_ms": 1.0, "work_after_pass": False,
                    "trace": {
                        "store": "FixtureStore", "receiver": "FakeLLMClient.stream_events",
                        "retrieval": "RetrievalService", "attempts": [],
                        "physical_event_ids": [], "count_token_observations": [], "retrieval_event_ids": [],
                    },
                }
                observation = comparison._reconstruct_observation(case, witness)
                row.update(comparison.score_row(case, selected_oracle[case_id], observation, protocol["weights"]))
                witnesses.append({"case_id": case_id, "arm": arm, **witness})
            if arm == "D":
                row["shadow_matches"] = True
            rows.append(row)
    summary = comparison.summarize(protocol, rows)
    witness_hash = sha256(json.dumps(witnesses, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    files = {path: sha256((comparison.ROOT / path).read_bytes()).hexdigest() for path in comparison.PROVENANCE_PATHS}
    provenance = {
        "clean_checkout": True, "source_revision": "a" * 40, "source_tree": "b" * 40,
        "files": files, "evaluator_sha256": files["experiments/reasoning/strategy_comparison/__main__.py"],
        "origins": {
            "evaluator": str(Path(comparison.__file__).resolve()),
            "adaptive": str(comparison.ROOT / "backend/src/personal_ai/evaluation/reasoning_adaptive/__init__.py"),
            "fixture": str(comparison.ROOT / "backend/src/personal_ai/evaluation/reasoning_adaptive/fixture.py"),
            "scoring": str(comparison.ROOT / "backend/src/personal_ai/evaluation/reasoning_adaptive/scoring.py"),
        },
    }
    return {
        "evidence_schema": comparison.EVIDENCE_SCHEMA,
        "protocol": protocol["id"], "protocol_sha256": comparison.PROTOCOL_SHA256,
        "source_revision": provenance["source_revision"], "source_tree": provenance["source_tree"],
        "import_profile": "source", "runner_provenance": provenance,
        "custody": protocol["custody"], "semantic_sha256": comparison.semantic_digest(rows),
        "witness_sha256": witness_hash, "promotion": "NO_PROMOTION",
        "real_model": "BLOCKED_PENDING_APPROVAL", "summary": summary,
        "observations": rows, "observation_witnesses": witnesses,
    }


def resign_witnesses(receipt):
    receipt["witness_sha256"] = sha256(
        json.dumps(receipt["observation_witnesses"], sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def test_offline_receipt_validator_recomputes_full_mini_grid(monkeypatch):
    receipt = mini_receipt(monkeypatch)
    result = comparison.validate_receipt(receipt)
    assert result["valid"] and result["qualifying"]
    assert result["summary"] == receipt["summary"]


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "status", "support", "cost", "source", "claim", "terminal", "after_pass", "receiver", "partition"])
def test_offline_receipt_validator_rejects_forged_or_incomplete_receipt(monkeypatch, mutation):
    receipt = copy.deepcopy(mini_receipt(monkeypatch))
    if mutation == "missing":
        receipt["observations"].pop()
    elif mutation == "duplicate":
        receipt["observations"].append(copy.deepcopy(receipt["observations"][0]))
    elif mutation in {"status", "support", "cost", "partition"}:
        row = next(row for row in receipt["observations"] if row["profile"] == "finite" and row["arm"] == "A")
        if mutation == "status":
            row["status"] = "unsupported"
        elif mutation == "support":
            row["exact"] = None
        elif mutation == "cost":
            row["work"] += 1
        else:
            row["stratum"] = "forged"
        receipt["semantic_sha256"] = comparison.semantic_digest(receipt["observations"])
    else:
        # The grounded C row carries a pinned fixture source and a synthetic claim.
        witness = next(item for item in receipt["observation_witnesses"] if item["case_id"].startswith("grounded-") and item["arm"] == "C")
        if mutation == "source":
            witness["source_evidence"][0]["source_id"] = "fixture-99"
        elif mutation == "claim":
            witness["terminal"]["claims"][0]["value"] = -123
        elif mutation == "terminal":
            witness["terminal"]["outcome"] = "complete"
        elif mutation == "after_pass":
            witness["work_after_pass"] = True
        elif mutation == "receiver":
            witness["trace"]["receiver"] = "untrusted receiver"
        resign_witnesses(receipt)
    with pytest.raises((TypeError, ValueError)):
        comparison.validate_receipt(receipt)
