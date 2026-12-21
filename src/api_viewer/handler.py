"""AWS Lambda handler providing Presigned URL API for the Before/After comparison web UI.

Compatible with both AWS Lambda Function URL and API Gateway HTTP API (v2) / REST API (v1).
Keeps S3 Block Public Access = ON at all times by issuing short-lived Presigned URLs:
- `GET /health`      -> Service health, bucket name, region, expiry settings.
- `GET /items`       -> Lists processed metadata JSONs in `metadata/` with 15-minute
                        Presigned GET URLs for `input/` (before) and `output/` (after).
- `POST /upload-url` -> Validates extension whitelist and returns a 5-minute Presigned PUT URL
                        for `input/<sanitized_filename>` (auto-triggers Step Functions).
"""

from __future__ import annotations

import base64
import json
import logging
import os
import posixpath
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

try:
    import boto3
    from botocore.config import Config as BotoConfig
except ImportError:  # pragma: no cover - allows offline unit testing without boto3 installed
    boto3 = None  # type: ignore[assignment]
    BotoConfig = None  # type: ignore[assignment]

logger = logging.getLogger("api_viewer")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _stream_handler = logging.StreamHandler()
    _stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_stream_handler)
    logger.propagate = False

ALLOWED_UPLOAD_EXTENSIONS: Dict[str, Tuple[str, str]] = {
    ".jpg": ("IMAGE", "image/jpeg"),
    ".jpeg": ("IMAGE", "image/jpeg"),
    ".png": ("IMAGE", "image/png"),
    ".mp4": ("VIDEO", "video/mp4"),
    ".mov": ("VIDEO", "video/quicktime"),
    ".mkv": ("VIDEO", "video/x-matroska"),
    ".avi": ("VIDEO", "video/x-msvideo"),
}

VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".mkv", ".avi"})
IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png"})

DEFAULT_PRESIGNED_GET_EXPIRY = 900  # 15 minutes
DEFAULT_PRESIGNED_PUT_EXPIRY = 300  # 5 minutes

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _get_env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return int(raw)


def _normalize_prefix(prefix: str) -> str:
    cleaned = prefix.strip("/")
    return f"{cleaned}/" if cleaned else ""


def emit_structured_log(level: str, event_name: str, **fields: Any) -> Dict[str, Any]:
    """Emit a single-line JSON structured log entry for CloudWatch Logs Insights."""
    record: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "service": "api_viewer",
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


def _build_cors_headers() -> Dict[str, str]:
    headers: Dict[str, str] = {"Content-Type": "application/json; charset=utf-8"}
    include_cors = os.environ.get("INCLUDE_CORS_HEADERS", "true").strip().lower() != "false"
    if include_cors:
        origin = os.environ.get("CORS_ALLOW_ORIGIN", "*")
        headers.update(
            {
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Requested-With",
            }
        )
    return headers


def _json_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": _build_cors_headers(),
        "body": json.dumps(body, ensure_ascii=False),
    }


def _extract_method_and_path(event: Dict[str, Any]) -> Tuple[str, str]:
    """Support Lambda Function URL, API Gateway HTTP API (v2), and REST API (v1)."""
    http_ctx = ((event.get("requestContext") or {}).get("http")) or {}
    method = str(http_ctx.get("method") or event.get("httpMethod") or "GET").upper()
    raw_path = str(event.get("rawPath") or http_ctx.get("path") or event.get("path") or "/")

    # Strip stage prefix if present in REST/HTTP APIs (e.g. /prod/items -> /items)
    stage = (event.get("requestContext") or {}).get("stage")
    if stage and stage != "$default" and raw_path.startswith(f"/{stage}/"):
        raw_path = raw_path[len(stage) + 1 :]
    elif stage and stage != "$default" and raw_path == f"/{stage}":
        raw_path = "/"

    normalized = "/" + raw_path.strip("/")
    return method, normalized


def _parse_json_body(event: Dict[str, Any]) -> Dict[str, Any]:
    raw_body = event.get("body")
    if raw_body is None or raw_body == "":
        return {}
    if isinstance(raw_body, dict):
        return raw_body
    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode("utf-8")
    parsed = json.loads(raw_body)
    if not isinstance(parsed, dict):
        raise ValueError("JSON request body must be an object.")
    return parsed


