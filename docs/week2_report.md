# Báo Cáo Tổng Hợp & Worklog Tuần 2 – Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)

## 1. Thông tin chung & Xác nhận khắc phục góp ý Tuần 1

| Thông tin | Chi tiết |
| :--- | :--- |
| **Tên đề tài** | Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML) |
| **Môn học** | Điện toán Đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027 |
| **Giảng viên hướng dẫn (GVHD)** | Huỳnh Xuân Phụng |
| **Sinh viên thực hiện** | **Trần Thiên Bảo** – MSSV `24110162` (`24110162@student.hcmute.edu.vn`) |
| **Quy mô nhóm** | 1 sinh viên (đạt quy định ≤ 2 sinh viên) |
| **GitHub Repository** | https://github.com/thienbao184841-debug/Automatic-Face-Blurring (nhánh `main`) |
| **Tệp đính kèm Tuần 2** | `24110162_TranThienBao_Tuan2.zip` (< 5 MB; gồm `WEEK2_SUMMARY_24110162.md` ngay gốc, mã nguồn Image/Video Lambda, unit tests, IaC CloudFormation, 6 ảnh ghép Before/After, JSON kết quả & CloudWatch logs thật) |
| **Thời gian thực hiện Tuần 2** | 14/12/2026 – 16/12/2026 (**Tổng: 11.5 giờ**, đạt yêu cầu ≥ 8 giờ/tuần) |

### Xác nhận đã khắc phục 100% góp ý Tuần 1 của GVHD
- **Góp ý Tuần 1:** Trong worklog/báo cáo ghi `"Terraform v5"` dễ gây nhầm lẫn vì `v5` là phiên bản của **Terraform AWS Provider (`v5.100.0`)**, còn **Terraform CLI** là `v1.17.2`.
- **Đã khắc phục:** Rà soát toàn bộ repo và sửa chính xác thành **`Terraform v1.17.2 (AWS Provider v5.100.0)`** tại `docs/worklog/week1.md` và `docs/week1_report.md` (xác minh 0 chuỗi `"Terraform v5"` còn sót).
- **Minh chứng Commit:** [`db89046`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/db89046) (`docs(week1): clarify Terraform v1.17.2 vs AWS Provider v5.100.0 per lecturer feedback`).

---

## 2. Đối chiếu yêu cầu Tuần 2 & Ràng buộc AWS Academy Learner Lab

### 2.1. Checklist hoàn thành yêu cầu GVHD giao cho Tuần 2
- [x] Viết và triển khai **AWS Lambda `face-blurring-image-processor`** chạy thực tế trên AWS Learner Lab (`us-east-1`, `LabRole`).
- [x] Tích hợp **Amazon Rekognition** (`DetectFaces` + `DetectLabels` kết hợp `DetectText` lọc biển số xe) và làm mờ bằng **Pillow** theo đúng công thức **padding 8% (`0.08`)**.
- [x] Đóng gói **Lambda Layer Pillow** (`pillow==11.1.0`, Linux `manylinux2014_x86_64`, Python `3.12`, quyền `0755` cho toàn bộ 23 file `.so`/`.so.*`).
- [x] Viết **15 unit test** với mock `boto3` (`tests/test_image_processor.py`), chạy pass **15/15 (100%, 0 warning)** trên cả `unittest` và `pytest`.
- [x] Chạy kiểm thử thật trên **đúng bộ 18 ảnh** trong `test_data/images/`: **18/18 `SUCCEEDED`**, cả **3/3 ca `edge_no_target` (`img_16`–`img_18`) đều trả về rỗng (`0` mặt, `0` biển số)**, không làm mờ nhầm.
- [x] Mỗi ảnh ghi **1 bản ghi structured JSON log** chuẩn CloudWatch Logs Insights; đã trích xuất đủ **18/18 log thật** vào `evidence/week2/cloudwatch_logs_week2.json`.
- [x] **Mở rộng hoàn thành luôn nhánh Video (FFmpeg):** Đóng gói **FFmpeg static binary Lambda Layer** (`bin/ffmpeg`, Linux amd64 ELF `76.13 MB`, zip `28.12 MB`), triển khai **`face-blurring-video-processor`** với kỹ thuật lấy mẫu **2.0 fps** (tiết kiệm **89.2%** lượt gọi Rekognition), chạy thành công **2/2 video** (`vid_01`, `vid_02`) kèm ảnh so sánh frame Before/After và CloudWatch logs thật.
- [x] Đầy đủ **link commit GitHub cho từng bước**, **6 ảnh ghép Before/After** và **6 ảnh chụp AWS Console** (rõ Account ID `9818-8741-8173`, Region `us-east-1`, thời gian thực `12/16/2026`).

