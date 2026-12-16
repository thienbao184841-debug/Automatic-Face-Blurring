"""Run Week 2 full 18-image batch test against live AWS Lambda `face-blurring-image-processor`.

Workflow:
1. Upload all 18 images from `test_data/images/` to `s3://<bucket>/input/` (SSE-S3 AES256).
2. Invoke live AWS Lambda `face-blurring-image-processor` for every image and record metrics.
3. Verify all `edge_no_target` images (`img_16`..`img_18`) return 0 faces & 0 license plates.
4. Download all 18 blurred outputs + 18 metadata JSON files into `build/week2_batch/`.
5. Render 5 compact, high-clarity Before | After comparison collages by scenario group under
   `evidence/week2/before_after/` and save `evidence/week2/batch_results_18_images.json`.
6. Export real CloudWatch structured JSON logs for the 18-image run to
   `evidence/week2/cloudwatch_logs_week2.json`.
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_IMAGES_DIR = REPO_ROOT / "test_data" / "images"
MANIFEST_PATH = REPO_ROOT / "test_data" / "dataset_manifest.json"
BUILD_BATCH_DIR = REPO_ROOT / "build" / "week2_batch"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "week2"
BEFORE_AFTER_DIR = EVIDENCE_DIR / "before_after"

REGION = "us-east-1"
BUCKET_NAME = "face-blurring-media-24110162-2026"
FUNCTION_NAME = "face-blurring-image-processor"
LOG_GROUP_NAME = "/aws/lambda/face-blurring-image-processor"

SCENARIO_GROUPS: List[Tuple[str, str, str]] = [
    ("face_single", "01_face_single_before_after.jpg", "Group 1: Single Face (DetectFaces, 8% Padding)"),
    ("face_group", "02_face_group_before_after.jpg", "Group 2: Multiple Faces (Group Portraits, 8% Padding)"),
    ("plate_car", "03_plate_car_before_after.jpg", "Group 3: Car License Plates (DetectLabels + DetectText)"),
    ("street_mixed", "04_street_mixed_before_after.jpg", "Group 4: Street Mixed (Faces & Vehicles)"),
    ("edge_no_target", "05_edge_no_target_before_after.jpg", "Group 5: Edge Case - No Target (Must Return 0 Blurred)"),
]


def _run_aws(args: List[str]) -> str:
    env = os.environ.copy()
    # Ensure AWS CLI installed via winget is on PATH in Windows subprocesses
    cmd = ["aws"] + args
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if proc.returncode != 0:
        raise RuntimeError(f"AWS CLI failed ({' '.join(cmd)}):\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
    return proc.stdout.strip()


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguisb.ttf"]
        if bold
        else ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _fit_box(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Letterbox-fit image cleanly into (target_w, target_h) preserving aspect ratio."""
    im = ImageOps.exif_transpose(img).convert("RGB")
    im.thumbnail((target_w, target_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), color=(24, 28, 36))
    ox = (target_w - im.width) // 2
    oy = (target_h - im.height) // 2
    canvas.paste(im, (ox, oy))
    return canvas


