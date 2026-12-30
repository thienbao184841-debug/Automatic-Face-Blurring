# Tài Liệu Ôn Thi Vấn Đáp – Bảo Vệ Đồ Án (12/01/2027)
## Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)

- **Sinh viên:** Trần Thiên Bảo – MSSV `24110162`
- **Mục tiêu:** Trả lời ngắn gọn (30–60 giây/câu), trúng trọng tâm kỹ thuật, bám sát **100% mã nguồn, cấu hình `iac/template.yaml` và số liệu thực nghiệm thật** của dự án.

---

### Câu 1: Vì sao dự án chọn kiến trúc Serverless-First và triển khai hoàn toàn bằng `LabRole` trên `us-east-1`?
- **Trả lời ngắn:**
  1. **Phù hợp tính chất sự kiện (Event-Driven) & chi phí tối ưu:** Nhu cầu làm mờ ảnh/video phát sinh theo đợt upload chứ không chạy 24/7. Serverless (`S3` + `Lambda` + `Step Functions` + `Rekognition`) tự scale theo tải và trả tiền đúng theo lượt gọi (*pay-per-use*), tránh hoàn toàn chi phí EC2/GPU chạy ngầm. Thực tế cả 4 tuần chỉ tốn **`$1.59` / `$50.00`** (`3.18%` ngân sách).
  2. **Tuân thủ ràng buộc AWS Academy Learner Lab:** Môi trường Lab chỉ cho phép `us-east-1`/`us-west-2` và cấm tạo mới IAM User/Role. Do đó toàn bộ 5 Lambda Functions và Step Functions trong `iac/template.yaml` đều dùng chung `LabRole` có sẵn (`arn:aws:iam::981887418173:role/LabRole`) và gắn đủ tags `Project=Automatic-Face-Blurring`, `Owner=24110162`.

---

### Câu 2: Ban đầu có dùng Terraform không? Vì sao cuối cùng lại chuyển sang AWS CloudFormation?
- **Trả lời ngắn:**
  - Ở Tuần 1, em có thử khởi tạo S3 bằng `Terraform v1.17.2 (AWS Provider v5.100.0)` nhưng bị **Organization SCP của AWS Academy Learner Lab chặn quyền `s3:GetBucketObjectLockConfiguration`** (API mà AWS Provider tự động gọi để refresh state ngay sau khi tạo bucket), khiến `terraform apply` báo `AccessDenied`.
  - Em chuyển toàn bộ IaC sang **AWS CloudFormation (`iac/template.yaml` + `iac/deploy.ps1` + `iac/destroy.ps1`)** — dịch vụ native của AWS không bị SCP chặn, quản lý trọn gói **21 Resources & 21 Outputs**, đảm bảo triển khai lặp lại và dọn dẹp sạch 100% chỉ bằng 1 lệnh.

---

### Câu 3: Khi gắn S3 Event Notification vào `MediaBucket` trong CloudFormation, làm sao tránh lỗi Circular Dependency (phụ thuộc vòng) và vòng lặp vô hạn (infinite recursion)?
- **Trả lời ngắn:**
  1. **Tránh Circular Dependency trong `iac/template.yaml`:** Nếu `MediaBucket` trỏ `!GetAtt TriggerFunction.Arn` còn các Lambda/Permission lại `!Ref MediaBucket` thì CloudFormation sẽ lỗi vòng lặp. Em phá vòng bằng cách dùng tên bucket xác định `!Sub "face-blurring-media-${BucketSuffix}"` cho biến môi trường Lambda và `SourceArn` literal cho `TriggerS3InvokePermission`, đồng thời dùng `!Select [0, [!GetAtt TriggerFunction.Arn, !Ref TriggerS3InvokePermission]]` trong nhánh điều kiện `!If [DeployOrchestration, ...]` để ép Permission tạo trước Event Notification.
  2. **Tránh đệ quy vô hạn (Infinite Loop):** S3 Event Notification chỉ lọc duy nhất `prefix: input/`, trong khi ảnh/video kết quả luôn ghi vào `output/` và JSON ghi vào `metadata/`. Ngoài ra `src/trigger/handler.py` cũng kiểm tra và bỏ qua folder marker kết thúc bằng `/`.

---

