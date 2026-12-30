"""Generate high-resolution AWS Phase 1 End-to-End Architecture Diagram PNG.

Reflects the exact deployed AWS CloudFormation architecture (`iac/template.yaml`):
- S3 MediaBucket (Block Public Access ON, SSE-S3 AES256, CORS, S3 Event `prefix: input/`)
- Lambda `face-blurring-trigger` -> Step Functions `face-blurring-pipeline` (STANDARD, LabRole)
- Step Functions states: ValidateAndRoute (`router`) -> Choice -> ProcessImage (`image_processor`, Pillow Layer, 8% padding)
  / ProcessVideo (`video_processor`, Pillow + FFmpeg Layers, 2 fps -89.2% API, 15% padding)
  / Retry & Catch -> MarkFailureAction -> RecordFailure -> PipelineFailed
- Lambda `face-blurring-api-viewer` (Function URL + CORS + InvokedViaFunctionUrl, 15m GET / 5m PUT Presigned URLs)
- Static Web UI (`web/index.html`: Before/After Slider, Video Sync Player, Direct Upload)
- Amazon CloudWatch (5 Log Groups 14d, Dashboard `face-blurring-operations` 4 widgets, 2 Alarms)
- AWS CloudFormation IaC (`LabRole` only, `us-east-1`, Tags `Project`/`Owner`)
"""

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

matplotlib.use("Agg")


def draw_box(
    ax,
    x,
    y,
    w,
    h,
    title,
    lines,
    fc,
    ec,
    title_color="#0F172A",
    lw=2.0,
    title_size=10.0,
    body_size=8.2,
):
    box = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.16",
        facecolor=fc,
        edgecolor=ec,
        linewidth=lw,
        zorder=3,
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2,
        y + h - 0.16,
        title,
        ha="center",
        va="top",
        fontsize=title_size,
        fontweight="bold",
        color=title_color,
        family="DejaVu Sans",
        zorder=4,
    )
    if lines:
        body = "\n".join(lines)
        ax.text(
            x + w / 2,
            y + h - 0.48,
            body,
            ha="center",
            va="top",
            fontsize=body_size,
            color="#1E293B",
            family="DejaVu Sans",
            linespacing=1.32,
            zorder=4,
        )


def draw_arrow(ax, start, end, label="", color="#1E293B", ls="-", rad=0.0, label_offset=(0, 0.15)):
    arrow = FancyArrowPatch(
        start,
        end,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=6.8,head_width=4.2",
        color=color,
        linewidth=1.8,
        linestyle=ls,
        zorder=5,
    )
    ax.add_patch(arrow)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=7.9,
            fontweight="bold",
            color=color,
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.9),
            zorder=6,
        )


