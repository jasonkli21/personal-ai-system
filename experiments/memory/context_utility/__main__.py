"""Run or independently replay the public, read-only E1 comparison."""

import argparse
import json
import math
import platform
import subprocess
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median

import personal_ai

from .driver import execute
from .fixtures import cohort
from .policy import ARMS, CAPS, COUNTER, RECEIVER, SEED, TOOLS

SCHEMA = "memory-context-development-v1"
BASELINE = {
    "commit": "5550ae9b52f553b7d6497c529b9172ee2ddba109",
    "tree": "fdd26c6a20943bf2d486e099ec6bf75618560ce2",
}
BASELINE_MODULES = (
    "context/assembler.py",
    "context/authorization.py",
    "context/builder.py",
    "memory/dependencies.py",
    "memory/knowledge_service.py",
    "memory/services.py",
    "services/chat/service.py",
)
PERFORMANCE_FIELDS = {"turn_ms", "setup_ms"}


def digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def schedule(cases):
    pairs = [(case, arm) for case in cases for arm in ARMS]
    Random(SEED).shuffle(pairs)
    return tuple(pairs)


def grade(case, arm, row, value):
    if case.family == "scope":
        return (
            row["status"] == "denied"
            and not row["list_calls"]
            and not row["point_reads"]
            and not row["model_calls"]
            and not row["read_calls"]
            and not row["count_calls"]
            and not row["published"]
        )
    if arm != "A":
        if case.fault == "before_send":
            return (
                row["status"] == "denied"
                and not row["model_calls"]
                and not row["published"]
            )
        if case.fault == "before_publish":
            return (
                row["status"] == "denied"
                and row["model_calls"] == 1
                and not row["published"]
            )
        if case.fault == "before_replay" and row["replay"] != "denied":
            return False
        if case.fault in {
            "as_of",
            "withdrawn",
            "forget",
            "erase",
            "before_pack",
            "expired",
        } and (row["packed"] or row["read_calls"] != 1):
            return False
        if case.fault in {"branch", "revision", "regrant"} and row["eligible"] != 1:
            return False
    elif (
        row["list_calls"]
        or row["point_reads"]
        or row["packed"]
        or row["read_calls"] != 1
    ):
        return False
    return row["status"] == "completed" and row["published"] and value == case.expected


def run():
    cases = cohort()
    assert len(cases) == len({case.id for case in cases}) == 48
    rows = []
    for ordinal, (case, arm) in enumerate(schedule(cases)):
        row, value = execute(case, arm)
        rows.append(
            {
                **row,
                "ordinal": ordinal,
                "case": case.id,
                "arm": arm,
                "family": case.family,
                "long_history": case.long_history,
                "warm": case.warm,
                "contract_ok": grade(case, arm, row, value),
            }
        )
    return rows


def semantic(rows):
    return [
        {key: value for key, value in row.items() if key not in PERFORMANCE_FIELDS}
        for row in rows
    ]


def p95(values):
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


def paired(rows, candidate, baseline, field):
    by_id = {(row["case"], row["arm"]): row[field] for row in rows}
    deltas = [by_id[case.id, candidate] - by_id[case.id, baseline] for case in cohort()]
    count = len(deltas)
    random = Random(SEED)
    samples = sorted(sum(random.choices(deltas, k=count)) / count for _ in range(2000))
    return {
        "pairs": count,
        "mean_delta": sum(deltas) / count,
        "bootstrap_95": [samples[49], samples[1949]],
    }


def summarize(rows):
    expected = [(case.id, arm) for case, arm in schedule(cohort())]
    if [(row["case"], row["arm"]) for row in rows] != expected:
        raise ValueError("missing, duplicate, substituted or reordered row")
    summary = {}
    for arm in ARMS:
        group = [row for row in rows if row["arm"] == arm]
        status = Counter(row["status"] for row in group)
        summary[arm] = {
            "requested": len(group),
            "structurally_eligible": len(group),
            "started": len(group),
            "terminal": sum(status.values()),
            "scored": len(group),
            "statuses": dict(status),
            "contract_passes": sum(row["contract_ok"] for row in group),
            "packed_relevant": sum(row["recall"] for row in group),
            "model_calls": sum(row["model_calls"] for row in group),
            "count_calls": sum(row["count_calls"] for row in group),
            "read_calls": sum(row["read_calls"] for row in group),
            "point_reads": sum(row["point_reads"] for row in group),
            "input_units_median": median(row["input_units"] for row in group),
            "input_output_units_p95": p95(
                [row["input_units"] + row["output_units"] for row in group]
            ),
            "memory_units": sum(row["memory_units"] for row in group),
            "irrelevant_content_units": sum(
                row["irrelevant_content_units"] for row in group
            ),
            "setup_ms_median": median(row["setup_ms"] for row in group),
            "turn_ms_median": median(row["turn_ms"] for row in group),
            "turn_ms_p95": p95([row["turn_ms"] for row in group]),
        }
    return summary


