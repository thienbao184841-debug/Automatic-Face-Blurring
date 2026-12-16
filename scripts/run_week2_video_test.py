"""Run live AWS Lambda `face-blurring-video-processor` test on both public videos in `test_data/videos/`.

Produces:
- `evidence/week2/video_results_2_videos.json`
- `evidence/week2/before_after/06_video_frames_before_after.jpg` (4 Before|After keyframe pairs across 2 videos)
- `evidence/week2/cloudwatch_logs_video_week2.json`
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import cv2
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_VIDEOS_DIR = REPO_ROOT / "test_data" / "videos"
BUILD_VID_DIR = REPO_ROOT / "build" / "week2_videos"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "week2"
BEFORE_AFTER_DIR = EVIDENCE_DIR / "before_after"

REGION = "us-east-1"
BUCKET_NAME = "face-blurring-media-24110162-2026"
FUNCTION_NAME = "face-blurring-video-processor"
LOG_GROUP_NAME = "/aws/lambda/face-blurring-video-processor"


def _run_aws(args: List[str]) -> str:
    proc = subprocess.run(["aws"] + args, capture_output=True, text=True, env=os.environ.copy())
    if proc.returncode != 0:
        raise RuntimeError(f"AWS CLI failed ({' '.join(args)}):\nSTDOUT: {proc.stdout}\nSTDERR: {proc.stderr}")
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


def _grab_frame_rgb(video_path: Path, frame_index: int) -> Image.Image:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {video_path}")
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    ok, bgr = cap.read()
    cap.release()
    if not ok or bgr is None:
        raise RuntimeError(f"Failed to read frame {frame_index} from {video_path}")
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)


def _fit_box(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    im = img.convert("RGB")
    im.thumbnail((target_w, target_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (target_w, target_h), color=(24, 28, 36))
    canvas.paste(im, ((target_w - im.width) // 2, (target_h - im.height) // 2))
    return canvas


def render_video_frames_collage(pairs: List[Tuple[str, str, Image.Image, Image.Image]], out_path: Path) -> None:
    cell_w, cell_h = 560, 315
    pad = 20
    gap = 18
    header_h = 64
    col_header_h = 30
    row_label_h = 34

    total_w = pad * 2 + cell_w * 2 + gap
    total_h = header_h + col_header_h + len(pairs) * (row_label_h + cell_h + pad) + pad

    canvas = Image.new("RGB", (total_w, total_h), color=(248, 250, 252))
    draw = ImageDraw.Draw(canvas)
    f_title = _load_font(22, bold=True)
    f_col = _load_font(16, bold=True)
    f_row = _load_font(15, bold=True)
    f_badge = _load_font(14, bold=False)

    draw.rectangle([0, 0, total_w, header_h], fill=(35, 47, 62))
    draw.text(
        (pad, 19),
        "Group 6: Video Processing Before | After Keyframes (FFmpeg + 2 fps Sampling, 15% Padding)",
        fill=(255, 255, 255),
        font=f_title,
    )

    y_col = header_h + 6
    draw.text((pad + cell_w // 2 - 80, y_col), "BEFORE (Original Frame)", fill=(30, 64, 175), font=f_col)
    draw.text(
        (pad + cell_w + gap + cell_w // 2 - 120, y_col),
        "AFTER (Lambda FFmpeg Blurred)",
        fill=(21, 128, 61),
        font=f_col,
    )

    y = header_h + col_header_h + 6
    for left_label, right_label, b_im, a_im in pairs:
        draw.rectangle([pad, y, total_w - pad, y + row_label_h - 4], fill=(226, 232, 240))
        draw.text((pad + 10, y + 6), left_label, fill=(15, 23, 42), font=f_row)
        draw.text((pad + cell_w + gap + 8, y + 7), right_label, fill=(30, 41, 59), font=f_badge)

        y_img = y + row_label_h
        canvas.paste(_fit_box(b_im, cell_w, cell_h), (pad, y_img))
        canvas.paste(_fit_box(a_im, cell_w, cell_h), (pad + cell_w + gap, y_img))
        draw.rectangle([pad, y_img, pad + cell_w - 1, y_img + cell_h - 1], outline=(148, 163, 184), width=2)
        draw.rectangle(
            [pad + cell_w + gap, y_img, pad + cell_w * 2 + gap - 1, y_img + cell_h - 1],
            outline=(22, 163, 74),
            width=2,
        )
        y = y_img + cell_h + pad

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, "JPEG", quality=82, optimize=True)
    print(f"[collage] Saved {out_path.relative_to(REPO_ROOT)} ({out_path.stat().st_size / 1024.0:.1f} KB)")


def main() -> None:
    (BUILD_VID_DIR / "outputs").mkdir(parents=True, exist_ok=True)
    (BUILD_VID_DIR / "metadata").mkdir(parents=True, exist_ok=True)
    BEFORE_AFTER_DIR.mkdir(parents=True, exist_ok=True)

    videos = sorted(TEST_VIDEOS_DIR.glob("*.mp4"))
    if len(videos) != 2:
        raise RuntimeError(f"Expected 2 videos in {TEST_VIDEOS_DIR}, found {len(videos)}")

    identity = json.loads(_run_aws(["sts", "get-caller-identity", "--output", "json"]))
    batch_start_ms = int(time.time() * 1000) - 2000
    print(f"[video-test] Account={identity['Account']} | Region={REGION} | Function={FUNCTION_NAME}\n")

    results: List[Dict[str, Any]] = []
    request_ids: List[str] = []
    collage_pairs: List[Tuple[str, str, Image.Image, Image.Image]] = []

    with tempfile.TemporaryDirectory(prefix="vid_inv_") as tmp_str:
        tmp_dir = Path(tmp_str)
        for idx, vid_path in enumerate(videos, 1):
            fname = vid_path.name
            stem = vid_path.stem
            s3_input_key = f"input/{fname}"

            print(f"[{idx}/2] Uploading {fname} to s3://{BUCKET_NAME}/{s3_input_key} ...")
            _run_aws(
                [
                    "s3",
                    "cp",
                    str(vid_path),
                    f"s3://{BUCKET_NAME}/{s3_input_key}",
                    "--region",
                    REGION,
                    "--sse",
                    "AES256",
                    "--only-show-errors",
                ]
            )

            payload_file = tmp_dir / f"payload_{idx}.json"
            resp_file = tmp_dir / f"resp_{idx}.json"
            payload_file.write_text(json.dumps({"bucket": BUCKET_NAME, "key": s3_input_key}), encoding="utf-8")

            print(f"[{idx}/2] Invoking {FUNCTION_NAME} on {fname} (FFmpeg + 2 fps Rekognition sampling)...")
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
                    "--cli-read-timeout",
                    "320",
                    "--payload",
                    f"file://{payload_file}",
                    str(resp_file),
                ]
            )
            resp = json.loads(resp_file.read_text(encoding="utf-8"))
            if resp.get("statusCode") != 200 or resp.get("status") != "SUCCEEDED":
                raise RuntimeError(f"Video Lambda failed on {fname}: {resp}")

            out_vid_local = BUILD_VID_DIR / "outputs" / fname
            out_meta_local = BUILD_VID_DIR / "metadata" / f"{stem}.json"
            _run_aws(
                [
                    "s3",
                    "cp",
                    f"s3://{BUCKET_NAME}/{resp['output_key']}",
                    str(out_vid_local),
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
            results.append(meta)
            request_ids.append(meta["request_id"])
            print(
                f"  -> SUCCEEDED | frames={meta['total_frames']} | sampled={meta['sampled_keyframes']} "
                f"(saved {meta['rekognition_calls_saved_pct']}% calls) | max_faces={meta['max_faces_per_frame']} "
                f"| max_plates={meta['max_plates_per_frame']} {meta['unique_plate_texts']} "
                f"| total={meta['metrics_ms']['total_ms']:.0f} ms"
            )

            # Extract 2 representative frames per video (t=1.5s frame 30 & t=4.5s frame 90)
            for f_idx, t_sec in ((30, 1.5), (90, 4.5)):
                b_im = _grab_frame_rgb(vid_path, f_idx)
                a_im = _grab_frame_rgb(out_vid_local, f_idx)
                left_lbl = f"{fname} — Frame #{f_idx} (t={t_sec}s, 1280x720)"
                right_lbl = (
                    f"Sampled {meta['sampled_keyframes']}/{meta['total_frames']} frames "
                    f"(-{meta['rekognition_calls_saved_pct']}% API) | "
                    f"Max Faces: {meta['max_faces_per_frame']}, Plates: {meta['max_plates_per_frame']}"
                )
                collage_pairs.append((left_lbl, right_lbl, b_im, a_im))

    # Save Before | After video frames collage
    render_video_frames_collage(collage_pairs, BEFORE_AFTER_DIR / "06_video_frames_before_after.jpg")

    # Save JSON summary
    summary = {
        "run_at_utc": datetime.now(timezone.utc).isoformat(),
        "aws_account_id": identity["Account"],
        "aws_region": REGION,
        "s3_bucket": BUCKET_NAME,
        "lambda_function": FUNCTION_NAME,
        "cloudwatch_log_group": LOG_GROUP_NAME,
        "total_videos": len(results),
        "succeeded_videos": sum(1 for r in results if r["status"] == "SUCCEEDED"),
        "results": results,
    }
    out_summary = EVIDENCE_DIR / "video_results_2_videos.json"
    out_summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[summary] Saved {out_summary.relative_to(REPO_ROOT)}")

    # Export CloudWatch structured logs
    print(f"[logs] Waiting 8s for CloudWatch Logs ingestion ({LOG_GROUP_NAME})...")
    time.sleep(8)
    raw_logs = _run_aws(
        [
            "logs",
            "filter-log-events",
            "--region",
            REGION,
            "--log-group-name",
            LOG_GROUP_NAME,
            "--start-time",
            str(batch_start_ms),
            "--filter-pattern",
            "video_processed",
            "--output",
            "json",
        ]
    )
    req_set = set(request_ids)
    parsed_logs = []
    for ev in json.loads(raw_logs).get("events", []):
        try:
            obj = json.loads(ev.get("message", "").strip())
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
    log_export = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "region": REGION,
        "log_group_name": LOG_GROUP_NAME,
        "matched_log_count": len(parsed_logs),
        "events": parsed_logs,
    }
    log_file = EVIDENCE_DIR / "cloudwatch_logs_video_week2.json"
    log_file.write_text(json.dumps(log_export, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[logs] Exported {len(parsed_logs)}/2 structured video logs to {log_file.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
