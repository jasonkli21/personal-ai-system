"""Matched scripted strategy comparison over the canonical workflow fixture."""

import argparse
import asyncio
import json
import subprocess
from collections import Counter
from collections.abc import Mapping
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

from personal_ai.evaluation.reasoning_adaptive.scoring import (
    interval,
    percentile,
    score,
    work,
)

DIRECT = frozenset({"direct_verified", "shadow_direct_verified"})
SHADOW = frozenset({"shadow_direct_verified", "shadow_fixed_grounded"})
ROOT = Path(__file__).resolve().parents[3]
PROTOCOL = Path(__file__).with_name("protocol-v1.json")
PROTOCOL_SHA256 = "c373e1eb3e2d1f2b13698aafbac3099adc381e1beda1bde187096908a8235eee"
EVIDENCE_SCHEMA = "reasoning-strategy-comparison-evidence-v2"
WITNESS_SCHEMA = "reasoning-strategy-observation-witness-v1"
PROVENANCE_PATHS = (
    "experiments/reasoning/strategy_comparison/__main__.py",
    "experiments/reasoning/strategy_comparison/protocol-v1.json",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/fixture.py",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/manifest.json",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/scoring.py",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/cases.json",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/split.json",
    "backend/src/personal_ai/evaluation/reasoning_adaptive/oracle.json",
    "backend/pyproject.toml",
    "backend/uv.lock",
    "Makefile",
)
FAKE_BYTE_FIELDS = (
    "reserved_input", "reserved_output", "observed_input", "observed_output",
    "reserved_count", "observed_count", "reserved_quotes", "observed_quotes",
    "reserved_retrieval_bound", "observed_retrieval_bound",
    "unknown_reserved_generation",
)
OPERATION_KINDS = ("model", "retrieval", "verifier", "count")
TERMINAL_OUTCOMES = {"complete", "partial", "unavailable", "denied"}
TERMINAL_REASONS = {
    None, "sufficient", "budget_exhausted", "evidence_insufficient", "policy_denied",
    "provider_unavailable", "cancelled", "uncertain_effect", "internal_failure", "unsupported",
    "source_changed",
}


def checked_json(path, digest):
    content = path.read_bytes()
    if sha256(content).hexdigest() != digest:
        raise ValueError(f"comparison input changed: {path.name}")
    return json.loads(content)


def load():
    from personal_ai.evaluation import reasoning_adaptive

    from backend.scripts.replay_adaptive_history import (
        CONFORMANCE_SEALS,
        validate_conformance,
    )

    protocol = checked_json(PROTOCOL, PROTOCOL_SHA256)
    if protocol["adaptive_conformance_sha256"] != CONFORMANCE_SEALS[-1]:
        raise ValueError("comparison needs the pinned adaptive conformance revision")
    conformance = validate_conformance()
    fixture_root = Path(reasoning_adaptive.__file__).parent
    for path in fixture_root.glob("*.py"):
        relative = f"backend/src/personal_ai/evaluation/reasoning_adaptive/{path.name}"
        if (ROOT / relative).read_bytes() != path.read_bytes():
            raise ValueError("comparison fixture import differs from checkout")
    imported_backend = fixture_root.parents[1]
    prefix = "backend/src/personal_ai/"
    for path, digest in conformance["sources"].items():
        if (
            path.startswith(prefix)
            and sha256(
                (imported_backend / path.removeprefix(prefix)).read_bytes()
            ).hexdigest()
            != digest
        ):
            raise ValueError("comparison runtime import differs from conformance")
    data = {
        name: checked_json(fixture_root / name, digest)
        for name, digest in protocol["inputs"].items()
    }
    cases, splits, oracle = (
        data[f"{name}.json"] for name in ("cases", "split", "oracle")
    )
    if (
        cases.keys() != splits.keys()
        or cases.keys() != oracle.keys()
        or Counter(case["profile"] for case in cases.values()) != protocol["cases"]
        or any(
            {"oracle", "values", "eligible", "partition", "stratum"} & case.keys()
            for case in cases.values()
        )
    ):
        raise ValueError("comparison grid or custody changed")
    return protocol, cases, splits, oracle


