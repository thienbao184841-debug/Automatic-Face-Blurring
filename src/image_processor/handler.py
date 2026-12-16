"""AWS Lambda handler for automatic face and license plate blurring in images.

Supports:
- Direct invocation / Step Functions payload: {"bucket": "...", "key": "input/photo.jpg", ...}
- S3 Event Notification payload: {"Records": [{"s3": {"bucket": {"name": ...}, "object": {"key": ...}}}]}

Workflow per image:
1. Call Amazon Rekognition DetectFaces, DetectLabels, and DetectText on S3Object.
2. Filter faces (Confidence >= 80%) and license plates (DetectLabels + DetectText + regex).
3. Download image from S3, apply EXIF-safe Pillow blurring with 8% default padding.
4. Upload blurred image to `output/` and metadata JSON to `metadata/` (SSE-S3 AES256).
5. Emit a single-line structured JSON log record to CloudWatch for observability.
"""

from __future__ import annotations

import io
import json
import logging
import os
import posixpath
import time
from datetime import datetime, timezone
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
        DEFAULT_PADDING,
        DEFAULT_TEXT_CONFIDENCE,
        blur_image_regions,
        extract_face_detections,
        extract_license_plate_detections,
    )
except ImportError:
    from src.image_processor.blur_utils import (
        DEFAULT_FACE_CONFIDENCE,
        DEFAULT_LABEL_CONFIDENCE,
        DEFAULT_PADDING,
        DEFAULT_TEXT_CONFIDENCE,
        blur_image_regions,
        extract_face_detections,
        extract_license_plate_detections,
    )

logger = logging.getLogger("image_processor")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _stream_handler = logging.StreamHandler()
    _stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_stream_handler)
    logger.propagate = False

SUPPORTED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png"})


def _get_env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    return float(raw)


def _normalize_prefix(prefix: str) -> str:
    cleaned = prefix.strip("/")
    return f"{cleaned}/" if cleaned else ""


def build_output_keys(
    source_key: str,
    input_prefix: str = "input/",
    output_prefix: str = "output/",
    metadata_prefix: str = "metadata/",
) -> Tuple[str, str]:
    """Map an input S3 key (e.g. `input/sub/img_01.jpg`) to output image & metadata JSON keys."""
    in_pref = _normalize_prefix(input_prefix)
    out_pref = _normalize_prefix(output_prefix)
    meta_pref = _normalize_prefix(metadata_prefix)

    rel_key = source_key.lstrip("/")
    if in_pref and rel_key.startswith(in_pref):
        rel_key = rel_key[len(in_pref) :]

    output_key = f"{out_pref}{rel_key}"
    stem, _ = posixpath.splitext(rel_key)
    metadata_key = f"{meta_pref}{stem}.json"
    return output_key, metadata_key


