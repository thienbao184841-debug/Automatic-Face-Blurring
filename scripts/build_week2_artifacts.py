"""Build AWS Lambda deployment artifacts (Week 2 Image/Video + Week 3 Orchestration/API).

Produces under `build/`:
- pillow-layer.zip        : Pillow wheel for AWS Lambda Linux x86_64 (Python 3.12) under `python/`
- ffmpeg-layer.zip        : Static Linux amd64 FFmpeg binary under `bin/ffmpeg` (mode 0755)
- image-processor.zip     : `src/image_processor/*.py` at archive root
- video-processor.zip     : `src/video_processor/handler.py` + reused `blur_utils.py` at root
- trigger.zip             : `src/trigger/*.py` at archive root (S3 Event -> Step Functions)
- router.zip              : `src/router/*.py` at archive root (Validate/Route + RecordFailure)
- api-viewer.zip          : `src/api_viewer/*.py` at archive root (Presigned URL API)
- artifacts_manifest.json : File sizes and SHA-256 hashes for deterministic S3 uploads
"""

from __future__ import annotations

import hashlib
import json
import lzma
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = REPO_ROOT / "build"
CACHE_DIR = BUILD_DIR / "cache"
SRC_IMAGE_PROCESSOR_DIR = REPO_ROOT / "src" / "image_processor"
SRC_VIDEO_PROCESSOR_DIR = REPO_ROOT / "src" / "video_processor"
SRC_TRIGGER_DIR = REPO_ROOT / "src" / "trigger"
SRC_ROUTER_DIR = REPO_ROOT / "src" / "router"
SRC_API_VIEWER_DIR = REPO_ROOT / "src" / "api_viewer"

PILLOW_SPEC = "pillow==11.1.0"
TARGET_PYTHON_VERSION = "3.12"
TARGET_PLATFORM = "manylinux2014_x86_64"

FFMPEG_STATIC_URLS = [
    "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz",
    "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz",
]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_file_to_zip(
    zf: zipfile.ZipFile,
    src_path: Path,
    arcname: str,
    executable: bool | None = None,
) -> None:
    """Write a file into ZipFile with Linux-friendly forward slashes and Unix permissions."""
    arcname_posix = arcname.replace("\\", "/")
    info = zipfile.ZipInfo(arcname_posix)
    info.date_time = (2026, 1, 1, 0, 0, 0)  # deterministic timestamp for reproducible SHA-256
    info.compress_type = zipfile.ZIP_DEFLATED
    if executable is None:
        executable = ".so" in src_path.suffixes
    mode = 0o755 if executable else 0o644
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

        for junk in python_dir.rglob("__pycache__"):
            shutil.rmtree(junk, ignore_errors=True)

        files = sorted(p for p in python_dir.rglob("*") if p.is_file())
        if not files:
            raise RuntimeError("No files installed into Pillow layer staging directory!")

        with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for file_path in files:
                rel = file_path.relative_to(tmp_dir)
                _write_file_to_zip(zf, file_path, str(rel))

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