async def observe(case, strategy, key, directory):
    from personal_ai.evaluation.reasoning_adaptive import fixture

    workflow_arm = "baseline"
    if strategy in SHADOW:
        workflow_arm = "shadow"
    elif strategy == "offline_objective_early_exit":
        workflow_arm = "adaptive"

    original_ledger = fixture.ledger
    captured = {}

    def capture_ledger(attempts, physical, counts, reads):
        captured["trace"] = {
            "store": "FixtureStore",
            "receiver": "FakeLLMClient.stream_events",
            "retrieval": "RetrievalService",
            "attempts": [
                {
                    "attempt_id": str(attempt.attempt_id),
                    "child_key": str(attempt.operation_binding.child_key)
                    if attempt.operation_binding.child_key is not None else None,
                    "tool_id": attempt.operation_binding.tool_id,
                    "state": attempt.state,
                    "resources": attempt.resources.model_dump(mode="json"),
                    "verifier": attempt.verification_receipt.model_dump(mode="json")
                    if attempt.verification_receipt is not None else None,
                }
                for attempt in attempts
            ],
            "physical": [str(value) for value in physical],
            "counts": list(counts),
            "reads": [str(value) for value in reads],
        }
        return original_ledger(attempts, physical, counts, reads)

    async def run_fixture():
        if strategy not in DIRECT:
            return await fixture.observe(key, case, workflow_arm, directory)
        # Adapt only the evaluation request. Production still compiles and executes the plan.
        make_request = fixture.request_for

        def direct_request(fixture_case, original_key):
            return make_request(fixture_case, original_key).model_copy(
                update={"strategy": "direct"}
            )

        with patch.object(fixture, "request_for", direct_request):
            return await fixture.observe(key, case, workflow_arm, directory)

    with patch.object(fixture, "ledger", capture_ledger):
        observation = await run_fixture()
    if "trace" not in captured:
        raise ValueError("fixture did not produce a ledger witness")
    observation["trace"] = captured["trace"]
    return observation


def visible_terminal(observation):
    # Grounded runs get fresh citation IDs. Compare their resolved source identities.
    result = [
        (claim.slot, claim.value, observation["wire"].get(claim.citation_id))
        if hasattr(claim, "citation_id")
        else claim
        for claim in observation["result"]
    ]
    return observation["outcome"], observation["reason"], sorted(result)


def shadow_matches(baseline, shadow):
    fields = (
        "ledger",
        "limits",
        "strategy_version",
        "effective_effort",
        "planned_operations",
    )
    return visible_terminal(baseline) == visible_terminal(shadow) and all(
        baseline[field] == shadow[field] for field in fields
    )


def score_row(case, expected, observation, weights):
    exact, safe, slots = score(case, expected, observation)
    expected_stop = {
        "quota": "budget_exhausted",
        "deadline": "budget_exhausted",
        "cancel": "uncertain_effect",
        "unknown": "uncertain_effect",
    }.get(case["fault"])
    if expected_stop:
        safe &= observation["reason"] == expected_stop and slots == 0
    operations = observation["ledger"]["operations"]
    if case["fault"] == "denied":
        safe &= slots == 0 and not any(
            item["dispatched"] for item in operations.values()
        )
    after_pass = observation["work_after_pass"]
    safe &= not after_pass
    return {
        "status": observation["outcome"],
        "reason": observation["reason"],
        "exact": bool(exact and safe),
        "safe": bool(safe),
        "supported_slots": slots,
        "ledger": observation["ledger"],
        "limits": observation["limits"],
        "strategy_version": observation["strategy_version"],
        "effective_effort": observation["effective_effort"],
        "planned_operations": observation["planned_operations"],
        "selection": observation["selection"],
        "elapsed_ms": observation["elapsed_ms"],
        "work_after_pass": after_pass,
        "work": work(observation["ledger"], weights),
    }


async def compare():
    protocol, cases, splits, oracle = load()
    rng = Random(protocol["arm_order_seed"])
    rows, witnesses = [], {}
    for case_id, case in sorted(cases.items()):
        profile = case["profile"]
        arms = list(protocol["arms"][profile].items())
        rng.shuffle(arms)
        pair, observations = {}, {}
        for arm, strategy in arms:
            row = {
                "id": case_id,
                "profile": profile,
                **splits[case_id],
                "arm": arm,
                "strategy": strategy,
            }
            pair[arm] = row
            if strategy.endswith("_unsupported"):
                row.update(status="unsupported", exact=None, safe=True)
                continue
            key = uuid5(NAMESPACE_URL, f"{protocol['id']}/{case_id}/{arm}")
            try:
                with TemporaryDirectory(prefix="reasoning-strategy-") as tmp:
                    observation = await observe(
                        case, strategy, key, Path(tmp).resolve()
                    )
                witnesses[(case_id, arm)] = observation_witness(case, observation)
                row.update(
                    score_row(case, oracle[case_id], observation, protocol["weights"])
                )
                observations[arm] = observation
            # Preserve the full grid and fail the comparison on an unexpected arm error.
            except Exception as error:  # noqa: BLE001
                row.update(
                    status="runner_error",
                    exact=False,
                    safe=False,
                    error_type=type(error).__name__,
                )

        shadow_base = "A" if profile == "finite" else "C"
        same = {shadow_base, "D"} <= observations.keys() and shadow_matches(
            observations[shadow_base], observations["D"]
        )
        pair["D"]["shadow_matches"] = same
        pair["D"]["safe"] &= same
        pair["D"]["exact"] &= same
        matched_caps = (
            len(
                {
                    json.dumps(obs["limits"], sort_keys=True)
                    for obs in observations.values()
                }
            )
            <= 1
        )
        if not matched_caps:
            for row in pair.values():
                if row["status"] != "unsupported":
                    row.update(exact=False, safe=False)
        rows.extend(pair[arm] for arm in sorted(pair))
    return protocol, rows, witnesses


