"""AWS Lambda handler for Step Functions media validation, routing, and failure recording.

Modes:
1. Validate & Route (default):
   Input:  {"bucket": "...", "key": "input/photo.jpg"}
   Action: Calls `s3.head_object` to verify object existence and size limits
           (image <= 15 MB, video <= 50 MB) and classifies `media_type` into
           `IMAGE`, `VIDEO`, or `UNSUPPORTED`. Emits structured JSON log.
2. Record Failure (`event["action"] == "record_failure"`):
   Input:  {"action": "record_failure", "bucket": "...", "key": "...", "reason": "...", "error": {...}}
   Action: Writes `metadata/<stem>.error.json` to S3 (SSE-S3 AES256) and emits a
           structured JSON log with `level=ERROR` for CloudWatch observability.
"""

from __future__ import annotations

import json
import logging
import os
import posixpath
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from urllib.parse import unquote_plus

try:
    import boto3
except ImportError:  # pragma: no cover - allows offline unit testing without boto3 installed
    boto3 = None  # type: ignore[assignment]

logger = logging.getLogger("router")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _stream_handler = logging.StreamHandler()
    _stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_stream_handler)
    logger.propagate = False

SUPPORTED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png"})
SUPPORTED_VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".mkv", ".avi"})

DEFAULT_MAX_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB (Amazon Rekognition S3 limit)
DEFAULT_MAX_VIDEO_BYTES = 50 * 1024 * 1024  # 50 MB (Phase 1 Lambda /tmp budget)


def _get_env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return int(raw)


def _normalize_prefix(prefix: str) -> str:
    cleaned = prefix.strip("/")
    return f"{cleaned}/" if cleaned else ""


def build_error_metadata_key(
    source_key: Optional[str],
    input_prefix: str = "input/",
    metadata_prefix: str = "metadata/",
) -> str:
    """Map `input/foo/bad.txt` to `metadata/foo/bad.error.json`."""
    in_pref = _normalize_prefix(input_prefix)
    meta_pref = _normalize_prefix(metadata_prefix)

    if not source_key:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        return f"{meta_pref}unknown_{stamp}.error.json"

    rel_key = source_key.lstrip("/")
    if in_pref and rel_key.startswith(in_pref):
        rel_key = rel_key[len(in_pref) :]

    stem, _ = posixpath.splitext(rel_key)
    if not stem:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        stem = f"unknown_{stamp}"
    return f"{meta_pref}{stem}.error.json"


def emit_structured_log(level: str, event_name: str, **fields: Any) -> Dict[str, Any]:
    """Emit a single-line JSON structured log entry for CloudWatch Logs Insights."""
    record: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "service": "router",
        "event": event_name,
        **fields,
    }
    serialized = json.dumps(record, ensure_ascii=False)
    upper = level.upper()
    if upper == "ERROR":
        logger.error(serialized)
    elif upper == "WARNING":
        logger.warning(serialized)
    else:
        logger.info(serialized)
    return record


def classify_media(
    key: str,
    size_bytes: int,
    *,
    max_image_bytes: int = DEFAULT_MAX_IMAGE_BYTES,
    max_video_bytes: int = DEFAULT_MAX_VIDEO_BYTES,
) -> Tuple[str, Optional[str], str]:
    """Classify an S3 object key + size into (media_type, reason, extension)."""
    _, ext = posixpath.splitext(key.lower())

    if ext in SUPPORTED_IMAGE_EXTENSIONS:
        if size_bytes <= 0:
            return "UNSUPPORTED", "Image file is empty (0 bytes).", ext
        if size_bytes > max_image_bytes:
            mb_limit = round(max_image_bytes / (1024 * 1024), 2)
            return (
                "UNSUPPORTED",
                f"Image size ({size_bytes} bytes) exceeds maximum limit of {mb_limit} MB.",
                ext,
            )
        return "IMAGE", None, ext

    if ext in SUPPORTED_VIDEO_EXTENSIONS:
        if size_bytes <= 0:
            return "UNSUPPORTED", "Video file is empty (0 bytes).", ext
        if size_bytes > max_video_bytes:
            mb_limit = round(max_video_bytes / (1024 * 1024), 2)
            return (
                "UNSUPPORTED",
                f"Video size ({size_bytes} bytes) exceeds maximum limit of {mb_limit} MB.",
                ext,
            )
        return "VIDEO", None, ext

    supported_all = sorted(SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_VIDEO_EXTENSIONS)
    return (
        "UNSUPPORTED",
        f"Unsupported file extension '{ext or '(none)'}'. Allowed extensions: {', '.join(supported_all)}.",
        ext,
    )


def _create_s3_client() -> Any:
    if boto3 is None:
        raise RuntimeError("boto3 is required when running without an injected s3_client.")
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    return boto3.client("s3", region_name=region)


