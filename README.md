# Automatic Face & License Plate Blurring Pipeline on AWS

> **Môn học:** Điện toán Đám mây – Đợt 2, HK1 2026–2027 (HCMUTE)  
> **GVHD:** Huỳnh Xuân Phụng  
> **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (Nhóm 1 sinh viên – Solo)  
> **Phạm vi:** Phase 1 (4 tuần — **Hoàn thành 100%**) – Hệ thống Serverless tự động nhận diện và làm mờ khuôn mặt, biển số xe trong ảnh/video trên AWS Academy Learner Lab.  
> **Tài liệu chính:** [Báo cáo Tổng kết Cuối kỳ (`docs/final_report.md`)](./docs/final_report.md) • [Video Demo Thực tế `06:30` Full HD](https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing) • [Tài liệu Ôn thi Vấn đáp (`docs/defense_qa.md`)](./docs/defense_qa.md)

---

## 1. Kiến trúc hệ thống (Serverless-First End-to-End)

![AWS Architecture Diagram](./architecture/diagram.png)

- **Lưu trữ (`MediaBucket`):** Amazon S3 (`face-blurring-media-24110162-2026`: `input/`, `output/`, `metadata/`, `temp/`, `artifacts/`), bật **Block Public Access = ON** (Direct S3 URL trả HTTP `403`), mã hóa SSE-S3 (`AES256`), CORS cho Presigned URL, Lifecycle dọn `temp/` sau 1 ngày và S3 Event Notification (`prefix: input/`).
- **Điều phối tự động:** `face-blurring-trigger` nhận S3 Event → khởi chạy **AWS Step Functions (`face-blurring-pipeline`, `STANDARD`, `LabRole`)** → `face-blurring-router` kiểm tra dung lượng (ảnh `≤ 15 MB`, video `≤ 50 MB`) và phân loại `IMAGE`/`VIDEO`/`UNSUPPORTED` → `Choice` rẽ nhánh với `Retry` (exponential backoff) & `Catch` → `RecordFailure` (ghi `metadata/<stem>.error.json` + log `ERROR`).
- **Xử lý Ảnh (`face-blurring-image-processor`):** AWS Lambda (`python3.12`, `1024 MB`, `60s`, gắn **Pillow Layer** Linux x86_64) gọi Amazon Rekognition (`DetectFaces`, `DetectLabels`, `DetectText`) + bộ lọc biển số thông minh + làm mờ Pillow (**padding 8%**), xuất ảnh vào `output/`, JSON vào `metadata/` và ghi structured JSON log.
- **Xử lý Video (`face-blurring-video-processor`):** AWS Lambda (`python3.12`, `2048 MB` RAM, `2048 MB` `/tmp`, `300s`, gắn **Pillow Layer + FFmpeg static Layer**) tách/ghép frame bằng FFmpeg, lấy mẫu **2.0 fps** gọi Rekognition (**tiết kiệm 89.2% lượt gọi API**), áp dụng bounding box với **padding 15%** bù chuyển động và xuất MP4 H.264 giữ nguyên audio.
- **Presigned URL API & Giao diện Before/After:** `face-blurring-api-viewer` (Lambda Function URL + `InvokedViaFunctionUrl` + CORS: `GET /health`, `GET /items` Presigned GET 15 phút, `POST /upload-url` Presigned PUT 5 phút) kết nối trực tiếp với trang web tĩnh **`web/index.html`** (thanh trượt **Before / After Slider** cho ảnh, trình phát **Video song song đồng bộ `H.264`**, form upload trực tiếp tự kích hoạt Step Functions).
- **Giám sát:** 5 CloudWatch Log Groups (`RetentionInDays: 14`), **CloudWatch Dashboard `face-blurring-operations`** (4 widgets) và **2 CloudWatch Alarms** (`face-blurring-image-processor-errors`, `face-blurring-sfn-executions-failed`).
- **Tự động hóa (IaC):** **AWS CloudFormation** (`iac/template.yaml` – **21 Resources, 21 Outputs**, `deploy.ps1`, `destroy.ps1`), tương thích 100% với chính sách SCP của AWS Learner Lab, chỉ dùng `LabRole` có sẵn và gắn đủ tags `Project`/`Owner`.

Chi tiết ràng buộc xem tại [constraints.md](./constraints.md) và kế hoạch 4 tuần tại [plan.md](./plan.md).

---

## 2. Kết quả kiểm thử & Thực nghiệm định lượng nổi bật (Live AWS `us-east-1`)