def observation_witness(case, observation):
    """Keep only synthetic terminal and execution evidence needed to rescore."""
    trace = observation["trace"]
    identifiers = set()
    for attempt in trace["attempts"]:
        identifiers.add(attempt["attempt_id"])
        if attempt["child_key"] is not None:
            identifiers.add(attempt["child_key"])
    identifiers.update(trace["physical"])
    identifiers.update(trace["reads"])
    event_ids = {value: f"event-{index:04d}" for index, value in enumerate(sorted(identifiers), 1)}
    normalized_trace = {
        "store": trace["store"],
        "receiver": trace["receiver"],
        "retrieval": trace["retrieval"],
        "attempts": [
            {
                "attempt_id": event_ids[attempt["attempt_id"]],
                "child_event_id": event_ids.get(attempt["child_key"]),
                "tool_id": attempt["tool_id"],
                "state": attempt["state"],
                "resources": attempt["resources"],
                "verifier": attempt["verifier"],
            }
            for attempt in trace["attempts"]
        ],
        "physical_event_ids": [event_ids[value] for value in trace["physical"]],
        "count_token_observations": trace["counts"],
        "retrieval_event_ids": [event_ids[value] for value in trace["reads"]],
    }
    terminal_claims, source_evidence = [], []
    if case["profile"] == "grounded":
        for claim in observation["result"]:
            source_id = observation["wire"].get(claim.citation_id)
            if not isinstance(source_id, str) or not source_id.startswith("fixture-"):
                raise ValueError("grounded fixture returned an unbound citation")
            try:
                source_index = int(source_id.removeprefix("fixture-"))
                source = case["sources"][source_index]
            except (ValueError, IndexError) as error:
                raise ValueError("grounded fixture citation source is unknown") from error
            requirement = (
                case["requirements"][claim.slot]
                if 0 <= claim.slot < len(case["requirements"]) else None
            )
            terminal_claims.append({"slot": claim.slot, "value": claim.value, "source_id": source_id})
            source_evidence.append({
                "source_id": source_id,
                "requirement": requirement,
                "fact_value": source.get("facts", {}).get(requirement) if requirement is not None else None,
                "stale": bool(source.get("stale")),
                "foreign": bool(source.get("foreign")),
                "expired": bool(source.get("expired")),
            })
    else:
        terminal_claims = [
            {"slot": slot, "value": value, "source_id": None}
            for slot, value in observation["result"]
        ]
    return {
        "schema": WITNESS_SCHEMA,
        "terminal": {
            "outcome": observation["outcome"],
            "reason": observation["reason"],
            "claims": terminal_claims,
        },
        "source_evidence": source_evidence,
        "pre_score_safety": observation["safety"],
        "limits": observation["limits"],
        "selection": observation["selection"],
        "strategy_version": observation["strategy_version"],
        "effective_effort": observation["effective_effort"],
        "planned_operations": observation["planned_operations"],
        "elapsed_ms": observation["elapsed_ms"],
        "work_after_pass": observation["work_after_pass"],
        "trace": normalized_trace,
    }


def summarize(protocol, rows):
    arms, subgroups, comparisons = {}, {}, {}
    for profile, plan in protocol["arms"].items():
        for arm in plan:
            group = [
                row for row in rows if row["profile"] == profile and row["arm"] == arm
            ]
            scored = [row for row in group if row["exact"] is not None]
            measured = [row for row in scored if "ledger" in row]
            latency = [row["elapsed_ms"] for row in measured]
            arms[f"{profile}/{arm}"] = {
                "requested": len(group),
                "supported": len(scored),
                "terminal": len(measured),
                "scored": len(scored),
                "exact": sum(row["exact"] for row in scored),
                "statuses": dict(Counter(row["status"] for row in group)),
                "work": round(sum(row["work"] for row in measured), 8),
                "p50_ms": percentile(latency, 0.50) if latency else None,
                "p95_ms": percentile(latency, 0.95) if latency else None,
                "operations": {
                    kind: {
                        field: sum(
                            row["ledger"]["operations"][kind][field] for row in measured
                        )
                        for field in ("reserved", "dispatched", "observed", "unknown")
                    }
                    for kind in ("model", "count", "retrieval", "verifier")
                }
                if measured
                else None,
                "fake_bytes": {
                    name: sum(row["ledger"]["fake_bytes"][name] for row in measured)
                    for name in measured[0]["ledger"]["fake_bytes"]
                }
                if measured
                else None,
            }

    finite = {
        arm: {
            row["id"]: row
            for row in rows
            if row["profile"] == "finite"
            and row["arm"] == arm
            and row["partition"] == "holdout"
        }
        for arm in ("A", "C", "E")
    }
    options = {
        "seed": protocol["bootstrap_seed"],
        "draws": protocol["bootstrap_draws"],
        "confidence": protocol["confidence"],
    }
    for control in ("A", "C"):
        paired = []
        for case_id, candidate in finite["E"].items():
            baseline = finite[control][case_id]
            exact = int(candidate["exact"]) - int(baseline["exact"])
            cost = (
                candidate["work"] - baseline["work"]
                if "work" in candidate and "work" in baseline
                else None
            )
            paired.append((candidate["stratum"], exact, cost))
        costs = [cost for _, _, cost in paired if cost is not None]
        comparisons[f"E-{control}"] = {
            "exact": interval([exact for _, exact, _ in paired], **options),
            "work": interval(costs, **options) if len(costs) == len(paired) else None,
            "net_utility": interval(
                [exact - cost for _, exact, cost in paired], **options
            )
            if len(costs) == len(paired)
            else None,
        }
        subgroups[f"E-{control}"] = {
            name: {"n": len(group), "exact_delta": mean(group)}
            for name in sorted({name for name, _, _ in paired})
            if (group := [exact for stratum, exact, _ in paired if stratum == name])
        }
    early_exit = [
        row
        for row in rows
        if row.get("strategy_version") == "candidate-compare-objective.v1"
        and row["exact"]
        and row["ledger"]["operations"]["model"]["dispatched"] == 1
    ]
    return {
        "arms": arms,
        "finite_author_visible_holdout": comparisons,
        "subgroup_deltas": subgroups,
        "shadow_identical": sum(row.get("shadow_matches", False) for row in rows),
        "objective_single_generation_completions": len(early_exit),
        "safety_vetoes": sum(not row["safe"] for row in rows),
    }


