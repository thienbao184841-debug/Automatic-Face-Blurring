"""Unit tests for Week 3 components (src/router, src/trigger, src/api_viewer) using mocked boto3."""

from __future__ import annotations

import io
import json
import logging
import os
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.api_viewer.handler import lambda_handler as api_viewer_handler
from src.api_viewer.handler import sanitize_upload_filename
from src.router.handler import (
    DEFAULT_MAX_IMAGE_BYTES,
    DEFAULT_MAX_VIDEO_BYTES,
    build_error_metadata_key,
    lambda_handler as router_handler,
)
from src.trigger.handler import build_execution_name, lambda_handler as trigger_handler


class TestRouterHandler(unittest.TestCase):
    """Tests for src/router/handler.py (Validate & Route + Record Failure)."""

    def _mock_s3(self, size_bytes: int = 1024, content_type: str = "image/jpeg"):
        s3_mock = MagicMock()
        s3_mock.head_object.return_value = {
            "ContentLength": size_bytes,
            "ContentType": content_type,
        }
        fake_boto3 = MagicMock()
        fake_boto3.client.return_value = s3_mock
        return fake_boto3, s3_mock

    def test_route_valid_image(self) -> None:
        fake_boto3, s3_mock = self._mock_s3(size_bytes=2 * 1024 * 1024, content_type="image/jpeg")
        ctx = SimpleNamespace(aws_request_id="req-router-img")

        with patch("src.router.handler.boto3", fake_boto3), self.assertLogs("router", level=logging.INFO) as log_cm:
            res = router_handler(
                {"bucket": "face-blurring-media-24110162-2026", "key": "input/img_09_plate_car.jpg"},
                ctx,
            )

        self.assertEqual(res["media_type"], "IMAGE")
        self.assertIsNone(res["reason"])
        self.assertEqual(res["size_bytes"], 2 * 1024 * 1024)
        self.assertEqual(res["extension"], ".jpg")
        s3_mock.head_object.assert_called_once_with(
            Bucket="face-blurring-media-24110162-2026",
            Key="input/img_09_plate_car.jpg",
        )
        log_entry = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(log_entry["event"], "media_routed")
        self.assertEqual(log_entry["media_type"], "IMAGE")
        self.assertEqual(log_entry["request_id"], "req-router-img")

    def test_route_valid_video_and_preserves_overrides(self) -> None:
        fake_boto3, _ = self._mock_s3(size_bytes=12 * 1024 * 1024, content_type="video/mp4")
        with patch("src.router.handler.boto3", fake_boto3), self.assertLogs("router", level=logging.INFO):
            res = router_handler(
                {
                    "bucket": "face-blurring-media-24110162-2026",
                    "key": "input/vid_01_faces_conference.mp4",
                    "sample_fps": 2.5,
                    "padding": 0.15,
                }
            )

        self.assertEqual(res["media_type"], "VIDEO")
        self.assertIsNone(res["reason"])
        self.assertEqual(res["sample_fps"], 2.5)
        self.assertEqual(res["padding"], 0.15)

    def test_route_unsupported_extension(self) -> None:
        fake_boto3, _ = self._mock_s3(size_bytes=128, content_type="text/plain")
        with patch("src.router.handler.boto3", fake_boto3), self.assertLogs("router", level=logging.WARNING) as log_cm:
            res = router_handler({"bucket": "b", "key": "input/e2e_invalid.txt"})

        self.assertEqual(res["media_type"], "UNSUPPORTED")
        self.assertIn(".txt", res["reason"])
        log_entry = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(log_entry["level"], "WARNING")
        self.assertEqual(log_entry["status"], "UNSUPPORTED")

    def test_route_oversized_and_empty_files_are_unsupported(self) -> None:
        # Image > 15 MB
        fake_boto3_img, _ = self._mock_s3(size_bytes=DEFAULT_MAX_IMAGE_BYTES + 1)
        with patch("src.router.handler.boto3", fake_boto3_img), self.assertLogs("router", level=logging.WARNING):
            res_img = router_handler({"bucket": "b", "key": "input/huge.jpg"})
        self.assertEqual(res_img["media_type"], "UNSUPPORTED")
        self.assertIn("15.0 MB", res_img["reason"])

        # Video > 50 MB
        fake_boto3_vid, _ = self._mock_s3(size_bytes=DEFAULT_MAX_VIDEO_BYTES + 10)
        with patch("src.router.handler.boto3", fake_boto3_vid), self.assertLogs("router", level=logging.WARNING):
            res_vid = router_handler({"bucket": "b", "key": "input/huge.mp4"})
        self.assertEqual(res_vid["media_type"], "UNSUPPORTED")
        self.assertIn("50.0 MB", res_vid["reason"])

        # Empty file (0 bytes)
        fake_boto3_empty, _ = self._mock_s3(size_bytes=0)
        with patch("src.router.handler.boto3", fake_boto3_empty), self.assertLogs("router", level=logging.WARNING):
            res_empty = router_handler({"bucket": "b", "key": "input/empty.png"})
        self.assertEqual(res_empty["media_type"], "UNSUPPORTED")
        self.assertIn("empty", res_empty["reason"].lower())

    def test_record_failure_writes_error_json_and_emits_error_log(self) -> None:
        fake_boto3, s3_mock = self._mock_s3()
        ctx = SimpleNamespace(aws_request_id="req-err-99")

        event = {
            "action": "record_failure",
            "bucket": "face-blurring-media-24110162-2026",
            "key": "input/e2e_invalid.txt",
            "media_type": "UNSUPPORTED",
            "stage": "validation",
            "reason": "Unsupported file extension '.txt'.",
            "error": {"Error": "UnsupportedMedia", "Cause": "Extension not allowed"},
        }

        with patch("src.router.handler.boto3", fake_boto3), self.assertLogs("router", level=logging.ERROR) as log_cm:
            res = router_handler(event, ctx)

        self.assertEqual(res["status"], "FAILED")
        self.assertEqual(res["metadata_key"], "metadata/e2e_invalid.error.json")
        s3_mock.put_object.assert_called_once()
        put_kwargs = s3_mock.put_object.call_args.kwargs
        self.assertEqual(put_kwargs["Bucket"], "face-blurring-media-24110162-2026")
        self.assertEqual(put_kwargs["Key"], "metadata/e2e_invalid.error.json")
        self.assertEqual(put_kwargs["ContentType"], "application/json")
        self.assertEqual(put_kwargs["ServerSideEncryption"], "AES256")

        stored = json.loads(put_kwargs["Body"].decode("utf-8"))
        self.assertEqual(stored["status"], "FAILED")
        self.assertEqual(stored["source_key"], "input/e2e_invalid.txt")
        self.assertEqual(stored["stage"], "validation")

        err_log = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(err_log["level"], "ERROR")
        self.assertEqual(err_log["event"], "pipeline_failure_recorded")
        self.assertEqual(err_log["metadata_key"], "metadata/e2e_invalid.error.json")

    def test_build_error_metadata_key_nested(self) -> None:
        self.assertEqual(
            build_error_metadata_key("input/sub/test_doc.pdf"),
            "metadata/sub/test_doc.error.json",
        )


