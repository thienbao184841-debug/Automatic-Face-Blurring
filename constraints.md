# Các Ràng Buộc Bắt Buộc Phải Tuân Theo

Tài liệu tổng hợp toàn bộ quy định và giới hạn bắt buộc trích từ [project.md](./project.md) cho đồ án **Automatic Face Blurring to Protect Privacy in Images/Video** (Môn Điện toán Đám mây – Đợt 2, HK1 2026–2027).

---

## 1. Ràng buộc AWS Learner Lab (Hạ tầng & Tài nguyên)

- [ ] **Region:** Chỉ được phép triển khai ở `us-east-1` hoặc `us-west-2`.
- [ ] **IAM:** Chỉ sử dụng sẵn `LabRole` / `LabInstanceProfile`. **Tuyệt đối không** tạo IAM User hoặc IAM Role mới.
- [ ] **EC2 / Compute:**
  - Chỉ dùng instance size từ `nano` đến `large`.
  - Tối đa **9 instances** và tối đa **32 vCPU** chạy đồng thời trên mỗi region.
- [ ] **EBS:** Dung lượng tối đa **100 GB**, chỉ dùng loại `gp2` hoặc `gp3`.
- [ ] **Gắn thẻ (Tagging):** Mọi tài nguyên tạo ra đều phải gắn tag `Project` và `Owner`.
- [ ] **Quản lý chi phí & Dọn dẹp:**
  - Tắt (stop) hoặc xóa (delete) tài nguyên ngay sau mỗi phiên làm việc.
  - Thống kê và báo cáo **chi phí cuối đợt** (final cost).

---

## 2. Ràng buộc Kỹ thuật & Dữ liệu

- [ ] **Dịch vụ AWS:** Sử dụng đúng các dịch vụ yêu cầu: **Amazon S3**, **AWS Lambda**, **Amazon Rekognition** (`DetectFaces` / `DetectText`), **AWS Step Functions**, **CloudWatch** (giám sát), và **AWS Batch** (tùy chọn cho xử lý video). Áp dụng tự động hóa / IaC khi phù hợp.
- [ ] **Chức năng cốt lõi (Phase 1):**
  - Upload ảnh/video lên S3 → nhận diện khuôn mặt & biển số xe → làm mờ bằng Pillow/OpenCV (tách frame video bằng FFmpeg).
  - Có phần **so sánh Trước / Sau (Before/After)**.
- [ ] **Quyền riêng tư dữ liệu (BẮT BUỘC):** Chỉ sử dụng ảnh/video **có sự đồng ý (with consent)** hoặc **dữ liệu công khai (public data)**.
- [ ] **Khả năng tái sử dụng:** Code và IaC của Phase 1 cần tổ chức rõ ràng để có thể tái sử dụng nếu phát triển tiếp Phase 2–3 sau này (vẫn tuân thủ giới hạn AWS Learner Lab).

---

## 3. Ràng buộc về Nhóm, Tiến độ & Worklog

- [ ] **Quy mô nhóm:** Tối đa **2 sinh viên**.
- [ ] **Thời gian thực hiện:** Hoàn thành trong **4 tuần** (mục tiêu môn học là **Phase 1**: phiên bản chạy thực tế + báo cáo + minh chứng).
- [ ] **Thời lượng cam kết:** Mỗi sinh viên làm tối thiểu **8 giờ/tuần**.
- [ ] **Worklog hàng tuần:** Phải nộp worklog mỗi tuần, ghi rõ **vai trò** và **số giờ làm việc** của từng sinh viên.

---

## 4. Ràng buộc về Sử dụng AI & Thi Vấn đáp

- [ ] **Triển khai thực tế:** Mọi tài nguyên bắt buộc phải được triển khai và chạy thật trên **AWS Learner Lab** (không làm giả/chạy local thay thế).
- [ ] **Khai báo sử dụng AI:** Được phép dùng LLM/AI (ChatGPT, Claude, Amazon Q Developer, ...) để tham khảo, viết code, debug, nhưng **bắt buộc phải nêu rõ phần nào có sự hỗ trợ của AI**.
- [ ] **Hiểu rõ hệ thống:** Sinh viên phải giải thích được **mọi cấu hình và đoạn code** trong buổi thi vấn đáp.

---

## 5. Ràng buộc về Minh chứng & Sản phẩm Nộp (Evidence & Deliverables)

- [ ] **Ảnh chụp màn hình Console/CLI:** Mọi ảnh minh chứng bắt buộc phải hiển thị rõ 3 thông tin:
  1. **Account ID**
  2. **Region**
  3. **Thời gian (Time)**
- [ ] **Mã nguồn:** Đẩy đầy đủ source code và IaC templates lên **Git**.
- [ ] **Báo cáo:** Bao gồm báo cáo hoàn chỉnh, **sơ đồ kiến trúc (architecture diagram)**, **worklog hàng tuần** và **báo cáo chi phí cuối đợt**.
- [ ] **Video Demo:** Thời lượng tối đa **10 phút**.
