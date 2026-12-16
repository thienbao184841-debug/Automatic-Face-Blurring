# Automatic Face & License Plate Blurring Pipeline on AWS

> **Môn học:** Điện toán Đám mây – Đợt 2, HK1 2026–2027  
> **GVHD:** Huỳnh Xuân Phụng  
> **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (Nhóm 1 sinh viên)  
> **Phạm vi:** Phase 1 (4 tuần) – Hệ thống tự động nhận diện và làm mờ khuôn mặt, biển số xe trong ảnh/video trên AWS Academy Learner Lab.

---

## 1. Kiến trúc hệ thống (Serverless-First)

![AWS Architecture Diagram](./architecture/diagram.png)

- **Lưu trữ:** Amazon S3 (`face-blurring-media-24110162-2026`: `input/`, `output/`, `metadata/`, `temp/`, `artifacts/`), bật Block Public Access, mã hóa SSE-S3 (`AES256`) và Lifecycle tự động dọn `temp/` sau 1 ngày.
- **Xử lý Ảnh (`face-blurring-image-processor`):** AWS Lambda (`python3.12`, `1024 MB`, `60s`, gắn **Pillow Layer** Linux x86_64) gọi Amazon Rekognition (`DetectFaces`, `DetectLabels`, `DetectText`) + bộ lọc biển số thông minh + làm mờ Pillow (**padding 8%**), xuất ảnh vào `output/`, JSON vào `metadata/` và ghi structured JSON log.
- **Xử lý Video (`face-blurring-video-processor`):** AWS Lambda (`python3.12`, `2048 MB` RAM, `2048 MB` `/tmp`, `300s`, gắn **Pillow Layer + FFmpeg static Layer**) tách/ghép frame bằng FFmpeg, lấy mẫu **2.0 fps** gọi Rekognition (**tiết kiệm 89.2% lượt gọi API**), áp dụng bounding box với **padding 15%** bù chuyển động và xuất MP4 H.264 giữ nguyên audio.
- **Điều phối & So sánh Before/After (Tuần 3):** AWS Step Functions (`Choice` Ảnh/Video + `Retry`/`Catch`) + giao diện web tĩnh đọc ảnh/video an toàn qua **S3 Presigned URL**.
- **Giám sát:** Amazon CloudWatch Structured JSON Logs (`RetentionInDays: 14`), Dashboard & Alarm (Tuần 3).
- **Tự động hóa (IaC):** **AWS CloudFormation** (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`), tương thích 100% với chính sách SCP của AWS Learner Lab, chỉ sử dụng `LabRole` có sẵn và tự động gắn tags `Project`/`Owner`.

Chi tiết ràng buộc xem tại [constraints.md](./constraints.md) và kế hoạch 4 tuần tại [plan.md](./plan.md).

---

## 2. Cấu trúc thư mục
```text
.
├── architecture/       # Sơ đồ kiến trúc (.drawio, .png)
├── docs/
│   ├── worklog/        # Nhật ký công việc hàng tuần (week1.md, week2.md, ...)
│   ├── week1_report.md # Báo cáo tổng hợp Tuần 1
│   ├── week2_report.md # Báo cáo tổng hợp Tuần 2 (bảng 18 ảnh, 2 video, CloudWatch logs)
│   ├── week1_tech_notes.md
│   └── ai_usage.md     # Khai báo minh bạch phần có AI hỗ trợ
├── evidence/
│   ├── week1/          # 5 ảnh minh chứng AWS Console Tuần 1
│   └── week2/          # 6 ảnh Console, 6 ảnh Before/After, JSON kết quả & CloudWatch logs
├── iac/                # AWS CloudFormation template.yaml + deploy.ps1 / destroy.ps1
├── scripts/            # build_week2_artifacts.py, run_week2_batch_test.py, run_week2_video_test.py, ...
├── src/
│   ├── image_processor/# blur_utils.py + handler.py (Rekognition + Pillow, padding 8%)
│   └── video_processor/# handler.py (FFmpeg + 2 fps Rekognition sampling, padding 15%)
├── tests/              # Unit tests với mock boto3 (15/15 PASS)
├── test_data/          # 18 ảnh + 2 video public hợp pháp kèm DATA_SOURCES.md
└── web/                # Giao diện so sánh Before/After (Tuần 3)
```

---

## 3. Hướng dẫn build, test & triển khai (IaC – AWS CloudFormation)

### Yêu cầu cài đặt
- Python 3.10+ (cài `pillow`, `pytest`, `opencv-python` để chạy test/collage local)
- AWS CLI v2

### Các lệnh chính
```powershell
# 1. Chạy unit tests offline (15/15 PASS)
pytest -v

# 2. Build Lambda Layers (Pillow + FFmpeg) + code zips & triển khai lên AWS Learner Lab
.\iac\deploy.ps1

# 3. Chạy kiểm thử thật trên bộ 18 ảnh + tạo 5 ảnh Before/After + xuất CloudWatch logs
python scripts/run_week2_batch_test.py

# 4. Chạy kiểm thử thật trên 2 video + tạo ảnh so sánh keyframe Before/After + xuất CloudWatch logs
python scripts/run_week2_video_test.py

# 5. Dọn dẹp toàn bộ tài nguyên khi kết thúc đợt
.\iac\destroy.ps1
```

---

## 4. Tiến độ thực hiện
- [x] **Tuần 1 (Đã duyệt):** Nghiên cứu dịch vụ, vẽ sơ đồ kiến trúc, kết nối AWS Learner Lab (`Account 981887418173`, `us-east-1`, `LabRole`), triển khai S3 Foundation bằng CloudFormation + tags, thu thập 18 ảnh & 2 video public hợp pháp, chụp 5 ảnh minh chứng Console.
- [x] **Tuần 2:** Đóng gói Pillow Layer + FFmpeg Layer, triển khai `face-blurring-image-processor` & `face-blurring-video-processor` trên AWS Learner Lab; pass 15/15 unit tests; chạy thật 18/18 ảnh (`30` mặt, `5` biển số, `3/3 edge_no_target = 0`, `avg = 1.58s`) và 2/2 video (`-89.2%` API calls); xuất đầy đủ ảnh Before/After & CloudWatch structured logs.
- [ ] **Tuần 3:** Tích hợp Step Functions, giao diện so sánh Before/After (Presigned URL), CloudWatch Dashboard & Alarm.
- [ ] **Tuần 4:** Kiểm thử tổng thể, benchmark RAM & tối ưu chi phí, viết báo cáo cuối kỳ, quay video demo ≤ 10 phút, dọn sạch tài nguyên.
