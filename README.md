# Automatic Face & License Plate Blurring Pipeline on AWS

> **Môn học:** Điện toán Đám mây – Đợt 2, HK1 2026–2027  
> **GVHD:** Huỳnh Xuân Phụng  
> **Phạm vi:** Phase 1 (4 tuần) – Hệ thống tự động nhận diện và làm mờ khuôn mặt, biển số xe trong ảnh/video trên AWS Learner Lab.

---

## 1. Giới thiệu bài toán
Hệ thống xây dựng một pipeline tự động trên AWS giúp bảo vệ quyền riêng tư trước khi xuất bản hình ảnh và video:
- Khi người dùng tải ảnh (`.jpg`, `.png`) hoặc video (`.mp4`) lên **Amazon S3**, hệ thống tự động kích hoạt quy trình xử lý qua **AWS Step Functions**.
- Sử dụng **Amazon Rekognition** (`DetectFaces`, `DetectText`, kết hợp `DetectLabels`) để nhận diện khuôn mặt và biển số xe.
- Làm mờ tự động bằng **Pillow / OpenCV** (ảnh) và **FFmpeg** (tách/ghép khung hình video), sau đó xuất file kết quả kèm metadata JSON.
- Cung cấp giao diện **so sánh Trước / Sau (Before / After)** sử dụng **S3 Presigned URL** an toàn.

---

## 2. Kiến trúc hệ thống (Serverless-First)
- **Lưu trữ:** Amazon S3 (`input/`, `output/`, `metadata/`), bật Block Public Access & SSE-S3.
- **Điều phối:** AWS Step Functions (`Validate & Route` → `Choice` → nhánh Image / Video → `Retry` & `Catch`).
- **Xử lý:** AWS Lambda (Python 3.10+, Pillow/OpenCV, FFmpeg) + Amazon Rekognition.
- **Giám sát:** Amazon CloudWatch Logs, Dashboard & Alarm.
- **Tự động hóa (IaC):** Terraform (`iac/`), tự động gắn tag `Project` và `Owner` cho toàn bộ tài nguyên.
- **Tuân thủ AWS Learner Lab:** Chỉ dùng region `us-east-1`, chỉ dùng `LabRole` có sẵn (không tạo IAM User/Role mới).

Chi tiết ràng buộc xem tại [constraints.md](./constraints.md) và kế hoạch 4 tuần tại [plan.md](./plan.md).

---

## 3. Cấu trúc thư mục
```text
.
├── architecture/       # Sơ đồ kiến trúc hệ thống (.drawio, .png)
├── docs/
│   ├── worklog/        # Nhật ký công việc hàng tuần (Tuần 1–4)
│   └── ai_usage.md     # Khai báo minh bạch phần có AI hỗ trợ
├── evidence/           # Ảnh chụp minh chứng AWS Console/CLI (Account ID, Region, Time)
├── iac/                # Mã nguồn hạ tầng Terraform (S3, Lambda, Step Functions, CloudWatch)
├── scripts/            # Script hỗ trợ test, benchmark và dọn dẹp tài nguyên
├── src/
│   ├── trigger/        # Lambda kích hoạt Step Functions từ S3 Event
│   ├── router/         # Lambda kiểm tra định dạng & phân loại Ảnh/Video
│   ├── image_processor/# Lambda làm mờ khuôn mặt & biển số cho Ảnh
│   ├── video_processor/# Lambda tách frame bằng FFmpeg & làm mờ Video
│   └── api_viewer/     # Lambda tạo Presigned URL cho giao diện Before/After
├── test_data/          # Dữ liệu mẫu công khai / có sự đồng ý + DATA_SOURCES.md
└── web/                # Giao diện so sánh Before/After (HTML/CSS/JS)
```

---

## 4. Hướng dẫn triển khai nhanh (IaC – Terraform)

### Yêu cầu cài đặt trên máy
- Python 3.10+
- AWS CLI v2
- Terraform 1.6+

### Các bước triển khai nền tảng (Tuần 1)
1. Khởi động **AWS Learner Lab**, mở mục **AWS Details** → **AWS CLI** và copy thông tin phiên (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`) vào PowerShell.
2. Sao chép file biến mẫu:
   ```powershell
   Copy-Item iac/terraform.tfvars.example iac/terraform.tfvars
   ```
3. Điền `account_id`, `owner`, và `bucket_suffix` (để tên S3 bucket là duy nhất toàn cầu) vào `iac/terraform.tfvars`.
4. Triển khai hạ tầng:
   ```powershell
   cd iac
   terraform init
   terraform plan
   terraform apply
   ```
5. Dọn dẹp tài nguyên sau khi kết thúc phiên (khi cần xóa toàn bộ):
   ```powershell
   terraform destroy
   ```

---

## 5. Tài liệu dự án
- [project.md](./project.md): Mô tả đề bài gốc từ giảng viên.
- [constraints.md](./constraints.md): Checklist các ràng buộc bắt buộc.
- [plan.md](./plan.md): Kế hoạch thực hiện chi tiết 4 tuần.
- [docs/ai_usage.md](./docs/ai_usage.md): Khai báo sử dụng công cụ AI.
- [test_data/DATA_SOURCES.md](./test_data/DATA_SOURCES.md): Nguồn và bản quyền dữ liệu thử nghiệm.
