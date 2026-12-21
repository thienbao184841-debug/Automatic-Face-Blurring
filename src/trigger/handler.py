"""AWS Lambda trigger converting S3 `input/` upload events into Step Functions executions.

Safety guards:
- Decodes URL-encoded S3 object keys (`unquote_plus`).
- Skips S3 folder marker objects ending with `/`.
- Ignores any object outside the configured `INPUT_PREFIX` (default `input/`) to guarantee
  zero infinite-recursion loops when downstream Lambdas write to `output/` or `metadata/`.
- Generates collision-free Step Functions execution names (<= 80 chars, `[A-Za-z0-9_-]`).
"""

from __future__ import annotations

import json
import logging
import os
import posixpath
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import unquote_plus

try:
    import boto3
except ImportError:  # pragma: no cover - allows offline unit testing without boto3 installed
    boto3 = None  # type: ignore[assignment]

logger = logging.getLogger("trigger")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _stream_handler = logging.StreamHandler()
    _stream_handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_stream_handler)
    logger.propagate = False

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _normalize_prefix(prefix: str) -> str:
    cleaned = prefix.strip("/")
    return f"{cleaned}/" if cleaned else ""


def emit_structured_log(level: str, event_name: str, **fields: Any) -> Dict[str, Any]:
    """Emit a single-line JSON structured log entry for CloudWatch Logs Insights."""
    record: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "level": level.upper(),
        "service": "trigger",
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


def build_execution_name(key: str, *, now_utc: Optional[datetime] = None, suffix: Optional[str] = None) -> str:
    """Create a unique, Step Functions-compliant execution name (<= 80 chars)."""
    basename = posixpath.basename(key)
    stem, _ = posixpath.splitext(basename)
    sanitized = _SAFE_NAME_RE.sub("-", stem).strip("-_") or "media"
    ts = (now_utc or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    unique_suffix = (suffix or uuid.uuid4().hex[:8]).lower()
    # "blur-" (5) + stem (<=40) + "-" (1) + ts (16) + "-" (1) + suffix (8) = 71 <= 80
    name = f"blur-{sanitized[:40]}-{ts}-{unique_suffix[:8]}"
    return name[:80]


def _create_sfn_client() -> Any:
    if boto3 is None:
        raise RuntimeError("boto3 is required when running without an injected sfn_client.")
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "us-east-1"
    return boto3.client("stepfunctions", region_name=region)


def lambda_handler(
    event: Dict[str, Any],
    context: Any = None,
    *,
    sfn_client: Any = None,
) -> Dict[str, Any]:
    """Handle S3 Event Notification records and launch Step Functions executions."""
    request_id = getattr(context, "aws_request_id", None)
    if not isinstance(event, dict):
        raise ValueError("Event payload must be a JSON object.")

    state_machine_arn = event.get("state_machine_arn") or os.environ.get("STATE_MACHINE_ARN")
    if not state_machine_arn:
        raise ValueError("STATE_MACHINE_ARN environment variable is required.")

    input_prefix = _normalize_prefix(os.environ.get("INPUT_PREFIX", "input/"))
    records = event.get("Records")
    if not isinstance(records, list):
        raise ValueError("S3 trigger event must contain a 'Records' list.")

    client = sfn_client or _create_sfn_client()
    executions: List[Dict[str, Any]] = []
    skipped: List[Dict[str, Any]] = []

    try:
        for record in records:
            s3_info = record.get("s3") or {}
            bucket = (s3_info.get("bucket") or {}).get("name")
            obj_info = s3_info.get("object") or {}
            raw_key = obj_info.get("key")

            if not bucket or not raw_key:
                skipped.append({"reason": "malformed_record", "record": record})
                emit_structured_log(
                    "WARNING",
                    "s3_event_skipped",
                    request_id=request_id,
                    reason="malformed_record",
                )
                continue

            key = unquote_plus(str(raw_key))

            if key.endswith("/"):
                skipped.append({"bucket": bucket, "key": key, "reason": "folder_marker"})
                emit_structured_log(
                    "INFO",
                    "s3_event_skipped",
                    request_id=request_id,
                    bucket=bucket,
                    source_key=key,
                    reason="folder_marker",
                )
                continue

            if input_prefix and not key.startswith(input_prefix):
                skipped.append({"bucket": bucket, "key": key, "reason": "outside_input_prefix"})
                emit_structured_log(
                    "WARNING",
                    "s3_event_skipped",
                    request_id=request_id,
                    bucket=bucket,
                    source_key=key,
                    expected_prefix=input_prefix,
                    reason="outside_input_prefix",
                )
                continue

            exec_name = build_execution_name(key)
            sfn_input = {
                "bucket": str(bucket),
                "key": key,
                "trigger_source": "s3_event",
                "event_time": record.get("eventTime"),
                "object_size": obj_info.get("size"),
            }

            resp = client.start_execution(
                stateMachineArn=str(state_machine_arn),
                name=exec_name,
                input=json.dumps(sfn_input, ensure_ascii=False),
            )
            exec_arn = resp.get("executionArn")

            executions.append(
                {
                    "bucket": str(bucket),
                    "key": key,
                    "execution_name": exec_name,
                    "execution_arn": exec_arn,
                }
            )
            emit_structured_log(
                "INFO",
                "pipeline_triggered",
                request_id=request_id,
                status="STARTED",
                bucket=str(bucket),
                source_key=key,
                state_machine_arn=str(state_machine_arn),
                execution_name=exec_name,
                execution_arn=exec_arn,
            )

        return {
            "statusCode": 200,
            "started_count": len(executions),
            "skipped_count": len(skipped),
            "executions": executions,
            "skipped": skipped,
        }
    except Exception as exc:
        emit_structured_log(
            "ERROR",
            "trigger_failed",
            request_id=request_id,
            status="FAILED",
            state_machine_arn=str(state_machine_arn),
            error_type=type(exc).__name__,
            error_message=str(exc),
        )
        raise