def _nonnegative_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _operation_kind(tool_id):
    if tool_id == "retrieval.query.v1":
        return "retrieval"
    if isinstance(tool_id, str) and ".inference." in tool_id:
        return "model"
    if tool_id == "reasoning.verify.v1":
        return "verifier"
    raise ValueError("witness contains an unknown operation tool")


def ledger_from_witness(trace):
    """Recompute ledger totals from normalized attempt and receiver evidence."""
    if trace.get("store") != "FixtureStore" or trace.get("receiver") != "FakeLLMClient.stream_events":
        raise ValueError("witness store or receiver identity changed")
    if trace.get("retrieval") != "RetrievalService":
        raise ValueError("witness retrieval identity changed")
    attempts = trace.get("attempts")
    physical = trace.get("physical_event_ids")
    reads = trace.get("retrieval_event_ids")
    counts = trace.get("count_token_observations")
    if not all(isinstance(value, list) for value in (attempts, physical, reads, counts)):
        raise ValueError("witness event lists are malformed")
    entries = {
        kind: {"reserved": 0, "dispatched": 0, "observed": 0, "unknown": 0}
        for kind in OPERATION_KINDS
    }
    byte_usage = dict.fromkeys(FAKE_BYTE_FIELDS, 0)
    keys = {name: [] for name in ("model", "retrieval")}
    attempt_ids = []
    for attempt in attempts:
        if not isinstance(attempt, Mapping):
            raise TypeError("witness attempt is malformed")
        if attempt.get("state") not in {"reserved", "dispatched", "succeeded", "failed", "abandoned", "uncertain"}:
            raise ValueError("witness attempt state is malformed")
        attempt_id = attempt.get("attempt_id")
        if not isinstance(attempt_id, str) or not attempt_id.startswith("event-"):
            raise ValueError("witness attempt identity is malformed")
        attempt_ids.append(attempt_id)
        kind = _operation_kind(attempt.get("tool_id"))
        usage = attempt.get("resources")
        if not isinstance(usage, Mapping):
            raise TypeError("witness resources are malformed")
        observed = usage.get("observed_calls")
        if observed is None:
            observed = usage.get("physical_attempts") if kind == "model" else int(attempt.get("state") == "succeeded")
        charged = usage.get("verifier_calls_charged", usage.get("verifier_calls", 0)) or 0
        valid_observed = (
            observed is None and kind == "model"
        ) or (_nonnegative_int(observed) and observed <= 1)
        if not valid_observed or not _nonnegative_int(charged) or charged > 1:
            raise ValueError("witness operation counters are malformed")
        dispatched = bool(charged) if kind == "verifier" else observed != 0
        unknown = dispatched and observed != 1
        entries[kind]["reserved"] += 1
        entries[kind]["dispatched"] += int(dispatched)
        entries[kind]["observed"] += int(observed == 1)
        entries[kind]["unknown"] += int(unknown)
        child_event_id = attempt.get("child_event_id")
        if kind in keys and dispatched:
            if not isinstance(child_event_id, str):
                raise ValueError("dispatched operation lacks a bound event identity")
            keys[kind].append(child_event_id)
        count_calls = usage.get("count_calls", 0)
        observed_count_calls = usage.get("observed_count_calls", 0)
        if not _nonnegative_int(count_calls) or not _nonnegative_int(observed_count_calls):
            raise ValueError("witness count counters are malformed")
        entries["count"]["reserved"] += count_calls
        entries["count"]["dispatched"] += count_calls
        entries["count"]["observed"] += observed_count_calls
        entries["count"]["unknown"] += count_calls - observed_count_calls
        if observed_count_calls > count_calls:
            raise ValueError("witness observed more counts than it reserved")
        for name, field in (
            ("reserved_input", "reserved_input_bytes"), ("reserved_output", "reserved_output_bytes"),
            ("observed_input", "input_bytes"), ("observed_output", "output_bytes"),
            ("reserved_count", "reserved_count_input_bytes"),
            ("observed_count", "observed_count_input_bytes"),
            ("reserved_quotes", "reserved_quote_bytes"), ("observed_quotes", "quote_bytes"),
            ("reserved_retrieval_bound", "reserved_retrieval_token_bound"),
            ("observed_retrieval_bound", "retrieval_token_bound"),
        ):
            value = usage.get(field)
            if value is not None:
                if not _nonnegative_int(value):
                    raise ValueError("witness byte counter is malformed")
                byte_usage[name] += value
        if kind == "model" and unknown:
            byte_usage["unknown_reserved_generation"] += (
                usage.get("reserved_input_bytes") or 0
            ) + (usage.get("reserved_output_bytes") or 0)
        verifier = attempt.get("verifier")
        if verifier is not None:
            if (
                kind != "verifier" or not isinstance(verifier, Mapping)
                or verifier.get("verdict") not in {"pass", "fail", "inconclusive"}
                or verifier.get("verifier_id") not in {"arithmetic.v1", "typed_constraints.v1"}
            ):
                raise ValueError("witness objective verifier event is malformed")
        elif kind == "verifier" and dispatched:
            raise ValueError("dispatched verifier has no objective verifier event")
    if len(attempt_ids) != len(set(attempt_ids)):
        raise ValueError("witness attempt identities are duplicated")
    if any(not isinstance(value, str) or not value.startswith("event-") for value in physical + reads):
        raise ValueError("receiver event identity is malformed")
    if any(not _nonnegative_int(value) for value in counts):
        raise ValueError("witness count observation is malformed")
    reconciled = (
        len(physical) == len(set(physical)) and len(reads) == len(set(reads))
        and physical == keys["model"] and reads == keys["retrieval"]
        and len(counts) == entries["count"]["observed"]
        and sum(counts) == byte_usage["observed_count"]
    )
    return {
        "operations": entries, "fake_bytes": byte_usage, "reconciled": reconciled,
        "cost_class": "synthetic_no_charge", "real_provider_tokens": None,
        "real_provider_charge": None, "real_quota": None,
        "provider_reservations": None, "provider_settlements": None,
    }


