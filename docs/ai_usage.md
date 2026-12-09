# Khai Báo Sử Dụng Công Cụ AI (AI Usage Disclosure)

Theo quy định của môn học, tài liệu này ghi nhận **minh bạch** vai trò phân công giữa sinh viên thực hiện (**Trần Thiên Bảo – MSSV `24110162`**) và công cụ AI hỗ trợ (**Google Antigravity IDE – AI Agent / Gemini**) trong quá trình làm đồ án. Mọi tài nguyên đều đã được triển khai và kiểm chứng chạy thực tế trên **AWS Academy Learner Lab** (`Account ID: 981887418173`, `Region: us-east-1`), và sinh viên trực tiếp kiểm tra, hiểu rõ toàn bộ cấu hình cũng như mã nguồn để phục vụ thi vấn đáp.

---

## 1. Phân công vai trò tổng quát (Tuần 1)
- **Vai trò của sinh viên (Quản lý dự án, Thiết kế định hướng & Kiểm duyệt):**
  - Cung cấp yêu cầu đề tài, xác định mục tiêu Phase 1 (4 tuần) và đối chiếu toàn bộ ràng buộc bắt buộc của AWS Learner Lab.
  - Quản lý tài khoản GitHub (`thienbao184841-debug/Automatic-Face-Blurring`), tài khoản trường và phiên làm việc AWS Academy Learner Lab.
  - Phê duyệt phương án kiến trúc **Serverless-first**, quyết định chọn công cụ IaC phù hợp (chấp thuận chuyển từ Terraform sang **AWS CloudFormation** sau khi gặp giới hạn SCP của Learner Lab).
  - Rà soát, chỉnh sửa thông tin cá nhân, kiểm duyệt bộ dữ liệu công khai, đối chiếu ảnh minh chứng trên AWS Console và nắm rõ cấu hình/mã nguồn để giải thích khi vấn đáp.
- **Vai trò của AI Agent (Hỗ trợ lập trình, cài đặt công cụ & tự động hóa setup):**
  - Tổng hợp checklist ràng buộc, đề xuất kế hoạch 4 tuần chi tiết và ghi chú kỹ thuật dịch vụ AWS.
  - Hỗ trợ cài đặt AWS CLI v2, Terraform, khởi tạo Git, sinh sơ đồ kiến trúc (`.drawio`, `diagram.png`), viết template IaC CloudFormation (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`) và script tải dữ liệu công khai Wikimedia Commons.
  - Hỗ trợ thao tác cấu hình môi trường, triển khai stack lên AWS Learner Lab, chụp ảnh minh chứng và đóng gói bài nộp theo chỉ đạo của sinh viên.

---

## 2. Chi tiết từng hạng mục có sử dụng AI

| Tuần | Thành phần / File | Công cụ AI | Nội dung AI hỗ trợ tạo ra | Phần sinh viên quản lý, chỉnh sửa & kiểm chứng |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `constraints.md`, `plan.md`, `README.md`, `docs/week1_tech_notes.md` | Antigravity AI (Gemini) | Phân tích đề bài, tổng hợp ràng buộc Learner Lab, lập kế hoạch 4 tuần và ghi chú kỹ thuật Rekognition/Lambda/FFmpeg | Đối chiếu trực tiếp với đề bài gốc, quyết định phạm vi Phase 1, rà soát và phê duyệt kế hoạch cũng như công cụ lựa chọn |
| 1 | `architecture/diagram.drawio`, `architecture/diagram.png`, `scripts/render_architecture.py` | Antigravity AI (Gemini) | Sinh file sơ đồ kiến trúc draw.io và script xuất ảnh PNG độ phân giải cao | Kiểm tra luồng xử lý Ảnh/Video, các ràng buộc `LabRole`/Region/Tag và duyệt bản sơ đồ cuối |
| 1 | `iac/template.yaml`, `iac/deploy.ps1`, `iac/destroy.ps1` | Antigravity AI (Gemini) | Thiết lập AWS CLI/Terraform, phát hiện lỗi SCP chặn `s3:GetBucketObjectLockConfiguration`, viết lại toàn bộ IaC bằng AWS CloudFormation và chạy triển khai | Quản lý phiên AWS Academy Learner Lab, quyết định phương án chuyển sang CloudFormation, kiểm chứng kết quả stack `face-blurring-phase1`, S3 bucket, tags (`Project`/`Owner`), mã hóa SSE-S3 và chi phí `\$0.00` |
| 1 | `scripts/fetch_test_data.py`, `test_data/DATA_SOURCES.md` | Antigravity AI (Gemini) | Viết script truy vấn Wikimedia Commons API tải 18 ảnh công khai (CC/Public Domain) và tạo 2 video pan-zoom 720p test | Kiểm duyệt tính hợp pháp/phù hợp học thuật của dữ liệu thử nghiệm và xác nhận danh mục nguồn bản quyền |
| 1 | `docs/worklog/week1.md` & Nộp báo cáo Tuần 1 | Antigravity AI (Gemini) | Tạo khung worklog Tuần 1, hỗ trợ đóng gói mã nguồn & soạn tóm tắt nộp bài | Chỉnh sửa thông tin cá nhân (`Trần Thiên Bảo – 24110162`), rà soát khối lượng công việc, xác nhận khai báo minh bạch vai trò AI |
| | *(Cập nhật tiếp ở Tuần 2–4)* | | | |
