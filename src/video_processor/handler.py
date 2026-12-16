"""AWS Lambda handler for automatic face and license plate blurring in short videos.

Pipeline per video:
1. Download MP4 from S3 into `/tmp/<job_id>/input.mp4`.
2. Probe source FPS & audio presence using FFmpeg (`/opt/bin/ffmpeg` from FFmpeg Layer).
3. Extract frames as JPEGs via FFmpeg.
4. Sample keyframes at `SAMPLE_FPS` (default 2.0 fps, ~10x fewer Rekognition API calls vs 20 fps).
   Call Amazon Rekognition (`detect_faces`, `detect_labels`, `detect_text`) on each keyframe and
   reuse `blur_utils.py` for face/plate filtering.
5. Propagate nearest keyframe bounding boxes to intermediate frames with `VIDEO_PADDING` (default
   15% = 0.15) to compensate for inter-frame motion, blurring every frame via Pillow.
6. Re-encode blurred frames into H.264 MP4 (`yuv420p`, `+faststart`), preserving original audio
   when present (`-map 1:a? -c:a copy`), upload to `output/` + JSON to `metadata/`, and emit a
   single-line structured JSON log to CloudWatch.
"""

from __future__ import annotations

import json
import logging
import os
import posixpath
import re
import shutil
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote_plus

from PIL import Image

try:
    import boto3
except ImportError:  # pragma: no cover - allows offline unit testing without boto3 installed
    boto3 = None  # type: ignore[assignment]

try:
    from blur_utils import (
        DEFAULT_FACE_CONFIDENCE,
        DEFAULT_LABEL_CONFIDENCE,
        DEFAULT_TEXT_CONFIDENCE,
        blur_image_regions,
        extract_face_detections,
        extract_license_plate_detections,
    )
except ImportError:
    from src.image_processor.blur_utils import (
        DEFAULT_FACE_CONFIDENCE,
        DEFAULT_LABEL_CONFIDENCE,
        DEFAULT_TEXT_CONFIDENCE,
        blur_image_regions,
        extract_face_detections,
        extract_license_plate_detections,
    )

logger = logging.getLogger("video_processor")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _stream_handler = logging.StreamHandler()
    _stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_stream_handler)
    logger.propagate = False

SUPPORTED_VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".mkv", ".avi"})
DEFAULT_SAMPLE_FPS: float = 2.0
DEFAULT_VIDEO_PADDING: float = 0.15  # 15% motion-compensation padding (docs/week1_tech_notes.md)


def _get_env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return float(raw)


def _normalize_prefix(prefix: str) -> str:
    cleaned = prefix.strip("/")
    return f"{cleaned}/" if cleaned else ""


def _resolve_ffmpeg_bin() -> str:
    for candidate in ("/opt/bin/ffmpeg", shutil.which("ffmpeg")):
        if candidate and os.path.exists(candidate):
            return candidate
    raise FileNotFoundError("FFmpeg executable not found at /opt/bin/ffmpeg or in PATH.")


def build_output_keys(
    source_key: str,
    input_prefix: str = "input/",
    output_prefix: str = "output/",
    metadata_prefix: str = "metadata/",
) -> Tuple[str, str]:
    """Map an input video key (`input/vid_01.mp4`) to `output/vid_01.mp4` and `metadata/vid_01.json`."""
    in_pref = _normalize_prefix(input_prefix)
    out_pref = _normalize_prefix(output_prefix)
    meta_pref = _normalize_prefix(metadata_prefix)

    rel_key = source_key.lstrip("/")
    if in_pref and rel_key.startswith(in_pref):
        rel_key = rel_key[len(in_pref) :]

    stem, _ = posixpath.splitext(rel_key)
    output_key = f"{out_pref}{stem}.mp4"
    metadata_key = f"{meta_pref}{stem}.json"
    return output_key, metadata_key