### 2.2. Tuân thủ 100% ràng buộc AWS Learner Lab
| Ràng buộc | Trạng thái thực tế Tuần 2 | Minh chứng |
| :--- | :--- | :--- |
| Region `us-east-1` / `us-west-2` | **`us-east-1`** (N. Virginia) | CloudFormation Outputs + 6 ảnh Console |
| IAM chỉ dùng `LabRole`, không tạo User/Role mới | Cả 2 Lambda đều dùng `arn:aws:iam::981887418173:role/LabRole` | `iac/template.yaml` + Console |
| EC2 `nano`–`large` (≤ 9 instances, ≤ 32 vCPU), EBS ≤ 100 GB | **0** EC2, **0** vCPU, **0 GB** EBS (100% Serverless) | `evidence/week2/05-console-cost-usage.png` |
| Gắn tags `Project` & `Owner` cho mọi tài nguyên | Gắn 4 tags (`Project=Automatic-Face-Blurring`, `Owner=ThienBao-24110162`, `ManagedBy=CloudFormation`, `Phase=Phase1`) trên Stack, S3, 2 Log Groups và 2 Lambda Functions | `iac/template.yaml` + `iac/deploy.ps1` |
| Dữ liệu công khai / có sự đồng ý | Chạy trên đúng bộ 18 ảnh + 2 video Public Domain / CC đã duyệt từ Tuần 1 | `test_data/DATA_SOURCES.md` |
| Theo dõi chi phí & dọn dẹp | Billing Console hiện **`$0.00`**; ước tính phí Rekognition thực tế cả đợt test ~`$0.16` / `$50.00` budget (không có tài nguyên chạy ngầm tính phí theo giờ) | `evidence/week2/05-console-cost-usage.png` |

---

## 3. Kiến trúc triển khai Tuần 2 & CloudFormation Stack Outputs

```mermaid
flowchart LR
    Test["Batch Runner / S3 Upload<br/>(18 Images + 2 Videos)"] --> S3In["Amazon S3 (input/)<br/>face-blurring-media-24110162-2026<br/>SSE-S3 AES256 | Block Public Access"]
    S3In --> ImgFn["Lambda: face-blurring-image-processor<br/>Python 3.12 | 1024 MB | 60s | LabRole<br/>Layer: Pillow (py3.12 x86_64)"]
    S3In --> VidFn["Lambda: face-blurring-video-processor<br/>Python 3.12 | 2048 MB | /tmp 2048 MB | 300s<br/>Layers: Pillow + FFmpeg (Linux amd64)"]
    ImgFn -->|"DetectFaces + DetectLabels + DetectText<br/>(S3Object, Padding 8%)"| Rek["Amazon Rekognition"]
    VidFn -->|"2.0 fps Keyframe Sampling (-89.2% calls)<br/>(Bytes, Motion Padding 15%)"| Rek
    ImgFn -->|"Blurred JPG + JSON Metadata"| S3Out["Amazon S3 (output/ & metadata/)"]
    VidFn -->|"Blurred H.264 MP4 + JSON Metadata"| S3Out
    ImgFn -->|"Structured JSON Log"| CW["Amazon CloudWatch Logs<br/>Retention: 14 days"]
    VidFn -->|"Structured JSON Log"| CW
```

### CloudFormation Stack `face-blurring-phase1` (`UPDATE_COMPLETE` – `iac/template.yaml`)

| OutputKey | OutputValue thực tế trên AWS Learner Lab |
| :--- | :--- |
| `AwsAccountId` | `981887418173` |
| `AwsRegion` | `us-east-1` |
| `LabRoleArn` | `arn:aws:iam::981887418173:role/LabRole` |
| `MediaBucketName` | `face-blurring-media-24110162-2026` |
| `PillowLayerVersionArn` | `arn:aws:lambda:us-east-1:981887418173:layer:Automatic-Face-Blurring-pillow-py312:1` |
| `ImageProcessorFunctionName` | `face-blurring-image-processor` |
| `ImageProcessorFunctionArn` | `arn:aws:lambda:us-east-1:981887418173:function:face-blurring-image-processor` |
| `ImageProcessorLogGroupName` | `/aws/lambda/face-blurring-image-processor` (`RetentionInDays: 14`) |
| `FfmpegLayerVersionArn` | `arn:aws:lambda:us-east-1:981887418173:layer:Automatic-Face-Blurring-ffmpeg-x86_64:1` |
| `VideoProcessorFunctionName` | `face-blurring-video-processor` |
| `VideoProcessorFunctionArn` | `arn:aws:lambda:us-east-1:981887418173:function:face-blurring-video-processor` |
| `VideoProcessorLogGroupName` | `/aws/lambda/face-blurring-video-processor` (`RetentionInDays: 14`) |

---

## 4. Chi tiết thuật toán cốt lõi & Kiểm thử đơn vị

