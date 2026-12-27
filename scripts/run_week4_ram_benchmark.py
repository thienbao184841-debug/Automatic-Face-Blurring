"""Week 4 Phase 4.2: AWS Lambda RAM Benchmark (512 MB vs 1024 MB vs 2048 MB).

Addresses lecturer feedback from Week 3 (`nhận xét/week3.md`):
  "Benchmark 3 mức RAM theo kế hoạch mục 9.3, kèm số liệu đo thực tế trên môi trường Lab"

Methodology:
1. For each MemorySize in [512, 1024, 2048] MB on `face-blurring-image-processor`:
   - Call `update_function_configuration` and wait until `LastUpdateStatus == "Successful"`.
     (Updating MemorySize forces a fresh Lambda execution environment -> genuine Cold Start.)
   - Invoke 1 Cold Start run (`input/img_01_face_single.jpg`) with `LogType="Tail"`.
   - Invoke 5 Warm runs across 5 scenario groups (`img_01`, `img_05`, `img_09`, `img_13`, `img_16`)
     with `LogType="Tail"`.
   - Parse exact `Init Duration`, `Duration`, `Billed Duration`, `Memory Size`, `Max Memory Used`
     directly from the AWS Lambda `REPORT` log line, plus `rekognition_ms` / `blur_ms` from payload.
   - Compute Lambda Compute cost & total (Lambda + Rekognition) cost per 10,000 images (us-east-1).
2. Always restore `MemorySize = 1024` MB in `finally` to stay aligned with `iac/template.yaml`.
3. Save full JSON evidence to `evidence/week4/ram_benchmark_results.json` and render
   comparison chart `evidence/week4/ram_benchmark_chart.png`.
"""

from __future__ import annotations

import base64
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import boto3
import matplotlib
import matplotlib.pyplot as plt
import numpy as np

matplotlib.use("Agg")

REPO_ROOT = Path(__file__).resolve().parents[1]
IMAGES_DIR = REPO_ROOT / "test_data" / "images"
EVIDENCE_DIR = REPO_ROOT / "evidence" / "week4"

REGION = "us-east-1"
FUNCTION_NAME = "face-blurring-image-processor"
DEFAULT_BUCKET = "face-blurring-media-24110162-2026"
DEFAULT_RESTORE_MEMORY_MB = 1024
MEMORY_TIERS_MB = [512, 1024, 2048]

COLD_IMAGE = "img_01_face_single.jpg"
WARM_IMAGES = [
    "img_01_face_single.jpg",   # Single face
    "img_05_face_group.jpg",    # Group (9 faces)
    "img_09_plate_car.jpg",     # Car plate + 4 faces
    "img_13_street_mixed.jpg",  # Wide street
    "img_16_edge_no_target.jpg",  # Edge: no target
]

# AWS us-east-1 on-demand pricing (x86_64 Lambda + Amazon Rekognition)
LAMBDA_PRICE_PER_GB_SEC_USD = 0.0000166667
LAMBDA_PRICE_PER_REQUEST_USD = 0.0000002  # $0.20 / 1,000,000 requests
REKOGNITION_CALLS_PER_IMAGE = 3  # DetectFaces + DetectLabels + DetectText
REKOGNITION_PRICE_PER_CALL_USD = 0.001  # $1.00 / 1,000 calls

_REPORT_PATTERNS = {
    "duration_ms": re.compile(r"Duration:\s*([\d.]+)\s*ms"),
    "billed_duration_ms": re.compile(r"Billed Duration:\s*([\d.]+)\s*ms"),
    "memory_size_mb": re.compile(r"Memory Size:\s*(\d+)\s*MB"),
    "max_memory_used_mb": re.compile(r"Max Memory Used:\s*(\d+)\s*MB"),
    "init_duration_ms": re.compile(r"Init Duration:\s*([\d.]+)\s*ms"),
}


def parse_lambda_report_line(log_tail: str) -> Dict[str, Any]:
    """Extract exact AWS Lambda REPORT metrics from decoded LogResult tail."""
    report_line = ""
    for line in reversed(log_tail.splitlines()):
        if "REPORT RequestId:" in line:
            report_line = line.strip()
            break
    if not report_line:
        raise RuntimeError(f"Could not find AWS Lambda REPORT line in LogResult:\n{log_tail}")

    parsed: Dict[str, Any] = {"raw_report_line": report_line}
    for key, pattern in _REPORT_PATTERNS.items():
        match = pattern.search(report_line)
        if match:
            val_str = match.group(1)
            parsed[key] = int(val_str) if key.endswith("_mb") else float(val_str)
        else:
            parsed[key] = None
    return parsed