### Câu 4: Tại sao `ApiViewerUrl` (`AuthType: NONE`) lúc triển khai Tuần 3 bị lỗi HTTP 403, và em đã xử lý CORS như thế nào?
- **Trả lời ngắn:**
  - Theo chính sách bảo mật cập nhật của AWS cho Lambda Function URL chế độ công khai (`AuthType: NONE`), chỉ cấp quyền `lambda:InvokeFunctionUrl` là chưa đủ mà bắt buộc phải bổ sung thêm `lambda:InvokeFunction` kèm điều kiện **`InvokedViaFunctionUrl: true`** (`ApiViewerInvokeViaUrlPermission` trong `iac/template.yaml`, commit `7de87fe`).
  - Về CORS: em cấu hình CORS tập trung ngay trên `AWS::Lambda::Url` và tắt header CORS thủ công trong Python (`INCLUDE_CORS_HEADERS=false`) để tránh trình duyệt chặn do trùng lặp header `Access-Control-Allow-Origin`.

---

### Câu 5: Giải thích công thức chuyển đổi tọa độ Rekognition sang pixel với padding `8%`, lỗi IEEE-754 và xử lý EXIF Orientation?
- **Trả lời ngắn:**
  - Rekognition trả về `BoundingBox` tỷ lệ `[0, 1]` (`Left`, `Top`, `Width`, `Height`). Trong `src/image_processor/blur_utils.py`, em mở rộng mỗi cạnh thêm `p = 0.08` (ảnh) hoặc `0.15` (video), nhân với `(W, H)` rồi clamp trong `[0, W] × [0, H]`:
    `x1 = max(0, floor(round((L - p*Wb) * W, 9)))`, `x2 = min(W, ceil(round((L + (1+p)*Wb) * W, 9)))`.
  - **Vì sao có `round(..., 9)`?** Vì số thực nhị phân IEEE-754 khiến `(0.2 + 1.08 * 0.25) * 1000 = 470.00000000000006`, làm `ceil` nhảy thừa lên `471` pixel.
  - **Vì sao có `ImageOps.exif_transpose()`?** Ảnh chụp dọc từ điện thoại có cờ xoay EXIF; Rekognition tự xoay theo EXIF còn Pillow mở ảnh thô không tự xoay, nên bắt buộc phải transpose trước khi cắt/làm mờ để box không bị lệch 90°.
  - Bán kính GaussianBlur được tính thích ứng theo kích thước vùng (`max(12, min(40, min(w, h) * 0.22))`) và có hỗ trợ thêm chế độ `pixelate`.

---

### Câu 6: Thuật toán lọc biển số hoạt động ra sao để không làm mờ nhầm biển báo giao thông hay ảnh phong cảnh (`edge_no_target`)?
- **Trả lời ngắn:**
  - Trong `extract_license_plate_detections()` em dùng cơ chế **2 lớp bảo vệ**:
    1. **Anti-False-Positive Gate:** Kiểm tra `DetectLabels` có ít nhất một nhãn `License Plate` hoặc nhóm phương tiện (`Car`, `Vehicle`, `Truck`, `Motorcycle`,...) đạt `confidence >= 70%` hay không. Nếu không có xe/biển số, trả về rỗng ngay — đảm bảo **`3/3` ảnh `edge_no_target` (`img_16`–`18`) trả về `0` mặt, `0` biển số**.
    2. **Hợp nhất đa tín hiệu + Regex:** Nếu có nhãn `License Plate`, em hợp nhất thêm các dòng `DetectText` giao trực tiếp với nó (giúp che kín cả chữ phụ `"Alberta"` trên đỉnh biển nghiêng `JSP-257` ở `img_09`). Với chữ nằm bên trong bounding box xe, em chỉ nhận chuỗi khớp regex biển số (4–12 ký tự, có cả chữ và số, loại trừ số điện thoại `516.676.` hay tên đường `E 180 St`, `BOSTON RD`, logo `AXXION`), cuối cùng khử trùng lặp bằng IoU.

---

