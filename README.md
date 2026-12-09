# Automatic Face & License Plate Blurring Pipeline on AWS

> **Môn học:** Điện toán Đám mây – Đợt 2, HK1 2026–2027  
> **GVHD:** Huỳnh Xuân Phụng  
> **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (Nhóm 1 sinh viên)  
> **Phạm vi:** Phase 1 (4 tuần) – Hệ thống tự động nhận diện và làm mờ khuôn mặt, biển số xe trong ảnh/video trên AWS Academy Learner Lab.

---

## 1. Kiến trúc hệ thống (Serverless-First)

![AWS Architecture Diagram](./architecture/diagram.png)

- **Lưu trữ:** Amazon S3 (`input/`, `output/`, `metadata/`, `temp/`), bật Block Public Access, mã hóa SSE-S3 (`AES256`) và Lifecycle tự động dọn `temp/` sau 1 ngày.
- **Điều phối:** AWS Step Functions (`Validate & Route` → `Choice` → nhánh Image / Video → `Retry` & `Catch`).
- **Xử lý:** AWS Lambda (Python 3.10+, Pillow/OpenCV, FFmpeg) + Amazon Rekognition (`DetectFaces`, `DetectText`, kết hợp `DetectLabels`).
- **So sánh Before / After:** Giao diện web tĩnh đọc ảnh/video an toàn qua **S3 Presigned URL** (hết hạn sau 15 phút).
- **Giám sát:** Amazon CloudWatch Logs, Dashboard & Alarm.
- **Tự động hóa (IaC):** **AWS CloudFormation** (`iac/template.yaml`), tương thích 100% với chính sách SCP của AWS Learner Lab, tự động gắn tag `Project` và `Owner`.
- **Tuân thủ AWS Learner Lab:** Region `us-east-1`, chỉ sử dụng `LabRole` có sẵn (không tạo IAM User/Role mới).

Chi tiết ràng buộc xem tại [constraints.md](./constraints.md) và kế hoạch 4 tuần tại [plan.md](./plan.md).

---

## 2. Cấu trúc thư mục
```text
.
├── architecture/       # Sơ đồ kiến trúc (.drawio, .png)
├── docs/
│   ├── worklog/        # Nhật ký công việc hàng tuần (Tuần 1–4)
│   ├── ai_usage.md     # Khai báo minh bạch phần có AI hỗ trợ
│   └── week1_tech_notes.md
├── evidence/           # Ảnh chụp minh chứng AWS Console/CLI (Account ID, Region, Time)
├── iac/                # AWS CloudFormation template.yaml + deploy.ps1 / destroy.ps1
├── scripts/            # Script vẽ sơ đồ, tải bộ test data, benchmark
├── src/                # Mã nguồn các AWS Lambda functions (Tuần 2–3)
├── test_data/          # 18 ảnh + 2 video public hợp pháp kèm DATA_SOURCES.md
└── web/                # Giao diện so sánh Before/After (Tuần 3)
```

---

## 3. Hướng dẫn triển khai nhanh (IaC – AWS CloudFormation)

### Yêu cầu cài đặt
- Python 3.10+
- AWS CLI v2

### Triển khai hạ tầng
1. Khởi động **AWS Academy Learner Lab** → bấm **AWS Details** → **AWS CLI (Show)** và dán vào `~/.aws/credentials`.
2. Chạy script triển khai (tự động nhận `Account ID`, gắn `LabRole`, gắn tags `Project`/`Owner`, tạo S3 bucket và các thư mục `input/`, `output/`, `metadata/`, `temp/`):
   ```powershell
   .\iac\deploy.ps1
   ```
3. Dọn dẹp toàn bộ tài nguyên khi kết thúc phiên / cuối kỳ:
   ```powershell
   .\iac\destroy.ps1
   ```

---

## 4. Tiến độ thực hiện
- [x] **Tuần 1:** Nghiên cứu dịch vụ, vẽ sơ đồ kiến trúc, kết nối AWS Learner Lab (`Account 981887418173`, `us-east-1`, `LabRole`), triển khai S3 Foundation bằng CloudFormation + tags, thu thập 18 ảnh & 2 video public hợp pháp, chụp 5 ảnh minh chứng Console.
- [ ] **Tuần 2:** Hiện thực & kiểm thử lõi xử lý ảnh (`DetectFaces`/`DetectText` + Pillow/OpenCV) và video (`FFmpeg`) trên AWS Lambda.
- [ ] **Tuần 3:** Tích hợp Step Functions, giao diện so sánh Before/After, CloudWatch Dashboard & Alarm, hoàn thiện IaC.
- [ ] **Tuần 4:** Kiểm thử tổng thể, benchmark & tối ưu chi phí, viết báo cáo, quay video demo ≤ 10 phút, dọn sạch tài nguyên.
