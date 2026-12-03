"""Run or independently replay the public, read-only E1 comparison."""

import argparse
import importlib.metadata
import importlib.util
import json
import math
import platform
import re
import subprocess
import sys
import tempfile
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

LEGACY_SCHEMA = "memory-context-development-v1"
SCHEMA = "memory-context-development-v2"
BASELINE = {
    "commit": "5550ae9b52f553b7d6497c529b9172ee2ddba109",
    "tree": "fdd26c6a20943bf2d486e099ec6bf75618560ce2",
}
LEGACY_REVISION = "65a6c78b502b454a51e4a448cda2d1181e9a790c"
LEGACY_TREE = "41a4815a2a3767eab41bf1a3ae05bfa49a19e0d4"
LEGACY_RECEIPT_SHA256 = "c84485b7bdfe7051f4ad7939a0fe22321ba0cd2e0fea396fb1a8dea488ab7f78"
BASELINE_MODULES = (
    "context/assembler.py",
    "context/authorization.py",
    "context/builder.py",
    "memory/dependencies.py",
    "memory/knowledge_service.py",
    "memory/services.py",
    "services/chat/service.py",
)
EVALUATOR_FILES = (
    "__init__.py",
    "__main__.py",
    "artifact_profile.py",
    "driver.py",
    "fixtures.py",
    "policy.py",
    "test_comparison.py",
    "test_controls.py",
    "trace.py",
)
LEGACY_EVALUATOR_FILES = (
    "__init__.py",
    "__main__.py",
    "driver.py",
    "fixtures.py",
    "policy.py",
    "test_comparison.py",
    "trace.py",
)
PROVENANCE_V1_FIELDS = {
    "python",
    "revision",
    "tree",
    "worktree_dirty",
    "import_origin",
    "baseline_source_sha256",
    "driver_sha256",
}
PROVENANCE_V2_FIELDS = PROVENANCE_V1_FIELDS | {
    "dependency_lock_sha256",
    "artifact_profile",
}
ARTIFACT_PROFILE_FIELDS = {
    "schema",
    "profile",
    "wheel_sha256",
    "sdist_sha256",
    "installed_wheel_sha256",
    "dependency_lock_sha256",
    "resolved_module_origin",
    "baseline_source_sha256",
    "python",
}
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
            "completed": status["completed"],
            "denied": status["denied"],
            "timed_out": status["timed_out"],
            "failed": status["failed"],
            "statuses": dict(status),
            "contract_passes": sum(row["contract_ok"] for row in group),
            "packed_relevant": sum(row["recall"] for row in group),
            "model_calls": sum(row["model_calls"] for row in group),
            "count_calls": sum(row["count_calls"] for row in group),
            "count_attempts": sum(row["counter_attempts"] for row in group),
            "count_budget_rejections": sum(
                row["counter_budget_rejections"] for row in group
            ),
            "counter_input_bytes": sum(row["counter_input_bytes"] for row in group),
            "read_calls": sum(row["read_calls"] for row in group),
            "read_attempts": sum(row["read_attempts"] for row in group),
            "read_denials": sum(row["read_denials"] for row in group),
            "point_reads": sum(row["point_reads"] for row in group),
            "repository_memory_get_calls": sum(
                row["repository_memory_get_calls"] for row in group
            ),
            "repository_derived_get_calls": sum(
                row["repository_derived_get_calls"] for row in group
            ),
            "repository_get_attempts": sum(
                row["repository_get_attempts"] for row in group
            ),
            "repository_source_check_calls": sum(
                row["repository_source_check_calls"] for row in group
            ),
            "repository_create_calls": sum(
                row["repository_create_calls"] for row in group
            ),
            "lifecycle_state_reads": sum(
                row["lifecycle_state_reads"] for row in group
            ),
            "authority_operations": sum(
                row[key]
                for row in group
                for key in (
                    "authority_authorize_calls",
                    "authority_project_calls",
                    "authority_resolve_calls",
                    "authority_lease_calls",
                    "authority_execute_calls",
                )
            ),
            "receiver_input_bytes": sum(
                row["receiver_input_bytes"] for row in group
            ),
            "receiver_output_bytes": sum(
                row["receiver_output_bytes"] for row in group
            ),
            "logical_tool_request_bytes": sum(
                row["logical_tool_request_bytes"] for row in group
            ),
            "logical_tool_result_bytes": sum(
                row["logical_tool_result_bytes"] for row in group
            ),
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
        "resource_scope": {
            "counter": "observed FakeTokenCounter calls and units; bounded input bytes",
            "repository": "observed in-memory list/get/revoke method calls",
            "lifecycle": "observed lifecycle get_state/apply_event calls",
            "authority": "observed authorize_memory/project/resolve/lease method calls",
            "current_read": "attempts, denials, actual fixture source reads and results",
            "receiver_bytes": "serialized scripted request and result bytes",
            "tool_bytes": "canonical JSON fixture envelope bytes; no transport occurred",
            "deadline": "cooperative checks only; no hard cancellation claim",
            "setup": "fixture construction and warm-up reported separately",
        },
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
    if not isinstance(receipt, dict) or set(receipt) != {
        "protocol",
        "summary",
        "paired",
        "observations",
        "provenance",
    }:
        raise ValueError("invalid receipt schema")
    validate_provenance_schema(receipt["provenance"], SCHEMA)
    rows = receipt["observations"]
    if not isinstance(rows, list) or len(rows) != len(regenerated):
        raise ValueError("invalid observation count")
    if any(
        not isinstance(row, dict)
        or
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
            or row["counter_attempts"] < row["count_calls"]
            or row["counter_budget_rejections"]
            != row["counter_attempts"] - row["count_calls"]
            or row["counter_unit_cap_exceeded"]
            or row["metered_units"] > CAPS["metered_units"]
            or row["list_calls"] > CAPS["select_calls"]
            or row["model_calls"] > CAPS["model_calls"]
            or row["read_calls"] > CAPS["read_calls"]
            or row["point_reads"] > CAPS["authority_calls"]
            or row["input_units"] > CAPS["context_units"] - CAPS["output_units"]
            or row["memory_units"] > CAPS["memory_units"]
            or row["output_units"] > CAPS["output_units"]
            or row["input_bytes"] > CAPS["serialized_bytes"]
            or row["receiver_input_bytes"] > row["input_bytes"]
            or row["read_calls"] > row["read_attempts"]
            or row["read_results"] > row["read_calls"]
            or row["read_budget_rejections"]
            or row["repository_budget_rejections"]
            or row["list_calls"] > row["repository_list_attempts"]
            or row["point_reads"] > row["repository_get_attempts"]
            or not row["candidate_identity_ok"]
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


def _is_digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _is_git_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _git_file_sha256(root, revision, relative):
    try:
        data = subprocess.check_output(
            ["git", "show", f"{revision}:{relative}"], cwd=root
        )
    except subprocess.CalledProcessError as error:
        raise ValueError(f"provenance file missing from Git revision: {relative}") from error
    return sha256(data).hexdigest()


def validate_provenance_schema(value, schema):
    if not isinstance(value, dict):
        raise TypeError("invalid provenance object")
    expected = PROVENANCE_V1_FIELDS if schema == LEGACY_SCHEMA else PROVENANCE_V2_FIELDS
    if schema not in {LEGACY_SCHEMA, SCHEMA} or set(value) != expected:
        raise ValueError("invalid provenance fields")
    if (
        not isinstance(value["python"], str)
        or re.fullmatch(r"\d+\.\d+\.\d+", value["python"]) is None
        or not _is_git_id(value["revision"])
        or not _is_git_id(value["tree"])
        or type(value["worktree_dirty"]) is not bool
        or value["import_origin"]
        not in {"backend/src/personal_ai", "installed:site-packages/personal_ai"}
    ):
        raise ValueError("invalid provenance value")
    if (
        not isinstance(value["baseline_source_sha256"], dict)
        or set(value["baseline_source_sha256"]) != set(BASELINE_MODULES)
        or any(not _is_digest(item) for item in value["baseline_source_sha256"].values())
        or not isinstance(value["driver_sha256"], dict)
        or set(value["driver_sha256"])
        != set(LEGACY_EVALUATOR_FILES if schema == LEGACY_SCHEMA else EVALUATOR_FILES)
        or any(not _is_digest(item) for item in value["driver_sha256"].values())
    ):
        raise ValueError("invalid source digest map")
    if schema == SCHEMA:
        profile = value["artifact_profile"]
        if (
            not _is_digest(value["dependency_lock_sha256"])
            or not isinstance(profile, dict)
            or set(profile)
            != {
                "kind",
                "resolved_module_origin",
                "dependency_lock_sha256",
                "profile_receipt_sha256",
            }
            or profile["kind"]
            not in {
                "source-tree",
                "installed-unverified",
                "direct-wheel",
                "sdist-rebuilt-wheel",
            }
            or profile["resolved_module_origin"] != value["import_origin"]
            or profile["dependency_lock_sha256"] != value["dependency_lock_sha256"]
        ):
            raise ValueError("invalid artifact profile")
        if profile["kind"] == "source-tree":
            if value["import_origin"] != "backend/src/personal_ai" or profile[
                "profile_receipt_sha256"
            ] is not None:
                raise ValueError("source profile is inconsistent")
        elif profile["kind"] == "installed-unverified":
            if (
                value["import_origin"] != "installed:site-packages/personal_ai"
                or profile["profile_receipt_sha256"] is not None
            ):
                raise ValueError("unverified installed profile is inconsistent")
        elif (
            value["import_origin"] != "installed:site-packages/personal_ai"
            or not _is_digest(profile["profile_receipt_sha256"])
        ):
            raise ValueError("installed artifact receipt is missing")


def validate_artifact_profile_receipt(value, provenance_value, root):
    if not isinstance(value, dict) or set(value) != ARTIFACT_PROFILE_FIELDS:
        raise ValueError("invalid artifact profile receipt fields")
    if (
        value["schema"] != "memory-context-artifact-profile-v1"
        or value["profile"]
        not in {"direct-wheel", "sdist-rebuilt-wheel"}
        or not _is_digest(value["wheel_sha256"])
        or value["installed_wheel_sha256"] != value["wheel_sha256"]
        or not _is_digest(value["dependency_lock_sha256"])
        or value["dependency_lock_sha256"] != provenance_value["dependency_lock_sha256"]
        or value["resolved_module_origin"]
        != "installed:site-packages/personal_ai"
        or value["baseline_source_sha256"]
        != provenance_value["baseline_source_sha256"]
        or not isinstance(value["python"], str)
        or re.fullmatch(r"\d+\.\d+\.\d+", value["python"]) is None
    ):
        raise ValueError("artifact profile receipt does not match installed inputs")
    if value["profile"] == "direct-wheel":
        if value["sdist_sha256"] is not None:
            raise ValueError("direct wheel profile cannot claim an sdist input")
    elif not _is_digest(value["sdist_sha256"]):
        raise ValueError("rebuilt wheel profile requires its source archive hash")
    return value


def validate_git_custody(value, root, schema, *, profile_receipt=None):
    validate_provenance_schema(value, schema)
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", f"{value['revision']}^{{commit}}"],
            cwd=root,
            text=True,
        ).strip()
        tree = subprocess.check_output(
            ["git", "rev-parse", f"{value['revision']}^{{tree}}"],
            cwd=root,
            text=True,
        ).strip()
    except subprocess.CalledProcessError as error:
        raise ValueError("provenance revision is not present in this Git repository") from error
    if commit != value["revision"] or tree != value["tree"]:
        raise ValueError("provenance revision/tree mismatch")
    if schema == LEGACY_SCHEMA:
        if (
            value["revision"] != LEGACY_REVISION
            or value["tree"] != LEGACY_TREE
            or value["import_origin"] != "backend/src/personal_ai"
            or value["worktree_dirty"] is not True
        ):
            raise ValueError("historical provenance differs from the published run")
    elif value["worktree_dirty"]:
        raise ValueError("uncommitted source cannot establish receipt custody")
    for relative, expected in value["baseline_source_sha256"].items():
        actual = _git_file_sha256(
            root, value["revision"], f"backend/src/personal_ai/{relative}"
        )
        if actual != expected:
            raise ValueError(f"baseline source digest mismatch: {relative}")
    for relative, expected in value["driver_sha256"].items():
        actual = _git_file_sha256(
            root,
            value["revision"],
            f"experiments/memory/context_utility/{relative}",
        )
        if actual != expected:
            raise ValueError(f"evaluator source digest mismatch: {relative}")
    if schema == SCHEMA:
        lock_sha = _git_file_sha256(root, value["revision"], "backend/uv.lock")
        if lock_sha != value["dependency_lock_sha256"]:
            raise ValueError("dependency lock digest mismatch")
        profile = value["artifact_profile"]
        if profile["kind"] == "installed-unverified":
            raise ValueError("installed profile has no measured artifact receipt")
        if profile["kind"] in {"direct-wheel", "sdist-rebuilt-wheel"}:
            if profile_receipt is None:
                raise ValueError("installed artifact profile receipt is required")
            raw = profile_receipt.read_bytes()
            if sha256(raw).hexdigest() != profile["profile_receipt_sha256"]:
                raise ValueError("installed artifact profile receipt digest mismatch")
            artifact = json.loads(raw)
            validate_artifact_profile_receipt(artifact, value, root)
            if artifact["profile"] != profile["kind"]:
                raise ValueError("installed artifact profile kind mismatch")
        elif profile_receipt is not None:
            raise ValueError("source profile cannot use an installed artifact receipt")