- **Unit Tests offline (`pytest -v`):** **`29 / 29 PASS`** (`15` image processor + `14` trigger/router/api_viewer).
- **Batch 18 ảnh công khai:** **`18 / 18 SUCCEEDED`**, `30` khuôn mặt, `5` biển số (`35` vùng mờ), **`3/3` ảnh `edge_no_target` = `0`** (0% False Positive), độ trễ `avg = 1579.42 ms`, `p95 = 1908.72 ms`.
- **Video 2 clip (`720p`, `20 fps`, `6 s`):** **`2 / 2 SUCCEEDED`** (`vid_01`: `31.38 s`, max `9` mặt; `vid_02`: `22.99 s`, max `2` biển số), tiết kiệm **`89.2%`** API Rekognition nhờ keyframe sampling `2.0 fps`.
- **Step Functions E2E & Bảo mật:** **`4 / 4` ca tự động PASS** (Image `4996.0 ms`, Video `28569.0 ms`, Invalid `.txt` qua `Catch/RecordFailure` `690.0 ms`, Presigned PUT `1907.0 ms`); **Presigned GET `200` vs Direct S3 URL `403 AccessDenied`**.
- **Thí nghiệm Multi-Scale (`< 80 px`):** Chứng minh giới hạn quang học `< 15 px` trên `img_13`–`15` (`0` FP biển báo/logo, `img_16 = 0`); trên `img_09`, **Config B (Tiled 2×2 Overlap 20% + NMS)** phát hiện thêm biển số nền xa `16 AP` (`1 → 2` biển số, `+100%` plate recall) với đánh đổi `4×` chi phí API (`$12.00` vs `$3.00`/1k ảnh).
- **Benchmark 3 mức RAM Lambda (`face-blurring-image-processor`):**

| Mức RAM | Cold Total (ms) | Warm Avg (ms) | Avg Rekognition (ms) | Avg Blur (ms) | Peak RAM | Lambda Cost / 10k ảnh | Tổng (Lambda + Rek) / 10k ảnh |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`512 MB`** *(tối ưu chi phí)* | `2896.39` | `1871.71` | `1554.17` | `174.03` | `122 MB` (`23.8%`) | **`$0.1580`** | **`$30.1580`** |
| **`1024 MB`** *(cân bằng mặc định)* | `2393.14` | **`1643.57`** | `1363.15` | `145.53` | `122 MB` (`11.9%`) | `$0.2760` | `$30.2760` |
| **`2048 MB`** | **`2294.04`** | `1647.95` | `1441.57` | **`85.52`** | `122 MB` (`6.0%`) | `$0.5514` | `$30.5514` |

- **Chi phí cuối khóa & Dọn dẹp:** Đã quay xong [Video Demo `06:30` Full HD](https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing), chạy `.\iac\destroy.ps1` xóa sạch **100%** tài nguyên AWS (`DELETE_COMPLETE`, kiểm chứng `evidence/week4/cleanup_verification.json` = `0` tài nguyên tồn đọng), chốt **Chi phí cuối khóa: `$1.59` / `$50.00` (`3.18%`)**.

---

## 3. Cấu trúc thư mục
```text
.
├── architecture/       # Sơ đồ kiến trúc End-to-End (.drawio, .png – 21 Resources, 21 Outputs)
├── docs/
│   ├── worklog/        # Nhật ký công việc 4 tuần (week1.md .. week4.md — tổng 43.5 giờ)
│   ├── final_report.md # Báo cáo Tổng kết Cuối kỳ Phase 1 (8 chương)
│   ├── defense_qa.md   # 12 câu hỏi & đáp án ôn thi vấn đáp (12/01/2027)
│   ├── demo_script.md  # Kịch bản & thông tin kiểm chứng Video Demo (06:30)
│   ├── week1_report.md .. week4_report.md
│   ├── week1_tech_notes.md
│   └── ai_usage.md     # Khai báo minh bạch phần có AI hỗ trợ (đủ 4 tuần)
├── evidence/
│   ├── week1/          # 5 ảnh minh chứng AWS Console Tuần 1
│   ├── week2/          # 6 ảnh Console, 6 ảnh Before/After, JSON kết quả & CloudWatch logs
│   ├── week3/          # 7 ảnh Console/Web UI/Chi phí, ảnh Multi-Scale, JSON E2E/Multi-Scale & CloudWatch logs
│   └── week4/          # 4 ảnh Console (RAM Metrics, Destroy, Cleanup, Final Cost $1.59), biểu đồ RAM & JSONs
├── iac/                # AWS CloudFormation template.yaml (21 resources, 21 outputs) + deploy.ps1 / destroy.ps1
├── scripts/            # build_week2_artifacts.py, run_week2_*, run_week3_*, run_week4_ram_benchmark.py, render_architecture.py
├── src/
│   ├── trigger/        # handler.py (S3 Event input/ -> Step Functions StartExecution)
│   ├── router/         # handler.py (Validate/Route + RecordFailure cho Step Functions Catch)
│   ├── image_processor/# blur_utils.py + handler.py (Rekognition + Pillow, padding 8%)
│   ├── video_processor/# handler.py (FFmpeg + 2 fps Rekognition sampling, padding 15%)
│   └── api_viewer/     # handler.py (GET /health, GET /items Presigned GET 15m, POST /upload-url Presigned PUT 5m)
├── tests/              # Unit tests với mock boto3 (29/29 PASS)
├── test_data/          # 18 ảnh + 2 video public hợp pháp (H.264) kèm DATA_SOURCES.md
└── web/                # index.html — Giao diện Before/After Slider, Video Sync Player & Direct Upload
```

