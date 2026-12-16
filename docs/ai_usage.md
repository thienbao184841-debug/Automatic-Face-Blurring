# Khai Báo Sử Dụng Công Cụ AI (AI Usage Disclosure)

Theo quy định của môn học, tài liệu này ghi nhận **minh bạch** vai trò phân công giữa sinh viên thực hiện (**Trần Thiên Bảo – MSSV `24110162`**) và công cụ AI hỗ trợ (**Google Antigravity IDE – AI Agent / Gemini**) trong quá trình làm đồ án. Mọi tài nguyên đều đã được triển khai và kiểm chứng chạy thực tế trên **AWS Academy Learner Lab** (`Account ID: 981887418173`, `Region: us-east-1`), và sinh viên trực tiếp kiểm tra, hiểu rõ toàn bộ cấu hình cũng như mã nguồn để phục vụ thi vấn đáp.

---

## 1. Phân công vai trò tổng quát (Tuần 1 – Tuần 2)
- **Vai trò của sinh viên (Quản lý dự án, Thiết kế định hướng & Kiểm duyệt):**
  - Cung cấp yêu cầu đề tài, xác định mục tiêu Phase 1 (4 tuần), lập kế hoạch phân rã công việc từng tuần và đối chiếu toàn bộ ràng buộc bắt buộc của AWS Learner Lab + nhận xét GVHD.
  - Quản lý tài khoản GitHub (`thienbao184841-debug/Automatic-Face-Blurring`), tài khoản trường và phiên làm việc AWS Academy Learner Lab.
  - Phê duyệt phương án kiến trúc **Serverless-first**, quyết định chọn **AWS CloudFormation** (thay Terraform sau lỗi SCP), phê duyệt thiết kế Lambda Layer (Pillow + FFmpeg static), ngưỡng lọc biển số và chiến lược tối ưu video 2 fps.
  - Rà soát, chỉnh sửa thông tin cá nhân, kiểm duyệt trực quan kết quả Before/After (18 ảnh + 2 video), đối chiếu CloudWatch logs & ảnh minh chứng AWS Console và nắm rõ mã nguồn/cấu hình để giải thích khi thi vấn đáp.