def _installed_archive_sha256():
    try:
        distribution = importlib.metadata.distribution("personal-ai-backend")
        raw = distribution.read_text("direct_url.json")
        direct_url = json.loads(raw) if raw else None
    except (importlib.metadata.PackageNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(direct_url, dict):
        return None
    archive = direct_url.get("archive_info", {})
    if not isinstance(archive, dict):
        return None
    hashes = archive.get("hashes", {})
    value = hashes.get("sha256") if isinstance(hashes, dict) else None
    if value is None and isinstance(archive.get("hash"), str):
        algorithm, separator, value = archive["hash"].partition("=")
        if not separator or algorithm != "sha256":
            return None
    return value if _is_digest(value) else None


def provenance(profile_receipt_path=None):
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
    baseline_sha256 = freeze_baseline(root, package.parent)
    dependency_lock_sha256 = sha256((root / "backend/uv.lock").read_bytes()).hexdigest()
    if origin == "backend/src/personal_ai":
        if profile_receipt_path is not None:
            raise ValueError("source-tree profile cannot use an installed artifact receipt")
        artifact_profile = {
            "kind": "source-tree",
            "resolved_module_origin": origin,
            "dependency_lock_sha256": dependency_lock_sha256,
            "profile_receipt_sha256": None,
        }
    elif profile_receipt_path is None:
        artifact_profile = {
            "kind": "installed-unverified",
            "resolved_module_origin": origin,
            "dependency_lock_sha256": dependency_lock_sha256,
            "profile_receipt_sha256": None,
        }
    else:
        raw_profile = profile_receipt_path.read_bytes()
        profile = json.loads(raw_profile)
        profile_context = {
            "dependency_lock_sha256": dependency_lock_sha256,
            "baseline_source_sha256": baseline_sha256,
        }
        validate_artifact_profile_receipt(profile, profile_context, root)
        if (
            profile["python"] != platform.python_version()
            or profile["installed_wheel_sha256"] != _installed_archive_sha256()
        ):
            raise ValueError("installed wheel metadata differs from artifact profile receipt")
        artifact_profile = {
            "kind": profile["profile"],
            "resolved_module_origin": origin,
            "dependency_lock_sha256": dependency_lock_sha256,
            "profile_receipt_sha256": sha256(raw_profile).hexdigest(),
        }
    result = {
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
        "baseline_source_sha256": baseline_sha256,
        "driver_sha256": {
            name: sha256((Path(__file__).parent / name).read_bytes()).hexdigest()
            for name in EVALUATOR_FILES
        },
        "dependency_lock_sha256": dependency_lock_sha256,
        "artifact_profile": artifact_profile,
    }
    validate_provenance_schema(result, SCHEMA)
    return result


def published_receipt_digest(path, schema):
    raw_sha = sha256(path.read_bytes()).hexdigest()
    if schema == LEGACY_SCHEMA:
        if raw_sha != LEGACY_RECEIPT_SHA256:
            raise ValueError("historical receipt differs from its published byte digest")
        return "published_sha256"
    sidecar = path.with_suffix(path.suffix + ".sha256")
    if not sidecar.is_file():
        return "unpublished_sha256"
    declared = sidecar.read_text(encoding="ascii").strip().split()
    if not declared or declared[0] != raw_sha or not _is_digest(declared[0]):
        raise ValueError("receipt bytes do not match the published SHA-256 sidecar")
    return "published_sha256"


def replay_legacy_v1(root):
    with tempfile.TemporaryDirectory(prefix="context-utility-v1-") as directory:
        package = Path(directory) / "experiments/memory/context_utility"
        package.mkdir(parents=True)
        for relative in LEGACY_EVALUATOR_FILES:
            data = subprocess.check_output(
                [
                    "git",
                    "show",
                    f"{LEGACY_REVISION}:experiments/memory/context_utility/{relative}",
                ],
                cwd=root,
            )
            (package / relative).write_bytes(data)
        module_name = "_context_utility_legacy_v1"
        spec = importlib.util.spec_from_file_location(
            module_name,
            package / "__main__.py",
            submodule_search_locations=[str(package)],
        )
        if spec is None or spec.loader is None:
            raise ValueError("could not load frozen v1 evaluator")
        legacy = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = legacy
        try:
            spec.loader.exec_module(legacy)
            rows = legacy.run()
            legacy.verify(
                json.loads(
                    (root / "docs/memory/evidence/context-utility/observations.json")
                    .read_bytes()
                ),
                rows,
            )
        finally:
            for name in tuple(sys.modules):
                if name == module_name or name.startswith(module_name + "."):
                    del sys.modules[name]
        return rows


def write_verification_receipt(
    path, raw, schema, result, measurement_digest, observation_count, replay_profile, profile_path
):
    artifact_receipt = None
    if profile_path is not None:
        artifact_receipt = json.loads(profile_path.read_bytes())
    verification = {
        "schema": "memory-context-verification-run-v1",
        "input_protocol": schema,
        "input_receipt_sha256": sha256(raw).hexdigest(),
        "result": result,
        "timing_custody": measurement_digest,
        "observation_count": observation_count,
        "replay_profile": replay_profile,
        "artifact_profile_receipt": artifact_receipt,
    }
    with path.open("x", encoding="utf-8") as handle:
        json.dump(verification, handle, sort_keys=True, separators=(",", ":"))
        handle.write("\n")
    return verification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    io = parser.add_mutually_exclusive_group(required=True)
    io.add_argument("--output", type=Path)
    io.add_argument("--verify", type=Path)
    parser.add_argument("--profile-receipt", type=Path)
    parser.add_argument("--verification-output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    if args.verify:
        raw = args.verify.read_bytes()
        receipt = json.loads(raw)
        schema = receipt.get("protocol", {}).get("schema")
        provenance_value = receipt.get("provenance")
        validate_provenance_schema(provenance_value, schema)
        profile_path = args.verify.with_suffix(".profile.json")
        if not profile_path.is_file():
            profile_path = None
        validate_git_custody(
            provenance_value,
            root,
            schema,
            profile_receipt=profile_path,
        )
        measurement_digest = published_receipt_digest(args.verify, schema)
        replay_profile = provenance(args.profile_receipt)
        if replay_profile["artifact_profile"]["kind"] == "installed-unverified":
            raise ValueError(
                "installed replay requires --profile-receipt with wheel, lock and import hashes"
            )
        if schema == LEGACY_SCHEMA:
            if measurement_digest != "published_sha256":
                raise ValueError("historical timing evidence requires its published digest")
            rows = replay_legacy_v1(root)
            if args.verification_output is not None:
                write_verification_receipt(
                    args.verification_output,
                    raw,
                    schema,
                    "PASS",
                    measurement_digest,
                    len(rows),
                    replay_profile,
                    args.profile_receipt,
                )
            print(
                f"Verified frozen v1 receipt against {len(rows)} historical observations; "
                f"current replay profile={replay_profile['artifact_profile']['kind']} "
                f"({replay_profile['import_origin']}); timing custody=published_sha256"
            )
            return
        if schema != SCHEMA:
            raise ValueError("unsupported receipt protocol")
        rows = run()
        verify(receipt, rows)
        if args.verification_output is not None:
            write_verification_receipt(
                args.verification_output,
                raw,
                schema,
                "PASS",
                measurement_digest,
                len(rows),
                replay_profile,
                args.profile_receipt,
            )
        print(
            f"Verified {len(rows)} v2 scripted observations; "
            f"current replay profile={replay_profile['artifact_profile']['kind']} "
            f"({replay_profile['import_origin']}); timing custody={measurement_digest}"
        )
        return
    current = provenance(args.profile_receipt)
    rows = run()
    validate_contracts(rows)
    result = {**report(rows), "provenance": current}
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(
            result, handle, sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        handle.write("\n")
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