### Câu 7: Nhánh xử lý Video tối ưu chi phí Rekognition thế nào? Và em đã sửa lỗi video gốc bị màn hình đen trên Chrome ra sao?
- **Trả lời ngắn:**
  1. **Tối ưu chi phí & tốc độ (`src/video_processor/handler.py`):** Em đóng gói FFmpeg static binary (Linux amd64) vào `FfmpegLayer`. Với video 6 giây (`20 fps` = `120 frames`), thay vì gọi Rekognition cả `120` lần, hệ thống chỉ lấy mẫu **`2.0 fps`** (tức **`13 keyframes`**) rồi áp dụng bounding box cho các frame kề nhau với **padding tăng lên `15%`** để bù chuyển động. Kết quả tiết kiệm **`89.2%`** lượt gọi API Rekognition mà vẫn che kín `9` khuôn mặt (`vid_01`, `31.38 s`) và `4` biển số `16 AP`, `330 P4`, `JSP-257`, `MO-36` (`vid_02`, `22.99 s`).
  2. **Sửa lỗi màn hình đen Chrome `<video>` (Tuần 4, commit `4f0d34e`):** Hai video đầu vào tạo bằng OpenCV Tuần 1 dùng codec `mp4v` (MPEG-4 Part 2) không được Chrome HTML5 hỗ trợ (trong khi video output từ FFmpeg là `H.264`). Em chuyển mã chuẩn hóa toàn bộ video input sang **`H.264 (libx264, yuv420p, +faststart)`** và gọi `.load()` sau khi gán `src` trong `web/index.html`, giúp trình phát đồng bộ Before/After chạy mượt.

---

### Câu 8: Luồng AWS Step Functions xử lý phân nhánh Ảnh/Video, Retry và lỗi ra sao?
- **Trả lời ngắn:**
  - State Machine `face-blurring-pipeline` (`STANDARD`, 7 states):
    1. `ValidateAndRoute` gọi Lambda `router` kiểm tra `s3.head_object` (ảnh `≤ 15 MB`, video `≤ 50 MB`) và phân loại `IMAGE` / `VIDEO` / `UNSUPPORTED`.
    2. `RouteByMediaType` (`Choice`) rẽ sang `ProcessImage` hoặc `ProcessVideo`; cả hai đều cấu hình **`Retry` exponential backoff** (Image: 3 lần, 2s, ×2; Video: 2 lần, 3s, ×2) để chịu lỗi mạng hoặc Rekognition throttling.
    3. Nếu quá số lần Retry hoặc tệp không hợp lệ (`Default` / `Catch`), luồng đi qua `MarkFailureAction` → `RecordFailure` (gọi `router` với `action="record_failure"` để ghi `metadata/<stem>.error.json` và structured log `level=ERROR`) → kết thúc ở `PipelineFailed` (`Fail`), đồng thời kích hoạt CloudWatch Alarm `face-blurring-sfn-executions-failed` (đã chứng minh chuyển `ALARM → OK` với ca `e2e_invalid.txt`).

---

### Câu 9: Tại sao không bật Public Read cho S3 bucket để web tải ảnh trực tiếp cho nhanh mà phải dùng Presigned URL?
- **Trả lời ngắn:**
  - Đề tài là **bảo vệ quyền riêng tư**, trong S3 có chứa ảnh/video **gốc chưa làm mờ** trong `input/` và ảnh đầu ra `output/`. Nếu mở public bucket thì bất kỳ ai biết URL đều tải được dữ liệu nhạy cảm.
  - Em bật đủ 4 cờ **S3 Block Public Access = ON** và mã hóa **SSE-S3 (`AES256`)**. Trình duyệt không chứa AWS credentials mà xin **Presigned PUT URL (hạn 5 phút)** để upload thẳng lên `input/` (chặn `.exe`/`.txt` bằng HTTP `400`) và **Presigned GET URL (hạn 15 phút)** để xem Before/After. Em đã kiểm chứng thực tế: Presigned GET trả HTTP **`200 OK`**, còn truy cập trực tiếp URL S3 bị chặn HTTP **`403 AccessDenied`**.

---

### Câu 10: Kết quả thực nghiệm Multi-Scale / Tiled Detection trên `img_13`–`15` và `img_09` rút ra kết luận gì?
- **Trả lời ngắn:**
  - Em so sánh 3 cấu hình: **Config A (Baseline, 3 calls)**, **Config B (Tiled 2×2 Overlap 20% + NMS IoU 0.35, 12 calls)** và **Config C (Tiled 2×2 + 2× Lanczos + NMS, 12 calls)**.
  - **Phát hiện 1 (Giới hạn quang học `< 15 px`):** Trên 3 ảnh phố rộng `img_13`–`15`, người và biển số ở rất xa nhỏ hơn `15 px`, thiếu thông tin điểm ảnh nên cả 3 cấu hình đều trả về `0` — đồng thời chứng minh bộ lọc giữ **`0%` False Positive** trên biển báo (`E 180 St`, `BOSTON RD`) và ảnh đối chứng `img_16`.
  - **Phát hiện 2 (Hiệu quả thực ở dải `20–80 px`):** Trên `img_09_plate_car.jpg`, **Config B (Tiled 2×2 + NMS)** bắt thêm được biển số nền xa **`16 AP`** (`27×11 px`, `82.04%`) mà Baseline bỏ sót (**tăng `+100%` plate recall: `1 → 2` biển**), giữ nguyên `9` mặt (nhỉnh hơn Config C chỉ còn `8` mặt do nội suy 2× trên mặt siêu nhỏ).
  - **Đánh đổi:** Tiling làm tăng chi phí Rekognition **`4×`** (`$12.00` vs `$3.00` / 1.000 ảnh) và tăng độ trễ `2.2×–3.2×`, nên thực tế chỉ nên kích hoạt có chọn lọc (**Selective Hybrid Multi-Scale**).