### 4.1. Công thức chuyển tọa độ Rekognition (Padding 8%) & Làm mờ Pillow (`src/image_processor/blur_utils.py`)
- Với ảnh kích thước `(W, H)` sau khi chuẩn hóa xoay EXIF (`ImageOps.exif_transpose`) và `BoundingBox = {Left, Top, Width, Height}`:
  - `x1 = max(0, floor(round((Left - p * Width) * W, 9)))`
  - `y1 = max(0, floor(round((Top - p * Height) * H, 9)))`
  - `x2 = min(W, ceil(round((Left + (1 + p) * Width) * W, 9)))`
  - `y2 = min(H, ceil(round((Top + (1 + p) * Height) * H, 9)))`
  - Trong đó `p = 0.08` (8%) cho ảnh tĩnh và `p = 0.15` (15%) bù chuyển động giữa các keyframe cho video. Dùng `round(..., 9)` trước `floor`/`ceil` giúp tránh sai số dấu phẩy động IEEE-754 (ví dụ `470.00000000000006` bị làm tròn lên `471`).
- **Làm mờ thích ứng:** `GaussianBlur(radius = max(8, min(60, round(0.18 * min(box_w, box_h)))))` giúp cả mặt nhỏ ở xa lẫn mặt cận cảnh đều không thể nhận dạng; đồng thời hỗ trợ tùy chọn `pixelate`.

### 4.2. Thuật toán lọc biển số xe thông minh (`DetectLabels` + `DetectText` + Regex)
1. Giữ trực tiếp mọi instance nhãn **`License Plate`** (`Confidence >= 70%`) từ `DetectLabels`.
2. Thu thập các vùng xe (`Car`, `Vehicle`, `Truck`, `Motorcycle`, `Bus`, `Van`, `Automobile`, `Transportation`).
3. **Cổng chống false positive (Anti-false-positive gate):** Nếu ảnh **không có** nhãn `License Plate` lẫn vùng xe nào → trả về `[]` ngay lập tức (bảo vệ tuyệt đối các ảnh chân dung/phong cảnh `edge_no_target` khỏi bị mờ nhầm chữ).
4. **Hợp nhất & lọc văn bản:**
   - Nếu `DetectText` (`Confidence >= 70%`) giao với box `License Plate` sẵn có (`containment >= 0.45` hoặc `IoU >= 0.30`): hợp nhất vào cùng 1 box (kèm cả dòng tiêu đề bang/tỉnh bị nghiêng như `"Alberta"` trên `img_09` — phát hiện và tinh chỉnh trong commit `0249395`) mà **không đếm trùng**.
   - Nếu nằm trong box xe (`containment >= 0.50`) nhưng chưa có nhãn `License Plate`: chỉ chấp nhận khi khớp **regex biển số VN & quốc tế** (`51A-123.45`, `30G 12345`, `JSP-257`, `330 P4`, `MO-36`, `7XYZ123`...) và loại trừ URL, ngày tháng, giá tiền, chữ bảng hiệu quá lớn.

### 4.3. Unit Testing (`tests/test_image_processor.py`)
- Viết **15 unit test** dùng `unittest` + `unittest.mock` (mock `boto3` S3 & Rekognition), kiểm chứng công thức padding 8%, clamping biên ảnh, Gaussian/Pixelate, EXIF Orientation = 6, regex biển số, hợp nhất không trùng, edge case `edge_no_target`, cả payload direct invoke lẫn S3 Event Notification, và xác thực định dạng structured JSON log.
- **Kết quả:** **`15 passed in 0.13s`** (100% pass, 0 warning trên cả `unittest` và `pytest`).

---

## 5. Kết quả kiểm thử thực tế trên bộ 18 ảnh (`evidence/week2/batch_results_18_images.json`)

Chạy thực tế ngày **16/12/2026 (`02:34–02:37 UTC` / `09:34–09:37 UTC+7`)** qua `scripts/run_week2_batch_test.py` trên AWS Lambda `face-blurring-image-processor` (`1024 MB`, `BLUR_PADDING=0.08`):