def parse_event_targets(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract video processing targets from either direct invoke / Step Functions or S3 Event."""
    if not isinstance(event, dict):
        raise ValueError("Event payload must be a JSON object.")

    if "Records" in event and isinstance(event["Records"], list):
        targets: List[Dict[str, Any]] = []
        for record in event["Records"]:
            s3_info = record.get("s3") or {}
            bucket = (s3_info.get("bucket") or {}).get("name")
            raw_key = (s3_info.get("object") or {}).get("key")
            if not bucket or not raw_key:
                raise ValueError(f"Malformed S3 event record: {record}")
            key = unquote_plus(raw_key)
            if key.endswith("/"):
                continue
            targets.append({"bucket": bucket, "key": key})
        return targets

    bucket = event.get("bucket") or os.environ.get("BUCKET_NAME") or os.environ.get("MEDIA_BUCKET")
    key = event.get("key")
    if not bucket or not key:
        raise ValueError("Direct invoke payload must include 'bucket' and 'key'.")

    return [
        {
            "bucket": str(bucket),
            "key": unquote_plus(str(key)),
            "sample_fps": event.get("sample_fps"),
            "padding": event.get("padding"),
            "blur_method": event.get("blur_method"),
        }
    ]


def emit_structured_log(level: str, event_name: str, **fields: Any) -> Dict[str, Any]:
    """Emit a single-line JSON structured log entry for CloudWatch Logs Insights."""
    record: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "service": "video_processor",
        "event": event_name,
        **fields,
    }
    serialized = json.dumps(record, ensure_ascii=False)
    if level.upper() == "ERROR":
        logger.error(serialized)
    elif level.upper() == "WARNING":
        logger.warning(serialized)
    else:
        logger.info(serialized)
    return record


def probe_video_info(ffmpeg_bin: str, video_path: Path) -> Tuple[float, bool]:
    """Inspect source video FPS and audio stream presence via `ffmpeg -i` stderr output."""
    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(video_path)],
        capture_output=True,
        text=True,
    )
    stderr = proc.stderr or ""
    fps_match = re.search(r"(\d+(?:\.\d+)?)\s*fps", stderr)
    source_fps = float(fps_match.group(1)) if fps_match else 20.0
    if source_fps <= 0 or source_fps > 120:
        source_fps = 20.0
    has_audio = bool(re.search(r"Stream #\d+:\d+.*Audio:", stderr))
    return source_fps, has_audio


def select_keyframe_indices(total_frames: int, source_fps: float, sample_fps: float) -> List[int]:
    """Choose evenly spaced 0-based keyframe indices for Rekognition sampling."""
    if total_frames <= 0:
        return []
    eff_sample_fps = max(0.5, min(sample_fps, source_fps))
    stride = max(1, int(round(source_fps / eff_sample_fps)))
    indices = list(range(0, total_frames, stride))
    if (total_frames - 1) - indices[-1] >= max(1, stride // 2):
        indices.append(total_frames - 1)
    return indices


def _nearest_keyframe(frame_idx: int, sampled_indices: List[int]) -> int:
    """Return the sampled keyframe index closest to `frame_idx` to minimize motion lag."""
    return min(sampled_indices, key=lambda k: abs(k - frame_idx))


def process_single_video(
    bucket: str,
    key: str,
    s3_client: Any,
    rekognition_client: Any,
    *,
    sample_fps: Optional[float] = None,
    padding: Optional[float] = None,
    blur_method: Optional[str] = None,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Extract frames with FFmpeg, sample 2-3 fps via Rekognition, blur, re-encode MP4, and upload."""
    t_start = time.perf_counter()

    _, ext = posixpath.splitext(key.lower())
    if ext not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError(
            f"Unsupported video extension '{ext}' for key '{key}'. "
            f"Supported: {sorted(SUPPORTED_VIDEO_EXTENSIONS)}"
        )

    ffmpeg_bin = _resolve_ffmpeg_bin()
    eff_sample_fps = float(sample_fps if sample_fps is not None else _get_env_float("SAMPLE_FPS", DEFAULT_SAMPLE_FPS))
    eff_padding = float(padding if padding is not None else _get_env_float("VIDEO_PADDING", DEFAULT_VIDEO_PADDING))
    eff_method = (blur_method or os.environ.get("BLUR_METHOD", "gaussian")).strip().lower()
    eff_face_conf = _get_env_float("FACE_CONFIDENCE", DEFAULT_FACE_CONFIDENCE)
    eff_label_conf = _get_env_float("LABEL_CONFIDENCE", DEFAULT_LABEL_CONFIDENCE)
    eff_text_conf = _get_env_float("TEXT_CONFIDENCE", DEFAULT_TEXT_CONFIDENCE)

    input_prefix = os.environ.get("INPUT_PREFIX", "input/")
    output_prefix = os.environ.get("OUTPUT_PREFIX", "output/")
    metadata_prefix = os.environ.get("METADATA_PREFIX", "metadata/")
    output_key, metadata_key = build_output_keys(
        key,
        input_prefix=input_prefix,
        output_prefix=output_prefix,
        metadata_prefix=metadata_prefix,
    )

    work_dir = Path(tempfile.mkdtemp(prefix="vidblur_", dir="/tmp" if os.path.exists("/tmp") else None))
    try:
        input_video = work_dir / f"input{ext}"
        frames_dir = work_dir / "frames"
        blurred_dir = work_dir / "blurred"
        output_video = work_dir / "output.mp4"
        frames_dir.mkdir(parents=True, exist_ok=True)
        blurred_dir.mkdir(parents=True, exist_ok=True)

        # 1. Download video from S3
        s3_obj = s3_client.get_object(Bucket=bucket, Key=key)
        input_bytes = s3_obj["Body"].read()
        input_video.write_bytes(input_bytes)

        # 2. Probe FPS & extract frames via FFmpeg
        t_extract = time.perf_counter()
        source_fps, has_audio = probe_video_info(ffmpeg_bin, input_video)
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(input_video),
                "-q:v",
                "2",
                str(frames_dir / "frame_%06d.jpg"),
            ],
            check=True,
        )
        frame_files = sorted(frames_dir.glob("frame_*.jpg"))
        if not frame_files:
            raise RuntimeError(f"FFmpeg extracted 0 frames from {key}")
        extract_ms = round((time.perf_counter() - t_extract) * 1000.0, 2)

        total_frames = len(frame_files)
        sampled_indices = select_keyframe_indices(total_frames, source_fps, eff_sample_fps)

        # 3. Call Amazon Rekognition ONLY on sampled keyframes (reduces API cost by ~8-10x)
        t_rek = time.perf_counter()
        keyframe_detections: Dict[int, List[Dict[str, Any]]] = {}
        keyframe_summaries: List[Dict[str, Any]] = []
        unique_plate_texts: set[str] = set()
        max_faces_per_frame = 0
        max_plates_per_frame = 0

        for kf_idx in sampled_indices:
            kf_bytes = frame_files[kf_idx].read_bytes()
            img_payload = {"Bytes": kf_bytes}
            faces_resp = rekognition_client.detect_faces(Image=img_payload, Attributes=["DEFAULT"])
            labels_resp = rekognition_client.detect_labels(
                Image=img_payload,
                MaxLabels=50,
                MinConfidence=eff_label_conf,
            )
            text_resp = rekognition_client.detect_text(Image=img_payload)

            faces = extract_face_detections(faces_resp.get("FaceDetails", []), min_confidence=eff_face_conf)
            plates = extract_license_plate_detections(
                labels_resp.get("Labels", []),
                text_resp.get("TextDetections", []),
                min_label_confidence=eff_label_conf,
                min_text_confidence=eff_text_conf,
            )
            dets = faces + plates
            keyframe_detections[kf_idx] = dets

            max_faces_per_frame = max(max_faces_per_frame, len(faces))
            max_plates_per_frame = max(max_plates_per_frame, len(plates))
            for p in plates:
                if p.get("text"):
                    unique_plate_texts.add(str(p["text"]))

            keyframe_summaries.append(
                {
                    "frame_index": kf_idx,
                    "timestamp_sec": round(kf_idx / source_fps, 2),
                    "faces_detected": len(faces),
                    "plates_detected": len(plates),
                    "plate_texts": [p.get("text") for p in plates if p.get("text")],
                }
            )
        rekognition_ms = round((time.perf_counter() - t_rek) * 1000.0, 2)

        # 4. Apply nearest-keyframe bounding boxes with 15% motion-compensation padding to every frame
        t_blur = time.perf_counter()
        frame_width, frame_height = 0, 0
        blurred_frame_count = 0
        for i, frame_path in enumerate(frame_files):
            nearest_kf = _nearest_keyframe(i, sampled_indices)
            dets = keyframe_detections[nearest_kf]
            out_frame = blurred_dir / frame_path.name
            if not dets:
                shutil.copy2(frame_path, out_frame)
                if frame_width == 0:
                    with Image.open(frame_path) as tmp_im:
                        frame_width, frame_height = tmp_im.size
            else:
                with Image.open(frame_path) as im:
                    blurred_im, _ = blur_image_regions(im, dets, method=eff_method, padding=eff_padding)
                    frame_width, frame_height = blurred_im.size
                    blurred_im.convert("RGB").save(out_frame, "JPEG", quality=90)
                blurred_frame_count += 1
        blur_ms = round((time.perf_counter() - t_blur) * 1000.0, 2)

        # 5. Re-encode frames back into browser-compatible H.264 MP4 (preserving audio if present)
        t_encode = time.perf_counter()
        encode_cmd = [
            ffmpeg_bin,
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            f"{source_fps:.3f}",
            "-i",
            str(blurred_dir / "frame_%06d.jpg"),
        ]
        if has_audio:
            encode_cmd += ["-i", str(input_video), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
        encode_cmd += [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output_video),
        ]
        subprocess.run(encode_cmd, check=True)
        encode_ms = round((time.perf_counter() - t_encode) * 1000.0, 2)

        out_bytes = output_video.read_bytes()
        s3_client.put_object(
            Bucket=bucket,
            Key=output_key,
            Body=out_bytes,
            ContentType="video/mp4",
            ServerSideEncryption="AES256",
        )

        total_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
        saved_pct = round((1.0 - (len(sampled_indices) / total_frames)) * 100.0, 1)

        metadata: Dict[str, Any] = {
            "status": "SUCCEEDED",
            "request_id": request_id,
            "processed_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_bucket": bucket,
            "source_key": key,
            "output_key": output_key,
            "metadata_key": metadata_key,
            "video_width": frame_width,
            "video_height": frame_height,
            "source_fps": source_fps,
            "duration_sec": round(total_frames / source_fps, 2),
            "has_audio": has_audio,
            "input_bytes": len(input_bytes),
            "output_bytes": len(out_bytes),
            "blur_method": eff_method,
            "padding": eff_padding,
            "sample_fps": eff_sample_fps,
            "total_frames": total_frames,
            "sampled_keyframes": len(sampled_indices),
            "blurred_frames": blurred_frame_count,
            "rekognition_calls_saved_pct": saved_pct,
            "max_faces_per_frame": max_faces_per_frame,
            "max_plates_per_frame": max_plates_per_frame,
            "unique_plate_texts": sorted(unique_plate_texts),
            "keyframes": keyframe_summaries,
            "metrics_ms": {
                "extract_ms": extract_ms,
                "rekognition_ms": rekognition_ms,
                "blur_ms": blur_ms,
                "encode_ms": encode_ms,
                "total_ms": total_ms,
            },
        }

        s3_client.put_object(
            Bucket=bucket,
            Key=metadata_key,
            Body=json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8"),
            ContentType="application/json",
            ServerSideEncryption="AES256",
        )

        emit_structured_log(
            "INFO",
            "video_processed",
            request_id=request_id,
            status="SUCCEEDED",
            bucket=bucket,
            source_key=key,
            output_key=output_key,
            metadata_key=metadata_key,
            video_width=frame_width,
            video_height=frame_height,
            source_fps=source_fps,
            sample_fps=eff_sample_fps,
            padding=eff_padding,
            total_frames=total_frames,
            sampled_keyframes=len(sampled_indices),
            blurred_frames=blurred_frame_count,
            rekognition_calls_saved_pct=saved_pct,
            max_faces_per_frame=max_faces_per_frame,
            max_plates_per_frame=max_plates_per_frame,
            unique_plate_texts=sorted(unique_plate_texts),
            extract_ms=extract_ms,
            rekognition_ms=rekognition_ms,
            blur_ms=blur_ms,
            encode_ms=encode_ms,
            total_ms=total_ms,
        )

        return metadata
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _create_aws_clients() -> Tuple[Any, Any]:
    if boto3 is None:
        raise RuntimeError("boto3 is required when running without injected mock clients.")
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    return boto3.client("s3", region_name=region), boto3.client("rekognition", region_name=region)


