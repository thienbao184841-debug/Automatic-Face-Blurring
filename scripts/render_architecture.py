"""Generate high-resolution AWS architecture diagram PNG for Phase 1 report."""
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

def draw_box(ax, x, y, w, h, title, lines, fc, ec, title_color="#232F3E", lw=2, title_size=10.5, body_size=8.8):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.18",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(box)
    ax.text(
        x + w / 2, y + h - 0.28, title,
        ha="center", va="top", fontsize=title_size, fontweight="bold",
        color=title_color, family="DejaVu Sans", zorder=4
    )
    if lines:
        body = "\n".join(lines)
        ax.text(
            x + w / 2, y + h - 0.62, body,
            ha="center", va="top", fontsize=body_size,
            color="#232F3E", family="DejaVu Sans", linespacing=1.35, zorder=4
        )

def draw_arrow(ax, start, end, label="", color="#232F3E", ls="-", rad=0.0, label_offset=(0, 0.14)):
    arrow = FancyArrowPatch(
        start, end,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>,head_length=7,head_width=4.5",
        color=color, linewidth=1.8, linestyle=ls, zorder=5
    )
    ax.add_patch(arrow)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(
            mx, my, label, ha="center", va="center", fontsize=8.3,
            fontweight="bold", color=color,
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.88),
            zorder=6
        )