- **Vai trò của AI Agent (Hỗ trợ lập trình, đóng gói, chạy kiểm thử & soạn tài liệu):**
  - Tổng hợp checklist ràng buộc, đề xuất lộ trình chi tiết và ghi chú kỹ thuật dịch vụ AWS.
  - Hỗ trợ viết mã Python (`blur_utils.py`, `image_processor`, `video_processor`), bộ 15 unit tests, script build Layer (Pillow + FFmpeg Linux amd64), script batch test 18 ảnh / 2 video, và template IaC CloudFormation (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`).
  - Hỗ trợ thao tác cấu hình môi trường, triển khai stack lên AWS Learner Lab, chạy kiểm thử, trích xuất CloudWatch logs, chụp ảnh minh chứng Console và tổng hợp báo cáo/đóng gói bài nộp theo chỉ đạo của sinh viên.

---

## 2. Chi tiết từng hạng mục có sử dụng AI

| Tuần | Thành phần / File | Công cụ AI | Nội dung AI hỗ trợ tạo ra | Phần sinh viên quản lý, chỉnh sửa & kiểm chứng |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `constraints.md`, `plan.md`, `README.md`, `docs/week1_tech_notes.md` | Antigravity AI (Gemini) | Phân tích đề bài, tổng hợp ràng buộc Learner Lab, lập kế hoạch 4 tuần và ghi chú kỹ thuật Rekognition/Lambda/FFmpeg | Đối chiếu trực tiếp với đề bài gốc, quyết định phạm vi Phase 1, rà soát và phê duyệt kế hoạch cũng như công cụ lựa chọn |
| 1 | `architecture/diagram.drawio`, `architecture/diagram.png`, `scripts/render_architecture.py` | Antigravity AI (Gemini) | Sinh file sơ đồ kiến trúc draw.io và script xuất ảnh PNG độ phân giải cao | Kiểm tra luồng xử lý Ảnh/Video, các ràng buộc `LabRole`/Region/Tag và duyệt bản sơ đồ cuối |
| 1 | `iac/template.yaml`, `iac/deploy.ps1`, `iac/destroy.ps1` | Antigravity AI (Gemini) | Thiết lập AWS CLI/Terraform, phát hiện lỗi SCP chặn `s3:GetBucketObjectLockConfiguration`, viết lại toàn bộ IaC bằng AWS CloudFormation và chạy triển khai | Quản lý phiên AWS Academy Learner Lab, quyết định phương án chuyển sang CloudFormation, kiểm chứng kết quả stack `face-blurring-phase1`, S3 bucket, tags (`Project`/`Owner`), mã hóa SSE-S3 và chi phí `\$0.00` |
| 1 | `scripts/fetch_test_data.py`, `test_data/DATA_SOURCES.md` | Antigravity AI (Gemini) | Viết script truy vấn Wikimedia Commons API tải 18 ảnh công khai (CC/Public Domain) và tạo 2 video pan-zoom 720p test | Kiểm duyệt tính hợp pháp/phù hợp học thuật của dữ liệu thử nghiệm và xác nhận danh mục nguồn bản quyền |
| 1 | `docs/worklog/week1.md`, `docs/week1_report.md` | Antigravity AI (Gemini) | Tạo khung worklog/báo cáo Tuần 1, hỗ trợ đóng gói & nộp bài; sửa góp ý `Terraform v1.17.2 (AWS Provider v5.100.0)` | Chỉnh sửa thông tin cá nhân (`Trần Thiên Bảo – 24110162`), đọc nhận xét GVHD, chỉ đạo khắc phục và duyệt commit `db89046` |
| 2 | `src/image_processor/blur_utils.py`, `handler.py`, `tests/test_image_processor.py` | Antigravity AI (Gemini) | Viết hàm quy đổi tọa độ padding 8%, làm mờ Pillow (Gaussian/Pixelate + EXIF), lọc biển số `DetectLabels`+`DetectText`+regex, Lambda handler structured log và 15 unit tests | Rà soát công thức khớp `week1_tech_notes.md`, kiểm chứng 15/15 unit test pass và duyệt tinh chỉnh hợp nhất chữ phụ biển số nghiêng (`img_09`) |
| 2 | `scripts/build_week2_artifacts.py`, `iac/template.yaml`, `iac/deploy.ps1` | Antigravity AI (Gemini) | Tạo script build Pillow Layer (`py3.12 x86_64`) & FFmpeg static Layer (`Linux amd64`), mở rộng CloudFormation thêm 2 Lambda + 2 Log Groups + 2 Layers | Chỉ đạo tuân thủ 100% `LabRole` & tags `Project`/`Owner`, quản lý phiên AWS Learner Lab và xác nhận deploy `UPDATE_COMPLETE` trên Console |
| 2 | `src/video_processor/handler.py`, `scripts/run_week2_batch_test.py`, `scripts/run_week2_video_test.py` | Antigravity AI (Gemini) | Viết Lambda xử lý video (FFmpeg + lấy mẫu 2 fps, padding 15%), script batch test 18 ảnh + 2 video, ghép 6 ảnh Before/After và xuất CloudWatch logs | Kiểm tra trực quan toàn bộ 6 ảnh ghép Before/After, xác nhận 3/3 `edge_no_target` trả về rỗng, đối chiếu CloudWatch logs & chi phí trên AWS Console |
| 2 | `docs/week2_report.md`, `docs/worklog/week2.md` | Antigravity AI (Gemini) | Tổng hợp báo cáo Markdown Tuần 2 (bảng 18 ảnh, 2 video, CloudWatch logs, commit links), worklog và đóng gói ZIP < 5 MB | Rà soát toàn bộ số liệu thực tế, kiểm tra giới hạn file nộp & khai báo AI minh bạch trước khi nộp |
| | *(Cập nhật tiếp ở Tuần 3–4)* | | | |