def _ensure_ffmpeg_binary() -> Path:
    """Download and cache a static Linux amd64 `ffmpeg` binary for AWS Lambda."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached_bin = CACHE_DIR / "ffmpeg-linux-amd64"
    if cached_bin.exists() and cached_bin.stat().st_size > 10_000_000:
        print(f"[build] Using cached Linux amd64 ffmpeg binary ({cached_bin.stat().st_size / 1024 / 1024:.1f} MB)")
        return cached_bin

    archive_path = CACHE_DIR / "ffmpeg-static.tar.xz"
    last_err: Exception | None = None
    for url in FFMPEG_STATIC_URLS:
        try:
            print(f"[build] Downloading static Linux amd64 FFmpeg from {url} ...")
            req = urllib.request.Request(url, headers={"User-Agent": "HCMUTE-CloudComputing-Build/1.0"})
            with urllib.request.urlopen(req, timeout=120) as resp, archive_path.open("wb") as out_f:
                shutil.copyfileobj(resp, out_f)
            if archive_path.stat().st_size > 10_000_000:
                break
        except Exception as exc:
            last_err = exc
            print(f"[build] Download failed from {url}: {exc}")
    else:
        raise RuntimeError(f"Failed to download static FFmpeg binary: {last_err}")

    print("[build] Extracting `ffmpeg` binary from tar.xz archive...")
    extracted = False
    with lzma.open(archive_path, "rb") as xz_f, tarfile.open(fileobj=xz_f, mode="r|*") as tf:
        for member in tf:
            if member.isfile() and member.name.endswith("/ffmpeg"):
                src_f = tf.extractfile(member)
                if src_f is None:
                    continue
                with cached_bin.open("wb") as out_b:
                    shutil.copyfileobj(src_f, out_b)
                extracted = True
                break

    if not extracted or not cached_bin.exists():
        raise RuntimeError("Could not locate `ffmpeg` executable inside downloaded archive!")

    magic = cached_bin.read_bytes()[:4]
    if magic != b"\x7fELF":
        raise RuntimeError(f"Extracted ffmpeg binary is not a valid Linux ELF executable: {magic!r}")

    print(f"[build] Cached valid Linux ELF ffmpeg ({cached_bin.stat().st_size / 1024 / 1024:.2f} MB)")
    return cached_bin


def build_ffmpeg_layer(out_zip: Path) -> dict:
    """Package static Linux amd64 FFmpeg binary into Lambda Layer at `bin/ffmpeg` (mode 0755)."""
    ffmpeg_bin = _ensure_ffmpeg_binary()
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        _write_file_to_zip(zf, ffmpeg_bin, "bin/ffmpeg", executable=True)

    with zipfile.ZipFile(out_zip, "r") as zf:
        info = zf.getinfo("bin/ffmpeg")
        if (info.external_attr >> 16) != 0o100755:
            raise RuntimeError("bin/ffmpeg does not have 0755 executable permissions!")

    sha = _sha256_file(out_zip)
    size_mb = round(out_zip.stat().st_size / (1024.0 * 1024.0), 2)
    print(f"[build] Created {out_zip.relative_to(REPO_ROOT)} ({size_mb} MB, 1 file, sha256={sha[:12]})")
    return {"file": out_zip.name, "size_bytes": out_zip.stat().st_size, "sha256": sha, "entries": 1}


def build_simple_lambda_zip(src_dir: Path, out_zip: Path, required_files: tuple[str, ...] = ("handler.py",)) -> dict:
    """Package all `*.py` files in `src_dir` at archive root for Lambda `handler.lambda_handler`."""
    py_files = sorted(src_dir.glob("*.py"))
    if not py_files:
        raise RuntimeError(f"No Python files found in {src_dir}")

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in py_files:
            _write_file_to_zip(zf, file_path, file_path.name, executable=False)

    with zipfile.ZipFile(out_zip, "r") as zf:
        names = zf.namelist()
        missing = [req for req in required_files if req not in names]
        if missing:
            raise RuntimeError(f"Missing required files {missing} in {out_zip}: {names}")

    sha = _sha256_file(out_zip)
    size_kb = round(out_zip.stat().st_size / 1024.0, 2)
    print(f"[build] Created {out_zip.relative_to(REPO_ROOT)} ({size_kb} KB, {len(names)} files, sha256={sha[:12]})")
    return {"file": out_zip.name, "size_bytes": out_zip.stat().st_size, "sha256": sha, "entries": len(names)}


def build_image_processor_zip(out_zip: Path) -> dict:
    """Package `src/image_processor/*.py` at archive root for Lambda `handler.lambda_handler`."""
    return build_simple_lambda_zip(
        SRC_IMAGE_PROCESSOR_DIR,
        out_zip,
        required_files=("handler.py", "blur_utils.py"),
    )


def build_video_processor_zip(out_zip: Path) -> dict:
    """Package `src/video_processor/*.py` + reused `src/image_processor/blur_utils.py` at root."""
    video_files = sorted(SRC_VIDEO_PROCESSOR_DIR.glob("*.py"))
    blur_utils_path = SRC_IMAGE_PROCESSOR_DIR / "blur_utils.py"
    if not video_files:
        raise RuntimeError(f"No Python files found in {SRC_VIDEO_PROCESSOR_DIR}")
    if not blur_utils_path.exists():
        raise RuntimeError(f"Missing shared blur_utils.py at {blur_utils_path}")

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for file_path in video_files:
            _write_file_to_zip(zf, file_path, file_path.name, executable=False)
        _write_file_to_zip(zf, blur_utils_path, "blur_utils.py", executable=False)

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
    pillow_zip = BUILD_DIR / "pillow-layer.zip"
    ffmpeg_zip = BUILD_DIR / "ffmpeg-layer.zip"
    image_zip = BUILD_DIR / "image-processor.zip"
    video_zip = BUILD_DIR / "video-processor.zip"
    trigger_zip = BUILD_DIR / "trigger.zip"
    router_zip = BUILD_DIR / "router.zip"
    api_viewer_zip = BUILD_DIR / "api-viewer.zip"

    manifest = {
        "python_version": TARGET_PYTHON_VERSION,
        "platform": TARGET_PLATFORM,
        "pillow_spec": PILLOW_SPEC,
        "pillow_layer": build_pillow_layer(pillow_zip),
        "ffmpeg_layer": build_ffmpeg_layer(ffmpeg_zip),
        "image_processor": build_image_processor_zip(image_zip),
        "video_processor": build_video_processor_zip(video_zip),
        "trigger": build_simple_lambda_zip(SRC_TRIGGER_DIR, trigger_zip),
        "router": build_simple_lambda_zip(SRC_ROUTER_DIR, router_zip),
        "api_viewer": build_simple_lambda_zip(SRC_API_VIEWER_DIR, api_viewer_zip),
    }

    manifest_path = BUILD_DIR / "artifacts_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[build] Wrote manifest: {manifest_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