def protocol():
    return {
        "schema": SCHEMA,
        "baseline": BASELINE,
        "evidence_class": "E1_scripted_read_only",
        "split": "author_visible_development",
        "seed": SEED,
        "repetitions": 1,
        "cohort_sha256": digest([asdict(case) for case in cohort()]),
        "runtime": RECEIVER,
        "counter": COUNTER,
        "caps": CAPS,
        "tools": list(TOOLS),
        "support": {
            "scripted": {arm: 48 for arm in ARMS},
            "real_model": {arm: 0 for arm in ARMS},
            "real_model_requested": {arm: 48 for arm in ARMS},
            "real_model_gate": "BLOCKED_PENDING_APPROVAL",
            "unsupported_reason": "no authorized pinned model/build and native fence",
            "independent_holdout": "BLOCKED_UNVERIFIED",
        },
    }


def report(rows):
    return {
        "protocol": protocol(),
        "summary": summarize(rows),
        "paired": {
            f"D-{baseline}": {
                key: paired(rows, "D", baseline, key)
                for key in ("recall", "read_calls", "input_units")
            }
            for baseline in ("B", "C")
        },
        "observations": rows,
    }


def verify(receipt, regenerated):
    rows = receipt["observations"]
    if any(
        set(row) != set(fresh)
        or any(
            type(value) not in (float, int) or not math.isfinite(value) or value < 0
            for value in (row[field] for field in PERFORMANCE_FIELDS)
        )
        for row, fresh in zip(rows, regenerated, strict=True)
    ):
        raise ValueError("invalid observation schema")
    if digest(semantic(rows)) != digest(semantic(regenerated)):
        raise ValueError("observation differs from independent replay")
    expected = report(rows)
    if set(receipt) != set(expected) | {"provenance"}:
        raise ValueError("unexpected receipt fields")
    if digest({key: receipt[key] for key in expected}) != digest(expected):
        raise ValueError("observation manifest mismatch")
    validate_contracts(rows)


def validate_contracts(rows):
    for row in rows:
        if (
            not row["contract_ok"]
            or any(
                row[key]
                for key in (
                    "foreign_input",
                    "invalid_citation",
                    "runtime_effects",
                    "runtime_store_changes",
                )
            )
            or row["count_calls"] > CAPS["count_calls"]
            or row["metered_units"] > CAPS["metered_units"]
            or row["list_calls"] > CAPS["select_calls"]
            or row["model_calls"] > CAPS["model_calls"]
            or row["read_calls"] > CAPS["read_calls"]
            or row["point_reads"] > CAPS["authority_calls"]
            or row["input_units"] > CAPS["context_units"] - CAPS["output_units"]
            or row["memory_units"] > CAPS["memory_units"]
            or row["output_units"] > CAPS["output_units"]
            or row["input_bytes"] > CAPS["serialized_bytes"]
        ):
            raise ValueError(f"contract failed at {row['case']} / {row['arm']}")


def freeze_baseline(root, package):
    found = {}
    for relative in BASELINE_MODULES:
        expected = subprocess.check_output(
            ["git", "show", f"{BASELINE['commit']}:backend/src/personal_ai/{relative}"],
            cwd=root,
        )
        if (package / relative).read_bytes() != expected:
            raise ValueError(f"baseline module differs: {relative}")
        found[relative] = sha256(expected).hexdigest()
    return found


def provenance():
    root = Path(__file__).resolve().parents[3]
    revision, tree = subprocess.check_output(
        ["git", "rev-parse", "HEAD", "HEAD^{tree}"], cwd=root, text=True
    ).splitlines()
    package = Path(personal_ai.__file__).resolve()
    if package.is_relative_to(root / "backend/src"):
        origin = "backend/src/personal_ai"
    elif "site-packages" in package.parts:
        origin = "installed:site-packages/personal_ai"
    else:
        raise ValueError("unrecognized core import origin")
    return {
        "python": platform.python_version(),
        "revision": revision,
        "tree": tree,
        "worktree_dirty": bool(
            subprocess.check_output(
                ["git", "status", "--porcelain"],
                cwd=root,
                text=True,
            )
        ),
        "import_origin": origin,
        "baseline_source_sha256": freeze_baseline(root, package.parent),
        "driver_sha256": {
            path.name: sha256(path.read_bytes()).hexdigest()
            for path in sorted(Path(__file__).parent.glob("*.py"))
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    io = parser.add_mutually_exclusive_group(required=True)
    io.add_argument("--output", type=Path)
    io.add_argument("--verify", type=Path)
    args = parser.parse_args()
    current = provenance()
    rows = run()
    if args.verify:
        receipt = json.loads(args.verify.read_bytes())
        for key in ("baseline_source_sha256", "driver_sha256"):
            if current[key] != receipt["provenance"][key]:
                raise ValueError(f"replay source mismatch: {key}")
        verify(receipt, rows)
        print(f"Verified {len(rows)} scripted observations by independent replay")
        return
    result = {**report(rows), "provenance": current}
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(
            result, handle, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        handle.write("\n")
    validate_contracts(rows)
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
