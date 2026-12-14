# Worklog Tuần 1

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (`24110162@student.hcmute.edu.vn`)
- **Vai trò:** Thiết kế kiến trúc, cấu hình AWS Learner Lab, IaC CloudFormation, thu thập dữ liệu test & minh chứng (Solo)
- **Tuần thực hiện:** Tuần 1 (06/12/2026 – 07/12/2026)
- **Tổng số giờ thực tế:** 9.5 giờ *(Đạt yêu cầu ≥ 8 giờ/tuần)*

---

## Nhật ký công việc chi tiết

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (Commit / Ảnh) | Số giờ |
| :--- | :--- | :--- | :-: |
| 06/12/2026 | Đọc và phân tích đề bài, tổng hợp toàn bộ ràng buộc bắt buộc của AWS Learner Lab, lập kế hoạch chi tiết 4 tuần cho nhóm 1 người | `constraints.md`, `plan.md`, commit `4dd9f63` | 1.5h |
| 06/12/2026 | Khởi tạo Git repository, cấu trúc thư mục dự án, kết nối GitHub và cài đặt AWS CLI v2 (`2.43.3`) + Terraform (`1.17.2`) | `README.md`, `.gitignore`, GitHub repo | 1.5h |
| 07/12/2026 | Khởi động AWS Academy Learner Lab (`Account: 981887418173`, `Region: us-east-1`), cấu hình AWS CLI credentials, kiểm chứng `aws sts get-caller-identity` và ARN `LabRole` | `evidence/week1/01-console-home-cost.png`, `05-iam-labrole.png` | 1.5h |
| 07/12/2026 | Nghiên cứu giới hạn API Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`), Lambda timeout/RAM/layer và chiến lược tối ưu FFmpeg; vẽ sơ đồ kiến trúc hệ thống | `docs/week1_tech_notes.md`, `architecture/diagram.drawio`, `architecture/diagram.png` | 2.0h |
| 07/12/2026 | Triển khai nền tảng S3 bằng IaC: phát hiện SCP Learner Lab chặn `s3:GetBucketObjectLockConfiguration` trên Terraform `v1.17.2` (AWS Provider `v5.100.0`) → chuyển sang **AWS CloudFormation** (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`), triển khai thành công stack `face-blurring-phase1` kèm S3 bucket `face-blurring-media-24110162-2026`, SSE-S3, Block Public Access, Lifecycle và tags `Project`/`Owner` | `iac/template.yaml`, `evidence/week1/02-cloudformation-stack.png`, `03-s3-bucket-objects.png`, `04-s3-properties-tags.png` | 1.5h |
| 07/12/2026 | Thu thập bộ dữ liệu thử nghiệm công khai hợp pháp từ Wikimedia Commons (18 ảnh đa kịch bản + 2 video 720p MP4) và ghi nhận đầy đủ nguồn/bản quyền | `test_data/`, `test_data/DATA_SOURCES.md` | 1.5h |

---

## Khó khăn & Hướng xử lý
- **Lỗi SCP trên AWS Learner Lab khi dùng Terraform `v1.17.2` (AWS Provider `v5.100.0`):** AWS Academy Learner Lab có Organization SCP chặn hành động `s3:GetBucketObjectLockConfiguration`, làm Terraform AWS Provider `v5.100.0` báo `AccessDenied` khi đọc lại S3 bucket vừa tạo.  
  → **Hướng xử lý:** Chuyển IaC sang **AWS CloudFormation** (`iac/template.yaml`), chạy hoàn toàn tương thích với Learner Lab (`CREATE_COMPLETE`) và vẫn tự động gắn đầy đủ tags `Project`/`Owner`.

## Kế hoạch Tuần 2
- Hiện thực module xử lý ảnh với Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`) và làm mờ bằng Pillow/OpenCV.
- Đóng gói Lambda Layer (Pillow + FFmpeg Linux static) và triển khai `image_processor` + `video_processor` lên AWS Lambda với `LabRole`.
- Kiểm thử từng Lambda trên bộ 18 ảnh & 2 video test và chụp minh chứng Tuần 2.
