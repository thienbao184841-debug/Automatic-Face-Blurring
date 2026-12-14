"""Unit tests for src/image_processor (blur_utils & handler) using mocked boto3."""

from __future__ import annotations

import io
import json
import logging
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from PIL import Image, ImageDraw

# Ensure repo root is importable when running `pytest` directly
REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.image_processor.blur_utils import (
    DEFAULT_PADDING,
    bbox_to_pixels,
    blur_image_regions,
    extract_face_detections,
    extract_license_plate_detections,
    is_license_plate_text,
)
from src.image_processor.handler import build_output_keys, lambda_handler, parse_event_targets


def _make_checkerboard_jpeg(width: int = 400, height: int = 300, exif_orientation: int | None = None) -> bytes:
    """Create a high-contrast synthetic JPEG image so blur effects are clearly measurable."""
    img = Image.new("RGB", (width, height), color=(240, 240, 240))
    draw = ImageDraw.Draw(img)
    for x in range(0, width, 16):
        for y in range(0, height, 16):
            if ((x // 16) + (y // 16)) % 2 == 0:
                draw.rectangle([x, y, x + 15, y + 15], fill=(20, 40, 180))
    buf = io.BytesIO()
    if exif_orientation is not None:
        exif = img.getexif()
        exif[274] = exif_orientation  # 274 = EXIF Orientation tag
        img.save(buf, format="JPEG", quality=95, exif=exif.tobytes())
    else:
        img.save(buf, format="JPEG", quality=95)
    return buf.getvalue()


class TestBboxPaddingFormula(unittest.TestCase):
    """Verify exact 8% padding formula and clamping from docs/week1_tech_notes.md."""

    def test_standard_8_percent_padding(self) -> None:
        bbox = {"Left": 0.2, "Top": 0.3, "Width": 0.25, "Height": 0.4}
        w, h = 1000, 800
        p = DEFAULT_PADDING  # 0.08

        expected_x1 = max(0, math.floor(round((0.2 - p * 0.25) * w, 9)))  # floor(180.0) = 180
        expected_y1 = max(0, math.floor(round((0.3 - p * 0.4) * h, 9)))   # floor(214.4) = 214
        expected_x2 = min(w, math.ceil(round((0.2 + (1 + p) * 0.25) * w, 9)))  # ceil(470.0) = 470
        expected_y2 = min(h, math.ceil(round((0.3 + (1 + p) * 0.4) * h, 9)))   # ceil(585.6) = 586

        coords = bbox_to_pixels(bbox, w, h)
        self.assertEqual(coords, (expected_x1, expected_y1, expected_x2, expected_y2))
        self.assertEqual(coords, (180, 214, 470, 586))

    def test_clamping_near_image_edges(self) -> None:
        # Top-left corner overflow should clamp at 0
        tl = bbox_to_pixels({"Left": 0.01, "Top": 0.01, "Width": 0.3, "Height": 0.3}, 500, 500, padding=0.08)
        self.assertEqual(tl[0], 0)
        self.assertEqual(tl[1], 0)

        # Bottom-right corner overflow should clamp at (W, H)
        br = bbox_to_pixels({"Left": 0.85, "Top": 0.85, "Width": 0.2, "Height": 0.2}, 500, 500, padding=0.08)
        self.assertEqual(br[2], 500)
        self.assertEqual(br[3], 500)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            bbox_to_pixels({"Left": 0.1, "Top": 0.1, "Width": 0.2, "Height": 0.2}, 0, 500)
        with self.assertRaises(ValueError):
            bbox_to_pixels({"Left": 0.1, "Top": 0.1, "Width": 0.2, "Height": 0.2}, 500, 500, padding=-0.1)


class TestPillowBlurring(unittest.TestCase):
    """Verify Gaussian blur, pixelate option, EXIF orientation handling, and no-op edge case."""

    def test_gaussian_and_pixelate_blur_only_target_region(self) -> None:
        raw = _make_checkerboard_jpeg(400, 300)
        detections = [
            {
                "type": "face",
                "source": "detect_faces",
                "confidence": 99.5,
                "bounding_box": {"Left": 0.5, "Top": 0.5, "Width": 0.25, "Height": 0.25},
            }
        ]

        for method in ("gaussian", "pixelate"):
            with Image.open(io.BytesIO(raw)) as src:
                blurred, enriched = blur_image_regions(src, detections, method=method, padding=0.08)
                self.assertEqual(blurred.size, (400, 300))
                self.assertEqual(len(enriched), 1)
                pbox = enriched[0]["pixel_box"]

                # Inside blurred region: pixels should differ noticeably from original checkerboard
                cx = (pbox["x1"] + pbox["x2"]) // 2
                cy = (pbox["y1"] + pbox["y2"]) // 2
                orig_patch = src.crop((cx - 8, cy - 8, cx + 8, cy + 8)).tobytes()
                blur_patch = blurred.crop((cx - 8, cy - 8, cx + 8, cy + 8)).tobytes()
                self.assertNotEqual(orig_patch, blur_patch)

                # Far outside blurred region (top-left corner): pixels must remain identical
                self.assertEqual(
                    src.crop((0, 0, 32, 32)).tobytes(),
                    blurred.crop((0, 0, 32, 32)).tobytes(),
                )

    def test_exif_orientation_is_transposed(self) -> None:
        # Raw stored as 400x300 with EXIF Orientation=6 (90 deg CW -> displayed as 300x400)
        raw = _make_checkerboard_jpeg(400, 300, exif_orientation=6)
        with Image.open(io.BytesIO(raw)) as src:
            self.assertEqual(src.size, (400, 300))
            blurred, _ = blur_image_regions(src, [], method="gaussian")
            self.assertEqual(blurred.size, (300, 400))

    def test_empty_detections_leaves_image_unmodified(self) -> None:
        raw = _make_checkerboard_jpeg(200, 200)
        with Image.open(io.BytesIO(raw)) as src:
            blurred, enriched = blur_image_regions(src, [], method="gaussian")
            self.assertEqual(enriched, [])
            self.assertEqual(src.tobytes(), blurred.tobytes())


class TestLicensePlateAndFaceFiltering(unittest.TestCase):
    """Verify smart license plate regex + DetectLabels/DetectText fusion and anti-false-positive gating."""

    def test_license_plate_regex_patterns(self) -> None:
        valid_plates = ["51A-123.45", "30G 12345", "29A1-678.90", "ABC 1234", "AB12 CDE", "7XYZ123", "B-MW 2024"]
        for plate in valid_plates:
            self.assertTrue(is_license_plate_text(plate), f"Expected valid plate: {plate}")

        non_plates = ["WELCOME", "COFFEE SHOP", "STOP", "2026", "12/07/2026", "$50.00", "WWW.TEST.COM", "A1"]
        for txt in non_plates:
            self.assertFalse(is_license_plate_text(txt), f"Expected non-plate text: {txt}")

    def test_detect_labels_plus_detect_text_merges_without_duplicate(self) -> None:
        labels = [
            {
                "Name": "Car",
                "Confidence": 98.0,
                "Instances": [
                    {"Confidence": 98.0, "BoundingBox": {"Left": 0.1, "Top": 0.2, "Width": 0.7, "Height": 0.6}}
                ],
            },
            {
                "Name": "License Plate",
                "Confidence": 92.5,
                "Instances": [
                    {"Confidence": 92.5, "BoundingBox": {"Left": 0.35, "Top": 0.60, "Width": 0.16, "Height": 0.08}}
                ],
            },
        ]
        texts = [
            {
                "Type": "LINE",
                "DetectedText": "51A-123.45",
                "Confidence": 95.0,
                "Geometry": {"BoundingBox": {"Left": 0.36, "Top": 0.61, "Width": 0.14, "Height": 0.06}},
            },
            # Billboard text OUTSIDE the car box -> must be ignored even if alphanumeric
            {
                "Type": "LINE",
                "DetectedText": "SALE 50A",
                "Confidence": 94.0,
                "Geometry": {"BoundingBox": {"Left": 0.85, "Top": 0.05, "Width": 0.12, "Height": 0.05}},
            },
        ]

        plates = extract_license_plate_detections(labels, texts)
        self.assertEqual(len(plates), 1)
        self.assertEqual(plates[0]["text"], "51A-123.45")
        self.assertEqual(plates[0]["source"], "detect_labels+detect_text")

    def test_detect_text_inside_vehicle_box_without_license_plate_label(self) -> None:
        labels = [
            {
                "Name": "Vehicle",
                "Confidence": 96.0,
                "Instances": [
                    {"Confidence": 96.0, "BoundingBox": {"Left": 0.2, "Top": 0.2, "Width": 0.6, "Height": 0.6}}
                ],
            }
        ]
        texts = [
            {
                "Type": "LINE",
                "DetectedText": "AB12 CDE",
                "Confidence": 91.0,
                "Geometry": {"BoundingBox": {"Left": 0.42, "Top": 0.62, "Width": 0.15, "Height": 0.06}},
            },
            # Normal brand name on car body -> must NOT be blurred
            {
                "Type": "LINE",
                "DetectedText": "FERRARI",
                "Confidence": 97.0,
                "Geometry": {"BoundingBox": {"Left": 0.42, "Top": 0.45, "Width": 0.12, "Height": 0.04}},
            },
        ]
        plates = extract_license_plate_detections(labels, texts)
        self.assertEqual(len(plates), 1)
        self.assertEqual(plates[0]["text"], "AB12 CDE")
        self.assertEqual(plates[0]["source"], "detect_text+vehicle_label")

    def test_edge_no_target_returns_empty_even_with_plate_like_text(self) -> None:
        # Landscape image with NO Car/Vehicle/License Plate labels must return []
        labels = [
            {"Name": "Mountain", "Confidence": 99.0, "Instances": []},
            {"Name": "Nature", "Confidence": 98.5, "Instances": []},
            {"Name": "Sky", "Confidence": 97.0, "Instances": []},
        ]
        texts = [
            {
                "Type": "LINE",
                "DetectedText": "TR-2045",
                "Confidence": 92.0,
                "Geometry": {"BoundingBox": {"Left": 0.4, "Top": 0.5, "Width": 0.1, "Height": 0.05}},
            }
        ]
        self.assertEqual(extract_license_plate_detections(labels, texts), [])
        self.assertEqual(extract_face_detections([]), [])

    def test_face_confidence_threshold(self) -> None:
        face_details = [
            {"Confidence": 99.1, "BoundingBox": {"Left": 0.2, "Top": 0.2, "Width": 0.2, "Height": 0.2}},
            {"Confidence": 65.0, "BoundingBox": {"Left": 0.6, "Top": 0.2, "Width": 0.2, "Height": 0.2}},
        ]
        faces = extract_face_detections(face_details, min_confidence=80.0)
        self.assertEqual(len(faces), 1)
        self.assertEqual(faces[0]["confidence"], 99.1)


class TestLambdaHandler(unittest.TestCase):
    """End-to-end handler tests with mocked boto3 S3 and Rekognition clients."""

    def _build_mocks(self, image_bytes: bytes, faces: list, labels: list, texts: list):
        s3_mock = MagicMock()
        s3_mock.get_object.return_value = {"Body": io.BytesIO(image_bytes)}
        rek_mock = MagicMock()
        rek_mock.detect_faces.return_value = {"FaceDetails": faces}
        rek_mock.detect_labels.return_value = {"Labels": labels}
        rek_mock.detect_text.return_value = {"TextDetections": texts}

        fake_boto3 = MagicMock()
        fake_boto3.client.side_effect = lambda service, **kwargs: (
            s3_mock if service == "s3" else rek_mock
        )
        return fake_boto3, s3_mock, rek_mock

    def test_direct_invoke_face_and_plate_with_structured_log(self) -> None:
        raw = _make_checkerboard_jpeg(500, 400)
        faces = [
            {"Confidence": 98.7, "BoundingBox": {"Left": 0.1, "Top": 0.1, "Width": 0.2, "Height": 0.25}}
        ]
        labels = [
            {
                "Name": "Car",
                "Confidence": 97.5,
                "Instances": [
                    {"Confidence": 97.5, "BoundingBox": {"Left": 0.4, "Top": 0.4, "Width": 0.5, "Height": 0.5}}
                ],
            },
            {
                "Name": "License Plate",
                "Confidence": 91.0,
                "Instances": [
                    {"Confidence": 91.0, "BoundingBox": {"Left": 0.55, "Top": 0.72, "Width": 0.16, "Height": 0.08}}
                ],
            },
        ]
        texts = [
            {
                "Type": "LINE",
                "DetectedText": "51A-999.88",
                "Confidence": 94.2,
                "Geometry": {"BoundingBox": {"Left": 0.56, "Top": 0.73, "Width": 0.14, "Height": 0.06}},
            }
        ]

        fake_boto3, s3_mock, rek_mock = self._build_mocks(raw, faces, labels, texts)
        ctx = SimpleNamespace(aws_request_id="req-unit-001")

        with patch("src.image_processor.handler.boto3", fake_boto3), self.assertLogs(
            "image_processor", level=logging.INFO
        ) as log_cm:
            resp = lambda_handler(
                {"bucket": "face-blurring-media-24110162-2026", "key": "input/img_test.jpg"},
                ctx,
            )

        self.assertEqual(resp["statusCode"], 200)
        self.assertEqual(resp["faces_detected"], 1)
        self.assertEqual(resp["plates_detected"], 1)
        self.assertEqual(resp["total_blurred_regions"], 2)
        self.assertEqual(resp["output_key"], "output/img_test.jpg")
        self.assertEqual(resp["metadata_key"], "metadata/img_test.json")

        # Verify all 3 Rekognition APIs called on the S3Object
        rek_mock.detect_faces.assert_called_once()
        rek_mock.detect_labels.assert_called_once()
        rek_mock.detect_text.assert_called_once()

        # Verify 2 S3 put_object calls: output image + metadata JSON (both AES256)
        self.assertEqual(s3_mock.put_object.call_count, 2)
        img_put_kwargs = s3_mock.put_object.call_args_list[0].kwargs
        meta_put_kwargs = s3_mock.put_object.call_args_list[1].kwargs
        self.assertEqual(img_put_kwargs["Key"], "output/img_test.jpg")
        self.assertEqual(img_put_kwargs["ContentType"], "image/jpeg")
        self.assertEqual(img_put_kwargs["ServerSideEncryption"], "AES256")
        self.assertEqual(meta_put_kwargs["Key"], "metadata/img_test.json")
        self.assertEqual(meta_put_kwargs["ContentType"], "application/json")

        saved_meta = json.loads(meta_put_kwargs["Body"].decode("utf-8"))
        self.assertEqual(saved_meta["padding"], 0.08)
        self.assertEqual(saved_meta["faces_detected"], 1)
        self.assertEqual(saved_meta["plates_detected"], 1)

        # Verify structured JSON CloudWatch log
        structured_log = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(structured_log["event"], "image_processed")
        self.assertEqual(structured_log["request_id"], "req-unit-001")
        self.assertEqual(structured_log["faces_detected"], 1)
        self.assertEqual(structured_log["plates_detected"], 1)
        self.assertEqual(structured_log["status"], "SUCCEEDED")

    def test_s3_event_edge_no_target_returns_zero_regions(self) -> None:
        raw = _make_checkerboard_jpeg(320, 240)
        fake_boto3, s3_mock, _ = self._build_mocks(
            raw,
            faces=[],
            labels=[{"Name": "Landscape", "Confidence": 99.0, "Instances": []}],
            texts=[],
        )
        s3_event = {
            "Records": [
                {
                    "s3": {
                        "bucket": {"name": "face-blurring-media-24110162-2026"},
                        "object": {"key": "input/"},  # folder marker should be skipped
                    }
                },
                {
                    "s3": {
                        "bucket": {"name": "face-blurring-media-24110162-2026"},
                        "object": {"key": "input/img_16_edge_no_target.jpg"},
                    }
                },
            ]
        }

        with patch("src.image_processor.handler.boto3", fake_boto3), self.assertLogs(
            "image_processor", level=logging.INFO
        ):
            resp = lambda_handler(s3_event, SimpleNamespace(aws_request_id="req-edge-01"))

        self.assertEqual(resp["statusCode"], 200)
        self.assertEqual(resp["processed_count"], 1)
        res = resp["results"][0]
        self.assertEqual(res["faces_detected"], 0)
        self.assertEqual(res["plates_detected"], 0)
        self.assertEqual(res["total_blurred_regions"], 0)
        self.assertEqual(res["faces"], [])
        self.assertEqual(res["license_plates"], [])
        self.assertEqual(s3_mock.put_object.call_count, 2)

    def test_parse_event_and_output_keys_helpers(self) -> None:
        out_k, meta_k = build_output_keys("input/batch1/my_car.png")
        self.assertEqual(out_k, "output/batch1/my_car.png")
        self.assertEqual(meta_k, "metadata/batch1/my_car.json")

        targets = parse_event_targets(
            {"Records": [{"s3": {"bucket": {"name": "b"}, "object": {"key": "input/my+photo%201.jpg"}}}]}
        )
        self.assertEqual(targets[0]["key"], "input/my photo 1.jpg")

    def test_unsupported_extension_logs_error_and_raises(self) -> None:
        fake_boto3, _, _ = self._build_mocks(b"hello", [], [], [])
        with patch("src.image_processor.handler.boto3", fake_boto3), self.assertLogs(
            "image_processor", level=logging.ERROR
        ) as log_cm:
            with self.assertRaises(ValueError):
                lambda_handler({"bucket": "b", "key": "input/readme.txt"})

        err_log = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(err_log["level"], "ERROR")
        self.assertEqual(err_log["status"], "FAILED")
        self.assertEqual(err_log["error_type"], "ValueError")


if __name__ == "__main__":
    unittest.main()