def main():
    fig, ax = plt.subplots(figsize=(16, 9.6), dpi=200)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9.6)
    ax.axis("off")
    fig.patch.set_facecolor("white")

    # Title
    ax.text(
        8.0, 9.25,
        "Automatic Face & License Plate Blurring Pipeline on AWS (Phase 1)",
        ha="center", va="center", fontsize=17, fontweight="bold", color="#232F3E"
    )
    ax.text(
        8.0, 8.88,
        "Serverless-First Architecture  |  Region: us-east-1  |  IAM: LabRole only  |  Tags: Project, Owner  |  IaC: Terraform",
        ha="center", va="center", fontsize=10.2, color="#545B64"
    )

    # AWS Cloud Boundary
    aws_bg = FancyBboxPatch(
        (2.85, 0.45), 12.85, 8.05,
        boxstyle="round,pad=0.02,rounding_size=0.22",
        facecolor="#F8FAFC", edgecolor="#232F3E", linewidth=2.2, zorder=1
    )
    ax.add_patch(aws_bg)
    ax.text(
        3.08, 8.28, "AWS Cloud  (AWS Academy Learner Lab – Region: us-east-1)",
        ha="left", va="top", fontsize=11, fontweight="bold", color="#232F3E", zorder=2
    )

    # Step Functions Boundary
    sfn_bg = FancyBboxPatch(
        (7.75, 3.45), 7.65, 4.5,
        boxstyle="round,pad=0.02,rounding_size=0.2",
        facecolor="#FFFBEB", edgecolor="#D97706", linewidth=2.0, linestyle="--", zorder=2
    )
    ax.add_patch(sfn_bg)
    ax.text(
        7.95, 7.77, "AWS Step Functions – State Machine (STANDARD | Retry & Catch)",
        ha="left", va="top", fontsize=10.3, fontweight="bold", color="#92400E", zorder=3
    )

    # External Client & Web UI
    draw_box(
        ax, 0.3, 5.85, 2.1, 1.45,
        "User / Client",
        ["Public / Consented", "Images (.jpg/.png)", "& Videos (.mp4)"],
        fc="#DBEAFE", ec="#2563EB"
    )
    draw_box(
        ax, 0.3, 2.0, 2.1, 1.55,
        "Before / After UI",
        ["Static Web Demo", "Image Slider +", "Side-by-side Video", "Metadata Stats"],
        fc="#F3E8FF", ec="#7C3AED"
    )

    # S3 Input
    draw_box(
        ax, 3.15, 5.75, 2.15, 1.65,
        "Amazon S3 (input/)",
        ["media-bucket", "Block Public Access", "SSE-S3 (AES256)", "Lifecycle: temp/ 1d"],
        fc="#DCFCE7", ec="#15803D"
    )

    # Trigger Lambda
    draw_box(
        ax, 5.75, 6.0, 1.65, 1.15,
        "Lambda: trigger",
        ["S3 Event →", "StartExecution"],
        fc="#FFEDD5", ec="#EA580C"
    )

    # Step Functions Inner States
    draw_box(
        ax, 8.0, 5.9, 1.85, 1.35,
        "1. Validate & Route",
        ["Lambda: router", "Check extension", "& file size"],
        fc="#FFEDD5", ec="#EA580C", title_size=9.6, body_size=8.3
    )
    draw_box(
        ax, 10.2, 6.1, 1.35, 1.0,
        "Choice",
        ["Image vs", "Video"],
        fc="#FEF3C7", ec="#B45309", title_size=9.6, body_size=8.3
    )
    draw_box(
        ax, 12.0, 6.15, 3.15, 1.35,
        "2A. Lambda: image_processor",
        ["Rekognition DetectFaces / DetectText", "License plate filter + Pillow/OpenCV", "Gaussian Blur / Mosaic → S3 output/"],
        fc="#FFEDD5", ec="#EA580C", title_size=9.5, body_size=8.1
    )
    draw_box(
        ax, 12.0, 4.45, 3.15, 1.45,
        "2B. Lambda: video_processor",
        ["FFmpeg Layer: extract frames + audio", "2–3 fps sampling → Rekognition blur", "Re-encode MP4 (Batch optional Phase 2)"],
        fc="#FFEDD5", ec="#EA580C", title_size=9.5, body_size=8.1
    )
    draw_box(
        ax, 8.0, 3.7, 2.45, 1.15,
        "Error Handler (Catch)",
        ["Unsupported / Failed files", "Structured error log + metadata"],
        fc="#FEE2E2", ec="#DC2626", title_size=9.5, body_size=8.1
    )

    # Rekognition
    draw_box(
        ax, 12.15, 1.9, 3.0, 1.25,
        "Amazon Rekognition",
        ["DetectFaces (Faces)", "DetectText (License Plates)", "DetectLabels (Vehicle filter)"],
        fc="#CFFAFE", ec="#0E7490"
    )

    # S3 Output
    draw_box(
        ax, 7.85, 1.85, 2.75, 1.35,
        "Amazon S3 (output/)",
        ["output/ (Blurred Images & Videos)", "metadata/ (JSON stats & boxes)", "Private – Presigned access only"],
        fc="#DCFCE7", ec="#15803D"
    )

    # API Viewer Lambda
    draw_box(
        ax, 3.55, 2.0, 2.45, 1.45,
        "Lambda: api_viewer",
        ["Function URL / API", "Generates 15-min", "Presigned GET/PUT URLs", "& returns JSON stats"],
        fc="#FFEDD5", ec="#EA580C"
    )

    # CloudWatch & Terraform Governance Bar
    draw_box(
        ax, 3.15, 0.65, 6.25, 0.95,
        "Amazon CloudWatch (Observability)",
        ["Structured JSON Logs  |  Dashboard (Invocations, Duration, Errors)  |  Error Alarm"],
        fc="#FCE7F3", ec="#BE185D", title_size=9.8, body_size=8.5
    )
    draw_box(
        ax, 9.75, 0.65, 5.4, 0.95,
        "Terraform IaC & Learner Lab Governance",
        ["Auto-tags: Project, Owner  |  LabRole only  |  1-cmd deploy/destroy"],
        fc="#E0E7FF", ec="#4338CA", title_size=9.8, body_size=8.5
    )

    # Arrows
    draw_arrow(ax, (2.4, 6.58), (3.15, 6.58), "1. Upload", "#232F3E", label_offset=(0, 0.22))
    draw_arrow(ax, (5.3, 6.58), (5.75, 6.58), "Event", "#15803D", label_offset=(0, 0.22))
    draw_arrow(ax, (7.4, 6.58), (8.0, 6.58), "Start", "#EA580C", label_offset=(0, 0.22))
    draw_arrow(ax, (9.85, 6.58), (10.2, 6.58), "", "#92400E")
    draw_arrow(ax, (11.55, 6.72), (12.0, 6.82), "Img", "#15803D", label_offset=(-0.05, 0.22))
    draw_arrow(ax, (11.55, 6.32), (12.0, 5.35), "Vid", "#1D4ED8", label_offset=(-0.18, -0.05))
    draw_arrow(ax, (10.75, 6.1), (9.45, 4.85), "Invalid/Err", "#DC2626", ls="--", label_offset=(-0.55, 0.08))

    # Processing -> Rekognition & S3 Output
    draw_arrow(ax, (13.65, 4.45), (13.65, 3.15), "API Calls\n(Img & Vid)", "#0E7490", label_offset=(0.68, 0.0))
    draw_arrow(ax, (12.45, 4.45), (10.6, 2.7), "Save blurred\n+ JSON", "#15803D", label_offset=(0.15, -0.3))

    # S3 Output -> API Viewer -> Web UI -> User
    draw_arrow(ax, (7.85, 2.6), (6.0, 2.6), "Read & Presign", "#15803D", label_offset=(0, 0.22))
    draw_arrow(ax, (3.55, 2.65), (2.4, 2.65), "Presigned\nURLs", "#7C3AED", label_offset=(0, 0.3))
    draw_arrow(ax, (1.35, 5.85), (1.35, 3.55), "Compare\nBefore/After", "#2563EB", label_offset=(0.65, 0))

    plt.tight_layout(pad=0.3)
    plt.savefig("architecture/diagram.png", dpi=200, bbox_inches="tight", facecolor="white")
    print("Saved architecture/diagram.png successfully!")

if __name__ == "__main__":
    main()