| STT | File ảnh | Nhóm kịch bản | Kích thước | Mặt | Biển số (Text nhận diện) | Rekognition (ms) | Blur (ms) | Total (ms) | AWS RequestId (rút gọn) | Trạng thái |
| :-: | :--- | :--- | :-: | :-: | :--- | :-: | :-: | :-: | :--- | :-: |
| 01 | `img_01_face_single.jpg` | 1 khuôn mặt rõ | 1024×1280 | **1** | 0 | 1499.0 | 242.0 | 1826.4 | `1e551cb1-...` | SUCCEEDED |
| 02 | `img_02_face_single.jpg` | 1 khuôn mặt rõ | 1280×1280 | **1** | 0 | 1200.6 | 157.5 | 1425.3 | `30882969-...` | SUCCEEDED |
| 03 | `img_03_face_single.jpg` | 1 khuôn mặt rõ | 1024×1235 | **1** | 0 | 1295.9 | 112.3 | 1478.4 | `f7d8e390-...` | SUCCEEDED |
| 04 | `img_04_face_single.jpg` | 1 khuôn mặt rõ | 1024×1279 | **1** | 0 | 1251.1 | 112.4 | 1437.9 | `267afa75-...` | SUCCEEDED |
| 05 | `img_05_face_group.jpg` | Nhiều khuôn mặt | 1280×850 | **9** | 0 | 1900.0 | 118.3 | 2074.4 | `c2adb9ec-...` | SUCCEEDED |
| 06 | `img_06_face_group.jpg` | Nhiều khuôn mặt | 1280×752 | **3** | 0 | 1236.3 | 94.0 | 1421.5 | `110edf4a-...` | SUCCEEDED |
| 07 | `img_07_face_group.jpg` | Nhiều khuôn mặt | 1280×638 | **3** | 0 | 1757.8 | 73.6 | 1908.7 | `ebce635d-...` | SUCCEEDED |
| 08 | `img_08_face_group.jpg` | Nhiều khuôn mặt | 1280×852 | **5** | 0 | 1316.3 | 93.4 | 1484.0 | `efd6bb42-...` | SUCCEEDED |
| 09 | `img_09_plate_car.jpg` | Xe có biển số rõ | 1280×960 | **4** | **1** (`JSP-257`) | 1691.3 | 127.2 | 1902.3 | `14f6d728-...` | SUCCEEDED |
| 10 | `img_10_plate_car.jpg` | Xe có biển số rõ | 1280×824 | **2** | **2** (`330 P4`, `MO-36`) | 1709.4 | 108.9 | 1887.0 | `9c7e1e67-...` | SUCCEEDED |
| 11 | `img_11_plate_car.jpg` | Xe có biển số rõ | 1280×594 | 0 | **2** (`330 P4`, `MO-36`) | 1432.1 | 96.1 | 1571.5 | `c3fa12ed-...` | SUCCEEDED |
| 12 | `img_12_plate_car.jpg` | Xe có biển số rõ* | 1280×2140 | 0 | 0 *(xe mới chưa gắn biển)* | 1453.8 | 198.0 | 1742.7 | `5a3cc09a-...` | SUCCEEDED |
| 13 | `img_13_street_mixed.jpg` | Đường phố hỗn hợp | 1280×960 | 0 | 0 | 1234.3 | 100.6 | 1422.9 | `dab98d59-...` | SUCCEEDED |
| 14 | `img_14_street_mixed.jpg` | Đường phố hỗn hợp | 1280×960 | 0 | 0 | 1470.5 | 82.3 | 1630.8 | `b7f93a98-...` | SUCCEEDED |
| 15 | `img_15_street_mixed.jpg` | Đường phố hỗn hợp | 1280×960 | 0 | 0 | 1333.6 | 90.3 | 1493.7 | `418bad69-...` | SUCCEEDED |
| 16 | `img_16_edge_no_target.jpg` | **Edge: Không mục tiêu** | 1280×853 | **0** | **0** | 1422.7 | 72.6 | 1582.2 | `262bbea2-...` | **PASS (Rỗng)** |
| 17 | `img_17_edge_no_target.jpg` | **Edge: Không mục tiêu** | 1280×312 | **0** | **0** | 856.0 | 68.6 | 991.2 | `5eeb4dd0-...` | **PASS (Rỗng)** |
| 18 | `img_18_edge_no_target.jpg` | **Edge: Không mục tiêu** | 1280×823 | **0** | **0** | 991.7 | 85.1 | 1148.7 | `97bc3cd6-...` | **PASS (Rỗng)** |