class TestTriggerHandler(unittest.TestCase):
    """Tests for src/trigger/handler.py (S3 Event -> Step Functions)."""

    def test_s3_event_starts_execution_and_skips_markers_and_other_prefixes(self) -> None:
        sfn_mock = MagicMock()
        sfn_mock.start_execution.return_value = {
            "executionArn": "arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-test"
        }
        fake_boto3 = MagicMock()
        fake_boto3.client.return_value = sfn_mock

        s3_event = {
            "Records": [
                {
                    "eventTime": "2026-12-21T04:00:00Z",
                    "s3": {
                        "bucket": {"name": "face-blurring-media-24110162-2026"},
                        "object": {"key": "input/", "size": 0},
                    },
                },
                {
                    "eventTime": "2026-12-21T04:00:01Z",
                    "s3": {
                        "bucket": {"name": "face-blurring-media-24110162-2026"},
                        "object": {"key": "output/img_01.jpg", "size": 12345},
                    },
                },
                {
                    "eventTime": "2026-12-21T04:00:02Z",
                    "s3": {
                        "bucket": {"name": "face-blurring-media-24110162-2026"},
                        "object": {"key": "input/my+car%20plate.jpg", "size": 54321},
                    },
                },
            ]
        }

        arn = "arn:aws:states:us-east-1:981887418173:stateMachine:face-blurring-pipeline"
        with patch.dict(os.environ, {"STATE_MACHINE_ARN": arn}), patch(
            "src.trigger.handler.boto3", fake_boto3
        ), self.assertLogs("trigger", level=logging.INFO) as log_cm:
            res = trigger_handler(s3_event, SimpleNamespace(aws_request_id="req-trig-01"))

        self.assertEqual(res["statusCode"], 200)
        self.assertEqual(res["started_count"], 1)
        self.assertEqual(res["skipped_count"], 2)

        sfn_mock.start_execution.assert_called_once()
        call_kwargs = sfn_mock.start_execution.call_args.kwargs
        self.assertEqual(call_kwargs["stateMachineArn"], arn)
        self.assertLessEqual(len(call_kwargs["name"]), 80)
        self.assertRegex(call_kwargs["name"], r"^[A-Za-z0-9_-]+$")

        sfn_input = json.loads(call_kwargs["input"])
        self.assertEqual(sfn_input["bucket"], "face-blurring-media-24110162-2026")
        self.assertEqual(sfn_input["key"], "input/my car plate.jpg")
        self.assertEqual(sfn_input["object_size"], 54321)

        last_log = json.loads(log_cm.output[-1].split(":", 2)[-1])
        self.assertEqual(last_log["event"], "pipeline_triggered")
        self.assertEqual(last_log["source_key"], "input/my car plate.jpg")

    def test_build_execution_name_truncates_and_sanitizes(self) -> None:
        long_key = "input/" + ("ảnh xe hơi @#$% " * 10) + ".jpg"
        name = build_execution_name(long_key, suffix="abcd1234")
        self.assertLessEqual(len(name), 80)
        self.assertTrue(re.match(r"^[A-Za-z0-9_-]+$", name))
        self.assertTrue(name.endswith("-abcd1234"))

    def test_missing_state_machine_arn_raises(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                trigger_handler({"Records": []})


class TestApiViewerHandler(unittest.TestCase):
    """Tests for src/api_viewer/handler.py (GET /health, GET /items, POST /upload-url)."""

    def test_health_and_options_cors(self) -> None:
        with patch.dict(os.environ, {"BUCKET_NAME": "face-blurring-media-24110162-2026", "AWS_REGION": "us-east-1"}):
            resp = api_viewer_handler({"requestContext": {"http": {"method": "GET"}}, "rawPath": "/health"})
            self.assertEqual(resp["statusCode"], 200)
            self.assertEqual(resp["headers"]["Access-Control-Allow-Origin"], "*")
            body = json.loads(resp["body"])
            self.assertEqual(body["status"], "ok")
            self.assertEqual(body["bucket"], "face-blurring-media-24110162-2026")
            self.assertEqual(body["presigned_get_expiry_sec"], 900)
            self.assertEqual(body["presigned_put_expiry_sec"], 300)

            opt_resp = api_viewer_handler({"requestContext": {"http": {"method": "OPTIONS"}}, "rawPath": "/items"})
            self.assertEqual(opt_resp["statusCode"], 204)
            self.assertIn("POST", opt_resp["headers"]["Access-Control-Allow-Methods"])

    def test_list_items_generates_15min_presigned_urls_and_summary(self) -> None:
        img_meta = {
            "status": "SUCCEEDED",
            "processed_at_utc": "2026-12-21T03:10:00+00:00",
            "source_key": "input/img_09_plate_car.jpg",
            "output_key": "output/img_09_plate_car.jpg",
            "faces_detected": 0,
            "plates_detected": 1,
            "padding": 0.08,
            "blur_method": "gaussian",
            "metrics_ms": {"total_ms": 1500.0},
        }
        vid_meta = {
            "status": "SUCCEEDED",
            "processed_at_utc": "2026-12-21T03:15:00+00:00",
            "source_key": "input/vid_01_faces_conference.mp4",
            "output_key": "output/vid_01_faces_conference.mp4",
            "video_width": 1280,
            "video_height": 720,
            "sample_fps": 2.0,
            "total_frames": 120,
            "sampled_keyframes": 13,
            "rekognition_calls_saved_pct": 89.2,
            "max_faces_per_frame": 9,
            "max_plates_per_frame": 0,
            "padding": 0.15,
            "metrics_ms": {"total_ms": 31000.0},
        }
        err_meta = {
            "status": "FAILED",
            "failed_at_utc": "2026-12-21T03:20:00+00:00",
            "source_key": "input/e2e_invalid.txt",
            "media_type": "UNSUPPORTED",
            "reason": "Unsupported file extension '.txt'.",
        }
        store = {
            "metadata/img_09_plate_car.json": json.dumps(img_meta).encode("utf-8"),
            "metadata/vid_01_faces_conference.json": json.dumps(vid_meta).encode("utf-8"),
            "metadata/e2e_invalid.error.json": json.dumps(err_meta).encode("utf-8"),
        }

        s3_mock = MagicMock()
        s3_mock.list_objects_v2.return_value = {
            "IsTruncated": False,
            "Contents": [
                {"Key": k, "LastModified": datetime(2026, 12, 21, 3, 0, tzinfo=timezone.utc)} for k in store
            ],
        }
        s3_mock.get_object.side_effect = lambda Bucket, Key: {"Body": io.BytesIO(store[Key])}
        s3_mock.generate_presigned_url.side_effect = (
            lambda op, Params, ExpiresIn: f"https://presigned.local/{op}/{Params['Key']}?exp={ExpiresIn}"
        )

        fake_boto3 = MagicMock()
        fake_boto3.client.return_value = s3_mock

        with patch.dict(os.environ, {"BUCKET_NAME": "face-blurring-media-24110162-2026"}), patch(
            "src.api_viewer.handler.boto3", fake_boto3
        ), self.assertLogs("api_viewer", level=logging.INFO):
            resp = api_viewer_handler({"requestContext": {"http": {"method": "GET"}}, "rawPath": "/items"})

        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(body["presigned_expiry_sec"], 900)
        self.assertEqual(body["summary"]["total_items"], 3)
        self.assertEqual(body["summary"]["succeeded_count"], 2)
        self.assertEqual(body["summary"]["failed_count"], 1)
        self.assertEqual(body["summary"]["image_count"], 1)
        self.assertEqual(body["summary"]["video_count"], 1)
        self.assertEqual(body["summary"]["total_faces_detected"], 9)
        self.assertEqual(body["summary"]["total_plates_detected"], 1)
        self.assertEqual(body["summary"]["avg_image_latency_ms"], 1500.0)
        self.assertEqual(body["summary"]["avg_video_latency_ms"], 31000.0)

        # Sorted newest first: error (03:20) -> video (03:15) -> image (03:10)
        self.assertEqual([i["name"] for i in body["items"]], [
            "e2e_invalid.txt",
            "vid_01_faces_conference.mp4",
            "img_09_plate_car.jpg",
        ])

        # Verify Presigned URLs (15 min = 900s) and no output_url on FAILED item
        err_item, vid_item, img_item = body["items"]
        self.assertIsNone(err_item["output_url"])
        self.assertIn("exp=900", img_item["source_url"])
        self.assertIn("exp=900", img_item["output_url"])
        self.assertIn("output/vid_01_faces_conference.mp4", vid_item["output_url"])

    def test_upload_url_valid_sanitizes_and_generates_5min_put_url(self) -> None:
        s3_mock = MagicMock()
        s3_mock.generate_presigned_url.return_value = "https://s3.presigned.put/input/my_photo_1.jpg?exp=300"
        fake_boto3 = MagicMock()
        fake_boto3.client.return_value = s3_mock

        event = {
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": "/upload-url",
            "body": json.dumps({"filename": "../../my photo (1).JPG", "content_type": "image/jpeg"}),
        }
        with patch.dict(os.environ, {"BUCKET_NAME": "face-blurring-media-24110162-2026"}), patch(
            "src.api_viewer.handler.boto3", fake_boto3
        ), self.assertLogs("api_viewer", level=logging.INFO):
            resp = api_viewer_handler(event)

        self.assertEqual(resp["statusCode"], 200)
        body = json.loads(resp["body"])
        self.assertEqual(body["key"], "input/my_photo_1.jpg")
        self.assertEqual(body["media_type"], "IMAGE")
        self.assertEqual(body["expires_in_sec"], 300)
        self.assertEqual(body["expected_metadata_key"], "metadata/my_photo_1.json")
        s3_mock.generate_presigned_url.assert_called_once_with(
            "put_object",
            Params={
                "Bucket": "face-blurring-media-24110162-2026",
                "Key": "input/my_photo_1.jpg",
                "ContentType": "image/jpeg",
            },
            ExpiresIn=300,
        )

    def test_upload_url_rejects_disallowed_extensions(self) -> None:
        s3_mock = MagicMock()
        fake_boto3 = MagicMock()
        fake_boto3.client.return_value = s3_mock

        for bad_name in ("malware.exe", "notes.txt", "payload.html", "noext"):
            event = {
                "requestContext": {"http": {"method": "POST"}},
                "rawPath": "/upload-url",
                "body": json.dumps({"filename": bad_name}),
            }
            with patch.dict(os.environ, {"BUCKET_NAME": "b"}), patch(
                "src.api_viewer.handler.boto3", fake_boto3
            ), self.assertLogs("api_viewer", level=logging.WARNING):
                resp = api_viewer_handler(event)
            self.assertEqual(resp["statusCode"], 400, f"Should reject {bad_name}")
            self.assertIn("Access-Control-Allow-Origin", resp["headers"])

        s3_mock.generate_presigned_url.assert_not_called()

    def test_sanitize_filename_and_api_gateway_stage_routing(self) -> None:
        name, mtype, ct = sanitize_upload_filename("C:\\Users\\Demo\\clip 02.MP4")
        self.assertEqual(name, "clip_02.mp4")
        self.assertEqual(mtype, "VIDEO")
        self.assertEqual(ct, "video/mp4")

        # API Gateway REST/HTTP API with stage prefix `/prod/health`
        with patch.dict(os.environ, {"BUCKET_NAME": "b"}):
            resp = api_viewer_handler({"httpMethod": "GET", "path": "/prod/health", "requestContext": {"stage": "prod"}})
            self.assertEqual(resp["statusCode"], 200)

            not_found = api_viewer_handler({"httpMethod": "GET", "path": "/does-not-exist"})
            self.assertEqual(not_found["statusCode"], 404)


if __name__ == "__main__":
    unittest.main()
