# Automatic Face & License Plate Blurring Pipeline on AWS

> **Môn học:** Điện toán Đám mây – Đợt 2, HK1 2026–2027  
> **GVHD:** Huỳnh Xuân Phụng  
> **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (Nhóm 1 sinh viên)  
> **Phạm vi:** Phase 1 (4 tuần) – Hệ thống Serverless tự động nhận diện và làm mờ khuôn mặt, biển số xe trong ảnh/video trên AWS Academy Learner Lab.

---

## 1. Kiến trúc hệ thống (Serverless-First End-to-End)

![AWS Architecture Diagram](./architecture/diagram.png)

- **Lưu trữ (`MediaBucket`):** Amazon S3 (`face-blurring-media-24110162-2026`: `input/`, `output/`, `metadata/`, `temp/`, `artifacts/`), bật **Block Public Access = ON** (Direct S3 URL trả HTTP `403`), mã hóa SSE-S3 (`AES256`), CORS cho Presigned URL, Lifecycle dọn `temp/` sau 1 ngày và S3 Event Notification (`prefix: input/`).
- **Điều phối tự động (Tuần 3):** `face-blurring-trigger` nhận S3 Event → khởi chạy **AWS Step Functions (`face-blurring-pipeline`, `STANDARD`, `LabRole`)** → `face-blurring-router` kiểm tra dung lượng (ảnh ≤ 15 MB, video ≤ 50 MB) và phân loại `IMAGE`/`VIDEO`/`UNSUPPORTED` → `Choice` rẽ nhánh với `Retry` (exponential backoff) & `Catch` → `RecordFailure` (ghi `metadata/<stem>.error.json` + log `ERROR`).
- **Xử lý Ảnh (`face-blurring-image-processor`):** AWS Lambda (`python3.12`, `1024 MB`, `60s`, gắn **Pillow Layer** Linux x86_64) gọi Amazon Rekognition (`DetectFaces`, `DetectLabels`, `DetectText`) + bộ lọc biển số thông minh + làm mờ Pillow (**padding 8%**), xuất ảnh vào `output/`, JSON vào `metadata/` và ghi structured JSON log.
- **Xử lý Video (`face-blurring-video-processor`):** AWS Lambda (`python3.12`, `2048 MB` RAM, `2048 MB` `/tmp`, `300s`, gắn **Pillow Layer + FFmpeg static Layer**) tách/ghép frame bằng FFmpeg, lấy mẫu **2.0 fps** gọi Rekognition (**tiết kiệm 89.2% lượt gọi API**), áp dụng bounding box với **padding 15%** bù chuyển động và xuất MP4 H.264 giữ nguyên audio.
- **Presigned URL API & Giao diện Before/After (Tuần 3):** `face-blurring-api-viewer` (Lambda Function URL + CORS: `GET /health`, `GET /items` Presigned GET 15 phút, `POST /upload-url` Presigned PUT 5 phút) kết nối trực tiếp với trang web tĩnh **`web/index.html`** (thanh trượt **Before / After Slider** cho ảnh, trình phát **Video song song đồng bộ**, form upload trực tiếp tự kích hoạt Step Functions).
- **Giám sát (Tuần 3):** 5 CloudWatch Log Groups (`RetentionInDays: 14`), **CloudWatch Dashboard `face-blurring-operations`** (4 widgets) và **2 CloudWatch Alarms** (`face-blurring-image-processor-errors`, `face-blurring-sfn-executions-failed`).
- **Tự động hóa (IaC):** **AWS CloudFormation** (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`), tương thích 100% với chính sách SCP của AWS Learner Lab, chỉ dùng `LabRole` có sẵn và gắn đủ tags `Project`/`Owner`.

Chi tiết ràng buộc xem tại [constraints.md](./constraints.md) và kế hoạch 4 tuần tại [plan.md](./plan.md).

---

## 2. Cấu trúc thư mục
```text
.
├── architecture/       # Sơ đồ kiến trúc (.drawio, .png)
├── docs/
│   ├── worklog/        # Nhật ký công việc hàng tuần (week1.md, week2.md, week3.md)
│   ├── week1_report.md # Báo cáo tổng hợp Tuần 1
│   ├── week2_report.md # Báo cáo tổng hợp Tuần 2 (18 ảnh, 2 video, CloudWatch logs)
│   ├── week3_report.md # Báo cáo tổng hợp Tuần 3 (Step Functions E2E, Web UI, Multi-Scale, CloudWatch)
│   ├── week1_tech_notes.md
│   └── ai_usage.md     # Khai báo minh bạch phần có AI hỗ trợ
├── evidence/
│   ├── week1/          # 5 ảnh minh chứng AWS Console Tuần 1
│   ├── week2/          # 6 ảnh Console, 6 ảnh Before/After, JSON kết quả & CloudWatch logs
│   └── week3/          # 7 ảnh Console/Web UI/Chi phí, ảnh Multi-Scale, JSON E2E/Multi-Scale & CloudWatch logs
├── iac/                # AWS CloudFormation template.yaml (20 resources, 21 outputs) + deploy.ps1 / destroy.ps1
├── scripts/            # build_week2_artifacts.py, run_week2_*, run_week3_e2e_test.py, run_week3_multiscale_experiment.py
├── src/
│   ├── trigger/        # handler.py (S3 Event input/ -> Step Functions StartExecution)
│   ├── router/         # handler.py (Validate/Route + RecordFailure cho Step Functions Catch)
│   ├── image_processor/# blur_utils.py + handler.py (Rekognition + Pillow, padding 8%)
│   ├── video_processor/# handler.py (FFmpeg + 2 fps Rekognition sampling, padding 15%)
│   └── api_viewer/     # handler.py (GET /health, GET /items Presigned GET 15m, POST /upload-url Presigned PUT 5m)
├── tests/              # Unit tests với mock boto3 (29/29 PASS)
├── test_data/          # 18 ảnh + 2 video public hợp pháp kèm DATA_SOURCES.md
└── web/                # index.html — Giao diện Before/After Slider, Video Sync Player & Direct Upload
```

---

## 3. Hướng dẫn build, test & triển khai (IaC – AWS CloudFormation)

### Yêu cầu cài đặt
- Python 3.10+ (`pillow`, `pytest`, `boto3`, `opencv-python`)
- AWS CLI v2

### Các lệnh chính
```powershell
# 1. Chạy toàn bộ unit tests offline (29/29 PASS)
pytest -v

# 2. Build 2 Lambda Layers (Pillow + FFmpeg) + 5 code zips & triển khai full stack lên AWS Learner Lab
.\iac\deploy.ps1

# 3. Kiểm thử End-to-End tự động qua S3 upload -> Step Functions (Ảnh, Video, Catch, Presigned URL)
python scripts/run_week3_e2e_test.py

# 4. Chạy thí nghiệm Multi-Scale / Tiled Detection cho đối tượng nhỏ (< 80 px)
python scripts/run_week3_multiscale_experiment.py

# 5. Mở giao diện so sánh Before/After (truyền ApiViewerUrl từ CloudFormation Output)
#    web/index.html?api=https://<your-function-url>.lambda-url.us-east-1.on.aws

# 6. Dọn dẹp toàn bộ tài nguyên khi kết thúc đợt
.\iac\destroy.ps1
```

---

## 4. Tiến độ thực hiện
- [x] **Tuần 1 (Đã duyệt):** Nghiên cứu dịch vụ, vẽ sơ đồ kiến trúc, kết nối AWS Learner Lab (`Account 981887418173`, `us-east-1`, `LabRole`), triển khai S3 Foundation bằng CloudFormation + tags, thu thập 18 ảnh & 2 video public hợp pháp, chụp 5 ảnh minh chứng Console.
- [x] **Tuần 2 (Đã duyệt):** Đóng gói Pillow Layer + FFmpeg Layer, triển khai `face-blurring-image-processor` & `face-blurring-video-processor`; pass 15/15 unit tests; chạy thật 18/18 ảnh (`30` mặt, `5` biển số, `3/3 edge_no_target = 0`, `avg = 1.58s`) và 2/2 video (`-89.2%` API calls); xuất đầy đủ ảnh Before/After & CloudWatch structured logs.
- [x] **Tuần 3:** Triển khai trọn bộ AWS Step Functions (`trigger`, `router`, `Choice`, `Retry`/`Catch`, `RecordFailure`), `api_viewer` Presigned URL API + giao diện **`web/index.html`** (Before/After Slider & Video Sync), CloudWatch Dashboard (`face-blurring-operations`) + 2 Alarms; pass 29/29 unit tests & 4/4 ca E2E tự động (Presigned GET `200` vs Direct S3 `403`); hoàn thành thí nghiệm **Multi-Scale / Tiled Detection** (`img_13`–`15`, đối chứng `img_16` = 0 FP, `img_09` bắt thêm biển số nền xa `16 AP`); chốt chi phí cuối phiên `$0.31` / `$50`.
- [ ] **Tuần 4:** Benchmark RAM Lambda (`512/1024/2048 MB`), hoàn thiện báo cáo tổng kết cuối kỳ, quay video demo ≤ 10 phút và dọn sạch tài nguyên cuối đợt.