### Thống kê & Phân tích chất lượng trên bộ 18 ảnh
- **Tỉ lệ thành công:** **18/18 (`100%`)**, tổng cộng làm mờ **`30` khuôn mặt** và **`5` biển số xe** (`JSP-257`, `330 P4`, `MO-36`).
- **Hiệu năng (Latency):** `min = 991.2 ms` | **`avg = 1579.4 ms`** | **`p50 = 1532.6 ms`** | **`p95 = 1908.7 ms`** | `max = 2074.4 ms`. Trong đó ~85% thời gian là gọi 3 API Rekognition, chỉ ~110 ms là làm mờ Pillow + đọc/ghi S3.
- **Kiểm chứng bắt buộc `edge_no_target` (`img_16`–`img_18`):** **PASS 3/3 (`100%`)** — trả về chính xác `faces_detected = 0`, `plates_detected = 0`, `total_blurred_regions = 0`.
- **Khả năng chống làm mờ nhầm (Zero False Positives):**
  - Chữ trên áo phi hành gia (`img_01`), phông nền họp báo có URL (`img_06`), số điện thoại & website trên xe tải UPS mới chưa gắn biển (`img_12`: `1 800 PICK UPS`, `www.ups.com`), biển tên đường (`BOSTON RD`, `E 180 St`, `SPEED LIMIT 25`) và logo xe tải `AXXION` (`img_13`–`img_15`) đều **không bị làm mờ nhầm**.
  - **Giới hạn ghi nhận khách quan (sẽ phân tích sâu ở Tuần 4):** Trong 3 ảnh giao lộ góc rộng (`img_13`–`img_15`), người đi bộ và biển số xe ở xa có kích thước dưới ngưỡng tối thiểu của Rekognition (`< 80×80 px`), nên hệ thống trả về `0` — đây là giới hạn vật lý độ phân giải của bài toán.

---

## 6. Mở rộng nhánh xử lý Video với FFmpeg Lambda Layer (`evidence/week2/video_results_2_videos.json`)

Ngoài phần Ảnh bắt buộc, đã hoàn thiện và chạy thật **`face-blurring-video-processor`** (2048 MB RAM, 2048 MB `/tmp`, 300s timeout, gắn đồng thời 2 Layers: **Pillow + FFmpeg Linux amd64**) trên cả **2 video test** (`1280×720`, `20 fps`, `6 giây` = `120 frames`):

| Video | Tổng frames | Keyframes mẫu (`2.0 fps`) | Tiết kiệm API Rekognition | Phát hiện tối đa / Biển số nhận diện | Extract / Rek / Blur / Encode | Tổng thời gian | RequestId |
| :--- | :-: | :-: | :-: | :--- | :-: | :-: | :--- |
| `vid_01_faces_conference.mp4` | 120 | **13** | **-89.2%** | Max **9** mặt/frame, 0 biển số | 1.91s / 21.38s / 2.36s / 5.48s | **31.38s** | `afe4ca73-...` |
| `vid_02_cars_plates.mp4` | 120 | **13** | **-89.2%** | Max 0 mặt, **2** biển số/frame (`16 AP`, `330 P4`, `JSP-257`, `MO-36`) | 1.64s / 14.59s / 1.52s / 5.00s | **22.99s** | `8f6fcd7b-...` |

- Kết quả trực quan 4 cặp frame (`t = 1.5s` và `t = 4.5s`) lưu tại `evidence/week2/before_after/06_video_frames_before_after.jpg`: tất cả khuôn mặt và biển số di chuyển đều được che kín nhờ padding chuyển động **15%** (`VIDEO_PADDING=0.15`) trong khi giảm gần **9 lần** chi phí Rekognition.

---

## 7. Trích dẫn trực tiếp CloudWatch Structured JSON Logs thực tế

Toàn bộ log đã xuất qua `aws logs filter-log-events` lưu tại `evidence/week2/cloudwatch_logs_week2.json` (**18/18 ảnh**) và `evidence/week2/cloudwatch_logs_video_week2.json` (**2/2 video**). Dưới đây là mẫu log thật trích trực tiếp từ CloudWatch:

### 7.1. Log Group `/aws/lambda/face-blurring-image-processor` (Stream: `2026/12/16/[$LATEST]00ce0661ee0846a1978d0de197f06c1d`)
```json
{"timestamp_utc": "2026-12-16T02:34:18.303753+00:00", "level": "INFO", "service": "image_processor", "event": "image_processed", "request_id": "1e551cb1-03e8-4e1a-b010-5b7d23efa620", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/img_01_face_single.jpg", "output_key": "output/img_01_face_single.jpg", "metadata_key": "metadata/img_01_face_single.json", "image_width": 1024, "image_height": 1280, "blur_method": "gaussian", "padding": 0.08, "faces_detected": 1, "plates_detected": 0, "total_blurred_regions": 1, "rekognition_ms": 1499.01, "blur_ms": 242.02, "total_ms": 1826.43}
{"timestamp_utc": "2026-12-16T02:35:05.622382+00:00", "level": "INFO", "service": "image_processor", "event": "image_processed", "request_id": "c2adb9ec-7764-46b0-8af1-4851cfcf1526", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/img_05_face_group.jpg", "output_key": "output/img_05_face_group.jpg", "metadata_key": "metadata/img_05_face_group.json", "image_width": 1280, "image_height": 850, "blur_method": "gaussian", "padding": 0.08, "faces_detected": 9, "plates_detected": 0, "total_blurred_regions": 9, "rekognition_ms": 1900.04, "blur_ms": 118.25, "total_ms": 2074.37}
{"timestamp_utc": "2026-12-16T02:35:51.247163+00:00", "level": "INFO", "service": "image_processor", "event": "image_processed", "request_id": "14f6d728-f0f4-4504-8a3c-c54e716d3c06", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/img_09_plate_car.jpg", "output_key": "output/img_09_plate_car.jpg", "metadata_key": "metadata/img_09_plate_car.json", "image_width": 1280, "image_height": 960, "blur_method": "gaussian", "padding": 0.08, "faces_detected": 4, "plates_detected": 1, "total_blurred_regions": 5, "rekognition_ms": 1691.31, "blur_ms": 127.19, "total_ms": 1902.26}
{"timestamp_utc": "2026-12-16T02:37:13.585068+00:00", "level": "INFO", "service": "image_processor", "event": "image_processed", "request_id": "262bbea2-a908-4ebc-b5d6-b7fa691a3643", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/img_16_edge_no_target.jpg", "output_key": "output/img_16_edge_no_target.jpg", "metadata_key": "metadata/img_16_edge_no_target.json", "image_width": 1280, "image_height": 853, "blur_method": "gaussian", "padding": 0.08, "faces_detected": 0, "plates_detected": 0, "total_blurred_regions": 0, "rekognition_ms": 1422.72, "blur_ms": 72.56, "total_ms": 1582.2}
{"timestamp_utc": "2026-12-16T02:37:33.458498+00:00", "level": "INFO", "service": "image_processor", "event": "image_processed", "request_id": "97bc3cd6-f9cf-4e0b-8937-aaa455b7c531", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/img_18_edge_no_target.jpg", "output_key": "output/img_18_edge_no_target.jpg", "metadata_key": "metadata/img_18_edge_no_target.json", "image_width": 1280, "image_height": 823, "blur_method": "gaussian", "padding": 0.08, "faces_detected": 0, "plates_detected": 0, "total_blurred_regions": 0, "rekognition_ms": 991.65, "blur_ms": 85.12, "total_ms": 1148.71}
```

### 7.2. Log Group `/aws/lambda/face-blurring-video-processor` (Stream: `2026/12/16/[$LATEST]dae8c4c25a274dbe9d8972e54ae41f72`)
```json
{"timestamp_utc": "2026-12-16T02:49:09.790723+00:00", "level": "INFO", "service": "video_processor", "event": "video_processed", "request_id": "afe4ca73-fb99-4cad-8527-d3ca566e39da", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/vid_01_faces_conference.mp4", "output_key": "output/vid_01_faces_conference.mp4", "metadata_key": "metadata/vid_01_faces_conference.json", "video_width": 1280, "video_height": 720, "source_fps": 20.0, "sample_fps": 2.0, "padding": 0.15, "total_frames": 120, "sampled_keyframes": 13, "blurred_frames": 120, "rekognition_calls_saved_pct": 89.2, "max_faces_per_frame": 9, "max_plates_per_frame": 0, "unique_plate_texts": [], "extract_ms": 1908.11, "rekognition_ms": 21376.75, "blur_ms": 2363.34, "encode_ms": 5484.76, "total_ms": 31382.02}
{"timestamp_utc": "2026-12-16T02:49:43.696366+00:00", "level": "INFO", "service": "video_processor", "event": "video_processed", "request_id": "8f6fcd7b-a7ce-4747-a591-de7d2dd864f6", "status": "SUCCEEDED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/vid_02_cars_plates.mp4", "output_key": "output/vid_02_cars_plates.mp4", "metadata_key": "metadata/vid_02_cars_plates.json", "video_width": 1280, "video_height": 720, "source_fps": 20.0, "sample_fps": 2.0, "padding": 0.15, "total_frames": 120, "sampled_keyframes": 13, "blurred_frames": 110, "rekognition_calls_saved_pct": 89.2, "max_faces_per_frame": 0, "max_plates_per_frame": 2, "unique_plate_texts": ["16 AP", "330 P4", "JSP-257", "MO-36"], "extract_ms": 1643.39, "rekognition_ms": 14588.61, "blur_ms": 1519.95, "encode_ms": 4995.28, "total_ms": 22990.18}
```

---

## 8. Bảng Link Commit GitHub từng bước Tuần 2