def lambda_handler(
    event: Dict[str, Any],
    context: Any = None,
    *,
    s3_client: Any = None,
    rekognition_client: Any = None,
) -> Dict[str, Any]:
    """AWS Lambda entrypoint for video face/license-plate blurring."""
    request_id = getattr(context, "aws_request_id", None)
    try:
        targets = parse_event_targets(event)
        if not targets:
            emit_structured_log("INFO", "no_video_targets", request_id=request_id, status="SKIPPED")
            return {"statusCode": 200, "processed_count": 0, "results": []}

        if s3_client is None or rekognition_client is None:
            default_s3, default_rek = _create_aws_clients()
            s3_client = s3_client or default_s3
            rekognition_client = rekognition_client or default_rek

        results: List[Dict[str, Any]] = []
        for target in targets:
            res = process_single_video(
                bucket=target["bucket"],
                key=target["key"],
                s3_client=s3_client,
                rekognition_client=rekognition_client,
                sample_fps=target.get("sample_fps"),
                padding=target.get("padding"),
                blur_method=target.get("blur_method"),
                request_id=request_id,
            )
            results.append(res)

        if len(results) == 1 and "Records" not in event:
            return {"statusCode": 200, **results[0]}

        return {"statusCode": 200, "processed_count": len(results), "results": results}
    except Exception as exc:
        emit_structured_log(
            "ERROR",
            "video_processing_failed",
            request_id=request_id,
            status="FAILED",
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise
