"""Core image blurring and detection filtering utilities for the AWS privacy pipeline.

Implements:
- Normalized Rekognition BoundingBox (0..1) -> clamped pixel coordinates with 8% default padding.
- EXIF-safe Pillow blurring (adaptive GaussianBlur and optional Pixelate).
- Smart license plate filtering combining Rekognition DetectLabels (License Plate / Vehicle)
  with DetectText + regex + confidence thresholds to prevent false positives on non-vehicle images.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from PIL import Image, ImageFilter, ImageOps

# Default thresholds aligned with docs/week1_tech_notes.md
DEFAULT_PADDING: float = 0.08
DEFAULT_FACE_CONFIDENCE: float = 80.0
DEFAULT_LABEL_CONFIDENCE: float = 70.0
DEFAULT_TEXT_CONFIDENCE: float = 70.0

LICENSE_PLATE_LABEL: str = "License Plate"
VEHICLE_LABELS = frozenset(
    {
        "Car",
        "Vehicle",
        "Truck",
        "Motorcycle",
        "Bus",
        "Van",
        "Automobile",
        "Transportation",
    }
)

# Regex patterns for Vietnamese and international license plates:
# - Vietnam car/motorbike: 51A-123.45, 30G 12345, 59-S2 123.45, 29A1-123.45
# - International (US/UK/EU): ABC 1234, AB12 CDE, 7XYZ123, B-MW 2024, 458-GT, K829 JKL
_VN_PLATE_RE = re.compile(
    r"^(?:\d{2}[A-Z]{1,2}\d?[\s\-\.]?\d{3,5}(?:\.\d{2})?|\d{2}[\-\s]?[A-Z]\d[\s\-]?\d{3,5}(?:\.\d{2})?)$"
)
_INTL_PLATE_RE = re.compile(
    r"^(?=[A-Z0-9\-\s\.]{4,12}$)(?=.*\d)(?=.*[A-Z])(?:[A-Z0-9]{4,8}|[A-Z0-9]{1,4}(?:[\s\-\.][A-Z0-9]{1,5}){1,2})$"
)
# Purely numeric short plates (some classic / European / fleet rear plates inside vehicle boxes)
_NUMERIC_PLATE_RE = re.compile(r"^\d{3,7}(?:[\-\s]\d{1,4})?$")
# Common non-plate text patterns to explicitly reject
_DATE_OR_TIME_RE = re.compile(r"^(?:\d{1,2}[:/\-]\d{1,2}(?:[:/\-]\d{2,4})?|\d{4})$")
_PRICE_OR_URL_RE = re.compile(r"(?:[$€£¥@]|HTTP|WWW\.|\.COM|\.ORG|\.NET|\.VN)")


def bbox_to_pixels(
    bbox: Dict[str, float],
    img_width: int,
    img_height: int,
    padding: float = DEFAULT_PADDING,
) -> Tuple[int, int, int, int]:
    """Convert Rekognition normalized BoundingBox (0..1) to clamped pixel coordinates.

    Formula (docs/week1_tech_notes.md):
        x1 = max(0, floor((Left - p * Width) * W))
        y1 = max(0, floor((Top - p * Height) * H))
        x2 = min(W, ceil((Left + (1 + p) * Width) * W))
        y2 = min(H, ceil((Top + (1 + p) * Height) * H))
    """
    if img_width <= 0 or img_height <= 0:
        raise ValueError(f"Invalid image dimensions: {img_width}x{img_height}")
    if padding < 0:
        raise ValueError(f"Padding must be non-negative, got {padding}")

    left = float(bbox["Left"])
    top = float(bbox["Top"])
    width = float(bbox["Width"])
    height = float(bbox["Height"])

    x1 = max(0, math.floor(round((left - padding * width) * img_width, 9)))
    y1 = max(0, math.floor(round((top - padding * height) * img_height, 9)))
    x2 = min(img_width, math.ceil(round((left + (1.0 + padding) * width) * img_width, 9)))
    y2 = min(img_height, math.ceil(round((top + (1.0 + padding) * height) * img_height, 9)))

    # Guarantee valid clamped bounds
    x1 = min(x1, img_width)
    y1 = min(y1, img_height)
    x2 = max(x1, x2)
    y2 = max(y1, y2)
    return (x1, y1, x2, y2)


def _box_area(box: Dict[str, float]) -> float:
    return max(0.0, float(box["Width"])) * max(0.0, float(box["Height"]))


def _intersection_area(box_a: Dict[str, float], box_b: Dict[str, float]) -> float:
    ax1 = float(box_a["Left"])
    ay1 = float(box_a["Top"])
    ax2 = ax1 + max(0.0, float(box_a["Width"]))
    ay2 = ay1 + max(0.0, float(box_a["Height"]))

    bx1 = float(box_b["Left"])
    by1 = float(box_b["Top"])
    bx2 = bx1 + max(0.0, float(box_b["Width"]))
    by2 = by1 + max(0.0, float(box_b["Height"]))

    ix1 = max(ax1, bx1)
    iy1 = max(ay1, by1)
    ix2 = min(ax2, bx2)
    iy2 = min(ay2, by2)
    return max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)


def box_containment(inner: Dict[str, float], outer: Dict[str, float]) -> float:
    """Return the fraction of `inner` box area that lies inside `outer` box (0.0..1.0)."""
    inner_area = _box_area(inner)
    if inner_area <= 0.0:
        return 0.0
    return _intersection_area(inner, outer) / inner_area


def box_iou(box_a: Dict[str, float], box_b: Dict[str, float]) -> float:
    """Compute Intersection over Union (IoU) for two normalized Rekognition bounding boxes."""
    inter = _intersection_area(box_a, box_b)
    if inter <= 0.0:
        return 0.0
    union = _box_area(box_a) + _box_area(box_b) - inter
    return inter / union if union > 0.0 else 0.0


def _merge_boxes(box_a: Dict[str, float], box_b: Dict[str, float]) -> Dict[str, float]:
    """Return the tightest bounding box enclosing both box_a and box_b."""
    x1 = min(float(box_a["Left"]), float(box_b["Left"]))
    y1 = min(float(box_a["Top"]), float(box_b["Top"]))
    x2 = max(
        float(box_a["Left"]) + float(box_a["Width"]),
        float(box_b["Left"]) + float(box_b["Width"]),
    )
    y2 = max(
        float(box_a["Top"]) + float(box_a["Height"]),
        float(box_b["Top"]) + float(box_b["Height"]),
    )
    return {"Left": x1, "Top": y1, "Width": max(0.0, x2 - x1), "Height": max(0.0, y2 - y1)}


def _is_valid_bbox(bbox: Optional[Dict[str, Any]]) -> bool:
    if not isinstance(bbox, dict):
        return False
    required = ("Left", "Top", "Width", "Height")
    if not all(k in bbox for k in required):
        return False
    return float(bbox["Width"]) > 0.0 and float(bbox["Height"]) > 0.0


def is_license_plate_text(text: str, allow_numeric_only: bool = False) -> bool:
    """Return True if detected text matches Vietnamese or international license plate syntax."""
    if not text or not isinstance(text, str):
        return False

    cleaned = re.sub(r"\s+", " ", text.strip().upper())
    if len(cleaned) < 4 or len(cleaned) > 13:
        return False

    if _PRICE_OR_URL_RE.search(cleaned):
        return False
    if _DATE_OR_TIME_RE.match(cleaned):
        return False

    compact = re.sub(r"[\s\-\.]", "", cleaned)
    if len(compact) < 4 or len(compact) > 10:
        return False
    if not compact.isalnum():
        return False

    if _VN_PLATE_RE.match(cleaned):
        return True
    if _INTL_PLATE_RE.match(cleaned):
        return True
    if allow_numeric_only and _NUMERIC_PLATE_RE.match(cleaned):
        return True

    return False


def extract_face_detections(
    face_details: Sequence[Dict[str, Any]],
    min_confidence: float = DEFAULT_FACE_CONFIDENCE,
) -> List[Dict[str, Any]]:
    """Filter Rekognition DetectFaces results by confidence threshold."""
    results: List[Dict[str, Any]] = []
    for face in face_details or []:
        confidence = float(face.get("Confidence", 0.0))
        bbox = face.get("BoundingBox")
        if confidence >= min_confidence and _is_valid_bbox(bbox):
            results.append(
                {
                    "type": "face",
                    "source": "detect_faces",
                    "confidence": round(confidence, 2),
                    "bounding_box": {
                        "Left": float(bbox["Left"]),
                        "Top": float(bbox["Top"]),
                        "Width": float(bbox["Width"]),
                        "Height": float(bbox["Height"]),
                    },
                }
            )
    return results


def extract_license_plate_detections(
    labels: Sequence[Dict[str, Any]],
    text_detections: Sequence[Dict[str, Any]],
    min_label_confidence: float = DEFAULT_LABEL_CONFIDENCE,
    min_text_confidence: float = DEFAULT_TEXT_CONFIDENCE,
) -> List[Dict[str, Any]]:
    """Combine Rekognition DetectLabels and DetectText to accurately locate license plates.

    Strategy:
    1. Keep every high-confidence `License Plate` instance from DetectLabels directly.
    2. Collect high-confidence vehicle regions (`Car`, `Vehicle`, `Truck`, `Motorcycle`, etc.).
    3. If neither `License Plate` nor any vehicle region exists (e.g. `edge_no_target` or
       portrait-only images), return [] immediately so normal text is never blurred.
    4. For `DetectText` entries inside a vehicle region that match license plate regex and
       confidence threshold, add them while deduplicating overlaps with existing plate boxes.
    """
    plate_results: List[Dict[str, Any]] = []
    vehicle_boxes: List[Dict[str, float]] = []

    for label in labels or []:
        name = label.get("Name", "")
        label_conf = float(label.get("Confidence", 0.0))
        if label_conf < min_label_confidence:
            continue

        instances = label.get("Instances") or []
        for inst in instances:
            inst_conf = float(inst.get("Confidence", label_conf))
            bbox = inst.get("BoundingBox")
            if inst_conf < min_label_confidence or not _is_valid_bbox(bbox):
                continue

            norm_box = {
                "Left": float(bbox["Left"]),
                "Top": float(bbox["Top"]),
                "Width": float(bbox["Width"]),
                "Height": float(bbox["Height"]),
            }

            if name == LICENSE_PLATE_LABEL:
                plate_results.append(
                    {
                        "type": "license_plate",
                        "source": "detect_labels",
                        "text": None,
                        "confidence": round(inst_conf, 2),
                        "bounding_box": norm_box,
                    }
                )
            elif name in VEHICLE_LABELS:
                vehicle_boxes.append(norm_box)

    # Anti-false-positive gate: without any vehicle or license plate label, never blur text.
    if not plate_results and not vehicle_boxes:
        return []

    # Prioritize LINE detections first; fall back to WORD detections only if not already covered.
    sorted_texts = sorted(
        text_detections or [],
        key=lambda t: (0 if t.get("Type") == "LINE" else 1, -float(t.get("Confidence", 0.0))),
    )

    for det in sorted_texts:
        det_type = det.get("Type", "")
        if det_type not in ("LINE", "WORD"):
            continue

        confidence = float(det.get("Confidence", 0.0))
        if confidence < min_text_confidence:
            continue

        bbox = (det.get("Geometry") or {}).get("BoundingBox")
        if not _is_valid_bbox(bbox):
            continue

        norm_box = {
            "Left": float(bbox["Left"]),
            "Top": float(bbox["Top"]),
            "Width": float(bbox["Width"]),
            "Height": float(bbox["Height"]),
        }
        detected_text = str(det.get("DetectedText", "")).strip()

        # Check if this text already falls inside an explicit License Plate label box
        matched_plate = None
        for existing in plate_results:
            if (
                box_containment(norm_box, existing["bounding_box"]) >= 0.45
                or box_iou(norm_box, existing["bounding_box"]) >= 0.30
            ):
                matched_plate = existing
                break

        if matched_plate is not None:
            # Merge text boxes that belong to the same detected License Plate (including tilted header lines)
            if float(norm_box["Width"]) <= float(matched_plate["bounding_box"]["Width"]) * 1.25:
                matched_plate["bounding_box"] = _merge_boxes(
                    matched_plate["bounding_box"], norm_box
                )
            if is_license_plate_text(detected_text, allow_numeric_only=True):
                if not matched_plate.get("text"):
                    matched_plate["text"] = detected_text
                matched_plate["source"] = "detect_labels+detect_text"
            continue

        # Not already inside a License Plate box: require plate-like syntax AND vehicle overlap
        if not is_license_plate_text(detected_text, allow_numeric_only=False):
            continue

        # Reject overly huge text boxes (e.g., giant truck side logos / billboards)
        if float(norm_box["Width"]) > 0.45 or float(norm_box["Height"]) > 0.25:
            continue

        inside_vehicle = any(
            box_containment(norm_box, v_box) >= 0.50 for v_box in vehicle_boxes
        )
        if not inside_vehicle:
            continue

        plate_results.append(
            {
                "type": "license_plate",
                "source": "detect_text+vehicle_label",
                "text": detected_text,
                "confidence": round(confidence, 2),
                "bounding_box": norm_box,
            }
        )

    return plate_results


def blur_image_regions(
    image: Image.Image,
    detections: Iterable[Dict[str, Any]],
    method: str = "gaussian",
    padding: float = DEFAULT_PADDING,
) -> Tuple[Image.Image, List[Dict[str, Any]]]:
    """Apply EXIF orientation normalization and blur all detected regions using Pillow.

    Args:
        image: Input PIL Image.
        detections: Iterable of detection dicts containing a `bounding_box` key.
        method: "gaussian" (adaptive radius GaussianBlur) or "pixelate" (mosaic).
        padding: Fractional padding around each bounding box (default 0.08 = 8%).

    Returns:
        Tuple of (blurred PIL Image in RGB/RGBA mode, enriched detections with `pixel_box`).
    """
    method_norm = method.strip().lower()
    if method_norm not in ("gaussian", "pixelate"):
        raise ValueError(f"Unsupported blur method '{method}'. Expected 'gaussian' or 'pixelate'.")

    # Handle EXIF orientation so pixel coordinates align with Rekognition output
    oriented = ImageOps.exif_transpose(image)
    if oriented.mode not in ("RGB", "RGBA"):
        oriented = oriented.convert("RGB")
    result_img = oriented.copy()

    img_w, img_h = result_img.size
    enriched: List[Dict[str, Any]] = []

    for det in detections:
        bbox = det["bounding_box"]
        x1, y1, x2, y2 = bbox_to_pixels(bbox, img_w, img_h, padding=padding)
        box_w = x2 - x1
        box_h = y2 - y1

        item = dict(det)
        item["pixel_box"] = {"x1": x1, "y1": y1, "x2": x2, "y2": y2}

        if box_w <= 0 or box_h <= 0:
            enriched.append(item)
            continue

        roi = result_img.crop((x1, y1, x2, y2))

        if method_norm == "gaussian":
            # Adaptive radius proportional to region size so both small & close-up faces are obscured
            radius = max(8, min(60, int(round(min(box_w, box_h) * 0.18))))
            blurred_roi = roi.filter(ImageFilter.GaussianBlur(radius=radius))
        else:
            # Pixelate / mosaic: downsample to coarse grid then nearest-neighbor upscale
            grid_w = max(4, min(14, box_w // 12 or 4))
            grid_h = max(4, min(14, box_h // 12 or 4))
            small = roi.resize((grid_w, grid_h), Image.Resampling.BILINEAR)
            blurred_roi = small.resize((box_w, box_h), Image.Resampling.NEAREST)

        result_img.paste(blurred_roi, (x1, y1))
        enriched.append(item)

    return result_img, enriched
