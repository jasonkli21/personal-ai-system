"""Run the historical adaptive experiment or the sealed development controls."""

import json
import os
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVISION = "992118dd43cf7225541b1eb9866374a79fa6ec58"

CONFORMANCE_SEALS = (
    "dc525f49295aade18e58c243ec60519b1a371c6d9b7ed89640a1a81f612ad0f1",
    "103e2973aefc05d59df78acb3b779cdd602ad86c9eead963c12e141841c10bf5",
    "5f5ecb2152016509353999c2ed5cc080d5b20477a2d7c83b67908f774a641398",
    "464d4af4dfd5cd95afc4dc9535d18b92985ac0caafe74ec3f7429852afb77a71",
    "fb25b1d8fd968ee852b404643bbbd27e99a0c482a3a234f0f365bf594a59c217",
)


def validate_conformance(root=ROOT, seals=CONFORMANCE_SEALS):
    for generation, expected in enumerate(seals, 1):
        path = root / f"backend/evaluation/adaptive-development-conformance-v{generation}.json"
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError("adaptive_conformance_manifest_changed")
        manifest = json.loads(raw)
        if generation > 1 and manifest.get("supersedes_sha256") != seals[generation - 2]:
            raise ValueError("adaptive_conformance_migration_invalid")
        if generation == len(seals) - 1:
            predecessor = manifest
    if (
        manifest.get("version") != f"adaptive-development-source-identity-v{generation}"
        or set(manifest["sources"]) != set(predecessor["sources"])
        or any(manifest[key] != predecessor[key] for key in ("protocol", "custody", "promotion"))
    ):
        raise ValueError("adaptive_conformance_migration_invalid")
    if any(
        sha256((root / path).read_bytes()).hexdigest() != expected
        for path, expected in manifest["sources"].items()
    ):
        raise ValueError("adaptive_conformance_source_changed")
    return manifest


def conformance():
    manifest = validate_conformance()
    print(
        json.dumps(
            {
                "protocol": manifest["protocol"],
                "custody": manifest["custody"],
                "promotion": manifest["promotion"],
                "source_seal_sha256": CONFORMANCE_SEALS[-1],
            },
            sort_keys=True,
        ),
        flush=True,
    )
    os.chdir(ROOT)
    os.execv(
        sys.executable,
        [
            sys.executable,
            "-B",
            "backend/scripts/offline_test_runner.py",
            "-q",
            "backend/tests/test_reasoning_adaptive.py",
        ],
    )


def main():
    with tempfile.TemporaryDirectory(prefix="adaptive-history-") as tmp:
        with subprocess.Popen(
            ["git", "archive", REVISION],
            cwd=ROOT,
            stdout=subprocess.PIPE,
        ) as archive:
            subprocess.run(["tar", "-x", "-C", tmp], stdin=archive.stdout, check=True)
            if archive.wait() != 0:
                raise RuntimeError("historical_adaptive_revision_unavailable")
        env = {**os.environ, "PYTHONPATH": str(Path(tmp) / "backend/src")}
        subprocess.run(
            [
                sys.executable,
                "-B",
                "backend/scripts/offline_test_runner.py",
                "-qs",
                "backend/tests/test_reasoning_adaptive.py",
                "-k",
                "sealed_evaluation",
            ],
            cwd=tmp,
            env=env,
            check=True,
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["--conformance"]:
        conformance()
    else:
        main()