def sanitize_upload_filename(filename: str) -> Tuple[str, str, str]:
    """Sanitize uploaded filename and validate extension against image/video whitelist.

    Returns `(sanitized_filename, media_type, default_content_type)`.
    """
    if not filename or not isinstance(filename, str):
        raise ValueError("Field 'filename' is required.")

    # Strip any directory components (both POSIX and Windows separators)
    base = filename.replace("\\", "/").split("/")[-1].strip()
    if not base or base in (".", ".."):
        raise ValueError("Invalid filename.")

    stem, ext = posixpath.splitext(base)
    ext_lower = ext.lower()
    if ext_lower not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_UPLOAD_EXTENSIONS.keys()))
        raise ValueError(
            f"Unsupported file extension '{ext_lower or '(none)'}'. Allowed extensions: {allowed}."
        )

    clean_stem = _SAFE_FILENAME_RE.sub("_", stem).strip("._-")
    if not clean_stem:
        clean_stem = "upload"
    clean_stem = clean_stem[:100]

    media_type, default_ct = ALLOWED_UPLOAD_EXTENSIONS[ext_lower]
    return f"{clean_stem}{ext_lower}", media_type, default_ct


def _infer_media_type(meta: Dict[str, Any]) -> str:
    explicit = meta.get("media_type")
    if explicit in ("IMAGE", "VIDEO", "UNSUPPORTED"):
        return str(explicit)
    if "video_width" in meta or "sample_fps" in meta:
        return "VIDEO"
    source_key = str(meta.get("source_key") or "")
    _, ext = posixpath.splitext(source_key.lower())
    if ext in VIDEO_EXTENSIONS:
        return "VIDEO"
    if ext in IMAGE_EXTENSIONS:
        return "IMAGE"
    return "UNSUPPORTED" if meta.get("status") == "FAILED" else "IMAGE"


def _create_s3_client() -> Any:
    if boto3 is None:
        raise RuntimeError("boto3 is required when running without an injected s3_client.")
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    cfg = BotoConfig(signature_version="s3v4") if BotoConfig is not None else None
    return boto3.client("s3", region_name=region, config=cfg)


def handle_health(bucket: str, region: str) -> Dict[str, Any]:
    """Handle `GET /health`."""
    return _json_response(
        200,
        {
            "status": "ok",
            "service": "api_viewer",
            "bucket": bucket,
            "region": region,
            "presigned_get_expiry_sec": _get_env_int("PRESIGNED_EXPIRY_SEC", DEFAULT_PRESIGNED_GET_EXPIRY),
            "presigned_put_expiry_sec": _get_env_int("UPLOAD_URL_EXPIRY_SEC", DEFAULT_PRESIGNED_PUT_EXPIRY),
            "allowed_extensions": sorted(ALLOWED_UPLOAD_EXTENSIONS.keys()),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        },
    )