def percentile(values: List[float], pct: float) -> float:
    """Compute linear-interpolated percentile (e.g. p50, p95)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return round(ordered[0], 2)
    idx = (pct / 100.0) * (len(ordered) - 1)
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return round(ordered[lo], 2)
    frac = idx - lo
    return round(ordered[lo] * (1.0 - frac) + ordered[hi] * frac, 2)


def update_memory_and_wait(lambda_client: Any, function_name: str, memory_mb: int, timeout_sec: int = 90) -> None:
    """Update Lambda MemorySize and wait until LastUpdateStatus == Successful."""
    lambda_client.update_function_configuration(
        FunctionName=function_name,
        MemorySize=memory_mb,
    )
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        cfg = lambda_client.get_function_configuration(FunctionName=function_name)
        status = cfg.get("LastUpdateStatus")
        state = cfg.get("State")
        cur_mem = cfg.get("MemorySize")
        if status == "Successful" and state == "Active" and cur_mem == memory_mb:
            # Brief settle to guarantee routing hits the new configuration environment
            time.sleep(2.0)
            return
        if status == "Failed":
            raise RuntimeError(f"Lambda update failed: {cfg.get('LastUpdateStatusReason')}")
        time.sleep(1.5)
    raise TimeoutError(f"Timed out waiting for {function_name} update to {memory_mb} MB")


def ensure_test_images_in_s3(s3_client: Any, bucket: str) -> None:
    """Ensure benchmark images already exist under `input/` without re-uploading unnecessarily."""
    needed = sorted(set([COLD_IMAGE] + WARM_IMAGES))
    for name in needed:
        key = f"input/{name}"
        try:
            s3_client.head_object(Bucket=bucket, Key=key)
        except Exception:
            local_path = IMAGES_DIR / name
            print(f"  [setup] Uploading missing benchmark image -> s3://{bucket}/{key}")
            s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=local_path.read_bytes(),
                ContentType="image/jpeg",
                ServerSideEncryption="AES256",
            )


def invoke_once(lambda_client: Any, bucket: str, image_name: str, phase: str) -> Dict[str, Any]:
    """Invoke `face-blurring-image-processor` directly with LogType=Tail and parse metrics."""
    key = f"input/{image_name}"
    payload = json.dumps({"bucket": bucket, "key": key}).encode("utf-8")

    t0 = time.perf_counter()
    resp = lambda_client.invoke(
        FunctionName=FUNCTION_NAME,
        InvocationType="RequestResponse",
        LogType="Tail",
        Payload=payload,
    )
    client_wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    if resp.get("FunctionError"):
        err_body = resp["Payload"].read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Lambda invocation failed ({phase}, {image_name}): {err_body}")

    body = json.loads(resp["Payload"].read().decode("utf-8"))
    log_tail = base64.b64decode(resp.get("LogResult", "")).decode("utf-8", errors="replace")
    report = parse_lambda_report_line(log_tail)

    metrics_ms = body.get("metrics_ms") or {}
    return {
        "phase": phase,
        "image": image_name,
        "key": key,
        "request_id": body.get("request_id"),
        "status": body.get("status"),
        "faces_detected": body.get("faces_detected"),
        "plates_detected": body.get("plates_detected"),
        "init_duration_ms": report["init_duration_ms"],
        "duration_ms": report["duration_ms"],
        "billed_duration_ms": report["billed_duration_ms"],
        "memory_size_mb": report["memory_size_mb"],
        "max_memory_used_mb": report["max_memory_used_mb"],
        "rekognition_ms": metrics_ms.get("rekognition_ms"),
        "blur_ms": metrics_ms.get("blur_ms"),
        "handler_total_ms": metrics_ms.get("total_ms"),
        "client_wall_ms": client_wall_ms,
        "raw_report_line": report["raw_report_line"],
    }


def render_benchmark_chart(summary_tiers: List[Dict[str, Any]], out_path: Path) -> None:
    """Render 2-panel comparison chart: Latency Breakdown (Left) & Memory + Cost per 10k images (Right)."""
    labels = [f"{t['memory_mb']} MB" for t in summary_tiers]
    x = np.arange(len(labels))

    cold_total = [t["cold_total_ms"] for t in summary_tiers]
    warm_avg = [t["warm_avg_duration_ms"] for t in summary_tiers]
    warm_rek = [t["warm_avg_rekognition_ms"] for t in summary_tiers]
    warm_blur = [t["warm_avg_blur_ms"] for t in summary_tiers]

    max_mem = [t["max_memory_used_mb"] for t in summary_tiers]
    lambda_cost_10k = [t["lambda_compute_cost_per_10k_usd"] for t in summary_tiers]

    plt.style.use("default")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6.2), dpi=180)
    fig.patch.set_facecolor("#0B1120")

    for ax in (ax1, ax2):
        ax.set_facecolor("#111827")
        ax.tick_params(colors="#E2E8F0", labelsize=10)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_color("#334155")
        ax.spines["left"].set_color("#334155")
        ax.spines["bottom"].set_color("#334155")
        ax.grid(axis="y", color="#1E293B", linestyle="--", linewidth=0.8, zorder=0)

    # Panel 1: Latency comparison (Cold Total, Warm Avg Duration, Rekognition API, Pillow Blur)
    w = 0.20
    b1 = ax1.bar(x - 1.5 * w, cold_total, w, label="Cold Start Total (Init + Run)", color="#F59E0B", zorder=3)
    b2 = ax1.bar(x - 0.5 * w, warm_avg, w, label="Warm Avg Duration (Lambda)", color="#38BDF8", zorder=3)
    b3 = ax1.bar(x + 0.5 * w, warm_rek, w, label="Rekognition API (I/O Wait)", color="#A78BFA", zorder=3)
    b4 = ax1.bar(x + 1.5 * w, warm_blur, w, label="Pillow Blur + S3 (CPU)", color="#10B981", zorder=3)

    for bars in (b1, b2, b3, b4):
        for bar in bars:
            val = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                val + 35,
                f"{val:.0f}",
                ha="center",
                va="bottom",
                fontsize=8.2,
                fontweight="bold",
                color="#F8FAFC",
            )

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontweight="bold", color="#F8FAFC")
    ax1.set_ylabel("Latency (ms)", color="#CBD5E1", fontweight="bold")
    ax1.set_title("1. Latency Breakdown by Lambda Memory (Cold vs Warm)", color="#F8FAFC", fontweight="bold", pad=12)
    ax1.set_ylim(0, max(cold_total) * 1.24)
    leg1 = ax1.legend(facecolor="#0F172A", edgecolor="#334155", fontsize=8.5, loc="upper right")
    for text in leg1.get_texts():
        text.set_color("#E2E8F0")

    # Panel 2: Lambda Compute Cost per 10,000 Images (left axis) vs Max Memory Used (right axis)
    bars_cost = ax2.bar(x - 0.17, lambda_cost_10k, 0.34, label="Lambda Compute Cost / 10k imgs ($)", color="#38BDF8", zorder=3)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontweight="bold", color="#F8FAFC")
    ax2.set_ylabel("Lambda Compute Cost / 10,000 Images (USD)", color="#7DD3FC", fontweight="bold")
    ax2.set_ylim(0, max(lambda_cost_10k) * 1.38)
    ax2.set_title("2. Lambda Compute Cost vs Peak Memory Usage", color="#F8FAFC", fontweight="bold", pad=12)

    for bar in bars_cost:
        val = bar.get_height()
        ax2.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(lambda_cost_10k) * 0.03,
            f"${val:.3f}",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#7DD3FC",
        )

    ax2_r = ax2.twinx()
    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["right"].set_color("#34D399")
    ax2_r.tick_params(colors="#6EE7B7", labelsize=10)
    bars_mem = ax2_r.bar(x + 0.17, max_mem, 0.34, label="Peak Memory Used (MB)", color="#10B981", alpha=0.88, zorder=3)
    ax2_r.set_ylabel("Max Memory Used (MB)", color="#6EE7B7", fontweight="bold")
    ax2_r.set_ylim(0, max(max_mem) * 1.45)

    for bar in bars_mem:
        val = bar.get_height()
        ax2_r.text(
            bar.get_x() + bar.get_width() / 2,
            val + max(max_mem) * 0.03,
            f"{val:.0f} MB",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
            color="#6EE7B7",
        )

    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2_r.get_legend_handles_labels()
    leg2 = ax2.legend(lines1 + lines2, labels1 + labels2, facecolor="#0F172A", edgecolor="#334155", fontsize=8.5, loc="upper left")
    for text in leg2.get_texts():
        text.set_color("#E2E8F0")

    fig.suptitle(
        "AWS Lambda RAM Benchmark — face-blurring-image-processor (512 MB vs 1024 MB vs 2048 MB | us-east-1)",
        fontsize=13.5,
        fontweight="bold",
        color="#F8FAFC",
        y=0.98,
    )
    fig.text(
        0.5,
        0.015,
        "Note: Amazon Rekognition cost is fixed at $30.00 / 10,000 images (3 API calls/img) across all RAM tiers; workload is ~85% Rekognition network I/O bound.",
        ha="center",
        fontsize=9.0,
        color="#94A3B8",
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout(rect=[0, 0.045, 1, 0.93])
    plt.savefig(out_path, dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    sts = boto3.client("sts", region_name=REGION)
    s3 = boto3.client("s3", region_name=REGION)
    lam = boto3.client("lambda", region_name=REGION)

    account_id = sts.get_caller_identity()["Account"]
    fn_cfg = lam.get_function_configuration(FunctionName=FUNCTION_NAME)
    bucket = (fn_cfg.get("Environment") or {}).get("Variables", {}).get("BUCKET_NAME", DEFAULT_BUCKET)
    original_mem = int(fn_cfg.get("MemorySize", DEFAULT_RESTORE_MEMORY_MB))

    print(f"[RAM Benchmark] Account={account_id} | Region={REGION} | Function={FUNCTION_NAME} | Bucket={bucket}")
    ensure_test_images_in_s3(s3, bucket)

    tier_results: List[Dict[str, Any]] = []
    summary_tiers: List[Dict[str, Any]] = []

    try:
        for mem_mb in MEMORY_TIERS_MB:
            print(f"\n=== Testing MemorySize = {mem_mb} MB ===")
            update_memory_and_wait(lam, FUNCTION_NAME, mem_mb)

            cold_run = invoke_once(lam, bucket, COLD_IMAGE, phase="cold_start")
            cold_init = cold_run["init_duration_ms"] or 0.0
            cold_total = round(cold_init + (cold_run["duration_ms"] or 0.0), 2)
            print(
                f"  [COLD] {COLD_IMAGE:<26} init={cold_init:6.1f}ms | dur={cold_run['duration_ms']:7.1f}ms | "
                f"billed={cold_run['billed_duration_ms']:5.0f}ms | max_mem={cold_run['max_memory_used_mb']}MB"
            )

            warm_runs: List[Dict[str, Any]] = []
            for img_name in WARM_IMAGES:
                run = invoke_once(lam, bucket, img_name, phase="warm")
                warm_runs.append(run)
                print(
                    f"  [WARM] {img_name:<26} dur={run['duration_ms']:7.1f}ms | "
                    f"rek={run['rekognition_ms']:7.1f}ms | blur={run['blur_ms']:5.1f}ms | "
                    f"billed={run['billed_duration_ms']:5.0f}ms | max_mem={run['max_memory_used_mb']}MB"
                )

            warm_durs = [r["duration_ms"] for r in warm_runs if r["duration_ms"] is not None]
            warm_billed = [r["billed_duration_ms"] for r in warm_runs if r["billed_duration_ms"] is not None]
            warm_reks = [r["rekognition_ms"] for r in warm_runs if r["rekognition_ms"] is not None]
            warm_blurs = [r["blur_ms"] for r in warm_runs if r["blur_ms"] is not None]
            all_mems = [r["max_memory_used_mb"] for r in [cold_run] + warm_runs if r["max_memory_used_mb"] is not None]

            avg_dur = round(sum(warm_durs) / len(warm_durs), 2)
            p50_dur = percentile(warm_durs, 50)
            p95_dur = percentile(warm_durs, 95)
            avg_billed = round(sum(warm_billed) / len(warm_billed), 2)
            avg_rek = round(sum(warm_reks) / len(warm_reks), 2)
            avg_blur = round(sum(warm_blurs) / len(warm_blurs), 2)
            peak_mem = max(all_mems)
            mem_util_pct = round((peak_mem / mem_mb) * 100.0, 1)

            gb_sec_per_img = (mem_mb / 1024.0) * (avg_billed / 1000.0)
            lambda_cost_10k = round(
                10000.0 * (gb_sec_per_img * LAMBDA_PRICE_PER_GB_SEC_USD + LAMBDA_PRICE_PER_REQUEST_USD),
                4,
            )
            rek_cost_10k = round(10000.0 * REKOGNITION_CALLS_PER_IMAGE * REKOGNITION_PRICE_PER_CALL_USD, 2)
            total_cost_10k = round(lambda_cost_10k + rek_cost_10k, 4)

            tier_summary = {
                "memory_mb": mem_mb,
                "cold_init_ms": round(cold_init, 2),
                "cold_duration_ms": cold_run["duration_ms"],
                "cold_total_ms": cold_total,
                "cold_billed_ms": cold_run["billed_duration_ms"],
                "warm_runs_count": len(warm_runs),
                "warm_avg_duration_ms": avg_dur,
                "warm_p50_duration_ms": p50_dur,
                "warm_p95_duration_ms": p95_dur,
                "warm_avg_billed_ms": avg_billed,
                "warm_avg_rekognition_ms": avg_rek,
                "warm_avg_blur_ms": avg_blur,
                "max_memory_used_mb": peak_mem,
                "memory_utilization_pct": mem_util_pct,
                "gb_seconds_per_image": round(gb_sec_per_img, 4),
                "lambda_compute_cost_per_10k_usd": lambda_cost_10k,
                "rekognition_cost_per_10k_usd": rek_cost_10k,
                "total_cost_per_10k_usd": total_cost_10k,
            }
            summary_tiers.append(tier_summary)
            tier_results.append(
                {
                    "memory_mb": mem_mb,
                    "summary": tier_summary,
                    "cold_run": cold_run,
                    "warm_runs": warm_runs,
                }
            )
    finally:
        restore_mb = DEFAULT_RESTORE_MEMORY_MB if DEFAULT_RESTORE_MEMORY_MB else original_mem
        print(f"\n[Cleanup] Restoring {FUNCTION_NAME} MemorySize back to {restore_mb} MB...")
        update_memory_and_wait(lam, FUNCTION_NAME, restore_mb)
        final_cfg = lam.get_function_configuration(FunctionName=FUNCTION_NAME)
        print(f"[Cleanup] Confirmed MemorySize = {final_cfg['MemorySize']} MB (State={final_cfg['State']})")

    # Pick lowest Lambda compute cost tier & fastest warm tier
    cheapest_tier = min(summary_tiers, key=lambda t: t["lambda_compute_cost_per_10k_usd"])
    fastest_blur_tier = min(summary_tiers, key=lambda t: t["warm_avg_blur_ms"])
    fastest_warm_tier = min(summary_tiers, key=lambda t: t["warm_avg_duration_ms"])

    chart_path = EVIDENCE_DIR / "ram_benchmark_chart.png"
    render_benchmark_chart(summary_tiers, chart_path)

    payload = {
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "account_id": account_id,
        "region": REGION,
        "function_name": FUNCTION_NAME,
        "bucket": bucket,
        "restored_memory_mb": DEFAULT_RESTORE_MEMORY_MB,
        "pricing_assumptions_us_east_1": {
            "lambda_gb_second_usd": LAMBDA_PRICE_PER_GB_SEC_USD,
            "lambda_request_usd": LAMBDA_PRICE_PER_REQUEST_USD,
            "rekognition_calls_per_image": REKOGNITION_CALLS_PER_IMAGE,
            "rekognition_per_call_usd": REKOGNITION_PRICE_PER_CALL_USD,
        },
        "test_images": {
            "cold_start_image": COLD_IMAGE,
            "warm_images": WARM_IMAGES,
        },
        "summary_by_memory_mb": summary_tiers,
        "analysis_highlights": {
            "lowest_lambda_compute_cost_mb": cheapest_tier["memory_mb"],
            "fastest_cpu_blur_mb": fastest_blur_tier["memory_mb"],
            "fastest_warm_avg_mb": fastest_warm_tier["memory_mb"],
            "recommended_production_memory_mb": 512 if cheapest_tier["max_memory_used_mb"] < 300 else 1024,
        },
        "tiers_detail": tier_results,
        "chart_path": str(chart_path.relative_to(REPO_ROOT)).replace("\\", "/"),
    }

    out_json = EVIDENCE_DIR / "ram_benchmark_results.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== RAM BENCHMARK SUMMARY ===")
    for s in summary_tiers:
        print(
            f"  {s['memory_mb']:4d} MB | cold_total={s['cold_total_ms']:7.1f}ms (init={s['cold_init_ms']:5.1f}ms) | "
            f"warm_avg={s['warm_avg_duration_ms']:7.1f}ms (p95={s['warm_p95_duration_ms']:7.1f}ms) | "
            f"rek={s['warm_avg_rekognition_ms']:6.1f}ms | blur={s['warm_avg_blur_ms']:5.1f}ms | "
            f"peak_mem={s['max_memory_used_mb']:3d}MB ({s['memory_utilization_pct']:4.1f}%) | "
            f"lambda/10k=${s['lambda_compute_cost_per_10k_usd']:.4f} | total/10k=${s['total_cost_per_10k_usd']:.4f}"
        )
    print(f"\n[OK] Saved JSON  -> {out_json.relative_to(REPO_ROOT)}")
    print(f"[OK] Saved Chart -> {chart_path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
