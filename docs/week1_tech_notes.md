# Ghi Chú Kỹ Thuật Tuần 1 – Nghiên Cứu Dịch Vụ AWS & Giới Hạn Thiết Kế

Tài liệu tổng hợp kết quả nghiên cứu kỹ thuật cho **Phase 1 – Automatic Face & License Plate Blurring Pipeline** trong phạm vi ràng buộc **AWS Learner Lab**.

---

## 1. Amazon Rekognition (Nhận diện khuôn mặt & biển số xe)

| API | Chức năng trong dự án | Giới hạn kỹ thuật (AWS Docs) | Ghi chú triển khai & Chi phí |
| :--- | :--- | :--- | :--- |
| `DetectFaces` | Trả về danh sách `FaceDetails`, mỗi khuôn mặt có `BoundingBox` (`Left`, `Top`, `Width`, `Height` tỷ lệ `0.0–1.0`) và `Confidence`. | Ảnh qua S3: tối đa **15 MB** (`.jpg`, `.png`); ảnh qua Bytes: tối đa **5 MB**. Độ phân giải tối thiểu 80×80 px. | Dùng `Attributes=['DEFAULT']` để nhanh hơn. Lọc `Confidence >= 80%`, cộng padding `8–10%` quanh bounding box để tránh lộ viền mặt. Giá: ~$0.001 / ảnh ($1 / 1.000 ảnh). |
| `DetectText` | Trả về `TextDetections` (`LINE` và `WORD`) kèm `Geometry.BoundingBox` và `Confidence`. | Hỗ trợ tối đa 100 từ/ảnh. Chỉ đọc chữ ngang/nghiêng vừa phải. | Vì `DetectText` bắt mọi chữ trong ảnh (biển quảng cáo, chữ trên áo), cần lọc biển số bằng **Regex chuẩn biển số xe** (VN & quốc tế) + **kết hợp vùng `Vehicle`/`License Plate` từ `DetectLabels`** để giảm false positive. Giá: ~$0.001 / ảnh. |
| `DetectLabels` *(tối ưu)* | Nhận diện nhãn `License Plate`, `Car`, `Vehicle`, `Truck`, `Motorcycle` kèm `Instances[].BoundingBox`. | Tương tự `DetectFaces` (15 MB qua S3). | Dùng để kiểm chứng: ưu tiên giữ các `TextDetections` nằm bên trong hoặc giao với bounding box của `License Plate` / `Vehicle`. |

### Công thức chuyển tọa độ Rekognition sang pixel (Pillow / OpenCV)
Cho ảnh kích thước $(W, H)$ và `BoundingBox = {Left, Top, Width, Height}`:
$$x_1 = \max(0,\; \lfloor (Left - p \cdot Width) \cdot W \rfloor), \quad y_1 = \max(0,\; \lfloor (Top - p \cdot Height) \cdot H \rfloor)$$
$$x_2 = \min(W,\; \lceil (Left + (1+p) \cdot Width) \cdot W \rceil), \quad y_2 = \min(H,\; \lceil (Top + (1+p) \cdot Height) \cdot H \rceil)$$
với $p \approx 0.08$ là hệ số padding mở rộng vùng mờ.

---

## 2. AWS Lambda & Chiến lược Đóng gói Thư viện

| Thông số Lambda | Giới hạn mặc định / tối đa | Cấu hình đề xuất cho dự án |
| :--- | :--- | :--- |
| Timeout | Tối đa **15 phút** (900s) | `trigger`/`router`: 15s; `image_processor`: 60s; `video_processor`: 300–600s |
| Memory (RAM) | 128 MB – 10.240 MB (CPU tỉ lệ thuận với RAM) | `image_processor`: 512–1024 MB (benchmark ở Tuần 4); `video_processor`: 2048–3008 MB |
| Ephemeral Storage (`/tmp`) | 512 MB – 10.240 MB | `video_processor`: 2048 MB (đủ lưu video MP4 + frames tách bởi FFmpeg) |
| Deployment Package | Zip trực tiếp ≤ 50 MB (giải nén ≤ 250 MB); Container Image ≤ 10 GB | Dùng **Lambda Layer** (Pillow + FFmpeg static binary Linux x86_64) để triển khai nhanh gọn với Terraform mà không cần Docker phức tạp |
| IAM Execution Role | Bắt buộc dùng **`LabRole`** có sẵn | Truyền qua biến `var.lab_role_arn` trong Terraform |

### Chiến lược tối ưu Video với FFmpeg (Giảm 10x chi phí Rekognition)
- Video 10 giây ở 30 fps có 300 khung hình; gọi Rekognition cho từng frame sẽ tốn ~$0.30–$0.60/video và rất chậm.
- **Giải pháp Phase 1:** Dùng FFmpeg tách frames theo tần suất mẫu **2–3 fps** (hoặc phân tích mỗi $N=10$ frame) để gọi Rekognition, sau đó áp dụng bounding box đã phát hiện (nới padding ~15% bù chuyển động) lên các frame trung gian rồi ghép lại kèm track âm thanh gốc (`-c:a copy`).
- **Hướng mở rộng Phase 2:** Chạy xử lý song song theo từng chunk video bằng **AWS Batch / Step Functions Map State** với container FFmpeg.

---

## 3. AWS Step Functions & Bảo mật S3

- **State Machine Type:** `STANDARD` (hiển thị lịch sử chạy trực quan trên AWS Console, thuận tiện chụp minh chứng & demo).
- **Xử lý lỗi chuẩn Cloud Native:**
  - `Retry`: Thử lại tối đa 3 lần (exponential backoff) cho lỗi `Rekognition.ProvisionedThroughputExceededException` / `ThrottlingException`.
  - `Catch`: Chuyển về nhánh `HandleFailure` ghi log cấu trúc + metadata lỗi khi file hỏng hoặc sai định dạng.
- **Bảo mật S3:**
  - Bật **Block All Public Access** và mã hóa **SSE-S3 (`AES256`)**.
  - Giao diện web **Before / After** không đọc trực tiếp URL công khai mà gọi Lambda tạo **Presigned URL** (hết hạn sau 15 phút).
  - Bật **S3 Lifecycle Rule** xóa tự động file tạm trong `temp/` sau 1 ngày và hủy multipart upload lỗi.

---

## 4. Ghi Nhận Thực Tế Về SCP Trên AWS Academy Learner Lab (Lý Do Chọn CloudFormation)

- Khi thử nghiệm triển khai S3 bucket bằng **Terraform AWS Provider v5.100.0**, Terraform tạo bucket thành công nhưng gặp lỗi ở bước refresh trạng thái:
  `AccessDenied: ... is not authorized to perform: s3:GetBucketObjectLockConfiguration ... with an explicit deny in a service control policy`.
- **Nguyên nhân:** Service Control Policy (SCP) của AWS Academy Learner Lab chặn tường minh hành động `s3:GetBucketObjectLockConfiguration`.
- **Giải pháp áp dụng:** Chuyển IaC sang **AWS CloudFormation** ([iac/template.yaml](../iac/template.yaml) kèm script [iac/deploy.ps1](../iac/deploy.ps1) và [iac/destroy.ps1](../iac/destroy.ps1)). CloudFormation là IaC chính chủ của AWS, không gọi API bị chặn bởi SCP, triển khai stack `face-blurring-phase1` thành công 100% (`CREATE_COMPLETE`) và hỗ trợ gắn đầy đủ tags `Project`/`Owner` cũng như dọn dẹp tài nguyên bằng 1 lệnh.