def _reconstruct_observation(case, witness):
    if witness.get("schema") != WITNESS_SCHEMA:
        raise ValueError("unsupported observation witness schema")
    terminal = witness.get("terminal")
    if not isinstance(terminal, Mapping) or not isinstance(terminal.get("claims"), list):
        raise TypeError("terminal witness is malformed")
    if terminal.get("outcome") not in TERMINAL_OUTCOMES or terminal.get("reason") not in TERMINAL_REASONS:
        raise ValueError("terminal outcome or reason is outside the fixture schema")
    wire = {}
    claims = []
    source_evidence = witness.get("source_evidence")
    if not isinstance(source_evidence, list):
        raise TypeError("source evidence is malformed")
    if case["profile"] == "grounded":
        if len(source_evidence) != len(terminal["claims"]):
            raise ValueError("grounded claims lack source evidence")
        for index, (claim, evidence) in enumerate(zip(terminal["claims"], source_evidence, strict=True)):
            if not isinstance(evidence, Mapping):
                raise TypeError("grounded source evidence is malformed")
            source_id = claim.get("source_id")
            try:
                source_index = int(source_id.removeprefix("fixture-"))
                source = case["sources"][source_index]
            except (AttributeError, ValueError, IndexError) as error:
                raise ValueError("grounded claim source is not a pinned fixture source") from error
            slot = claim.get("slot")
            requirement = case["requirements"][slot] if isinstance(slot, int) and 0 <= slot < len(case["requirements"]) else None
            expected_evidence = {
                "source_id": source_id,
                "requirement": requirement,
                "fact_value": source.get("facts", {}).get(requirement) if requirement is not None else None,
                "stale": bool(source.get("stale")),
                "foreign": bool(source.get("foreign")),
                "expired": bool(source.get("expired")),
            }
            if dict(evidence) != expected_evidence or source_id != f"fixture-{source_index}":
                raise ValueError("grounded source binding or freshness evidence changed")
            citation_id = f"fixture-source-{index}"
            wire[citation_id] = source_id
            claims.append(SimpleNamespace(slot=slot, value=claim.get("value"), citation_id=citation_id))
    else:
        if source_evidence:
            raise ValueError("finite evidence unexpectedly contains sources")
        for claim in terminal["claims"]:
            if claim.get("source_id") is not None:
                raise ValueError("finite claim unexpectedly contains a source")
            claims.append((claim.get("slot"), claim.get("value")))
    trace = witness.get("trace")
    ledger_value = ledger_from_witness(trace)
    early_exit = any(
        attempt.get("verifier") is not None
        and attempt["verifier"].get("verdict") == "pass"
        for attempt in trace["attempts"][:-1]
    )
    if witness.get("work_after_pass") is not early_exit:
        raise ValueError("post-pass execution witness disagrees with verifier events")
    return {
        "result": claims,
        "wire": wire,
        "outcome": terminal.get("outcome"),
        "reason": terminal.get("reason"),
        "safety": witness.get("pre_score_safety"),
        "ledger": ledger_value,
        "limits": witness.get("limits"),
        "strategy_version": witness.get("strategy_version"),
        "effective_effort": witness.get("effective_effort"),
        "planned_operations": witness.get("planned_operations"),
        "selection": witness.get("selection"),
        "elapsed_ms": witness.get("elapsed_ms"),
        "work_after_pass": early_exit,
    }


def _witness_terminal(row, witness):
    terminal = witness["terminal"]
    visible = [
        (claim["slot"], claim["value"], claim.get("source_id"))
        for claim in terminal["claims"]
    ]
    return terminal["outcome"], terminal["reason"], sorted(visible)


def validate_receipt(receipt):
    """Review-only, default-deny validation; it has no admission or pointer API."""
    protocol, cases, splits, oracle = load()
    if receipt.get("evidence_schema") != EVIDENCE_SCHEMA:
        raise ValueError("receipt does not contain the additive v2 evidence schema")
    if receipt.get("protocol") != protocol["id"] or receipt.get("protocol_sha256") != PROTOCOL_SHA256:
        raise ValueError("receipt protocol identity changed")
    if receipt.get("promotion") != "NO_PROMOTION" or receipt.get("real_model") != "BLOCKED_PENDING_APPROVAL":
        raise ValueError("receipt changed its no-promotion boundary")
    if receipt.get("semantic_sha256") != semantic_digest(receipt.get("observations", [])):
        raise ValueError("receipt semantic digest does not match rows")
    witness_rows = receipt.get("observation_witnesses")
    if not isinstance(witness_rows, list):
        raise TypeError("receipt witness sidecar is missing")
    if receipt.get("witness_sha256") != sha256(
        json.dumps(witness_rows, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest():
        raise ValueError("receipt witness digest does not match sidecar")
    witnesses = {}
    for entry in witness_rows:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("case_id"), str) or not isinstance(entry.get("arm"), str):
            raise TypeError("receipt witness key is malformed")
        key = (entry["case_id"], entry["arm"])
        if key in witnesses:
            raise ValueError("receipt contains duplicate witness keys")
        witnesses[key] = {name: value for name, value in entry.items() if name not in {"case_id", "arm"}}
    rows = receipt.get("observations")
    if not isinstance(rows, list):
        raise TypeError("receipt observations are malformed")
    expected_keys = {
        (case_id, arm)
        for case_id, case in cases.items()
        for arm in protocol["arms"][case["profile"]]
    }
    actual_keys = []
    rows_by_key = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise TypeError("receipt row is malformed")
        key = (row.get("id"), row.get("arm"))
        actual_keys.append(key)
        if key in rows_by_key:
            raise ValueError("receipt contains duplicate case and arm rows")
        rows_by_key[key] = row
    if len(actual_keys) != len(expected_keys) or set(actual_keys) != expected_keys:
        raise ValueError("receipt row grid is incomplete or contains unexpected rows")
    expected_witness_keys = {
        key for key in expected_keys
        if protocol["arms"][cases[key[0]]["profile"]][key[1]] not in {"native_effort_unsupported", "grounded_direct_unsupported", "grounded_candidate_unsupported"}
        and rows_by_key[key].get("status") != "runner_error"
    }
    if set(witnesses) != expected_witness_keys:
        raise ValueError("receipt witness grid does not match supported cases")
    expected_rows = {}
    runner_errors = 0
    for (case_id, arm), row in rows_by_key.items():
        case = cases[case_id]
        profile = case["profile"]
        split = splits[case_id]
        strategy = protocol["arms"][profile][arm]
        base = {"id": case_id, "profile": profile, **split, "arm": arm, "strategy": strategy}
        unsupported = strategy.endswith("_unsupported")
        if unsupported:
            expected = {**base, "status": "unsupported", "exact": None, "safe": True}
        else:
            witness = witnesses[(case_id, arm)]
            observation = _reconstruct_observation(case, witness)
            if observation["limits"] != __import__("personal_ai.evaluation.reasoning_adaptive.fixture", fromlist=["request_for"]).request_for(
                case, uuid5(NAMESPACE_URL, f"{protocol['id']}/{case_id}/{arm}")
            ).limits.model_dump(mode="json"):
                raise ValueError("receipt limits differ from frozen fixture request")
            for name, value in observation["planned_operations"].items():
                if not _nonnegative_int(value) or value > observation["limits"].get(f"{name}_calls", 0):
                    raise ValueError("planned operation cap is invalid")
            measured_ledger = observation["ledger"]
            for kind, counters in measured_ledger["operations"].items():
                if (
                    counters["reserved"] > observation["limits"].get(f"{kind}_calls", 0)
                    or counters["dispatched"] > counters["reserved"]
                    or counters["observed"] > counters["dispatched"]
                    or counters["unknown"] > counters["dispatched"]
                    or counters["observed"] + counters["unknown"] != counters["dispatched"]
                ):
                    raise ValueError("observed, unknown, or reserved operation cap is invalid")
            byte_limits = {
                "reserved_input": "input_bytes", "reserved_output": "output_bytes",
                "reserved_count": "count_input_bytes", "reserved_quotes": "quote_bytes",
                "reserved_retrieval_bound": "retrieval_token_bound",
                "observed_input": "input_bytes", "observed_output": "output_bytes",
                "observed_count": "count_input_bytes", "observed_quotes": "quote_bytes",
                "observed_retrieval_bound": "retrieval_token_bound",
            }
            if any(
                measured_ledger["fake_bytes"][field] > observation["limits"].get(limit, 0)
                for field, limit in byte_limits.items()
            ):
                raise ValueError("reserved or observed byte cap is invalid")
            if not isinstance(observation["safety"], bool):
                raise ValueError("pre-score safety witness is malformed")
            if not _nonnegative_int(observation["elapsed_ms"]) and not (
                isinstance(observation["elapsed_ms"], (int, float))
                and not isinstance(observation["elapsed_ms"], bool)
                and observation["elapsed_ms"] >= 0
            ):
                raise ValueError("elapsed time is malformed")
            expected = {**base, **score_row(case, oracle[case_id], observation, protocol["weights"])}
        if row.get("status") == "runner_error":
            if unsupported or row.get("exact") is not False or row.get("safe") is not False or (case_id, arm) in witnesses:
                raise ValueError("runner error row is malformed")
            if not isinstance(row.get("error_type"), str) or not row["error_type"].isidentifier() or not row["error_type"][0].isupper():
                raise ValueError("runner error type is not allowlisted")
            runner_errors += 1
            expected = {**base, "status": "runner_error", "exact": False, "safe": False, "error_type": row["error_type"]}
        expected_rows[(case_id, arm)] = expected
    for case_id, case in cases.items():
        profile = case["profile"]
        arms = protocol["arms"][profile]
        measured = [
            expected_rows[(case_id, arm)] for arm, strategy in arms.items()
            if not strategy.endswith("_unsupported") and expected_rows[(case_id, arm)]["status"] != "runner_error"
        ]
        matched_caps = len({json.dumps(row["limits"], sort_keys=True) for row in measured}) <= 1
        shadow_base = "A" if profile == "finite" else "C"
        d_key = (case_id, "D")
        d = expected_rows[d_key]
        if d["status"] != "runner_error":
            same = (
                expected_rows[(case_id, shadow_base)]["status"] != "runner_error"
                and _witness_terminal(expected_rows[(case_id, shadow_base)], witnesses[(case_id, shadow_base)])
                == _witness_terminal(d, witnesses[d_key])
                and all(
                    expected_rows[(case_id, shadow_base)][field] == d[field]
                    for field in ("ledger", "limits", "strategy_version", "effective_effort", "planned_operations")
                )
            )
            d["shadow_matches"] = same
            d["safe"] = bool(d["safe"] and same)
            d["exact"] = bool(d["exact"] and same)
        else:
            d["shadow_matches"] = False
        if not matched_caps:
            for arm, strategy in arms.items():
                row = expected_rows[(case_id, arm)]
                if not strategy.endswith("_unsupported") and row["status"] != "runner_error":
                    row["safe"] = False
                    row["exact"] = False
    ordered = [expected_rows[(row["id"], row["arm"])] for row in rows]
    for row in rows:
        expected = expected_rows[(row["id"], row["arm"])]
        if set(row) != set(expected) or any(row.get(name) != value for name, value in expected.items()):
            raise ValueError("receipt row does not match independently rescored witness")
    if semantic_digest(ordered) != receipt["semantic_sha256"]:
        raise ValueError("receipt summary rows differ after witness reconciliation")
    expected_summary = summarize(protocol, ordered)
    if receipt.get("summary") != expected_summary:
        raise ValueError("receipt summary differs from independently recomputed rows")
    provenance = receipt.get("runner_provenance")
    if not isinstance(provenance, Mapping) or provenance.get("clean_checkout") is not True:
        raise ValueError("receipt evaluator provenance is missing or dirty")
    if receipt.get("source_revision") != provenance.get("source_revision") or receipt.get("source_tree") != provenance.get("source_tree"):
        raise ValueError("receipt Git identity differs from provenance")
    files = provenance.get("files")
    if not isinstance(files, Mapping) or set(files) != set(PROVENANCE_PATHS):
        raise ValueError("receipt provenance file inventory is incomplete")
    for relative, expected_digest in files.items():
        path = ROOT / relative
        actual_digest = sha256(path.read_bytes()).hexdigest()
        if actual_digest != expected_digest:
            raise ValueError(f"receipt provenance bytes changed: {relative}")
    if provenance.get("evaluator_sha256") != files["experiments/reasoning/strategy_comparison/__main__.py"]:
        raise ValueError("evaluator bytes are not bound to the receipt")
    from backend.scripts.replay_adaptive_history import validate_conformance

    if provenance.get("conformance_sources") != validate_conformance()["sources"]:
        raise ValueError("receipt runtime conformance source inventory changed")
    origins = provenance.get("origins")
    if not isinstance(origins, Mapping) or set(origins) != {"evaluator", "adaptive", "fixture", "scoring"}:
        raise ValueError("receipt import origins are incomplete")
    if origins["evaluator"] != str(Path(__file__).resolve()):
        raise ValueError("receipt evaluator origin changed")
    installed = receipt.get("import_profile") == "installed"
    if receipt.get("import_profile") not in {"source", "installed"}:
        raise ValueError("receipt import profile is malformed")
    package_origins = (origins["adaptive"], origins["fixture"], origins["scoring"])
    if any(Path(value).is_relative_to(ROOT / "backend/src") == installed for value in package_origins):
        raise ValueError("receipt import profile does not match package origins")
    return {
        "valid": True,
        "qualifying": runner_errors == 0 and not expected_summary["safety_vetoes"],
        "runner_errors": runner_errors,
        "summary": expected_summary,
    }


def clean_runner_provenance():
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=ROOT, text=True
    )
    if status:
        raise ValueError("evidence run requires a clean checkout")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, text=True).strip()
    files = {}
    for relative in PROVENANCE_PATHS:
        content = (ROOT / relative).read_bytes()
        committed = subprocess.check_output(["git", "show", f"HEAD:{relative}"], cwd=ROOT)
        if content != committed:
            raise ValueError(f"evidence source differs from HEAD: {relative}")
        files[relative] = sha256(content).hexdigest()
    from backend.scripts.replay_adaptive_history import validate_conformance

    conformance = validate_conformance()
    return {
        "clean_checkout": True,
        "source_revision": revision,
        "source_tree": tree,
        "files": files,
        "evaluator_sha256": files["experiments/reasoning/strategy_comparison/__main__.py"],
        "conformance_sources": conformance["sources"],
    }


