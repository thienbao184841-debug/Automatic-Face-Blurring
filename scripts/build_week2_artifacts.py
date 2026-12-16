"""Build Week 2 AWS Lambda deployment artifacts (offline, Windows/Linux compatible).

Produces:
- build/pillow-layer.zip     : Pillow wheel for AWS Lambda Linux x86_64 (Python 3.12) under `python/`
- build/image-processor.zip  : Source files from `src/image_processor/*.py` at archive root
- build/artifacts_manifest.json : File sizes and SHA-256 hashes for deterministic S3 uploads
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = REPO_ROOT / "build"
SRC_IMAGE_PROCESSOR_DIR = REPO_ROOT / "src" / "image_processor"

PILLOW_SPEC = "pillow==11.1.0"
TARGET_PYTHON_VERSION = "3.12"
TARGET_PLATFORM = "manylinux2014_x86_64"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_file_to_zip(zf: zipfile.ZipFile, src_path: Path, arcname: str) -> None:
    """Write a file into ZipFile with Linux-friendly forward slashes and read/exec permissions."""
    arcname_posix = arcname.replace("\\", "/")
    info = zipfile.ZipInfo(arcname_posix)
    info.date_time = (2026, 1, 1, 0, 0, 0)  # deterministic timestamp for reproducible SHA-256
    info.compress_type = zipfile.ZIP_DEFLATED
    # Shared libraries (.so and versioned .so.*) get 0755; normal Python/text files get 0644
    mode = 0o755 if ".so" in src_path.suffixes else 0o644
    info.external_attr = (0o100000 | mode) << 16
    zf.writestr(info, src_path.read_bytes())


def build_pillow_layer(out_zip: Path) -> dict:
    """Download Linux x86_64 Python 3.12 Pillow wheel and zip it under `python/`."""
    with tempfile.TemporaryDirectory(prefix="pillow_layer_") as tmp_str:
        tmp_dir = Path(tmp_str)
        python_dir = tmp_dir / "python"
        python_dir.mkdir(parents=True, exist_ok=True)

        cmd = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--platform",
            TARGET_PLATFORM,
            "--implementation",
            "cp",
            "--python-version",
            TARGET_PYTHON_VERSION,
            "--only-binary=:all:",
            "--no-deps",
            "--upgrade",
            "--no-compile",
            "--target",
            str(python_dir),
            PILLOW_SPEC,
        ]
        print(f"[build] Installing {PILLOW_SPEC} for Lambda Linux x86_64 (Python {TARGET_PYTHON_VERSION})...")
        subprocess.run(cmd, check=True)

        # Remove bytecode caches or bin folders if any
        for junk in python_dir.rglob("__pycache__"):
            shutil.rmtree(junk, ignore_errors=True)

        files = sorted(p for p in python_dir.rglob("*") if p.is_file())
        if not files:
            raise RuntimeError("No files installed into Pillow layer staging directory!")

        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for file_path in files:
                rel = file_path.relative_to(tmp_dir)
                _write_file_to_zip(zf, file_path, str(rel))

    # Verify required Linux Python 3.12 Pillow layout inside the zip
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = zf.namelist()
        has_pil_init = "python/PIL/__init__.py" in names
        has_cp312_so = any(
            n.startswith("python/PIL/_imaging") and "cpython-312" in n and n.endswith(".so")
            for n in names
        )
        if not has_pil_init or not has_cp312_so:
            raise RuntimeError(
                f"Invalid pillow-layer.zip structure! has_pil_init={has_pil_init}, has_cp312_so={has_cp312_so}"
            )

    sha = _sha256_file(out_zip)
    size_kb = round(out_zip.stat().st_size / 1024.0, 2)
    print(f"[build] Created {out_zip.relative_to(REPO_ROOT)} ({size_kb} KB, {len(names)} files, sha256={sha[:12]})")
    return {"file": out_zip.name, "size_bytes": out_zip.stat().st_size, "sha256": sha, "entries": len(names)}


def build_image_processor_zip(out_zip: Path) -> dict:
    """Package `src/image_processor/*.py` at archive root for Lambda `handler.lambda_handler`."""
    py_files = sorted(SRC_IMAGE_PROCESSOR_DIR.glob("*.py"))
    if not py_files:
        raise RuntimeError(f"No Python files found in {SRC_IMAGE_PROCESSOR_DIR}")

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in py_files:
            _write_file_to_zip(zf, file_path, file_path.name)

    with zipfile.ZipFile(out_zip, "r") as zf:
        names = zf.namelist()
        if "handler.py" not in names or "blur_utils.py" not in names:
            raise RuntimeError(f"Missing handler.py or blur_utils.py in {out_zip}: {names}")

    sha = _sha256_file(out_zip)
    size_kb = round(out_zip.stat().st_size / 1024.0, 2)
    print(f"[build] Created {out_zip.relative_to(REPO_ROOT)} ({size_kb} KB, {len(names)} files, sha256={sha[:12]})")
    return {"file": out_zip.name, "size_bytes": out_zip.stat().st_size, "sha256": sha, "entries": len(names)}


def main() -> None:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    layer_zip = BUILD_DIR / "pillow-layer.zip"
    code_zip = BUILD_DIR / "image-processor.zip"

    manifest = {
        "python_version": TARGET_PYTHON_VERSION,
        "platform": TARGET_PLATFORM,
        "pillow_spec": PILLOW_SPEC,
        "pillow_layer": build_pillow_layer(layer_zip),
        "image_processor": build_image_processor_zip(code_zip),
    }

    manifest_path = BUILD_DIR / "artifacts_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[build] Wrote manifest: {manifest_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
