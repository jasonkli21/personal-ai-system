"""Read-only current-source verification and explicit additive lock proposals."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import subprocess
import sys
from datetime import UTC, date, datetime, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIRECTORY = Path(__file__).resolve().parent
if str(SCRIPTS_DIRECTORY) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIRECTORY))
sys.path.insert(0, str(ROOT / "backend/src"))

from historical_pins import (
    HISTORICAL_FIXTURES,
    HISTORICAL_FROZEN_CASES,
    HISTORICAL_MIGRATIONS,
    immutable_history,
)

from personal_ai.evaluation.source_contracts import (
    OFFLINE_BENCHMARK_MANIFEST_FILENAME,
    OFFLINE_BENCHMARK_OPTIONAL_SOURCES,
    OFFLINE_BENCHMARK_SOURCE_CONTRACT,
    OFFLINE_BENCHMARK_SOURCE_GENERATION,
    PLANNING_EVALUATOR_VERSION,
    PLANNING_LOCK_FILENAME,
    PLANNING_LOCK_GENERATION,
    PLANNING_REQUIRED_PATHS,
    PLANNING_SOURCE_CONTRACT,
    _planning_excluded,
    offline_benchmark_source_identity,
    planning_source_digest,
    planning_source_entries,
    source_file_differences,
)

PLANNING_RELATIVE = (
    "backend/src/personal_ai/evaluation/fixtures/context/" + PLANNING_LOCK_FILENAME
)
PLANNING_DIRECTORY = "backend/src/personal_ai/evaluation/fixtures/context"
OFFLINE_BENCHMARK_DIRECTORY = "backend/src/personal_ai/evaluation/fixtures/offline_information_handling"
OFFLINE_BENCHMARK_RELATIVE = f"{OFFLINE_BENCHMARK_DIRECTORY}/{OFFLINE_BENCHMARK_MANIFEST_FILENAME}"
RUNTIME_SCOPE = (
    "strict planning replay only; portable current-source conformance does not compare this runtime fingerprint"
)
PLANNING_LOCK_FIELDS = {
    "baseline_lock_version",
    "baseline_version",
    "configuration_digest",
    "evaluator_version",
    "source_identity_digest",
    "corpus_digest",
    "fixture_dependency_digest",
    "counter_identity",
    "python_runtime",
    "python_implementation",
    "python_abi",
    "platform_runtime",
    "runtime_distribution_count",
    "runtime_dependency_digest",
    "pydantic_runtime",
    "evidence_kind",
    "frozen_at",
    "preserved_corpus",
    "promotion_decision",
    "runtime_profile",
    "source_change_summary",
    "source_revision",
    "source_revision_binding",
    "supersedes",
    "source_contract_version",
    "source_identity_files",
    "runtime_identity_scope",
}
# Every historical byte is attested from the shared immutable-history registry
# so standalone ``source-contract-check`` notices mutations to any pinned
# predecessor, not only the two locks it validates in detail.
_HISTORICAL = immutable_history()
PLANNING_V35_SHA256 = _HISTORICAL[
    f"{PLANNING_DIRECTORY}/planning-baseline-v35.json"
]
PLANNING_V36_SHA256 = _HISTORICAL[
    f"{PLANNING_DIRECTORY}/planning-baseline-v36.json"
]
OFFLINE_GENERATION_9_SHA256 = _HISTORICAL[
    f"{OFFLINE_BENCHMARK_DIRECTORY}/source-manifest-v2-generation-9.json"
]
OFFLINE_GENERATION_10_SHA256 = _HISTORICAL[
    f"{OFFLINE_BENCHMARK_DIRECTORY}/source-manifest-v2-generation-10.json"
]
FROZEN_CASE_SHA256 = {
    Path(path).name: digest for path, digest in HISTORICAL_FROZEN_CASES.items()
}
FROZEN_FIXTURE_SHA256 = dict(HISTORICAL_FIXTURES)
VERSIONED_MIGRATION_SHA256 = dict(HISTORICAL_MIGRATIONS)
PLANNING_SOURCE_CHANGE_SUMMARY = (
    "Bind reviewed strict-free dispatch and usage accounting, subscription receipt binding, "
    "capability-aware inference, and the ordinary conversation routing projection. Preserve the "
    "planning protocol, corpus, runtime fingerprint and non-promotion decision."
)
PLANNING_FROZEN_AT = "2026-12-02T03:30:52Z"
OFFLINE_PREREGISTRATION = (
    "Source generation 19 was preregistered at 2026-12-02T03:30:52Z for the reviewed context, "
    "dispatch, inference and conversation projection changes and the additive longitudinal and "
    "planning candidates. Frozen cases, protocol, scoring and custody are preserved. Earlier "
    "measurements do not validate this generation, and no new measurements or promotion are "
    "claimed."
)
# Deliberately retained so future additive proposals cannot recycle the obsolete
# W0 restoration narrative or freeze date.
LEGACY_PLANNING_SOURCE_CHANGE_SUMMARY = (
    "Restored immutable migration and fixture bytes and hardened source-contract metadata "
    "validation; planning configuration, corpus, fixture dependencies, runtime provenance "
    "and non-promotion are unchanged."
)
LEGACY_PLANNING_FROZEN_AT = "2026-11-06"
# The W0 restoration preregistration must not be recycled for a later source
# generation that binds different changes.
LEGACY_OFFLINE_PREREGISTRATION = (
    "Frozen case bytes and scoring rules remain unchanged. The source generation 11 binds "
    "restored immutable migration and fixture bytes and hardened source-contract metadata; "
    "earlier measurements do not validate this generation; no new measurements are claimed; "
    "synthetic E1 only; non-promotion."
)
UNRESOLVED_SOURCE_CHANGE_SUMMARY = "<REVIEWER_SOURCE_CHANGE_SUMMARY>"
UNRESOLVED_FROZEN_AT = "<REVIEWER_FROZEN_AT>"
UNRESOLVED_PREREGISTRATION = "<REVIEWER_PREREGISTRATION>"
PLANNING_SOURCE_REVISION_BINDING = (
    "Per-file source SHA-256 values and aggregate digest identify current bytes; source_revision "
    "must resolve to a Git ancestor and records the reviewed source-tree anchor."
)
OFFLINE_SOURCE_REVISION_BINDING = (
    "Per-file source SHA-256 values and aggregate hashes identify the bytes; source_revision "
    "must resolve to a Git ancestor and records the reviewed source-tree anchor."
)


_PLANNING_LOCK_PATH = f"{PLANNING_DIRECTORY}/{PLANNING_LOCK_FILENAME}"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify_historical_bytes(root: Path):
    for relative, expected in _HISTORICAL.items():
        path = root / relative
        try:
            actual = _sha256(path)
        except OSError as error:
            raise VerificationError(f"historical evidence {relative}: cannot read bytes: {error}") from None
        if actual != expected:
            raise VerificationError(
                f"historical evidence {relative}: expected SHA-256={expected} current={actual}"
            )


def _read_pinned_json(root: Path, relative: str, expected_sha256: str, label: str) -> dict:
    path = root / relative
    try:
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual != expected_sha256:
            raise VerificationError(
                f"{label}: expected SHA-256={expected_sha256} current={actual} at {path}"
            )
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as error:
        raise VerificationError(f"{label}: cannot read pinned JSON at {path}: {error}") from None
    if not isinstance(value, dict):
        raise VerificationError(f"{label}: expected an object at {path}")
    return value


def _require_ancestor_revision(root: Path, revision: object, label: str):
    if not isinstance(revision, str) or re.fullmatch(r"[0-9a-f]{40}", revision) is None:
        raise VerificationError(f"{label} source_revision must be a full lowercase Git commit SHA")
    try:
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", revision, "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise VerificationError(
            f"{label} source_revision ancestry lookup failed: {error}"
        ) from None
    if result.returncode:
        raise VerificationError(
            f"{label} source_revision is not a verified ancestor of HEAD: {revision}"
        )

def _git_tree(root: Path, revision: str) -> dict[str, tuple[str, str]]:
    """Return committed file paths and (mode, blob id), failing closed on Git errors."""
    try:
        result = subprocess.run(
            ["git", "ls-tree", "-r", "-z", "--full-tree", revision],
            cwd=root,
            capture_output=True,
            check=False,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise VerificationError(f"cannot read source_revision Git tree: {error}") from None
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise VerificationError(f"cannot read source_revision Git tree: {detail}")
    entries = {}
    for record in result.stdout.split(b"\0"):
        if not record:
            continue
        try:
            metadata, raw_path = record.split(b"\t", 1)
            mode, _object_type, oid = metadata.decode("ascii").split(" ")
            path = raw_path.decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            raise VerificationError(
                "source_revision Git tree contains an invalid path record"
            ) from None
        entries[path] = (mode, oid)
    return entries


def _git_blob_hashes(root: Path, entries: dict[str, tuple[str, str]]) -> dict[str, str]:
    """Hash selected committed blobs in one bounded cat-file batch."""
    if not entries:
        return {}
    object_ids = [entries[path][1] for path in sorted(entries)]
    try:
        result = subprocess.run(
            ["git", "cat-file", "--batch"],
            cwd=root,
            input=("\n".join(object_ids) + "\n").encode("ascii"),
            capture_output=True,
            check=False,
            timeout=45,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise VerificationError(f"cannot read source_revision Git blobs: {error}") from None
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise VerificationError(f"cannot read source_revision Git blobs: {detail}")
    payload = result.stdout
    offset = 0
    hashes = {}
    for path, oid in zip(sorted(entries), object_ids, strict=True):
        line_end = payload.find(b"\n", offset)
        if line_end < 0:
            raise VerificationError(f"source_revision Git blob response is truncated at {path}")
        header = payload[offset:line_end].decode("ascii", errors="replace").split()
        offset = line_end + 1
        if len(header) != 3 or header[0] != oid or header[1] != "blob":
            raise VerificationError(f"source_revision Git blob lookup failed for {path}")
        try:
            size = int(header[2])
        except ValueError:
            raise VerificationError(
                f"source_revision Git blob size is invalid for {path}"
            ) from None
        content = payload[offset : offset + size]
        if len(content) != size or payload[offset + size : offset + size + 1] != b"\n":
            raise VerificationError(f"source_revision Git blob response is truncated at {path}")
        hashes[path] = hashlib.sha256(content).hexdigest()
        offset += size + 1
    return hashes


def _planning_tree_selection(tree: dict[str, tuple[str, str]]) -> dict[str, tuple[str, str]]:
    paths = set(PLANNING_REQUIRED_PATHS)
    paths.update(
        path
        for path in tree
        if path.startswith("backend/src/personal_ai/") and not _planning_excluded(path)
    )
    return {path: tree[path] for path in paths if path in tree}


def _package_tree_selection(
    tree: dict[str, tuple[str, str]], package_path: str
) -> dict[str, tuple[str, str]]:
    selected = {}
    prefix = package_path.rstrip("/") + "/"
    for path, entry in tree.items():
        if not path.startswith(prefix):
            continue
        relative = path[len(prefix) :]
        # The owning closure rejects symlinks even outside the file suffix filter.
        if entry[0] not in {"100644", "100755"}:
            selected[relative] = entry
            continue
        if Path(relative).suffix not in {".py", ".json"} or "__pycache__" in Path(relative).parts:
            continue
        if (
            package_path == "backend/src/personal_ai"
            and Path(relative).parent.name == "offline_information_handling"
            and re.fullmatch(
                r"(?:manifest-v[12]|source-manifest-v2-generation-\d+)\.json",
                Path(relative).name,
            )
        ):
            continue
        selected[relative] = entry
    return selected


def _compare_git_source_maps(
    root: Path, revision: str, planning_files: dict[str, str], benchmark_files: dict
) -> list[str]:
    tree = _git_tree(root, revision)
    core_path = "backend/src/personal_ai"
    generated_path = _PLANNING_LOCK_PATH.removeprefix(core_path + "/")
    core_expected = dict(benchmark_files["core_runtime"])
    # The planning lock may be sealed after the source anchor. The planning
    # source map is verified at that same anchor, and the generated
    # artifact must match the bytes committed at HEAD.
    if _PLANNING_LOCK_PATH not in tree and generated_path in core_expected:
        committed = _git_tree(root, "HEAD").get(_PLANNING_LOCK_PATH)
        if committed is None or committed[0] not in {"100644", "100755"}:
            raise VerificationError(f"missing committed generated planning lock {_PLANNING_LOCK_PATH}")
        digest = _git_blob_hashes(root, {_PLANNING_LOCK_PATH: committed})[_PLANNING_LOCK_PATH]
        if digest != core_expected.pop(generated_path):
            raise VerificationError(
                f"generated planning lock {_PLANNING_LOCK_PATH} does not match its committed seal bytes"
            )

    selections = [
        ("planning", planning_files, _planning_tree_selection(tree)),
        ("offline core_runtime", core_expected, _package_tree_selection(tree, core_path)),
    ]
    for package, path in OFFLINE_BENCHMARK_OPTIONAL_SOURCES.items():
        selections.append(
            (f"offline {package}", benchmark_files[package], _package_tree_selection(tree, path))
        )

    errors = []
    for label, expected, selected in selections:
        for path, (mode, _) in sorted(selected.items()):
            if mode not in {"100644", "100755"}:
                raise VerificationError(f"{label} source_revision {revision} unsupported file mode: {path}")
        actual = _git_blob_hashes(root, selected)
        errors.extend(
            f"{label} source_revision {revision} {item}"
            for item in source_file_differences(expected, actual)
        )
    return errors


class VerificationError(ValueError):
    pass


def _read_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_bytes())
    except (OSError, json.JSONDecodeError) as error:
        raise VerificationError(f"{label}: cannot read valid JSON at {path}: {error}") from None
    if not isinstance(value, dict):
        raise VerificationError(f"{label}: expected an object at {path}")
    return value


def _git_revision(root: Path) -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=False
    )
    if result.returncode:
        raise VerificationError(f"cannot identify source revision: {result.stderr.strip()}")
    return result.stdout.strip()


def _changed_paths(root: Path) -> set[str]:
    tracked = subprocess.run(
        ["git", "diff", "--name-only", "HEAD", "--"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if tracked.returncode or untracked.returncode:
        raise VerificationError("cannot inspect checkout status for current-source verification")
    return set(tracked.stdout.splitlines()) | set(untracked.stdout.splitlines())


def _verify_clean_identity_files(root: Path, planning_files: dict[str, str], benchmark_files: dict):
    bound = set(planning_files) | {
        PLANNING_RELATIVE,
        OFFLINE_BENCHMARK_RELATIVE,
        f"{OFFLINE_BENCHMARK_DIRECTORY}/source-manifest-v2-generation-{OFFLINE_BENCHMARK_SOURCE_GENERATION - 1}.json",
    }
    bound.update(f"backend/src/personal_ai/{path}" for path in benchmark_files["core_runtime"])
    for key, package_path in OFFLINE_BENCHMARK_OPTIONAL_SOURCES.items():
        bound.update(f"{package_path}/{path}" for path in benchmark_files[key])
    dirty = sorted(bound & _changed_paths(root))
    if dirty:
        preview = ", ".join(dirty[:8])
        suffix = f" (and {len(dirty) - 8} more)" if len(dirty) > 8 else ""
        raise VerificationError(
            "bound source or active lock is modified in the checkout; commit the reviewed "
            f"identity first, then rerun: {preview}{suffix}"
        )


def _validate_planning(root: Path) -> tuple[dict, dict[str, str], list[str]]:
    path = root / PLANNING_RELATIVE
    lock = _read_json(path, "planning lock")
    previous_relative = (
        f"{PLANNING_DIRECTORY}/planning-baseline-v{PLANNING_LOCK_GENERATION - 1}.json"
    )
    previous = _read_pinned_json(
        root,
        previous_relative,
        _HISTORICAL[previous_relative],
        "previous planning lock",
    )
    if set(lock) != PLANNING_LOCK_FIELDS:
        raise VerificationError(
            "planning lock field set mismatch: "
            f"unexpected={sorted(set(lock) - PLANNING_LOCK_FIELDS)} "
            f"missing={sorted(PLANNING_LOCK_FIELDS - set(lock))}"
        )
    if lock.get("supersedes") != previous.get("baseline_lock_version"):
        raise VerificationError("planning lock supersedes does not identify the pinned predecessor")
    if lock.get("counter_identity") != previous.get("counter_identity"):
        raise VerificationError(
            "planning lock counter_identity changed without a versioned metric migration"
        )
    required = {
        "baseline_lock_version": f"planning-baseline-lock-v{PLANNING_LOCK_GENERATION}",
        "source_contract_version": PLANNING_SOURCE_CONTRACT,
        "evaluator_version": PLANNING_EVALUATOR_VERSION,
        "runtime_identity_scope": RUNTIME_SCOPE,
        "source_revision_binding": PLANNING_SOURCE_REVISION_BINDING,
        "source_change_summary": PLANNING_SOURCE_CHANGE_SUMMARY,
        "frozen_at": PLANNING_FROZEN_AT,
    }
    for key, expected in required.items():
        if lock.get(key) != expected:
            raise VerificationError(
                f"planning lock {key}: expected={expected!r}, current={lock.get(key)!r}; "
                "use an additive reviewed lock proposal"
            )
    expected_files = lock.get("source_identity_files")
    if not isinstance(expected_files, dict) or not all(
        isinstance(key, str)
        and isinstance(value, str)
        and re.fullmatch(r"[0-9a-f]{64}", value) is not None
        for key, value in expected_files.items()
    ):
        raise VerificationError("planning lock source_identity_files is missing or malformed")
    if not isinstance(lock.get("source_identity_digest"), str) or re.fullmatch(
        r"[0-9a-f]{64}", lock["source_identity_digest"]
    ) is None:
        raise VerificationError("planning lock source_identity_digest is malformed")
    current_files = planning_source_entries(root)
    differences = source_file_differences(expected_files, current_files)
    expected_digest = lock.get("source_identity_digest")
    current_digest = planning_source_digest(current_files, PLANNING_EVALUATOR_VERSION)
    if expected_digest != current_digest:
        differences.insert(
            0,
            f"planning source_identity_digest: expected={expected_digest} current={current_digest}",
        )
    invariant_fields = {
        "baseline_version",
        "configuration_digest",
        "corpus_digest",
        "fixture_dependency_digest",
        "counter_identity",
        "evaluator_version",
        "python_runtime",
        "python_implementation",
        "python_abi",
        "platform_runtime",
        "runtime_distribution_count",
        "runtime_dependency_digest",
        "pydantic_runtime",
        "evidence_kind",
        "preserved_corpus",
        "promotion_decision",
        "runtime_profile",
        "runtime_identity_scope",
    }
    for key in sorted(invariant_fields):
        if lock.get(key) != previous.get(key):
            raise VerificationError(f"planning lock {key} changed from the pinned predecessor")
    if not str(lock.get("promotion_decision", "")).startswith("non_promotion"):
        raise VerificationError("planning lock promotion_decision must remain non-promotion")
    try:
        from personal_ai.evaluation.context_planner import FIXTURE_PATH
        from personal_ai.evaluation.planning import baseline_planner

        measured_inputs = {
            "configuration_digest": baseline_planner().configuration_digest,
            "corpus_digest": hashlib.sha256(
                (root / "backend/src/personal_ai/evaluation/fixtures/context/planning-heldout-v2.json").read_bytes()
            ).hexdigest(),
            "fixture_dependency_digest": hashlib.sha256(FIXTURE_PATH.read_bytes()).hexdigest(),
        }
    except (ImportError, OSError, AttributeError) as error:
        raise VerificationError(f"planning measured inputs could not be recomputed: {error}") from None
    for key, actual in measured_inputs.items():
        if lock.get(key) != actual:
            raise VerificationError(
                f"planning lock {key} does not match current measured input: "
                f"expected={actual} current={lock.get(key)}"
            )
    return lock, current_files, differences


def _validate_offline_benchmark(root: Path) -> tuple[dict, dict[str, dict[str, str]], list[str]]:
    path = root / OFFLINE_BENCHMARK_RELATIVE
    manifest = _read_json(path, "offline information handling manifest")
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 3:
        raise VerificationError(
            "offline information handling manifest schema_version: expected=3 "
            f"current={manifest.get('schema_version')!r}"
        )
    expected_fields = {
        "suite",
        "hashes",
        "preregistration",
        "frozen_before_measurement",
        "schema_version",
        "source_contract_version",
        "source_generation",
        "supersedes",
        "source_revision",
        "source_revision_binding",
        "changed_protocols",
        "source_files",
        "legacy_corpus_identity",
    }
    if set(manifest) != expected_fields:
        raise VerificationError(
            f"offline information handling manifest field set mismatch: unexpected={sorted(set(manifest) - expected_fields)} "
            f"missing={sorted(expected_fields - set(manifest))}"
        )
    active_fields = {
        "source_contract_version": OFFLINE_BENCHMARK_SOURCE_CONTRACT,
        "source_generation": OFFLINE_BENCHMARK_SOURCE_GENERATION,
        "supersedes": f"source-manifest-v2-generation-{OFFLINE_BENCHMARK_SOURCE_GENERATION - 1}",
        "frozen_before_measurement": True,
        "suite": "offline-information-handling-v2",
    }
    for key, expected in active_fields.items():
        if manifest.get(key) != expected:
            raise VerificationError(
                f"offline benchmark manifest {key}: expected={expected!r} current={manifest.get(key)!r}"
            )
    if manifest.get("preregistration") != OFFLINE_PREREGISTRATION:
        raise VerificationError(
            "offline benchmark preregistration must preserve frozen evidence and non-promotion"
        )
    if manifest.get("source_revision_binding") != OFFLINE_SOURCE_REVISION_BINDING:
        raise VerificationError("offline benchmark source_revision_binding is invalid")
    current_hashes, current_files = offline_benchmark_source_identity(root)
    expected_hashes = manifest.get("hashes")
    if not isinstance(expected_hashes, dict) or set(expected_hashes) != set(current_hashes):
        raise VerificationError("offline information handling manifest hash keys are malformed")
    differences = []
    for key in sorted(expected_hashes.keys() | current_hashes.keys()):
        before, after = expected_hashes.get(key), current_hashes.get(key)
        if before != after:
            differences.append(f"offline information handling hash {key}: expected={before} current={after}")
    expected_files = manifest.get("source_files")
    if not isinstance(expected_files, dict) or set(expected_files) != set(current_files):
        raise VerificationError("offline information handling manifest source_files field is malformed")
    for package in sorted(expected_files.keys() | current_files.keys()):
        before = expected_files.get(package)
        after = current_files.get(package)
        if not isinstance(before, dict) or after is None:
            differences.append(
                f"offline information handling source file map {package}: expected a file map, current={type(after).__name__}"
            )
            continue
        differences.extend(
            f"offline information handling {package} {item}"
            for item in source_file_differences(before, after, limit=12)
        )
    previous_relative = (
        f"{OFFLINE_BENCHMARK_DIRECTORY}/source-manifest-v2-generation-"
        f"{OFFLINE_BENCHMARK_SOURCE_GENERATION - 1}.json"
    )
    previous = _read_pinned_json(
        root,
        previous_relative,
        _HISTORICAL[previous_relative],
        "previous offline information handling manifest",
    )
    cases = _read_json(
        root / "backend/src/personal_ai/evaluation/fixtures/offline_information_handling/cases-v2.json",
        "frozen cases",
    )
    expected_legacy_identity = {key: cases.get(key) for key in ("suite", "rubric")}
    if manifest.get("legacy_corpus_identity") != expected_legacy_identity:
        differences.append(
            "offline benchmark legacy_corpus_identity does not match frozen case bytes"
        )
    changed_hashes = sorted(
        key for key in current_hashes if previous.get("hashes", {}).get(key) != current_hashes[key]
    )
    if manifest.get("changed_protocols") != changed_hashes:
        differences.append(
            "offline information handling changed_protocols: "
            f"expected={manifest.get('changed_protocols')} current={changed_hashes}"
        )
    if current_hashes.get("cases") != previous.get("hashes", {}).get("cases"):
        differences.append("offline information handling cases changed from the previous source generation")
    return manifest, current_files, differences


def check(root: Path = ROOT) -> list[str]:
    _verify_historical_bytes(root)
    planning_lock, planning_files, planning_errors = _validate_planning(root)
    benchmark_manifest, benchmark_files, benchmark_errors = _validate_offline_benchmark(root)
    if planning_lock.get("source_revision") != benchmark_manifest.get("source_revision"):
        planning_errors.append(
            "source revision anchors disagree: "
            f"planning={planning_lock.get('source_revision')} offline benchmark={benchmark_manifest.get('source_revision')}"
        )
    _require_ancestor_revision(root, planning_lock.get("source_revision"), "planning lock")
    _require_ancestor_revision(root, benchmark_manifest.get("source_revision"), "offline benchmark")
    revision = planning_lock.get("source_revision")
    _verify_clean_identity_files(root, planning_files, benchmark_files)
    errors = _compare_git_source_maps(root, revision, planning_files, benchmark_files)
    return planning_errors + benchmark_errors + errors


def _next_free_path(root: Path, directory: str, stem: str, start: int) -> tuple[int, Path]:
    generation = start
    while True:
        path = root / directory / f"{stem}{generation}.json"
        if not path.exists():
            return generation, path
        generation += 1


def _write_proposal(previous_path: Path, target_path: Path, candidate: dict, output: Path | None):
    before = previous_path.read_text().splitlines(keepends=True)
    after = (json.dumps(candidate, indent=2, sort_keys=False) + "\n").splitlines(keepends=True)
    diff = "".join(
        difflib.unified_diff(
            before,
            after,
            fromfile=str(previous_path),
            tofile=str(target_path),
        )
    )
    if output is None:
        print(f"PROPOSAL only; no file written: {target_path.relative_to(ROOT)}")
        print(diff, end="")
        return
    if output.resolve() != target_path.resolve():
        raise VerificationError(f"proposal output must be the next versioned path: {target_path}")
    try:
        with target_path.open("x", encoding="utf-8") as stream:
            json.dump(candidate, stream, indent=2)
            stream.write("\n")
    except FileExistsError:
        raise VerificationError(f"refusing to overwrite existing versioned lock: {target_path}") from None
    print(f"WROTE additive proposal: {target_path.relative_to(ROOT)}")
    print("Review this complete diff before accepting it:")
    print(diff, end="")


def _freeze_timestamp(value: str) -> tuple[datetime, bool]:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return datetime.combine(date.fromisoformat(value), time.min, UTC), False
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", value):
        return datetime.fromisoformat(value), True
    raise ValueError("invalid freeze time")


def _require_newer_freeze(root: Path, previous_file: Path, previous_value: str, proposed_value: str):
    try:
        proposed, proposed_has_time = _freeze_timestamp(proposed_value)
        previous, previous_has_time = _freeze_timestamp(previous_value)
        legacy, _ = _freeze_timestamp(LEGACY_PLANNING_FROZEN_AT)
    except (TypeError, ValueError):
        raise VerificationError(
            "planning proposal frozen_at must be a valid YYYY-MM-DD date or UTC timestamp"
        ) from None
    if proposed.date() == previous.date() and proposed_has_time and not previous_has_time:
        # Historical date-only locks predate the timestamp format. Use the
        # committed predecessor file as a lower bound for a same-day successor.
        committed_at = subprocess.check_output(
            ["git", "log", "-1", "--format=%ct", "--", previous_file.relative_to(root).as_posix()],
            cwd=root,
            text=True,
        ).strip()
        if not committed_at.isdigit():
            raise VerificationError("same-day planning proposal requires a committed predecessor")
        previous = max(previous, datetime.fromtimestamp(int(committed_at), UTC))
    if proposed <= max(previous, legacy):
        raise VerificationError(
            "planning proposal frozen_at must advance beyond the previous or legacy W0 freeze date"
        )


def propose_planning(
    root: Path,
    output: Path | None = None,
    *,
    source_change_summary: str | None = None,
    frozen_at: str | None = None,
):
    generation, target = _next_free_path(
        root, PLANNING_DIRECTORY, "planning-baseline-v", PLANNING_LOCK_GENERATION
    )
    previous = root / PLANNING_DIRECTORY / f"planning-baseline-v{generation - 1}.json"
    base = _read_json(previous, "previous planning lock")
    if output is not None and (not source_change_summary or not frozen_at):
        raise VerificationError(
            "writing a planning proposal requires explicit reviewer --source-change-summary "
            "and --frozen-at values"
        )
    if source_change_summary is not None and not source_change_summary.strip():
        raise VerificationError("planning proposal source_change_summary must not be blank")
    if source_change_summary is not None and (
        source_change_summary in {base.get("source_change_summary"), LEGACY_PLANNING_SOURCE_CHANGE_SUMMARY}
    ):
        raise VerificationError(
            "planning proposal source_change_summary is stale; describe the actual reviewed change"
        )
    if frozen_at is not None:
        _require_newer_freeze(root, previous, base["frozen_at"], frozen_at)
    files = planning_source_entries(root)
    revision = _git_revision(root)
    candidate = {
        **base,
        "baseline_lock_version": f"planning-baseline-lock-v{generation}",
        "source_contract_version": PLANNING_SOURCE_CONTRACT,
        "source_identity_files": files,
        "source_identity_digest": planning_source_digest(files, PLANNING_EVALUATOR_VERSION),
        "source_revision": revision,
        "source_revision_binding": PLANNING_SOURCE_REVISION_BINDING,
        "source_change_summary": source_change_summary or UNRESOLVED_SOURCE_CHANGE_SUMMARY,
        "runtime_identity_scope": RUNTIME_SCOPE,
        "supersedes": base["baseline_lock_version"],
        "frozen_at": frozen_at or UNRESOLVED_FROZEN_AT,
    }
    if output is None:
        _write_proposal(previous, target, candidate, None)
    else:
        _write_proposal(previous, target, candidate, output)


def propose_offline_benchmark(
    root: Path,
    output: Path | None = None,
    *,
    preregistration: str | None = None,
):
    generation, target = _next_free_path(
        root, OFFLINE_BENCHMARK_DIRECTORY, "source-manifest-v2-generation-", OFFLINE_BENCHMARK_SOURCE_GENERATION
    )
    previous_path = root / OFFLINE_BENCHMARK_DIRECTORY / f"source-manifest-v2-generation-{generation - 1}.json"
    previous = _read_json(previous_path, "previous offline information handling manifest")
    if output is not None and not preregistration:
        raise VerificationError(
            "writing an offline benchmark proposal requires an explicit reviewer "
            "--preregistration value"
        )
    if preregistration is not None and not preregistration.strip():
        raise VerificationError("offline benchmark proposal preregistration must not be blank")
    if preregistration is not None and preregistration in {
        previous.get("preregistration"),
        LEGACY_OFFLINE_PREREGISTRATION,
    }:
        raise VerificationError(
            "offline benchmark proposal preregistration is stale or recycles the W0 "
            "restoration narrative; state the reviewed change for this generation"
        )
    hashes, files = offline_benchmark_source_identity(root)
    changed = sorted(
        key for key in hashes if previous.get("hashes", {}).get(key) != hashes[key]
    )
    candidate = {
        "frozen_before_measurement": True,
        "hashes": hashes,
        "preregistration": preregistration or UNRESOLVED_PREREGISTRATION,
        "schema_version": 3,
        "source_contract_version": OFFLINE_BENCHMARK_SOURCE_CONTRACT,
        "source_generation": generation,
        "supersedes": f"source-manifest-v2-generation-{generation - 1}",
        "source_revision": _git_revision(root),
        "source_revision_binding": OFFLINE_SOURCE_REVISION_BINDING,
        "changed_protocols": changed,
        "source_files": files,
        "legacy_corpus_identity": {
            key: value
            for key, value in _read_json(
                root / "backend/src/personal_ai/evaluation/fixtures/offline_information_handling/cases-v2.json",
                "frozen cases",
            ).items()
            if key in {"suite", "rubric"}
        },
        "suite": "offline-information-handling-v2",
    }
    if output is None:
        _write_proposal(previous_path, target, candidate, None)
    else:
        _write_proposal(previous_path, target, candidate, output)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="verify active identities read-only")
    mode.add_argument("--propose-planning", action="store_true", help="propose the next planning lock")
    mode.add_argument("--propose-offline-benchmark", action="store_true", help="propose the next offline benchmark source manifest")
    parser.add_argument("--output", type=Path, help="write a new versioned proposal; refuses overwrite")
    parser.add_argument(
        "--source-change-summary",
        help="reviewer-provided planning change summary; required when writing",
    )
    parser.add_argument(
        "--frozen-at",
        help="reviewer-provided planning freeze date; required when writing",
    )
    parser.add_argument(
        "--preregistration",
        help="reviewer-provided offline benchmark preregistration; required when writing",
    )
    args = parser.parse_args(argv)
    if args.output and not (args.propose_planning or args.propose_offline_benchmark):
        parser.error("--output is valid only with an explicit proposal command")
    if args.propose_planning and args.preregistration:
        parser.error("--preregistration is valid only with --propose-offline-benchmark")
    if args.propose_offline_benchmark and (args.source_change_summary or args.frozen_at):
        parser.error("--source-change-summary/--frozen-at are valid only with --propose-planning")
    try:
        if args.propose_planning:
            propose_planning(
                ROOT,
                args.output,
                source_change_summary=args.source_change_summary,
                frozen_at=args.frozen_at,
            )
            return 0
        if args.propose_offline_benchmark:
            propose_offline_benchmark(ROOT, args.output, preregistration=args.preregistration)
            return 0
        if not args.check:
            parser.error("choose --check, --propose-planning, or --propose-offline-benchmark")
        errors = check(ROOT)
        if errors:
            for error in errors:
                print(f"FAIL: {error}", file=sys.stderr)
            print("Current-source identities do not match; inspect the paths, then propose a new version.", file=sys.stderr)
            return 1
    except VerificationError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"FAIL: source contract verification could not complete ({type(error).__name__}): {error}", file=sys.stderr)
        return 1
    print(
        "PORTABLE_SOURCE=PASS "
        f"planning={PLANNING_LOCK_FILENAME} offline_benchmark={OFFLINE_BENCHMARK_MANIFEST_FILENAME}; "
        "STRICT_HISTORICAL_RUNTIME_REPLAY=NOT_RUN; INSTALLED_NATIVE_CAPABILITY=NOT_RUN"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