def render_scenario_collage(
    group_title: str,
    rows: List[Dict[str, Any]],
    out_path: Path,
) -> None:
    """Render a clean side-by-side Before | After JPEG collage for a scenario group."""
    cell_w, cell_h = 560, 360
    pad = 20
    gap = 18
    header_h = 64
    row_label_h = 34
    col_header_h = 30

    total_w = pad * 2 + cell_w * 2 + gap
    total_h = header_h + col_header_h + len(rows) * (row_label_h + cell_h + pad) + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(248, 250, 252))
    draw = ImageDraw.Draw(canvas)

    f_title = _load_font(24, bold=True)
    f_col = _load_font(16, bold=True)
    f_row = _load_font(15, bold=True)
    f_badge = _load_font(14, bold=False)

    # Top title banner
    draw.rectangle([0, 0, total_w, header_h], fill=(35, 47, 62))
    draw.text((pad, 18), group_title, fill=(255, 255, 255), font=f_title)

    # Column headers
    y_col = header_h + 6
    draw.text((pad + cell_w // 2 - 75, y_col), "BEFORE (Original)", fill=(30, 64, 175), font=f_col)
    draw.text((pad + cell_w + gap + cell_w // 2 - 110, y_col), "AFTER (AWS Lambda Blurred)", fill=(21, 128, 61), font=f_col)

    y = header_h + col_header_h + 6
    for row in rows:
        fname = row["filename"]
        faces = row["faces_detected"]
        plates = row["plates_detected"]
        ms = row["total_ms"]
        plate_txts = [p["text"] for p in row.get("license_plates", []) if p.get("text")]
        plate_note = f" [{', '.join(plate_txts)}]" if plate_txts else ""

        # Row status bar
        draw.rectangle([pad, y, total_w - pad, y + row_label_h - 4], fill=(226, 232, 240))
        draw.text((pad + 10, y + 6), f"{fname} ({row['image_width']}x{row['image_height']})", fill=(15, 23, 42), font=f_row)
        stats_str = f"Faces: {faces} | Plates: {plates}{plate_note} | Total: {ms:.0f} ms | Padding: 8%"
        draw.text((pad + cell_w + gap + 8, y + 7), stats_str, fill=(30, 41, 59), font=f_badge)

        y_img = y + row_label_h
        before_path = TEST_IMAGES_DIR / fname
        after_path = BUILD_BATCH_DIR / "outputs" / fname

        with Image.open(before_path) as b_im, Image.open(after_path) as a_im:
            canvas.paste(_fit_box(b_im, cell_w, cell_h), (pad, y_img))
            canvas.paste(_fit_box(a_im, cell_w, cell_h), (pad + cell_w + gap, y_img))

        # Subtle borders around images
        draw.rectangle([pad, y_img, pad + cell_w - 1, y_img + cell_h - 1], outline=(148, 163, 184), width=2)
        draw.rectangle(
            [pad + cell_w + gap, y_img, pad + cell_w * 2 + gap - 1, y_img + cell_h - 1],
            outline=(22, 163, 74),
            width=2,
        )
        y = y_img + cell_h + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=82, optimize=True)
    kb = out_path.stat().st_size / 1024.0
    print(f"[collage] Saved {out_path.relative_to(REPO_ROOT)} ({kb:.1f} KB)")


def _scenario_key_from_filename(filename: str) -> str:
    # e.g. img_01_face_single.jpg -> face_single
    stem = Path(filename).stem
    parts = stem.split("_", 2)
    return parts[2] if len(parts) == 3 else "other"


def export_cloudwatch_logs(start_time_ms: int, expected_request_ids: List[str]) -> Dict[str, Any]:
    """Fetch real structured JSON logs emitted by Lambda during this 18-image batch run."""
    print(f"\n[logs] Waiting 8s for CloudWatch Logs ingestion ({LOG_GROUP_NAME})...")
    time.sleep(8)

    raw = _run_aws(
        [
            "logs",
            "filter-log-events",
            "--region",
            REGION,
            "--log-group-name",
            LOG_GROUP_NAME,
            "--start-time",
            str(start_time_ms),
            "--filter-pattern",
            "image_processed",
            "--output",
            "json",
        ]
    )
    data = json.loads(raw)
    events = data.get("events", [])
    req_set = set(expected_request_ids)

    parsed_logs: List[Dict[str, Any]] = []
    for ev in events:
        msg = ev.get("message", "").strip()
        try:
            obj = json.loads(msg)
        except json.JSONDecodeError:
            continue
        if obj.get("request_id") in req_set:
            parsed_logs.append(
                {
                    "logStreamName": ev.get("logStreamName"),
                    "ingestionTime": ev.get("ingestionTime"),
                    "timestamp": ev.get("timestamp"),
                    "eventId": ev.get("eventId"),
                    "parsed_message": obj,
                }
            )

    parsed_logs.sort(key=lambda x: x["parsed_message"].get("source_key", ""))
    export_obj = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "region": REGION,
        "log_group_name": LOG_GROUP_NAME,
        "start_time_ms": start_time_ms,
        "matched_log_count": len(parsed_logs),
        "events": parsed_logs,
    }
    out_file = EVIDENCE_DIR / "cloudwatch_logs_week2.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(export_obj, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[logs] Exported {len(parsed_logs)}/18 structured CloudWatch logs to {out_file.relative_to(REPO_ROOT)}")
    return export_obj


def main() -> None:
    (BUILD_BATCH_DIR / "outputs").mkdir(parents=True, exist_ok=True)
    (BUILD_BATCH_DIR / "metadata").mkdir(parents=True, exist_ok=True)
    BEFORE_AFTER_DIR.mkdir(parents=True, exist_ok=True)

    # Load dataset manifest descriptions if available
    manifest_map: Dict[str, Dict[str, Any]] = {}
    if MANIFEST_PATH.exists():
        for entry in json.loads(MANIFEST_PATH.read_text(encoding="utf-8")):
            manifest_map[Path(entry["filename"]).name] = entry

    images = sorted(TEST_IMAGES_DIR.glob("*.jpg"))
    if len(images) != 18:
        raise RuntimeError(f"Expected 18 images in {TEST_IMAGES_DIR}, found {len(images)}")

    # Capture AWS identity for audit trail
    identity = json.loads(_run_aws(["sts", "get-caller-identity", "--output", "json"]))
    batch_start_ms = int(time.time() * 1000) - 2000
    print(f"[batch] Account={identity['Account']} | Region={REGION} | Bucket={BUCKET_NAME} | Function={FUNCTION_NAME}")
    print(f"[batch] Starting 18-image batch run at {datetime.now(timezone.utc).isoformat()}\n")

    results: List[Dict[str, Any]] = []
    request_ids: List[str] = []

    with tempfile.TemporaryDirectory(prefix="lambda_inv_") as tmp_str:
        tmp_dir = Path(tmp_str)
        for idx, img_path in enumerate(images, 1):
            fname = img_path.name
            stem = img_path.stem
            scenario_key = _scenario_key_from_filename(fname)
            s3_input_key = f"input/{fname}"

            # 1. Upload original image to S3 input/
            _run_aws(
                [
                    "s3",
                    "cp",
                    str(img_path),
                    f"s3://{BUCKET_NAME}/{s3_input_key}",
                    "--region",
                    REGION,
                    "--sse",
                    "AES256",
                    "--only-show-errors",
                ]
            )

            # 2. Invoke live Lambda function
            payload_file = tmp_dir / f"payload_{idx:02d}.json"
            resp_file = tmp_dir / f"resp_{idx:02d}.json"
            payload_file.write_text(
                json.dumps({"bucket": BUCKET_NAME, "key": s3_input_key}),
                encoding="utf-8",
            )
            _run_aws(
                [
                    "lambda",
                    "invoke",
                    "--region",
                    REGION,
                    "--function-name",
                    FUNCTION_NAME,
                    "--cli-binary-format",
                    "raw-in-base64-out",
                    "--payload",
                    f"file://{payload_file}",
                    str(resp_file),
                ]
            )
            resp = json.loads(resp_file.read_text(encoding="utf-8"))
            if resp.get("statusCode") != 200 or resp.get("status") != "SUCCEEDED":
                raise RuntimeError(f"Lambda failed on {fname}: {resp}")

            # 3. Download blurred image & metadata JSON
            out_img_local = BUILD_BATCH_DIR / "outputs" / fname
            out_meta_local = BUILD_BATCH_DIR / "metadata" / f"{stem}.json"
            _run_aws(
                [
                    "s3",
                    "cp",
                    f"s3://{BUCKET_NAME}/{resp['output_key']}",
                    str(out_img_local),
                    "--region",
                    REGION,
                    "--only-show-errors",
                ]
            )
            _run_aws(
                [
                    "s3",
                    "cp",
                    f"s3://{BUCKET_NAME}/{resp['metadata_key']}",
                    str(out_meta_local),
                    "--region",
                    REGION,
                    "--only-show-errors",
                ]
            )

            meta = json.loads(out_meta_local.read_text(encoding="utf-8"))
            request_ids.append(meta["request_id"])
            row = {
                "index": idx,
                "filename": fname,
                "scenario_group": scenario_key,
                "scenario_label": manifest_map.get(fname, {}).get("scenario", scenario_key),
                "license": manifest_map.get(fname, {}).get("license", ""),
                "status": meta["status"],
                "request_id": meta["request_id"],
                "processed_at_utc": meta["processed_at_utc"],
                "image_width": meta["image_width"],
                "image_height": meta["image_height"],
                "padding": meta["padding"],
                "blur_method": meta["blur_method"],
                "faces_detected": meta["faces_detected"],
                "plates_detected": meta["plates_detected"],
                "total_blurred_regions": meta["total_blurred_regions"],
                "license_plates": meta["license_plates"],
                "faces": meta["faces"],
                "rekognition_ms": meta["metrics_ms"]["rekognition_ms"],
                "blur_ms": meta["metrics_ms"]["blur_ms"],
                "total_ms": meta["metrics_ms"]["total_ms"],
                "output_key": meta["output_key"],
                "metadata_key": meta["metadata_key"],
            }
            results.append(row)
            plate_texts = [p.get("text") or "(label)" for p in meta["license_plates"]]
            print(
                f"  [{idx:02d}/18] {fname:<28} | faces={row['faces_detected']:<2} "
                f"| plates={row['plates_detected']:<2} {str(plate_texts):<18} "
                f"| total={row['total_ms']:7.1f} ms | {row['status']}"
            )

    # 4. Strict Edge-Case Verification (img_16..18 MUST have 0 faces and 0 plates)
    edge_rows = [r for r in results if r["scenario_group"] == "edge_no_target"]
    edge_failures = [
        r for r in edge_rows if r["faces_detected"] != 0 or r["plates_detected"] != 0 or r["total_blurred_regions"] != 0
    ]

    # 5. Aggregate Metrics
    latencies = [r["total_ms"] for r in results]
    sorted_lat = sorted(latencies)
    p95_idx = max(0, min(len(sorted_lat) - 1, int(round(0.95 * (len(sorted_lat) - 1)))))
    summary = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "aws_account_id": identity["Account"],
        "aws_region": REGION,
        "s3_bucket": BUCKET_NAME,
        "lambda_function": FUNCTION_NAME,
        "cloudwatch_log_group": LOG_GROUP_NAME,
        "batch_start_ms": batch_start_ms,
        "total_images": len(results),
        "succeeded_images": sum(1 for r in results if r["status"] == "SUCCEEDED"),
        "total_faces_detected": sum(r["faces_detected"] for r in results),
        "total_plates_detected": sum(r["plates_detected"] for r in results),
        "total_blurred_regions": sum(r["total_blurred_regions"] for r in results),
        "edge_no_target_count": len(edge_rows),
        "edge_no_target_all_empty": len(edge_failures) == 0,
        "latency_ms": {
            "min": round(min(latencies), 2),
            "avg": round(statistics.mean(latencies), 2),
            "p50": round(statistics.median(latencies), 2),
            "p95": round(sorted_lat[p95_idx], 2),
            "max": round(max(latencies), 2),
        },
        "results": results,
    }

    summary_path = EVIDENCE_DIR / "batch_results_18_images.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[summary] Saved {summary_path.relative_to(REPO_ROOT)}")

    # 6. Render 5 Before | After comparison collages
    for group_key, out_filename, group_title in SCENARIO_GROUPS:
        group_rows = [r for r in results if r["scenario_group"] == group_key]
        if group_rows:
            render_scenario_collage(group_title, group_rows, BEFORE_AFTER_DIR / out_filename)

    # 7. Export CloudWatch structured logs for this 18-image run
    export_cloudwatch_logs(batch_start_ms, request_ids)

    print("\n=== BATCH SUMMARY ===")
    print(f"Images succeeded        : {summary['succeeded_images']}/{summary['total_images']}")
    print(f"Total faces detected    : {summary['total_faces_detected']}")
    print(f"Total plates detected   : {summary['total_plates_detected']}")
    print(f"Edge no-target all 0?   : {summary['edge_no_target_all_empty']} ({len(edge_rows)} images)")
    print(
        f"Latency (ms)            : min={summary['latency_ms']['min']}, "
        f"avg={summary['latency_ms']['avg']}, p50={summary['latency_ms']['p50']}, "
        f"p95={summary['latency_ms']['p95']}, max={summary['latency_ms']['max']}"
    )

    if edge_failures:
        print("\n[ERROR] False positive detected on edge_no_target images:", file=sys.stderr)
        for ef in edge_failures:
            print(f"  - {ef['filename']}: faces={ef['faces_detected']}, plates={ef['plates_detected']}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