def handle_list_items(
    bucket: str,
    region: str,
    s3_client: Any,
    *,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Handle `GET /items`: read metadata JSONs and generate 15-min Presigned GET URLs."""
    metadata_prefix = _normalize_prefix(os.environ.get("METADATA_PREFIX", "metadata/"))
    expiry_sec = _get_env_int("PRESIGNED_EXPIRY_SEC", DEFAULT_PRESIGNED_GET_EXPIRY)

    # Paginate through all JSON metadata objects in `metadata/`
    objects: List[Dict[str, Any]] = []
    continuation_token: Optional[str] = None
    while True:
        list_kwargs: Dict[str, Any] = {"Bucket": bucket, "Prefix": metadata_prefix}
        if continuation_token:
            list_kwargs["ContinuationToken"] = continuation_token
        resp = s3_client.list_objects_v2(**list_kwargs)
        objects.extend(resp.get("Contents") or [])
        if resp.get("IsTruncated") and resp.get("NextContinuationToken"):
            continuation_token = resp["NextContinuationToken"]
        else:
            break

    items: List[Dict[str, Any]] = []
    image_latencies: List[float] = []
    video_latencies: List[float] = []
    total_faces = 0
    total_plates = 0
    succeeded_count = 0
    failed_count = 0
    image_count = 0
    video_count = 0

    for obj in objects:
        meta_key = str(obj.get("Key") or "")
        if not meta_key.lower().endswith(".json"):
            continue

        try:
            body_bytes = s3_client.get_object(Bucket=bucket, Key=meta_key)["Body"].read()
            meta = json.loads(body_bytes.decode("utf-8"))
        except Exception as exc:
            emit_structured_log(
                "WARNING",
                "metadata_read_failed",
                request_id=request_id,
                metadata_key=meta_key,
                error_message=str(exc),
            )
            continue

        status = str(meta.get("status") or ("FAILED" if meta_key.endswith(".error.json") else "SUCCEEDED"))
        media_type = _infer_media_type(meta)
        source_key = meta.get("source_key")
        output_key = meta.get("output_key")

        source_url = (
            s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": source_key},
                ExpiresIn=expiry_sec,
            )
            if source_key
            else None
        )
        output_url = (
            s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": output_key},
                ExpiresIn=expiry_sec,
            )
            if (output_key and status == "SUCCEEDED")
            else None
        )

        metrics_ms = meta.get("metrics_ms") or {}
        total_ms = metrics_ms.get("total_ms")
        last_mod = obj.get("LastModified")
        last_mod_iso = last_mod.isoformat() if hasattr(last_mod, "isoformat") else str(last_mod or "")
        timestamp_utc = str(meta.get("processed_at_utc") or meta.get("failed_at_utc") or last_mod_iso)

        if status == "SUCCEEDED":
            succeeded_count += 1
        else:
            failed_count += 1

        if media_type == "IMAGE":
            image_count += 1
            total_faces += int(meta.get("faces_detected") or 0)
            total_plates += int(meta.get("plates_detected") or 0)
            if isinstance(total_ms, (int, float)):
                image_latencies.append(float(total_ms))
        elif media_type == "VIDEO":
            video_count += 1
            total_faces += int(meta.get("max_faces_per_frame") or 0)
            total_plates += int(meta.get("max_plates_per_frame") or 0)
            if isinstance(total_ms, (int, float)):
                video_latencies.append(float(total_ms))

        display_name = posixpath.basename(str(source_key or meta_key))
        items.append(
            {
                "id": meta_key,
                "name": display_name,
                "media_type": media_type,
                "status": status,
                "timestamp_utc": timestamp_utc,
                "source_key": source_key,
                "output_key": output_key,
                "metadata_key": meta_key,
                "source_url": source_url,
                "output_url": output_url,
                "faces_detected": meta.get("faces_detected"),
                "plates_detected": meta.get("plates_detected"),
                "max_faces_per_frame": meta.get("max_faces_per_frame"),
                "max_plates_per_frame": meta.get("max_plates_per_frame"),
                "unique_plate_texts": meta.get("unique_plate_texts"),
                "padding": meta.get("padding"),
                "blur_method": meta.get("blur_method"),
                "sample_fps": meta.get("sample_fps"),
                "total_frames": meta.get("total_frames"),
                "sampled_keyframes": meta.get("sampled_keyframes"),
                "rekognition_calls_saved_pct": meta.get("rekognition_calls_saved_pct"),
                "metrics_ms": metrics_ms,
                "reason": meta.get("reason"),
                "metadata": meta,
            }
        )

    items.sort(key=lambda x: x.get("timestamp_utc") or "", reverse=True)

    summary = {
        "total_items": len(items),
        "succeeded_count": succeeded_count,
        "failed_count": failed_count,
        "image_count": image_count,
        "video_count": video_count,
        "total_faces_detected": total_faces,
        "total_plates_detected": total_plates,
        "avg_image_latency_ms": round(sum(image_latencies) / len(image_latencies), 2) if image_latencies else None,
        "avg_video_latency_ms": round(sum(video_latencies) / len(video_latencies), 2) if video_latencies else None,
    }

    emit_structured_log(
        "INFO",
        "items_listed",
        request_id=request_id,
        bucket=bucket,
        item_count=len(items),
        succeeded_count=succeeded_count,
        failed_count=failed_count,
        presigned_expiry_sec=expiry_sec,
    )

    return _json_response(
        200,
        {
            "bucket": bucket,
            "region": region,
            "presigned_expiry_sec": expiry_sec,
            "summary": summary,
            "items": items,
        },
    )


def handle_upload_url(
    event: Dict[str, Any],
    bucket: str,
    s3_client: Any,
    *,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Handle `POST /upload-url`: validate extension whitelist & return 5-min Presigned PUT URL."""
    try:
        payload = _parse_json_body(event)
    except (ValueError, json.JSONDecodeError) as exc:
        return _json_response(400, {"error": f"Invalid JSON body: {exc}"})

    filename = payload.get("filename")
    try:
        sanitized_name, media_type, default_ct = sanitize_upload_filename(str(filename or ""))
    except ValueError as exc:
        emit_structured_log(
            "WARNING",
            "upload_url_rejected",
            request_id=request_id,
            filename=filename,
            reason=str(exc),
        )
        return _json_response(400, {"error": str(exc)})

    requested_ct = str(payload.get("content_type") or "").strip()
    content_type = requested_ct if requested_ct else default_ct

    input_prefix = _normalize_prefix(os.environ.get("INPUT_PREFIX", "input/"))
    output_prefix = _normalize_prefix(os.environ.get("OUTPUT_PREFIX", "output/"))
    metadata_prefix = _normalize_prefix(os.environ.get("METADATA_PREFIX", "metadata/"))
    expiry_sec = _get_env_int("UPLOAD_URL_EXPIRY_SEC", DEFAULT_PRESIGNED_PUT_EXPIRY)

    target_key = f"{input_prefix}{sanitized_name}"
    stem, ext = posixpath.splitext(sanitized_name)
    expected_output_key = (
        f"{output_prefix}{stem}.mp4" if media_type == "VIDEO" else f"{output_prefix}{sanitized_name}"
    )
    expected_metadata_key = f"{metadata_prefix}{stem}.json"

    upload_url = s3_client.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": bucket,
            "Key": target_key,
            "ContentType": content_type,
        },
        ExpiresIn=expiry_sec,
    )

    emit_structured_log(
        "INFO",
        "upload_url_generated",
        request_id=request_id,
        bucket=bucket,
        target_key=target_key,
        media_type=media_type,
        content_type=content_type,
        expires_in_sec=expiry_sec,
    )

    return _json_response(
        200,
        {
            "upload_url": upload_url,
            "method": "PUT",
            "bucket": bucket,
            "key": target_key,
            "filename": sanitized_name,
            "media_type": media_type,
            "content_type": content_type,
            "expires_in_sec": expiry_sec,
            "expected_output_key": expected_output_key,
            "expected_metadata_key": expected_metadata_key,
        },
    )