def main():
    fig, ax = plt.subplots(figsize=(17, 10.2), dpi=200)
    ax.set_xlim(0, 17)
    ax.set_ylim(0, 10.2)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Title Banner
    ax.text(
        8.5,
        9.82,
        "Automatic Face & License Plate Blurring Pipeline on AWS (Phase 1 — End-to-End Serverless)",
        ha="center",
        va="center",
        fontsize=16.5,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        8.5,
        9.44,
        "AWS Academy Learner Lab (Account 9818-8741-8173)  |  Region: us-east-1  |  IAM: LabRole only  |  Tags: Project, Owner  |  IaC: AWS CloudFormation",
        ha="center",
        va="center",
        fontsize=9.6,
        color="#475569",
    )

    # AWS Cloud Boundary
    aws_bg = FancyBboxPatch(
        (2.95, 0.35),
        13.75,
        8.75,
        boxstyle="round,pad=0.02,rounding_size=0.22",
        facecolor="#F8FAFC",
        edgecolor="#0F172A",
        linewidth=2.2,
        zorder=1,
    )
    ax.add_patch(aws_bg)
    ax.text(
        3.18,
        8.93,
        "AWS Cloud — CloudFormation Stack: face-blurring-phase1 (21 Resources, 21 Outputs | us-east-1)",
        ha="left",
        va="top",
        fontsize=10.4,
        fontweight="bold",
        color="#0F172A",
        zorder=2,
    )

    # Step Functions Boundary
    sfn_bg = FancyBboxPatch(
        (8.05, 3.65),
        8.35,
        4.88,
        boxstyle="round,pad=0.02,rounding_size=0.18",
        facecolor="#FFFBEB",
        edgecolor="#D97706",
        linewidth=2.0,
        linestyle="--",
        zorder=2,
    )
    ax.add_patch(sfn_bg)
    ax.text(
        8.25,
        8.38,
        "AWS Step Functions: face-blurring-pipeline (STANDARD | LabRole | Retry Exp. Backoff & Catch)",
        ha="left",
        va="top",
        fontsize=9.8,
        fontweight="bold",
        color="#92400E",
        zorder=3,
    )

    # External Client & Static Web UI
    draw_box(
        ax,
        0.25,
        6.15,
        2.25,
        1.70,
        "User / Browser",
        [
            "Public / Consented Media",
            "Images (.jpg/.png <=15MB)",
            "Videos (.mp4/.mov <=50MB)",
            "Zero AWS creds in client",
        ],
        fc="#DBEAFE",
        ec="#2563EB",
    )
    draw_box(
        ax,
        0.25,
        1.95,
        2.25,
        2.05,
        "Web UI (web/index.html)",
        [
            "Before / After Image Slider",
            "Side-by-Side Sync Video",
            "Direct Presigned PUT Upload",
            "Live KPI & JSON Metadata",
            "Auto-poll Step Functions",
        ],
        fc="#F3E8FF",
        ec="#7C3AED",
    )

    # S3 Input
    draw_box(
        ax,
        3.20,
        6.00,
        2.35,
        2.00,
        "Amazon S3 (input/)",
        [
            "face-blurring-media-24110162",
            "Block Public Access: ON (403)",
            "SSE-S3 (AES256) + CORS",
            "Event: s3:ObjectCreated:*",
            "Filter prefix: input/ (safe)",
        ],
        fc="#DCFCE7",
        ec="#15803D",
        title_size=9.7,
    )

    # Trigger Lambda
    draw_box(
        ax,
        6.00,
        6.25,
        1.70,
        1.45,
        "Lambda: trigger",
        [
            "256 MB | py3.12",
            "Skip '/' & non-input",
            "StartExecution",
            "(unique name)",
        ],
        fc="#FFEDD5",
        ec="#EA580C",
        title_size=9.5,
        body_size=7.9,
    )

    # Step Functions Inner States
    draw_box(
        ax,
        8.25,
        6.25,
        1.95,
        1.55,
        "1. ValidateAndRoute",
        [
            "Lambda: router (256MB)",
            "head_object size check",
            "IMAGE / VIDEO /",
            "UNSUPPORTED",
        ],
        fc="#FFEDD5",
        ec="#EA580C",
        title_size=9.2,
        body_size=7.9,
    )
    draw_box(
        ax,
        10.55,
        6.45,
        1.45,
        1.15,
        "Choice",
        ["RouteBy", "MediaType"],
        fc="#FEF3C7",
        ec="#B45309",
        title_size=9.4,
        body_size=8.2,
    )
    draw_box(
        ax,
        12.40,
        6.50,
        3.75,
        1.55,
        "2A. ProcessImage (Retry 3x + Catch)",
        [
            "Lambda: face-blurring-image-processor (1024 MB, 60s)",
            "Layer: Pillow (py3.12 x86_64) | EXIF-safe GaussianBlur",
            "Rekognition Faces+Labels+Text | Padding 8% (0.08)",
        ],
        fc="#FFEDD5",
        ec="#EA580C",
        title_size=9.1,
        body_size=7.7,
    )
    draw_box(
        ax,
        12.40,
        4.75,
        3.75,
        1.55,
        "2B. ProcessVideo (Retry 2x + Catch)",
        [
            "Lambda: face-blurring-video-processor (2048 MB, /tmp 2GB)",
            "Layers: Pillow + FFmpeg static (amd64) | H.264 + audio",
            "2.0 fps Keyframe Sampling (-89.2% API) | Padding 15%",
        ],
        fc="#FFEDD5",
        ec="#EA580C",
        title_size=9.1,
        body_size=7.7,
    )
    draw_box(
        ax,
        8.25,
        3.85,
        3.75,
        1.30,
        "3. Failure Handler (RecordFailure -> Fail)",
        [
            "MarkFailureAction -> RecordFailure (router)",
            "Writes metadata/<stem>.error.json + ERROR log",
            "Triggers CloudWatch ExecutionsFailed Alarm",
        ],
        fc="#FEE2E2",
        ec="#DC2626",
        title_size=8.7,
        body_size=7.6,
    )

    # Rekognition
    draw_box(
        ax,
        12.60,
        1.90,
        3.55,
        1.45,
        "Amazon Rekognition (us-east-1)",
        [
            "DetectFaces (Confidence >= 80%)",
            "DetectLabels (License Plate / Vehicle >= 70%)",
            "DetectText + VN/Intl Regex (0% FP gate)",
        ],
        fc="#CFFAFE",
        ec="#0E7490",
        title_size=9.6,
    )

    # S3 Output
    draw_box(
        ax,
        8.05,
        1.90,
        3.55,
        1.45,
        "Amazon S3 (output/ & metadata/)",
        [
            "output/ (Blurred JPG/PNG & H.264 MP4)",
            "metadata/ (*.json & *.error.json)",
            "temp/ (1-day Lifecycle) | Private AES256",
        ],
        fc="#DCFCE7",
        ec="#15803D",
        title_size=9.6,
    )

    # API Viewer Lambda
    draw_box(
        ax,
        3.40,
        1.95,
        3.60,
        1.95,
        "Lambda: api_viewer + Function URL",
        [
            "256 MB | AuthType: NONE + CORS",
            "InvokeFunctionUrl + InvokedViaFunctionUrl",
            "GET /health  |  GET /items (15m Presigned GET)",
            "POST /upload-url (5m Presigned PUT + whitelist)",
        ],
        fc="#FFEDD5",
        ec="#EA580C",
        title_size=9.4,
        body_size=7.9,
    )

    # Bottom Governance & Observability Bars
    draw_box(
        ax,
        3.20,
        0.55,
        7.55,
        1.05,
        "Amazon CloudWatch (Observability)",
        [
            "5 Log Groups (14-day retention, Structured JSON)  |  Dashboard: face-blurring-operations (4 widgets)",
            "2 Alarms: face-blurring-image-processor-errors (Errors>=1) & face-blurring-sfn-executions-failed (Failed>=1)",
        ],
        fc="#FCE7F3",
        ec="#BE185D",
        title_size=9.4,
        body_size=7.8,
    )
    draw_box(
        ax,
        11.00,
        0.55,
        5.40,
        1.05,
        "AWS CloudFormation IaC & Governance (iac/)",
        [
            "LabRole only (0 custom IAM)  |  Tags: Project, Owner, Phase1",
            "1-cmd deploy.ps1 / destroy.ps1  |  0 EC2 ($0/hr idle)",
        ],
        fc="#E0E7FF",
        ec="#4338CA",
        title_size=9.4,
        body_size=7.8,
    )

    # Flow Arrows
    draw_arrow(ax, (2.50, 7.00), (3.20, 7.00), "Presigned\nPUT", "#2563EB", label_offset=(0, 0.34))
    draw_arrow(ax, (5.55, 7.00), (6.00, 7.00), "Event", "#15803D", label_offset=(0, 0.22))
    draw_arrow(ax, (7.70, 7.00), (8.25, 7.00), "Start", "#EA580C", label_offset=(0, 0.22))
    draw_arrow(ax, (10.20, 7.02), (10.55, 7.02), "", "#92400E")
    draw_arrow(ax, (12.00, 7.22), (12.40, 7.28), "IMAGE", "#15803D", label_offset=(-0.03, 0.24))
    draw_arrow(ax, (12.00, 6.72), (12.40, 5.65), "VIDEO", "#1D4ED8", label_offset=(-0.22, -0.05))
    draw_arrow(ax, (11.15, 6.45), (10.35, 5.15), "Default /\nCatch", "#DC2626", ls="--", label_offset=(-0.55, 0.08))

    # Processing -> Rekognition & S3 Output
    draw_arrow(ax, (14.40, 4.75), (14.40, 3.35), "Rekognition API\n(Img & 2fps Vid)", "#0E7490", label_offset=(0.95, 0.0))
    draw_arrow(ax, (13.05, 4.75), (10.75, 3.35), "Write output/\n& metadata/", "#15803D", label_offset=(-0.15, -0.25))
    draw_arrow(ax, (9.65, 3.85), (9.65, 3.35), "*.error.json", "#DC2626", ls="--", label_offset=(-0.62, 0.0))

    # S3 Output -> API Viewer -> Web UI -> User
    draw_arrow(ax, (8.05, 2.75), (7.00, 2.75), "Read &\nPresign", "#15803D", label_offset=(0, 0.30))
    draw_arrow(ax, (3.40, 2.95), (2.50, 2.95), "HTTPS\nJSON/URLs", "#7C3AED", label_offset=(0, 0.34))
    draw_arrow(ax, (1.38, 6.15), (1.38, 4.00), "Upload &\nCompare", "#2563EB", label_offset=(0.56, 0.0))

    plt.tight_layout(pad=0.25)
    plt.savefig("architecture/diagram.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved updated architecture/diagram.png successfully!")


if __name__ == "__main__":
    main()