| Bước | Commit Hash | Link GitHub | Nội dung triển khai |
| :--- | :---: | :--- | :--- |
| Sửa góp ý Tuần 1 | `db89046` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/db89046 | Sửa chính xác `Terraform v1.17.2 (AWS Provider v5.100.0)` trong worklog & báo cáo Tuần 1 |
| Phase 2.1 – Core & Unit Tests | `a5a7be4` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/a5a7be4 | Viết `blur_utils.py` (padding 8%, lọc biển số), `handler.py` (structured log) & 15 unit tests pass 100% |
| Phase 2.2 – Pillow Layer & IaC | `2e0ed69` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/2e0ed69 | Tạo `build_week2_artifacts.py` (Pillow py3.12 x86_64 Layer) & cập nhật `iac/template.yaml`, `deploy.ps1` |
| Phase 2.3 – Deploy & Tinh chỉnh | `0249395` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/0249395 | Triển khai live lên AWS Learner Lab, smoke test 3 ảnh, tinh chỉnh hợp nhất chữ phụ trên biển số nghiêng (`img_09`) |
| Phase 2.4 – Batch 18 ảnh & Evidence | `59a7fde` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/59a7fde | Chạy thật 18/18 ảnh, tạo 5 ảnh Before/After, xuất 18 CloudWatch logs & chụp 5 ảnh Console |
| Phase 2.5 – Nhánh Video FFmpeg | `7876e05` | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7876e05 | Thêm FFmpeg static Linux amd64 Layer, `video_processor` (2 fps sampling, -89.2% API), test 2 video & Console evidence |
| Phase 2.6 – Báo cáo & Worklog Tuần 2 | *(commit mới nhất trên `main`)* | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commits/main | Báo cáo tổng hợp `docs/week2_report.md`, `docs/worklog/week2.md`, cập nhật `docs/ai_usage.md` & `README.md` |

---

## 9. Danh mục Minh chứng Tuần 2 & Báo cáo Chi phí

### 9.1. Ảnh ghép Before | After (`evidence/week2/before_after/`)
1. `01_face_single_before_after.jpg` (`img_01`–`img_04`: 4/4 khuôn mặt mờ chính xác)
2. `02_face_group_before_after.jpg` (`img_05`–`img_08`: 20 khuôn mặt mờ chính xác, chữ phông nền giữ nguyên)
3. `03_plate_car_before_after.jpg` (`img_09`–`img_12`: 5 biển số + 6 mặt mờ chính xác, xe UPS chưa gắn biển không mờ nhầm)
4. `04_street_mixed_before_after.jpg` (`img_13`–`img_15`: 0 false positive trên biển tên đường/logo xe tải)
5. `05_edge_no_target_before_after.jpg` (`img_16`–`img_18`: 3/3 ảnh trả về rỗng, nguyên vẹn 100%)
6. `06_video_frames_before_after.jpg` (`vid_01` & `vid_02`: 4 cặp keyframe Before | After tại `t=1.5s` và `t=4.5s`)

### 9.2. Ảnh chụp AWS Console (`evidence/week2/`, đều hiện rõ Account ID `9818-8741-8173`, Region `us-east-1`, đồng hồ `12/16/2026`)
1. `01-cloudformation-stack.png` — CloudFormation Stack `face-blurring-phase1` (`UPDATE_COMPLETE`)
2. `02-lambda-layer-tags.png` — Lambda `face-blurring-image-processor` (`Layers (1)`, `1024 MB`, `1 min`)
3. `03-s3-output-18-images.png` — S3 Bucket `output/` hiển thị đủ **`Objects (18)`** ảnh mờ
4. `04-cloudwatch-structured-logs.png` — CloudWatch Log Group `/aws/lambda/face-blurring-image-processor` với JSON logs thật
5. `05-console-cost-usage.png` — AWS Console Home & Cost/Usage (`$0.00`)
6. `06-lambda-video-ffmpeg.png` — Lambda `face-blurring-video-processor` (`Layers (2)`, `2048 MB` RAM, `2048 MB` `/tmp`, `5 mins`)

### 9.3. Báo cáo chi phí thực tế Tuần 2
- **AWS Console Cost & Usage & Learner Lab Budget:** Hiển thị **`$0.00` / `$50.00`** (Learner Lab cập nhật trễ theo chu kỳ billing).
- **Ước tính chi phí sử dụng thực tế trong Tuần 2:**
  - Amazon Rekognition: `(24 lượt ảnh test + 26 keyframes video) × 3 APIs × $0.001` ≈ **`$0.15`**
  - AWS Lambda (`1024 MB` × 24 ảnh × ~1.6s + `2048 MB` × 2 video × ~27s): **< `$0.003`** (nằm trong Free Tier)
  - Amazon S3 (~45 MB lưu trữ artifacts + test media) & CloudWatch Logs (< 1 MB): **< `$0.002`**
  - **Tổng ước tính thực tế Tuần 2:** **~`$0.16`** (~0.3% hạn mức `$50`), không có EC2/NAT/RDS chạy ngầm.

---

## 10. Worklog Tuần 2, Khai báo AI & Kế hoạch Tuần 3