def lambda_handler(
    event: Dict[str, Any],
    context: Any = None,
    *,
    s3_client: Any = None,
) -> Dict[str, Any]:
    """AWS Lambda entrypoint for Presigned URL viewer & upload API."""
    request_id = getattr(context, "aws_request_id", None)
    if not isinstance(event, dict):
        return _json_response(400, {"error": "Event payload must be a JSON object."})

    method, path = _extract_method_and_path(event)
    if method == "OPTIONS":
        return {"statusCode": 204, "headers": _build_cors_headers(), "body": ""}

    bucket = os.environ.get("BUCKET_NAME") or os.environ.get("MEDIA_BUCKET") or event.get("bucket")
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"

    try:
        if method == "GET" and path == "/health":
            return handle_health(str(bucket or ""), region)

        if method == "GET" and path == "/items":
            if not bucket:
                return _json_response(500, {"error": "BUCKET_NAME environment variable is not configured."})
            client = s3_client or _create_s3_client()
            return handle_list_items(str(bucket), region, client, request_id=request_id)

        if method == "POST" and path == "/upload-url":
            if not bucket:
                return _json_response(500, {"error": "BUCKET_NAME environment variable is not configured."})
            client = s3_client or _create_s3_client()
            return handle_upload_url(event, str(bucket), client, request_id=request_id)

        return _json_response(
            404,
            {
                "error": f"Route not found: {method} {path}",
                "available_routes": ["GET /health", "GET /items", "POST /upload-url"],
            },
        )
    except Exception as exc:
        emit_structured_log(
            "ERROR",
            "api_viewer_failed",
            request_id=request_id,
            method=method,
            path=path,
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        return _json_response(500, {"error": "Internal server error", "detail": str(exc)})
