# Worklog Tuần 1

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Sinh viên thực hiện:** [Điền Họ Tên] – [Điền MSSV]
- **Vai trò:** Thiết kế kiến trúc, cấu hình AWS Learner Lab, IaC Terraform, chuẩn bị dữ liệu test (Solo)
- **Tuần thực hiện:** Tuần 1 (từ DD/MM/2026 đến DD/MM/2026)
- **Tổng số giờ thực tế:** 0.0 giờ *(Mục tiêu: ≥ 8 giờ/tuần)*

---

## Nhật ký công việc chi tiết

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (Commit / Ảnh) | Số giờ |
| :--- | :--- | :--- | :-: |
| | Khởi tạo Git repository, liên kết GitHub, tổng hợp ràng buộc & lập kế hoạch 4 tuần | `README.md`, `constraints.md`, `plan.md` | |
| | Kiểm tra AWS Learner Lab (`Account ID`, `us-east-1`, `LabRole`), cài đặt & kết nối AWS CLI + Terraform | `evidence/week1/01-sts-caller-identity.png` | |
| | Nghiên cứu Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`), Lambda, Step Functions | Ghi chú kỹ thuật | |
| | Vẽ sơ đồ kiến trúc hệ thống bằng draw.io | `architecture/diagram.png` | |
| | Triển khai S3 Foundation bằng Terraform (Block Public Access, Encryption, Lifecycle, Tags `Project`/`Owner`) | `iac/`, `evidence/week1/02-s3-tags.png` | |
| | Thu thập bộ ảnh/video test công khai hợp pháp và ghi nhận nguồn/license | `test_data/`, `test_data/DATA_SOURCES.md` | |

---

## Khó khăn & Hướng xử lý (nếu có)
- *(Ghi chú các lỗi gặp phải trên AWS Learner Lab và cách khắc phục)*

## Kế hoạch Tuần 2
- Hiện thực module làm mờ ảnh bằng Pillow/OpenCV + Amazon Rekognition (`DetectFaces`, `DetectText`).
- Đóng gói dependency và triển khai Lambda xử lý ảnh & xử lý video với FFmpeg.