---

## 4. Hướng dẫn build, test, triển khai & dọn dẹp (IaC – AWS CloudFormation)

### Yêu cầu cài đặt
- Python 3.10+ (`pillow`, `pytest`, `boto3`, `opencv-python`, `matplotlib`)
- AWS CLI v2

### Các lệnh chính
```powershell
# 1. Chạy toàn bộ unit tests offline (29/29 PASS)
pytest -v

# 2. Build 2 Lambda Layers (Pillow + FFmpeg) + 5 code zips & triển khai full stack lên AWS Learner Lab
.\iac\deploy.ps1

# 3. Kiểm thử End-to-End tự động qua S3 upload -> Step Functions (Ảnh, Video, Catch, Presigned URL)
python scripts/run_week3_e2e_test.py

# 4. Chạy thí nghiệm Multi-Scale / Tiled Detection (< 80 px) & Benchmark 3 mức RAM Lambda
python scripts/run_week3_multiscale_experiment.py
python scripts/run_week4_ram_benchmark.py

# 5. Mở giao diện so sánh Before/After (truyền ApiViewerUrl từ CloudFormation Output)
#    web/index.html?api=https://<your-function-url>.lambda-url.us-east-1.on.aws

# 6. Dọn dẹp sạch 100% tài nguyên (S3 bucket + CloudFormation stack) sau khi hoàn tất demo
.\iac\destroy.ps1
```

---

## 5. Tiến độ thực hiện (4 / 4 Tuần – Hoàn thành 100%)
- [x] **Tuần 1 (Đã duyệt – 9.5h):** Nghiên cứu dịch vụ, vẽ sơ đồ kiến trúc, kết nối AWS Learner Lab (`Account 981887418173`, `us-east-1`, `LabRole`), triển khai S3 Foundation bằng CloudFormation + tags, thu thập 18 ảnh & 2 video public hợp pháp, chụp 5 ảnh minh chứng Console.
- [x] **Tuần 2 (Đã duyệt – 11.5h):** Đóng gói Pillow Layer + FFmpeg Layer, triển khai `face-blurring-image-processor` & `face-blurring-video-processor`; pass 15/15 unit tests; chạy thật 18/18 ảnh (`30` mặt, `5` biển số, `3/3 edge_no_target = 0`, `avg = 1579.42 ms`) và 2/2 video (`-89.2%` API calls); xuất đầy đủ ảnh Before/After & CloudWatch structured logs.
- [x] **Tuần 3 (Đã duyệt – 11.5h):** Triển khai trọn bộ AWS Step Functions (`trigger`, `router`, `Choice`, `Retry`/`Catch`, `RecordFailure`), `api_viewer` Presigned URL API + giao diện **`web/index.html`**, CloudWatch Dashboard + 2 Alarms; pass 29/29 unit tests & 4/4 ca E2E tự động (Presigned GET `200` vs Direct S3 `403`); hoàn thành thí nghiệm **Multi-Scale / Tiled Detection**; chi phí phiên `$0.31`.
- [x] **Tuần 4 (Hoàn thành – 11.0h):** Benchmark 3 mức RAM Lambda (`512/1024/2048 MB`, Peak `122 MB`), cập nhật sơ đồ `21 Resources`, quay **Video Demo sống `06:30` Full HD**, chạy `.\iac\destroy.ps1` xóa sạch 100% tài nguyên (`DELETE_COMPLETE`, **Chi phí cuối khóa `$1.59` / `$50.00`**), hoàn thiện **`docs/final_report.md`** (8 chương) & **`docs/defense_qa.md`** (12 câu hỏi vấn đáp).
