# Khai Báo Sử Dụng Công Cụ AI (AI Usage Disclosure)

Theo quy định của môn học, tài liệu này ghi nhận minh bạch các phần có sự hỗ trợ của công cụ AI trong quá trình thực hiện đồ án. Mọi tài nguyên đều được triển khai và chạy thực tế trên **AWS Learner Lab**, và sinh viên trực tiếp kiểm chứng, hiểu rõ toàn bộ cấu hình và mã nguồn.

| Tuần | Thành phần / File | Công cụ AI | Mức độ hỗ trợ của AI | Sinh viên tự thực hiện & kiểm chứng |
| :-: | :--- | :--- | :--- | :--- |
| 1 | `constraints.md`, `plan.md`, `README.md`, `docs/week1_tech_notes.md` | Antigravity AI | Tóm tắt yêu cầu đề bài, đề xuất kế hoạch 4 tuần, ghi chú kỹ thuật giới hạn dịch vụ AWS | Đối chiếu trực tiếp với đề bài gốc, quyết định kiến trúc Serverless-first và phạm vi Phase 1 |
| 1 | `architecture/diagram.drawio`, `scripts/render_architecture.py` | Antigravity AI | Sinh file sơ đồ kiến trúc `.drawio` và script Python xuất ảnh `diagram.png` | Kiểm tra trực quan từng khối dịch vụ, luồng dữ liệu, đảm bảo khớp 100% thiết kế và ràng buộc Learner Lab |
| 1 | `iac/template.yaml`, `iac/deploy.ps1`, `iac/destroy.ps1` | Antigravity AI | Sinh mã IaC CloudFormation và script triển khai/dọn dẹp tài nguyên sau khi phát hiện SCP Learner Lab chặn Terraform S3 ObjectLock | Trực tiếp chạy triển khai trên AWS Learner Lab (`Account 981887418173`, `us-east-1`), kiểm chứng trên AWS Console (CloudFormation, S3 Objects, Tags, Encryption, LabRole) và lưu ảnh minh chứng |
| 1 | `scripts/fetch_test_data.py`, `test_data/DATA_SOURCES.md` | Antigravity AI | Viết script truy vấn Wikimedia Commons API lấy ảnh CC/Public Domain và tạo 2 video pan-zoom 720p test | Rà soát, lọc lại bộ ảnh chân dung NASA Public Domain phù hợp môi trường học thuật và kiểm chứng đầy đủ nguồn/bản quyền |
| | *(Cập nhật thêm ở Tuần 2–4)* | | | |