### 10.1. Worklog chi tiết Tuần 2 (`docs/worklog/week2.md` – Tổng: 11.5 giờ ≥ 8 giờ/tuần)
| Ngày | Công việc đã thực hiện | Minh chứng / Commit | Số giờ |
| :--- | :--- | :--- | :-: |
| 14/12/2026 | Đọc nhận xét Tuần 1 của GVHD, sửa lỗi ghi phiên bản `Terraform v1.17.2 (AWS Provider v5.100.0)` | Commit `db89046` | 0.5h |
| 14/12/2026 | Thiết kế và triển khai lõi `blur_utils.py` (padding 8%, Gaussian thích ứng + Pixelate + EXIF, lọc biển số `DetectLabels`+`DetectText`+regex), `handler.py` và 15 unit tests (`15/15 PASS`) | Commit `a5a7be4`, `tests/test_image_processor.py` | 2.5h |
| 16/12/2026 | Xây dựng script build Pillow Lambda Layer (Linux x86_64 py3.12), cập nhật CloudFormation `iac/template.yaml` & `deploy.ps1` | Commit `2e0ed69`, `scripts/build_week2_artifacts.py` | 2.0h |
| 16/12/2026 | Khởi động AWS Learner Lab, deploy stack, chạy smoke test 3 ảnh, kiểm tra trực quan, tinh chỉnh hợp nhất chữ phụ biển số nghiêng (`img_09`) và re-deploy | Commit `0249395`, CloudWatch logs | 1.5h |
| 16/12/2026 | Viết & chạy batch test toàn bộ 18 ảnh trên AWS Lambda, kiểm chứng 3/3 `edge_no_target` = 0, tạo 5 ảnh ghép Before/After, xuất 18 CloudWatch logs & chụp 5 ảnh Console | Commit `59a7fde`, `evidence/week2/` | 2.0h |
| 16/12/2026 | Mở rộng nhánh Video: build FFmpeg static Linux amd64 Layer, viết & deploy `video_processor` (2 fps sampling, -89.2% API), test 2 video thật, tạo ảnh so sánh keyframe & chụp Console | Commit `7876e05`, `src/video_processor/handler.py` | 2.0h |
| 16/12/2026 | Tổng hợp báo cáo Markdown Tuần 2, worklog, cập nhật `ai_usage.md`, `README.md`, đóng gói ZIP < 5 MB và nộp bài | `docs/week2_report.md`, `24110162_TranThienBao_Tuan2.zip` | 1.0h |

### 10.2. Khai báo sử dụng công cụ AI minh bạch (`docs/ai_usage.md`)
- **Công cụ AI:** Google Antigravity IDE (AI Agent – Gemini).
- **Phân công vai trò minh bạch:**
  - **Sinh viên (Trần Thiên Bảo – MSSV `24110162`, vai trò quản lý, định hướng kỹ thuật & kiểm duyệt):** Tiếp nhận và rà soát nhận xét Tuần 1 của GVHD; lập kế hoạch chi tiết từng phase Tuần 2 (`docs/week2_plan.md`); quản lý tài khoản AWS Learner Lab & GitHub; phê duyệt thiết kế Lambda Layer (Pillow + FFmpeg static), ngưỡng lọc biển số và cơ chế frame sampling 2 fps; kiểm duyệt trực quan từng ảnh ghép Before/After (18 ảnh + 2 video), đối chiếu CloudWatch logs & chi phí trên AWS Console, và nắm vững từng đoạn mã/cấu hình phục vụ vấn đáp.
  - **AI Agent (vai trò hỗ trợ sinh mã, script tự động hóa & tổng hợp báo cáo):** Hỗ trợ viết mã `blur_utils.py`, `handler.py` (Image & Video), bộ 15 unit tests, script build Layer & batch test, cập nhật template CloudFormation/deploy.ps1, hỗ trợ thao tác chạy kiểm thử thực tế trên AWS Learner Lab, chụp minh chứng Console và tổng hợp báo cáo Markdown theo chỉ đạo của sinh viên.

### 10.3. Kế hoạch Tuần 3 (Tích hợp, Bảo mật, Giám sát & Giao diện Before/After)
1. Triển khai **AWS Step Functions (`STANDARD` State Machine)** + `trigger` & `router` Lambda: tự động kích hoạt khi upload file vào `s3://.../input/`, rẽ nhánh Ảnh/Video, có `Retry` (throttling) và `Catch` (file lỗi/sai định dạng).
2. Xây dựng `api_viewer` Lambda (tạo **Presigned GET/PUT URL** hết hạn 15 phút) và trang web tĩnh **so sánh Before / After dạng thanh trượt (Image Slider)** + trình phát song song Video.
3. Tạo **Amazon CloudWatch Dashboard** (Invocations, Duration, Errors của cả 2 Lambda + Step Functions) và **CloudWatch Alarm** cảnh báo lỗi, đồng bộ toàn bộ vào CloudFormation `iac/template.yaml`.