---

### Câu 11: Kết quả Benchmark 3 mức RAM Lambda (`512` / `1024` / `2048 MB`) cho thấy nút thắt nằm ở đâu và nên chọn mức RAM nào?
- **Trả lời ngắn:**
  - Em đo trực tiếp từ dòng **`REPORT`** của AWS Lambda Runtime (1 Cold Start + 5 Warm Runs cho mỗi mức):
    - **`512 MB`:** Warm Avg `1871.71 ms` (`Rekognition 1554.17 ms`, `Blur 174.03 ms`), Peak RAM `122 MB (23.8%)`, Lambda Cost **`$0.1580` / 10k ảnh**.
    - **`1024 MB`:** Warm Avg **`1643.57 ms`** (`Rekognition 1363.15 ms`, `Blur 145.53 ms`), Peak RAM `122 MB (11.9%)`, Lambda Cost **`$0.2760` / 10k ảnh**.
    - **`2048 MB`:** Warm Avg `1647.95 ms` (`Rekognition 1441.57 ms`, `Blur 85.52 ms`), Peak RAM `122 MB (6.0%)`, Lambda Cost **`$0.5514` / 10k ảnh**.
  - **Kết luận:** Nút thắt hiệu năng là **I/O mạng gọi Amazon Rekognition (`82.9%`–`87.5%`)**, không phải CPU/RAM (Peak RAM chỉ `122 MB`). Tăng lên `2048 MB` làm giảm thời gian blur CPU một nửa (`174 → 85.5 ms`) nhưng không cải thiện Warm Avg tổng thể trong khi tăng giá Lambda **`3.49×`**. Do đó khuyến nghị **`512 MB`** để tối ưu chi phí (tiết kiệm `42.8%` so với `1024 MB`) hoặc giữ **`1024 MB`** nếu ưu tiên độ trễ tương tác web.

---

### Câu 12: Chi phí cuối khóa hết bao nhiêu, tại sao có khoản CloudWatch, và nếu scale lên `10.000 ảnh/tháng` hoặc xử lý video 1 tiếng thì thiết kế thế nào?
- **Trả lời ngắn:**
  1. **Chi phí cuối khóa & Dọn dẹp:** Tổng chi phí 4 tuần là **`$1.59` / `$50.00`** (`3.18%`), gồm `~$0.95` CloudWatch (Dashboard & 2 Alarms chạy 9 ngày) và `~$0.64` Rekognition; Lambda/S3/EC2 xấp xỉ `$0.00`. Sau khi quay xong Video Demo `06:30`, em đã chạy `.\iac\destroy.ps1` xóa sạch 100% tài nguyên (`DELETE_COMPLETE`, kiểm chứng `cleanup_verification.json` = `0` tài nguyên tồn đọng).
  2. **Scale `10.000 ảnh/tháng` (`us-east-1`):** Tổng chi phí full pipeline khoảng **`$35.03 / tháng`** (ở `512 MB`, tức `~$0.0035/ảnh`), trong đó **Amazon Rekognition chiếm `85.64%` (`$30.00`)**, còn Lambda `image_processor` chỉ chiếm `0.45%` (`$0.1580`).
  3. **Mở rộng Phase 2 cho video dài 30–60 phút:** Vì Lambda giới hạn timeout `15 phút` và `/tmp` tối đa `10 GB`, Phase 2 sẽ chia video thành các đoạn `30–60 s` qua **Amazon SQS** để **AWS Batch (Fargate/Spot)** hoặc **Step Functions Distributed Map** xử lý song song kết hợp **Rekognition Video Async**, đồng thời tái sử dụng toàn bộ S3, `blur_utils.py`, `api_viewer` và IaC của Phase 1.