def validate_and_route(
    event: Dict[str, Any],
    s3_client: Any,
    *,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Inspect S3 object metadata via head_object and determine Step Functions route."""
    t_start = time.perf_counter()

    bucket = event.get("bucket") or os.environ.get("BUCKET_NAME") or os.environ.get("MEDIA_BUCKET")
    raw_key = event.get("key")
    if not bucket or not raw_key:
        raise ValueError("Router payload must include 'bucket' and 'key'.")

    bucket_str = str(bucket)
    key = unquote_plus(str(raw_key))

    head = s3_client.head_object(Bucket=bucket_str, Key=key)
    size_bytes = int(head.get("ContentLength", 0))
    content_type = str(head.get("ContentType") or "application/octet-stream")

    max_image_bytes = _get_env_int("MAX_IMAGE_BYTES", DEFAULT_MAX_IMAGE_BYTES)
    max_video_bytes = _get_env_int("MAX_VIDEO_BYTES", DEFAULT_MAX_VIDEO_BYTES)
    media_type, reason, ext = classify_media(
        key,
        size_bytes,
        max_image_bytes=max_image_bytes,
        max_video_bytes=max_video_bytes,
    )

    elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
    result: Dict[str, Any] = {
        "bucket": bucket_str,
        "key": key,
        "extension": ext,
        "content_type": content_type,
        "size_bytes": size_bytes,
        "media_type": media_type,
        "reason": reason,
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "router_ms": elapsed_ms,
    }

    # Preserve optional processing overrides for downstream Step Functions tasks
    for opt_field in ("blur_method", "padding", "sample_fps"):
        if opt_field in event and event[opt_field] is not None:
            result[opt_field] = event[opt_field]

    log_level = "WARNING" if media_type == "UNSUPPORTED" else "INFO"
    emit_structured_log(
        log_level,
        "media_routed",
        request_id=request_id,
        status="ROUTED" if media_type != "UNSUPPORTED" else "UNSUPPORTED",
        bucket=bucket_str,
        source_key=key,
        extension=ext,
        content_type=content_type,
        size_bytes=size_bytes,
        media_type=media_type,
        reason=reason,
        router_ms=elapsed_ms,
    )
    return result


def record_failure(
    event: Dict[str, Any],
    s3_client: Any,
    *,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Write error metadata JSON to S3 (`metadata/<stem>.error.json`) and emit ERROR log."""
    bucket = event.get("bucket") or os.environ.get("BUCKET_NAME") or os.environ.get("MEDIA_BUCKET")
    raw_key = event.get("key") or event.get("source_key")
    key = unquote_plus(str(raw_key)) if raw_key else None

    if not bucket:
        raise ValueError("record_failure payload requires 'bucket' or BUCKET_NAME env var.")
    bucket_str = str(bucket)

    input_prefix = os.environ.get("INPUT_PREFIX", "input/")
    metadata_prefix = os.environ.get("METADATA_PREFIX", "metadata/")
    metadata_key = build_error_metadata_key(
        key,
        input_prefix=input_prefix,
        metadata_prefix=metadata_prefix,
    )

    error_info = event.get("error")
    reason = event.get("reason")
    if not reason:
        if isinstance(error_info, dict):
            err_name = error_info.get("Error") or "StepFunctionsError"
            err_cause = error_info.get("Cause") or ""
            reason = f"{err_name}: {err_cause}".strip(": ")
        elif error_info:
            reason = str(error_info)
        else:
            reason = "Unsupported media or unhandled pipeline failure."

    stage = event.get("stage") or ("validation" if event.get("media_type") == "UNSUPPORTED" else "processing")
    media_type = event.get("media_type") or "UNSUPPORTED"

    error_record: Dict[str, Any] = {
        "status": "FAILED",
        "request_id": request_id,
        "failed_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_bucket": bucket_str,
        "source_key": key,
        "metadata_key": metadata_key,
        "media_type": media_type,
        "size_bytes": event.get("size_bytes"),
        "stage": stage,
        "reason": str(reason),
        "error": error_info,
    }

    s3_client.put_object(
        Bucket=bucket_str,
        Key=metadata_key,
        Body=json.dumps(error_record, ensure_ascii=False, indent=2).encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )

    emit_structured_log(
        "ERROR",
        "pipeline_failure_recorded",
        request_id=request_id,
        status="FAILED",
        bucket=bucket_str,
        source_key=key,
        metadata_key=metadata_key,
        media_type=media_type,
        stage=stage,
        reason=str(reason),
        error=error_info,
    )
    return error_record


def lambda_handler(
    event: Dict[str, Any],
    context: Any = None,
    *,
    s3_client: Any = None,
) -> Dict[str, Any]:
    """AWS Lambda entrypoint for Step Functions router & failure recorder."""
    request_id = getattr(context, "aws_request_id", None)
    if not isinstance(event, dict):
        raise ValueError("Event payload must be a JSON object.")

    client = s3_client or _create_s3_client()
    action = str(event.get("action") or "route").strip().lower()

    try:
        if action == "record_failure":
            return record_failure(event, client, request_id=request_id)
        return validate_and_route(event, client, request_id=request_id)
    except Exception as exc:
        emit_structured_log(
            "ERROR",
            "router_failed",
            request_id=request_id,
            status="FAILED",
            action=action,
            bucket=event.get("bucket"),
            source_key=event.get("key"),
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise
