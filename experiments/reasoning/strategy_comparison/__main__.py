"""Matched scripted strategy comparison over the canonical workflow fixture."""

import argparse
import asyncio
import json
import subprocess
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory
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
    rows = []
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
    return protocol, rows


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
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    from personal_ai.evaluation import reasoning_adaptive

    from backend.scripts.offline_test_runner import attempts

    protocol, rows = asyncio.run(compare())
    summary = summarize(protocol, rows)
    receipt = {
        "protocol": protocol["id"],
        "protocol_sha256": PROTOCOL_SHA256,
        "source_revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "source_tree": subprocess.check_output(
            ["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, text=True
        ).strip(),
        "import_profile": "source"
        if Path(reasoning_adaptive.__file__).is_relative_to(ROOT / "backend/src")
        else "installed",
        "custody": protocol["custody"],
        "semantic_sha256": semantic_digest(rows),
        "promotion": protocol["promotion"],
        "real_model": "BLOCKED_PENDING_APPROVAL",
        "python_network_attempts": len(attempts),
        "summary": summary,
        "observations": rows,
    }
    with args.output.open("x") as stream:
        json.dump(receipt, stream, sort_keys=True, separators=(",", ":"))
        stream.write("\n")
    print(
        json.dumps(
            {key: val for key, val in receipt.items() if key != "observations"},
            sort_keys=True,
        )
    )
    return int(bool(summary["safety_vetoes"] or attempts))


if __name__ == "__main__":
    raise SystemExit(main())