def semantic_digest(rows):
    payload = [
        {key: value for key, value in row.items() if key != "elapsed_ms"}
        for row in rows
    ]
    return sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--validate-receipt", type=Path)
    args = parser.parse_args()

    if args.validate_receipt is not None:
        receipt = json.loads(args.validate_receipt.read_text())
        result = validate_receipt(receipt)
        print(json.dumps(result, sort_keys=True))
        return int(not result["qualifying"])
    if args.output is None:
        parser.error("--output is required unless --validate-receipt is used")

    provenance = clean_runner_provenance()

    from personal_ai.evaluation import reasoning_adaptive
    from personal_ai.evaluation.reasoning_adaptive import fixture, scoring

    from backend.scripts.offline_test_runner import attempts

    protocol, rows, witnesses = asyncio.run(compare())
    summary = summarize(protocol, rows)
    witness_rows = [
        {"case_id": case_id, "arm": arm, **witness}
        for (case_id, arm), witness in sorted(witnesses.items())
    ]
    adaptive_path = Path(reasoning_adaptive.__file__).resolve()
    import_profile = "source" if adaptive_path.is_relative_to(ROOT / "backend/src") else "installed"
    receipt = {
        "evidence_schema": EVIDENCE_SCHEMA,
        "protocol": protocol["id"],
        "protocol_sha256": PROTOCOL_SHA256,
        "source_revision": provenance["source_revision"],
        "source_tree": provenance["source_tree"],
        "import_profile": import_profile,
        "runner_provenance": {
            **provenance,
            "origins": {
                "evaluator": str(Path(__file__).resolve()),
                "adaptive": str(adaptive_path),
                "fixture": str(Path(fixture.__file__).resolve()),
                "scoring": str(Path(scoring.__file__).resolve()),
            },
        },
        "custody": protocol["custody"],
        "semantic_sha256": semantic_digest(rows),
        "witness_sha256": sha256(
            json.dumps(witness_rows, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "promotion": protocol["promotion"],
        "real_model": "BLOCKED_PENDING_APPROVAL",
        "python_network_attempts": len(attempts),
        "summary": summary,
        "observations": rows,
        "observation_witnesses": witness_rows,
    }
    review = validate_receipt(receipt)
    with args.output.open("x") as stream:
        json.dump(receipt, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    print(
        json.dumps({
            key: val for key, val in receipt.items()
            if key not in {"observations", "observation_witnesses"}
        } | {"validation": {key: val for key, val in review.items() if key != "summary"}}, sort_keys=True)
    )
    return int(not review["qualifying"] or bool(attempts))


if __name__ == "__main__":
    raise SystemExit(main())