def parse_event_targets(event: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Extract a list of image processing targets from either direct invoke or S3 Event payload."""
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
            # Ignore S3 folder marker objects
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
            "blur_method": event.get("blur_method"),
            "padding": event.get("padding"),
        }
    ]


def emit_structured_log(level: str, event_name: str, **fields: Any) -> Dict[str, Any]:
    """Emit a single-line JSON structured log entry suitable for CloudWatch Logs Insights."""
    record: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "service": "image_processor",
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


def _encode_image(image: Image.Image, source_key: str) -> Tuple[bytes, str]:
    """Encode PIL Image back to JPEG or PNG bytes matching the source extension."""
    _, ext = posixpath.splitext(source_key.lower())
    buf = io.BytesIO()
    if ext == ".png":
        image.save(buf, format="PNG", optimize=True)
        return buf.getvalue(), "image/png"

    rgb_img = image.convert("RGB") if image.mode != "RGB" else image
    rgb_img.save(buf, format="JPEG", quality=92, optimize=True)
    return buf.getvalue(), "image/jpeg"


def process_single_image(
    bucket: str,
    key: str,
    s3_client: Any,
    rekognition_client: Any,
    *,
    blur_method: Optional[str] = None,
    padding: Optional[float] = None,
    face_confidence: Optional[float] = None,
    label_confidence: Optional[float] = None,
    text_confidence: Optional[float] = None,
    request_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run Rekognition detection, Pillow blurring, S3 upload, and structured logging for one image."""
    t_start = time.perf_counter()

    _, ext = posixpath.splitext(key.lower())
    if ext not in SUPPORTED_IMAGE_EXTENSIONS:
        raise ValueError(
            f"Unsupported image extension '{ext}' for key '{key}'. "
            f"Supported: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
        )

    eff_method = (blur_method or os.environ.get("BLUR_METHOD", "gaussian")).strip().lower()
    eff_padding = float(padding if padding is not None else _get_env_float("BLUR_PADDING", DEFAULT_PADDING))
    eff_face_conf = float(
        face_confidence
        if face_confidence is not None
        else _get_env_float("FACE_CONFIDENCE", DEFAULT_FACE_CONFIDENCE)
    )
    eff_label_conf = float(
        label_confidence
        if label_confidence is not None
        else _get_env_float("LABEL_CONFIDENCE", DEFAULT_LABEL_CONFIDENCE)
    )
    eff_text_conf = float(
        text_confidence
        if text_confidence is not None
        else _get_env_float("TEXT_CONFIDENCE", DEFAULT_TEXT_CONFIDENCE)
    )

    input_prefix = os.environ.get("INPUT_PREFIX", "input/")
    output_prefix = os.environ.get("OUTPUT_PREFIX", "output/")
    metadata_prefix = os.environ.get("METADATA_PREFIX", "metadata/")
    output_key, metadata_key = build_output_keys(
        key,
        input_prefix=input_prefix,
        output_prefix=output_prefix,
        metadata_prefix=metadata_prefix,
    )

    s3_image_ref = {"S3Object": {"Bucket": bucket, "Name": key}}

    # 1. Call Amazon Rekognition APIs
    t_rek = time.perf_counter()
    faces_resp = rekognition_client.detect_faces(Image=s3_image_ref, Attributes=["DEFAULT"])
    labels_resp = rekognition_client.detect_labels(
        Image=s3_image_ref,
        MaxLabels=50,
        MinConfidence=eff_label_conf,
    )
    text_resp = rekognition_client.detect_text(Image=s3_image_ref)
    rekognition_ms = round((time.perf_counter() - t_rek) * 1000.0, 2)

    # 2. Filter faces & license plates
    face_detections = extract_face_detections(
        faces_resp.get("FaceDetails", []),
        min_confidence=eff_face_conf,
    )
    plate_detections = extract_license_plate_detections(
        labels_resp.get("Labels", []),
        text_resp.get("TextDetections", []),
        min_label_confidence=eff_label_conf,
        min_text_confidence=eff_text_conf,
    )
    all_detections = face_detections + plate_detections

    # 3. Download source image from S3 and blur regions with Pillow
    t_blur = time.perf_counter()
    s3_obj = s3_client.get_object(Bucket=bucket, Key=key)
    raw_bytes = s3_obj["Body"].read()

    with Image.open(io.BytesIO(raw_bytes)) as src_img:
        blurred_img, enriched_detections = blur_image_regions(
            src_img,
            all_detections,
            method=eff_method,
            padding=eff_padding,
        )
        img_width, img_height = blurred_img.size
        out_bytes, content_type = _encode_image(blurred_img, key)
    blur_ms = round((time.perf_counter() - t_blur) * 1000.0, 2)

    # 4. Upload blurred image and JSON metadata to S3
    s3_client.put_object(
        Bucket=bucket,
        Key=output_key,
        Body=out_bytes,
        ContentType=content_type,
        ServerSideEncryption="AES256",
    )

    enriched_faces = [d for d in enriched_detections if d["type"] == "face"]
    enriched_plates = [d for d in enriched_detections if d["type"] == "license_plate"]
    processing_ms = round((time.perf_counter() - t_start) * 1000.0, 2)

    metadata: Dict[str, Any] = {
        "status": "SUCCEEDED",
        "request_id": request_id,
        "processed_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_bucket": bucket,
        "source_key": key,
        "output_key": output_key,
        "metadata_key": metadata_key,
        "image_width": img_width,
        "image_height": img_height,
        "input_bytes": len(raw_bytes),
        "output_bytes": len(out_bytes),
        "blur_method": eff_method,
        "padding": eff_padding,
        "thresholds": {
            "face_confidence": eff_face_conf,
            "label_confidence": eff_label_conf,
            "text_confidence": eff_text_conf,
        },
        "faces_detected": len(enriched_faces),
        "plates_detected": len(enriched_plates),
        "total_blurred_regions": len(enriched_detections),
        "faces": enriched_faces,
        "license_plates": enriched_plates,
        "metrics_ms": {
            "rekognition_ms": rekognition_ms,
            "blur_ms": blur_ms,
            "total_ms": processing_ms,
        },
    }

    s3_client.put_object(
        Bucket=bucket,
        Key=metadata_key,
        Body=json.dumps(metadata, ensure_ascii=False, indent=2).encode("utf-8"),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )

    # 5. Structured CloudWatch JSON log (one complete metrics record per image)
    emit_structured_log(
        "INFO",
        "image_processed",
        request_id=request_id,
        status="SUCCEEDED",
        bucket=bucket,
        source_key=key,
        output_key=output_key,
        metadata_key=metadata_key,
        image_width=img_width,
        image_height=img_height,
        blur_method=eff_method,
        padding=eff_padding,
        faces_detected=len(enriched_faces),
        plates_detected=len(enriched_plates),
        total_blurred_regions=len(enriched_detections),
        rekognition_ms=rekognition_ms,
        blur_ms=blur_ms,
        total_ms=processing_ms,
    )

    return metadata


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
    """AWS Lambda entrypoint for direct invoke, Step Functions, and S3 Event notifications."""
    request_id = getattr(context, "aws_request_id", None)

    try:
        targets = parse_event_targets(event)
        if not targets:
            emit_structured_log(
                "INFO",
                "no_targets_to_process",
                request_id=request_id,
                status="SKIPPED",
            )
            return {"statusCode": 200, "processed_count": 0, "results": []}

        if s3_client is None or rekognition_client is None:
            default_s3, default_rek = _create_aws_clients()
            s3_client = s3_client or default_s3
            rekognition_client = rekognition_client or default_rek

        results: List[Dict[str, Any]] = []
        for target in targets:
            res = process_single_image(
                bucket=target["bucket"],
                key=target["key"],
                s3_client=s3_client,
                rekognition_client=rekognition_client,
                blur_method=target.get("blur_method"),
                padding=target.get("padding"),
                request_id=request_id,
            )
            results.append(res)

        if len(results) == 1 and "Records" not in event:
            return {"statusCode": 200, **results[0]}

        return {
            "statusCode": 200,
            "processed_count": len(results),
            "results": results,
        }
    except Exception as exc:
        emit_structured_log(
            "ERROR",
            "image_processing_failed",
            request_id=request_id,
            status="FAILED",
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise
