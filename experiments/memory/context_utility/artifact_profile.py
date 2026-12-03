"""Record a separately measured installed wheel and dependency profile."""

import argparse
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse

BASELINE_MODULES = (
    "context/assembler.py",
    "context/authorization.py",
    "context/builder.py",
    "memory/dependencies.py",
    "memory/knowledge_service.py",
    "memory/services.py",
    "services/chat/service.py",
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def installed_wheel_sha256(wheel):
    distribution = importlib.metadata.distribution("personal-ai-backend")
    raw = distribution.read_text("direct_url.json")
    if raw is None:
        raise ValueError("installed distribution has no PEP 610 archive record")
    direct_url = json.loads(raw)
    parsed_url = urlparse(direct_url.get("url", ""))
    installed_archive = Path(unquote(parsed_url.path)).resolve()
    if parsed_url.scheme != "file" or installed_archive != wheel.resolve():
        raise ValueError("installed distribution does not point to the supplied wheel")
    archive = direct_url.get("archive_info", {})
    hashes = archive.get("hashes", {}) if isinstance(archive, dict) else {}
    value = hashes.get("sha256") if isinstance(hashes, dict) else None
    if value is None and isinstance(archive, dict) and isinstance(archive.get("hash"), str):
        algorithm, separator, legacy_value = archive["hash"].partition("=")
        if separator and algorithm == "sha256":
            value = legacy_value
    wheel_sha256 = sha256(wheel)
    if value is not None and value != wheel_sha256:
        raise ValueError("installed distribution archive hash differs from the supplied wheel")
    with zipfile.ZipFile(wheel) as installed_source:
        for member in installed_source.namelist():
            if member.endswith(".dist-info/RECORD"):
                continue
            installed_file = Path(distribution.locate_file(member))
            if (
                not installed_file.is_file()
                or installed_file.read_bytes() != installed_source.read(member)
            ):
                raise ValueError(f"installed wheel member differs: {member}")
    return wheel_sha256


def rebuild_wheel_from_sdist(sdist):
    with tempfile.TemporaryDirectory(prefix="context-utility-sdist-") as directory:
        source_root = Path(directory)
        output_dir = source_root / "wheelhouse"
        with tarfile.open(sdist, "r:*") as archive:
            archive.extractall(source_root, filter="data")
        projects = [path for path in source_root.iterdir() if (path / "pyproject.toml").is_file()]
        if len(projects) != 1:
            raise ValueError("sdist must contain exactly one project root")
        output_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "uv",
                "build",
                "--wheel",
                "--no-build-isolation",
                "--python",
                sys.executable,
                "--out-dir",
                str(output_dir),
            ],
            cwd=projects[0],
            check=True,
        )
        wheels = tuple(output_dir.glob("*.whl"))
        if len(wheels) != 1:
            raise ValueError("sdist build must produce exactly one wheel")
        return sha256(wheels[0])


def record(profile, wheel, sdist, output):
    import personal_ai

    package = Path(personal_ai.__file__).resolve()
    if "site-packages" not in package.parts:
        raise ValueError("artifact profile requires an installed core package")
    root = Path(__file__).resolve().parents[3]
    wheel = wheel.resolve()
    if profile == "direct-wheel":
        if sdist is not None:
            raise ValueError("direct-wheel profile does not accept an sdist")
    else:
        if sdist is None:
            raise ValueError("sdist-rebuilt-wheel profile requires its source archive")
        rebuilt_sha256 = rebuild_wheel_from_sdist(sdist.resolve())
        if rebuilt_sha256 != sha256(wheel):
            raise ValueError("installed wheel does not match the sdist rebuild")

    wheel_sha256 = sha256(wheel)
    installed_sha256 = installed_wheel_sha256(wheel)
    if installed_sha256 != wheel_sha256:
        raise ValueError("installed PEP 610 wheel digest differs from the supplied archive")
    profile_receipt = {
        "schema": "memory-context-artifact-profile-v1",
        "profile": profile,
        "wheel_sha256": wheel_sha256,
        "sdist_sha256": sha256(sdist.resolve()) if sdist is not None else None,
        "installed_wheel_sha256": installed_sha256,
        "dependency_lock_sha256": sha256(root / "backend/uv.lock"),
        "resolved_module_origin": "installed:site-packages/personal_ai",
        "baseline_source_sha256": {
            relative: hashlib.sha256((package.parent / relative).read_bytes()).hexdigest()
            for relative in BASELINE_MODULES
        },
        "python": platform.python_version(),
    }
    with output.open("x", encoding="utf-8") as handle:
        json.dump(profile_receipt, handle, sort_keys=True, separators=(",", ":"))
        handle.write("\n")
    return profile_receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("direct-wheel", "sdist-rebuilt-wheel"), required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--sdist", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = record(args.profile, args.wheel, args.sdist, args.output)
    print(json.dumps(receipt, sort_keys=True))


if __name__ == "__main__":
    main()
