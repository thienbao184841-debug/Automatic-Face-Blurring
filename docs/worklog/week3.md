# Worklog Tuần 3

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (`24110162@student.hcmute.edu.vn`)
- **Vai trò:** Quản lý dự án, định hướng kiến trúc tích hợp Step Functions / Presigned URL / CloudWatch, thiết kế & kiểm duyệt thí nghiệm Multi-Scale, quản lý AWS Learner Lab & GitHub (Solo)
- **Tuần thực hiện:** Tuần 3 (21/12/2026 – 22/12/2026)
- **Tổng số giờ thực tế:** **11.5 giờ** *(Đạt yêu cầu ≥ 8 giờ/tuần)*

---

## Nhật ký công việc chi tiết

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (Commit / File / Ảnh) | Số giờ |
| :--- | :--- | :--- | :-: |
| 21/12/2026 | Tiếp nhận nhận xét Tuần 2 của GVHD (3 hạng mục bắt buộc); viết 3 Lambda mới (`src/router/handler.py`, `src/trigger/handler.py`, `src/api_viewer/handler.py`), xây dựng giao diện `web/index.html` (Before/After Slider + Video Sync + Presigned PUT upload) và viết 14 unit tests mock `boto3` (**29/29 PASS**) | Commit [`693b9c9`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/693b9c9), `tests/test_week3_components.py` | 2.5h |
| 21/12/2026 | Mở rộng `scripts/build_week2_artifacts.py` đóng gói đủ 7 artifacts; cập nhật CloudFormation `iac/template.yaml` & `iac/deploy.ps1` thêm S3 CORS, S3 Event Notification (`prefix: input/`, 0 circular dependency), Step Functions (`STANDARD`, `LabRole`, `Choice`, `Retry`/`Catch`), Lambda Function URL, CloudWatch Dashboard (4 widgets) & 2 Alarms; validate YAML/ASL/DAG offline | Commit [`85132ea`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/85132ea), `iac/template.yaml` | 2.0h |
| 21/12/2026 | Khởi động phiên AWS Learner Lab (`Account: 981887418173`, `us-east-1`), deploy stack `face-blurring-phase1`; phát hiện & xử lý chính sách AWS mới yêu cầu `InvokedViaFunctionUrl: true` cho Lambda Function URL; viết và chạy `scripts/run_week3_e2e_test.py` pass **4/4 ca tự động** (Image `SUCCEEDED`, Video `SUCCEEDED`, Invalid `.txt` qua `RecordFailure`/`FAILED`, Presigned GET `200` vs Direct S3 `403`, Presigned PUT `200`); kiểm thử sống `web/index.html` trên Chrome | Commit [`7de87fe`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7de87fe), `evidence/week3/e2e_stepfunctions_results.json` | 2.0h |
| 22/12/2026 | Thiết kế và chạy thí nghiệm mở rộng **Multi-Scale / Tiled Detection** (`scripts/run_week3_multiscale_experiment.py`) trên AWS Rekognition so sánh Config A (Baseline), Config B (Tiled 2×2, Overlap 20% + NMS) và Config C (Tiled 2×2 + 2× Lanczos + NMS) trên `img_13`–`img_15`, đối chứng `img_16` (`0` FP) và nhóm xác thực `< 80 px` (`img_09`: bắt thêm biển số nền xa `16 AP`, `1 → 2` biển số); xuất JSON số liệu & ảnh ghép so sánh | Commit [`949b67f`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/949b67f), `evidence/week3/multiscale_experiment_results.json`, `multiscale_img13_15_comparison.jpg` | 2.0h |
| 22/12/2026 | Chụp trọn bộ **7 ảnh minh chứng** AWS Console (Stack, Step Functions Graph & Executions, CloudWatch Dashboard & Alarms, **Chi phí cuối phiên Lab `$0.31`**) và Web UI Before/After Slider; trích xuất 23 CloudWatch structured logs Tuần 3 | Commit [`c7ef3ff`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c7ef3ff), `evidence/week3/` | 1.5h |
| 22/12/2026 | Tổng hợp báo cáo Markdown `docs/week3_report.md`, `docs/worklog/week3.md`, cập nhật `docs/ai_usage.md` & `README.md`, đóng gói `24110162_TranThienBao_Tuan3.zip` (< 5 MB) và nộp bài Tuần 3 | `docs/week3_report.md`, `24110162_TranThienBao_Tuan3.zip` | 1.5h |

---

## Khó khăn & Hướng xử lý trong Tuần 3
1. **Nguy cơ Circular Dependency khi gắn S3 Event Notification vào `MediaBucket` trong CloudFormation:** Nếu các Lambda tham chiếu `!Ref MediaBucket` đồng thời `MediaBucket` trỏ sang `!GetAtt TriggerFunction.Arn` sẽ gây lỗi vòng lặp. → **Khắc phục:** Dùng tên bucket xác định `!Sub "face-blurring-media-${BucketSuffix}"` cho các Lambda/Layer và literal `SourceArn` cho `TriggerS3InvokePermission`, kết hợp `!Select [0, [!GetAtt TriggerFunction.Arn, !Ref TriggerS3InvokePermission]]` trong nhánh điều kiện `!If [DeployOrchestration, ...]`.
2. **Lỗi HTTP 403 trên AWS Lambda Function URL (`AuthType: NONE`):** Theo cập nhật bảo mật mới của AWS, public Function URL đòi hỏi cấp đồng thời cả `lambda:InvokeFunctionUrl` lẫn `lambda:InvokeFunction` có điều kiện `InvokedViaFunctionUrl: true`. → **Khắc phục:** Bổ sung `ApiViewerInvokeViaUrlPermission` trong `iac/template.yaml` (commit `7de87fe`) và tắt header CORS trùng trong Lambda (`INCLUDE_CORS_HEADERS=false`).
3. **Phân tích giới hạn quang học ở `img_13`–`img_15` khi chạy Multi-Scale:** Thử nghiệm thực tế chỉ ra đối tượng ở xa trên `img_13`–`img_15` nhỏ dưới `15 px` (dưới ngưỡng phân giải quang học) nên Tiling không tự tạo thêm chi tiết; mở rộng xác thực thêm trên ảnh thật `img_09_plate_car.jpg` giúp chứng minh định lượng vùng hiệu quả thực sự của **Config B (Tiled 2×2 + NMS)** ở dải `20–80 px` (tăng biển số phát hiện `1 → 2`, bắt được biển nền xa `16 AP`) đồng thời chỉ rõ trade-off `4×` chi phí API.

## Kế hoạch Tuần 4
- Benchmark RAM Lambda (`512 MB` / `1024 MB` / `2048 MB`) về thời gian xử lý & chi phí.
- Viết báo cáo tổng kết cuối kỳ (`docs/final_report.md`), quay video demo thực tế ≤ 10 phút.
- Chạy `.\iac\destroy.ps1` dọn dẹp tài nguyên và chốt báo cáo chi phí cuối đợt.
