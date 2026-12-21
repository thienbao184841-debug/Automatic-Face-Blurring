"""End-to-End live verification script for Week 3 AWS Serverless Pipeline.

Tests automatically triggered workflows via real S3 uploads (no manual Lambda invoke):
1. Image branch  : Upload `img_09_plate_car.jpg` -> `input/e2e_img_09.jpg` -> Step Functions `SUCCEEDED`
2. Video branch  : Upload `vid_01_faces_conference.mp4` -> `input/e2e_vid_01.mp4` -> Step Functions `SUCCEEDED`
3. Catch/Failure : Upload `e2e_invalid.txt` -> `input/e2e_invalid.txt` -> Step Functions `RecordFailure` -> `FAILED`
4. API & Security: `GET /health`, `GET /items`, Presigned GET (HTTP 200) vs Direct S3 URL (HTTP 403),
                   `POST /upload-url` rejection (`.exe` -> 400) & real Presigned PUT upload -> Step Functions `SUCCEEDED`.

Saves detailed results and Step Functions execution histories to:
`evidence/week3/e2e_stepfunctions_results.json`
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import boto3

REPO_ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = REPO_ROOT / "evidence" / "week3"
STACK_NAME = "face-blurring-phase1"
REGION = "us-east-1"


def get_stack_outputs(cfn_client: Any, stack_name: str = STACK_NAME) -> Dict[str, str]:
    resp = cfn_client.describe_stacks(StackName=stack_name)
    outputs = resp["Stacks"][0].get("Outputs", [])
    return {item["OutputKey"]: item["OutputValue"] for item in outputs}


def http_request(
    url: str,
    *,
    method: str = "GET",
    data: Optional[bytes] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 30,
) -> Tuple[int, Dict[str, str], bytes]:
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def wait_for_sfn_execution(
    sfn_client: Any,
    state_machine_arn: str,
    target_key: str,
    started_after_utc: datetime,
    *,
    timeout_sec: int = 180,
) -> Dict[str, Any]:
    """Poll Step Functions until an execution matching `target_key` finishes."""
    deadline = time.time() + timeout_sec
    matched_arn: Optional[str] = None

    while time.time() < deadline:
        if matched_arn is None:
            resp = sfn_client.list_executions(stateMachineArn=state_machine_arn, maxResults=25)
            for exe in resp.get("executions", []):
                start_dt = exe["startDate"]
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=timezone.utc)
                # Allow 5 seconds clock skew
                if start_dt.timestamp() < started_after_utc.timestamp() - 5:
                    continue
                desc = sfn_client.describe_execution(executionArn=exe["executionArn"])
                try:
                    inp = json.loads(desc.get("input") or "{}")
                except json.JSONDecodeError:
                    inp = {}
                if inp.get("key") == target_key:
                    matched_arn = exe["executionArn"]
                    print(f"    -> Matched execution: {exe['name']} ({desc['status']})")
                    break
        if matched_arn is not None:
            desc = sfn_client.describe_execution(executionArn=matched_arn)
            status = desc["status"]
            if status in ("SUCCEEDED", "FAILED", "TIMED_OUT", "ABORTED"):
                hist = sfn_client.get_execution_history(
                    executionArn=matched_arn,
                    maxResults=200,
                    includeExecutionData=True,
                )
                states_visited: List[Dict[str, Any]] = []
                for ev in hist.get("events", []):
                    ev_type = ev["type"]
                    if ev_type in (
                        "TaskStateEntered",
                        "ChoiceStateEntered",
                        "PassStateEntered",
                        "FailStateEntered",
                        "ExecutionSucceeded",
                        "ExecutionFailed",
                    ):
                        detail_key = (
                            "stateEnteredEventDetails"
                            if "StateEntered" in ev_type
                            else "executionFailedEventDetails"
                            if ev_type == "ExecutionFailed"
                            else "executionSucceededEventDetails"
                        )
                        details = ev.get(detail_key) or {}
                        states_visited.append(
                            {
                                "id": ev["id"],
                                "type": ev_type,
                                "timestamp_utc": ev["timestamp"].isoformat(),
                                "state_name": details.get("name"),
                                "error": details.get("error"),
                                "cause": details.get("cause"),
                            }
                        )

                start_dt = desc["startDate"]
                stop_dt = desc.get("stopDate")
                duration_ms = (
                    round((stop_dt - start_dt).total_seconds() * 1000.0, 2)
                    if stop_dt is not None
                    else None
                )
                return {
                    "execution_arn": matched_arn,
                    "execution_name": desc["name"],
                    "status": status,
                    "start_date_utc": start_dt.isoformat(),
                    "stop_date_utc": stop_dt.isoformat() if stop_dt else None,
                    "duration_ms": duration_ms,
                    "input": json.loads(desc.get("input") or "{}"),
                    "output": json.loads(desc["output"]) if desc.get("output") else None,
                    "error": desc.get("error"),
                    "cause": desc.get("cause"),
                    "states_visited": states_visited,
                }
        time.sleep(2.5)

    raise TimeoutError(
        f"Timed out after {timeout_sec}s waiting for Step Functions execution for '{target_key}'."
    )


def read_s3_json(s3_client: Any, bucket: str, key: str) -> Dict[str, Any]:
    raw = s3_client.get_object(Bucket=bucket, Key=key)["Body"].read()
    return json.loads(raw.decode("utf-8"))


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    sts = boto3.client("sts", region_name=REGION)
    cfn = boto3.client("cloudformation", region_name=REGION)
    s3 = boto3.client("s3", region_name=REGION)
    sfn = boto3.client("stepfunctions", region_name=REGION)
    cw = boto3.client("cloudwatch", region_name=REGION)

    identity = sts.get_caller_identity()
    outputs = get_stack_outputs(cfn, STACK_NAME)

    bucket = outputs["MediaBucketName"]
    state_machine_arn = outputs["StateMachineArn"]
    api_url = outputs["ApiViewerUrl"].rstrip("/")

    print(f"[E2E] Account={identity['Account']} | Region={REGION}")
    print(f"[E2E] Bucket={bucket}")
    print(f"[E2E] StateMachine={state_machine_arn}")
    print(f"[E2E] ApiViewerUrl={api_url}")

    results: Dict[str, Any] = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "account_id": identity["Account"],
        "region": REGION,
        "stack_name": STACK_NAME,
        "stack_outputs": outputs,
        "cases": {},
    }

    # ------------------------------------------------------------------
    # Case 1: Image Auto-Trigger via S3 Upload (img_09_plate_car.jpg)
    # ------------------------------------------------------------------
    print("\n[Case 1] Uploading image -> input/e2e_img_09.jpg (auto Step Functions IMAGE branch)...")
    img_path = REPO_ROOT / "test_data" / "images" / "img_09_plate_car.jpg"
    t1 = datetime.now(timezone.utc)
    s3.put_object(
        Bucket=bucket,
        Key="input/e2e_img_09.jpg",
        Body=img_path.read_bytes(),
        ContentType="image/jpeg",
        ServerSideEncryption="AES256",
    )
    img_exec = wait_for_sfn_execution(sfn, state_machine_arn, "input/e2e_img_09.jpg", t1, timeout_sec=90)
    assert img_exec["status"] == "SUCCEEDED", f"Case 1 failed: {img_exec}"
    img_out_head = s3.head_object(Bucket=bucket, Key="output/e2e_img_09.jpg")
    img_meta = read_s3_json(s3, bucket, "metadata/e2e_img_09.json")
    print(
        f"  [PASS] IMAGE SUCCEEDED in {img_exec['duration_ms']} ms | "
        f"faces={img_meta['faces_detected']}, plates={img_meta['plates_detected']}, "
        f"output_bytes={img_out_head['ContentLength']}"
    )
    results["cases"]["case1_image_auto"] = {
        "execution": img_exec,
        "output_key": "output/e2e_img_09.jpg",
        "output_bytes": img_out_head["ContentLength"],
        "metadata": img_meta,
    }

    # ------------------------------------------------------------------
    # Case 2: Video Auto-Trigger via S3 Upload (vid_01_faces_conference.mp4)
    # ------------------------------------------------------------------
    print("\n[Case 2] Uploading video -> input/e2e_vid_01.mp4 (auto Step Functions VIDEO branch)...")
    vid_path = REPO_ROOT / "test_data" / "videos" / "vid_01_faces_conference.mp4"
    t2 = datetime.now(timezone.utc)
    s3.put_object(
        Bucket=bucket,
        Key="input/e2e_vid_01.mp4",
        Body=vid_path.read_bytes(),
        ContentType="video/mp4",
        ServerSideEncryption="AES256",
    )
    vid_exec = wait_for_sfn_execution(sfn, state_machine_arn, "input/e2e_vid_01.mp4", t2, timeout_sec=180)
    assert vid_exec["status"] == "SUCCEEDED", f"Case 2 failed: {vid_exec}"
    vid_out_head = s3.head_object(Bucket=bucket, Key="output/e2e_vid_01.mp4")
    vid_meta = read_s3_json(s3, bucket, "metadata/e2e_vid_01.json")
    print(
        f"  [PASS] VIDEO SUCCEEDED in {vid_exec['duration_ms']} ms | "
        f"max_faces={vid_meta['max_faces_per_frame']}, saved_api={vid_meta['rekognition_calls_saved_pct']}%, "
        f"output_bytes={vid_out_head['ContentLength']}"
    )
    results["cases"]["case2_video_auto"] = {
        "execution": vid_exec,
        "output_key": "output/e2e_vid_01.mp4",
        "output_bytes": vid_out_head["ContentLength"],
        "metadata": vid_meta,
    }

    # ------------------------------------------------------------------
    # Case 3: Unsupported File Auto-Trigger -> Catch/RecordFailure -> FAILED
    # ------------------------------------------------------------------
    print("\n[Case 3] Uploading invalid file -> input/e2e_invalid.txt (expect RecordFailure -> FAILED)...")
    t3 = datetime.now(timezone.utc)
    s3.put_object(
        Bucket=bucket,
        Key="input/e2e_invalid.txt",
        Body=b"Invalid non-media file uploaded to verify Step Functions RecordFailure and CloudWatch Alarm.\n",
        ContentType="text/plain",
        ServerSideEncryption="AES256",
    )
    err_exec = wait_for_sfn_execution(sfn, state_machine_arn, "input/e2e_invalid.txt", t3, timeout_sec=90)
    assert err_exec["status"] == "FAILED", f"Case 3 expected FAILED, got: {err_exec}"
    err_meta = read_s3_json(s3, bucket, "metadata/e2e_invalid.error.json")
    assert err_meta["status"] == "FAILED"
    print(
        f"  [PASS] INVALID FILE routed to RecordFailure -> FAILED in {err_exec['duration_ms']} ms | "
        f"metadata/e2e_invalid.error.json reason={err_meta['reason']}"
    )
    results["cases"]["case3_invalid_catch"] = {
        "execution": err_exec,
        "error_metadata_key": "metadata/e2e_invalid.error.json",
        "error_metadata": err_meta,
    }

    # ------------------------------------------------------------------
    # Case 4: API Viewer + Presigned URL (200) vs Direct S3 (403) + Presigned PUT
    # ------------------------------------------------------------------
    print("\n[Case 4] Testing api_viewer (/health, /items, Presigned GET vs Direct 403, Presigned PUT)...")
    h_status, h_headers, h_body = http_request(f"{api_url}/health")
    health_json = json.loads(h_body.decode("utf-8"))
    assert h_status == 200 and health_json.get("status") == "ok", f"/health failed: {h_status} {h_body}"
    print(f"  [PASS] GET /health -> HTTP {h_status} ({health_json['bucket']})")

    i_status, i_headers, i_body = http_request(f"{api_url}/items")
    items_json = json.loads(i_body.decode("utf-8"))
    assert i_status == 200, f"/items failed: {i_status}"
    items_list = items_json.get("items", [])
    e2e_img_item = next((x for x in items_list if x.get("source_key") == "input/e2e_img_09.jpg"), None)
    e2e_vid_item = next((x for x in items_list if x.get("source_key") == "input/e2e_vid_01.mp4"), None)
    e2e_err_item = next((x for x in items_list if x.get("source_key") == "input/e2e_invalid.txt"), None)
    assert e2e_img_item and e2e_vid_item and e2e_err_item, "Missing E2E items in GET /items response"
    print(
        f"  [PASS] GET /items -> HTTP {i_status}, total_items={items_json['summary']['total_items']}, "
        f"all 3 E2E items present"
    )

    # Verify Presigned GET returns 200 while Direct S3 public URL returns 403 AccessDenied
    pg_status, _, pg_bytes = http_request(e2e_img_item["output_url"])
    assert pg_status == 200 and len(pg_bytes) > 1000, f"Presigned GET failed: {pg_status}"

    direct_s3_url = f"https://{bucket}.s3.{REGION}.amazonaws.com/output/e2e_img_09.jpg"
    direct_status, _, direct_body = http_request(direct_s3_url)
    assert direct_status == 403, f"Expected Direct S3 URL HTTP 403, got {direct_status}"
    print(
        f"  [PASS] Security check: Presigned GET -> HTTP {pg_status} ({len(pg_bytes)} B) | "
        f"Direct S3 URL -> HTTP {direct_status} (AccessDenied)"
    )

    # Verify POST /upload-url rejects disallowed extension (.exe -> 400)
    rej_status, _, rej_body = http_request(
        f"{api_url}/upload-url",
        method="POST",
        data=json.dumps({"filename": "blocked_script.exe"}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    assert rej_status == 400, f"Expected 400 for .exe upload, got {rej_status}"
    print(f"  [PASS] POST /upload-url (.exe) -> HTTP {rej_status} rejected cleanly")

    # Verify POST /upload-url (Presigned PUT) uploads real image & auto-triggers Step Functions
    up_req_status, _, up_req_body = http_request(
        f"{api_url}/upload-url",
        method="POST",
        data=json.dumps(
            {"filename": "e2e_presigned_img_01.jpg", "content_type": "image/jpeg"}
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    assert up_req_status == 200, f"POST /upload-url failed: {up_req_status} {up_req_body}"
    up_req_json = json.loads(up_req_body.decode("utf-8"))

    t4 = datetime.now(timezone.utc)
    img01_bytes = (REPO_ROOT / "test_data" / "images" / "img_01_face_single.jpg").read_bytes()
    put_status, _, _ = http_request(
        up_req_json["upload_url"],
        method="PUT",
        data=img01_bytes,
        headers={"Content-Type": up_req_json["content_type"]},
    )
    assert put_status == 200, f"Presigned PUT failed: HTTP {put_status}"
    put_exec = wait_for_sfn_execution(
        sfn, state_machine_arn, up_req_json["key"], t4, timeout_sec=90
    )
    assert put_exec["status"] == "SUCCEEDED", f"Presigned PUT execution failed: {put_exec}"
    put_meta = read_s3_json(s3, bucket, up_req_json["expected_metadata_key"])
    print(
        f"  [PASS] Presigned PUT upload -> HTTP {put_status} -> Step Functions SUCCEEDED "
        f"in {put_exec['duration_ms']} ms (faces={put_meta['faces_detected']})"
    )

    results["cases"]["case4_api_and_security"] = {
        "health_http_status": h_status,
        "health_response": health_json,
        "items_http_status": i_status,
        "items_summary": items_json["summary"],
        "presigned_get_http_status": pg_status,
        "presigned_get_bytes": len(pg_bytes),
        "direct_s3_url": direct_s3_url,
        "direct_s3_http_status": direct_status,
        "disallowed_upload_http_status": rej_status,
        "disallowed_upload_response": json.loads(rej_body.decode("utf-8")),
        "presigned_put_http_status": put_status,
        "presigned_put_key": up_req_json["key"],
        "presigned_put_execution": put_exec,
        "presigned_put_metadata": put_meta,
    }

    # Snapshot CloudWatch Alarms state
    alarm_names = [
        outputs["ImageProcessorErrorAlarmName"],
        outputs["StepFunctionsFailedAlarmName"],
    ]
    alarms_resp = cw.describe_alarms(AlarmNames=alarm_names)
    results["cloudwatch_alarms"] = [
        {
            "alarm_name": a["AlarmName"],
            "state_value": a["StateValue"],
            "state_reason": a.get("StateReason"),
            "metric_name": a.get("MetricName"),
            "namespace": a.get("Namespace"),
            "threshold": a.get("Threshold"),
        }
        for a in alarms_resp.get("MetricAlarms", [])
    ]

    out_path = EVIDENCE_DIR / "e2e_stepfunctions_results.json"
    out_path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[E2E] ALL 4 CASES PASSED! Saved results -> {out_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
