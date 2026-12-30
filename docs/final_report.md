# BÁO CÁO TỔNG KẾT CUỐI KỲ – PHASE 1
## Automatic Face Blurring to Protect Privacy in Images/Video

- **Môn học:** Điện toán Đám mây (Đợt 2, Học kỳ 1 – Năm học 2026–2027) — Trường Đại học Sư phạm Kỹ thuật TP.HCM (HCMUTE)
- **Giảng viên hướng dẫn (GVHD):** Huỳnh Xuân Phụng
- **Sinh viên thực hiện (Nhóm 1 thành viên – Solo):** Trần Thiên Bảo — MSSV `24110162` (`24110162@student.hcmute.edu.vn`)
- **Nhóm đề tài:** AI/ML — Bảo vệ quyền riêng tư tự động trong Ảnh và Video trên nền tảng AWS Serverless
- **Môi trường triển khai thực tế:** AWS Academy Learner Lab (`Account ID: 9818-8741-8173`, `Region: us-east-1` – N. Virginia)
- **Kho mã nguồn GitHub (nhánh `main`):** https://github.com/thienbao184841-debug/Automatic-Face-Blurring
- **Video Demo thực tế (`06:30` ≤ 10 phút, Full HD `1080p`):** https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing
- **Ngày hoàn tất báo cáo:** `30/12/2026` *(trước hạn `01/01/2027`)*

---

## Tóm Tắt Điều Hành (Executive Summary)

Đồ án **Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)** thiết kế, triển khai và kiểm chứng một hệ thống **100% Serverless-First** trên **AWS Academy Learner Lab (`us-east-1`)** nhằm tự động phát hiện và làm mờ **khuôn mặt người** cùng **biển số xe** trong cả **ảnh tĩnh** và **video**, bảo vệ quyền riêng tư (PII – Personally Identifiable Information) trước khi lưu trữ hoặc chia sẻ dữ liệu đa phương tiện.

Sau 4 tuần triển khai độc lập (**`43.5 giờ`** worklog thực tế, **`21+` commits** minh bạch trên GitHub), toàn bộ phạm vi Phase 1 đã hoàn thành **100%** với các kết quả định lượng kiểm chứng trực tiếp trên AWS thật:

| Hạng mục cốt lõi | Kết quả đạt được (Khớp 100% tệp JSON minh chứng) | Minh chứng nguồn |
| :--- | :--- | :--- |
| **Hạ tầng IaC (CloudFormation)** | Stack `face-blurring-phase1`: **21 Resources, 21 Outputs**, `LabRole` duy nhất, `us-east-1`, gắn đủ Tags `Project`/`Owner`, 0 circular dependency | `iac/template.yaml`, `evidence/week3/01-cloudformation-week3-stack.png` |
| **Kiểm thử Đơn vị (Unit Tests)** | **`29 / 29 PASS`** (15 tests lõi xử lý ảnh Tuần 2 + 14 tests điều phối/API Tuần 3, mock `boto3`) | `tests/test_image_processor.py`, `tests/test_week3_components.py` |
| **Batch 18 Ảnh (Live AWS)** | **`18 / 18 SUCCEEDED`**, **`30`** khuôn mặt, **`5`** biển số (`35` vùng mờ), **`3/3` ảnh `edge_no_target` = `0`** (0% False Positive), độ trễ `avg = 1579.42 ms`, `p50 = 1532.59 ms`, `p95 = 1908.72 ms` | `evidence/week2/batch_results_18_images.json` |
| **Video 2 Clip (FFmpeg Layer)** | **`2 / 2 SUCCEEDED`** (`vid_01`: `31382.02 ms`, max `9` mặt; `vid_02`: `22990.18 ms`, max `2` biển số `16 AP`/`330 P4`/`JSP-257`/`MO-36`), lấy mẫu `2.0 fps` tiết kiệm **`89.2%`** API calls, padding `15%` | `evidence/week2/video_results_2_videos.json` |
| **Step Functions E2E & Bảo mật** | **`4 / 4` ca tự động PASS** (Image `4996.0 ms`, Video `28569.0 ms`, Invalid `.txt` qua `Catch/RecordFailure` `690.0 ms`, Presigned PUT `1907.0 ms`); **Presigned GET `200` vs Direct S3 URL `403 AccessDenied`**; chặn `.exe` `400` | `evidence/week3/e2e_stepfunctions_results.json` |
| **Thí nghiệm Multi-Scale (`< 80 px`)** | Chứng minh giới hạn quang học `< 15 px` trên `img_13`–`15` (`0` FP biển báo/chữ xe), `img_16 = 0` ở cả 3 cấu hình; trên `img_09` Config B (Tiled 2×2 + NMS) phát hiện thêm biển nền xa `16 AP` (`1 → 2` biển, `+100%` plate recall) với trade-off `4×` chi phí (`$12.00` vs `$3.00` / 1.000 ảnh) | `evidence/week3/multiscale_experiment_results.json` |
| **Benchmark 3 mức RAM Lambda** | Đo trực tiếp từ CloudWatch `REPORT` line (`512` / `1024` / `2048 MB`): Peak RAM chỉ **`122 MB`**, nút thắt là I/O Rekognition (~`83%`–`88%`), khuyến nghị **`512 MB`** tối ưu chi phí (`$0.1580`/10k ảnh) hoặc **`1024 MB`** cân bằng độ trễ (`1643.57 ms` warm avg, `$0.2760`/10k ảnh) | `evidence/week4/ram_benchmark_results.json`, `evidence/week4/ram_benchmark_chart.png` |
| **Video Demo & Dọn dẹp cuối khóa** | Video Demo **`06:30`** Full HD `1080p` xem công khai; đã chạy `.\iac\destroy.ps1` xác nhận **`0` tài nguyên tồn đọng** (`DELETE_COMPLETE` lúc `2026-12-30T14:03:43Z`), **Chi phí cuối khóa: `$1.59` / `$50.00`** (**`3.18%`** ngân sách) | `docs/demo_script.md`, `evidence/week4/cleanup_verification.json`, `evidence/week4/04-final-cost-end-of-course.png` |

---

## Chương 1. Giới Thiệu Bài Toán, Phạm Vi Phase 1 & Ràng Buộc Môi Trường

### 1.1. Bối cảnh và động lực bảo vệ quyền riêng tư
Trong các hệ thống thu thập ảnh đường phố, camera hành trình, dữ liệu đào tạo mô hình AI hoặc kho lưu trữ truyền thông công cộng, hình ảnh khuôn mặt người qua đường và biển số phương tiện là dữ liệu định danh cá nhân (PII) nhạy cảm. Việc làm mờ thủ công tốn nhiều nhân lực, dễ bỏ sót và không đáp ứng quy mô lớn. Xây dựng một pipeline đám mây **tự động hoàn toàn theo sự kiện (Event-Driven Serverless)** giúp:
- Tự động kích hoạt ngay khi tệp ảnh hoặc video được tải lên kho lưu trữ.
- Che mờ nhất quán cả khuôn mặt lẫn biển số xe, đồng thời hạn chế làm mờ nhầm chữ thông thường (biển báo giao thông, logo quảng cáo) hay phong cảnh không có đối tượng.
- Kiểm soát chặt chẽ quyền truy cập dữ liệu gốc và dữ liệu đầu ra (không công khai S3 bucket), ghi nhận đầy đủ log giám sát và tối ưu chi phí theo lượt sử dụng thực tế (*pay-per-use*).

### 1.2. Phạm vi triển khai Phase 1 (4 tuần)
Phạm vi Phase 1 tập trung hoàn thiện một MVP vận hành đầy đủ End-to-End trên AWS:
1. **Tuần 1:** Thiết kế kiến trúc, nghiên cứu giới hạn kỹ thuật dịch vụ AWS, triển khai nền tảng S3 bằng IaC (CloudFormation) và xây dựng bộ dữ liệu kiểm thử công khai hợp pháp.
2. **Tuần 2:** Hiện thực và triển khai lõi xử lý ảnh (`image_processor` + Pillow Layer) và nhánh nâng cao xử lý video (`video_processor` + FFmpeg Static Layer), chạy batch test 18 ảnh + 2 video thật trên AWS.
3. **Tuần 3:** Tích hợp điều phối tự động **AWS Step Functions** (`trigger`, `router`, `Choice`, `Retry`/`Catch`, `RecordFailure`), xây dựng API Presigned URL (`api_viewer`), giao diện trực quan hóa Before/After (`web/index.html`), hệ thống giám sát **CloudWatch Dashboard & Alarms**, và thí nghiệm mở rộng **Multi-Scale / Tiled Detection** cho đối tượng nhỏ dưới `80 px`.
4. **Tuần 4:** Thực nghiệm **Benchmark 3 mức RAM Lambda (`512` / `1024` / `2048 MB`)**, cập nhật sơ đồ kiến trúc End-to-End, quay **Video Demo sống ≤ 10 phút**, chạy `.\iac\destroy.ps1` dọn sạch 100% tài nguyên sau demo, chốt báo cáo chi phí cuối khóa và tổng kết Phase 1.

### 1.3. Bộ dữ liệu kiểm thử công khai hợp pháp
Toàn bộ dữ liệu thử nghiệm được thu thập tự động qua Wikimedia Commons API (`scripts/fetch_test_data.py`), tuân thủ nghiêm ngặt bản quyền học thuật (Public Domain, CC0, CC BY 2.0, CC BY-SA 2.0/3.0/4.0) và không sử dụng ảnh riêng tư chưa xin phép (chi tiết nguồn từng tệp lưu tại `test_data/DATA_SOURCES.md`):

| Nhóm kịch bản | Danh sách tệp | Số lượng | Mục tiêu kiểm thử |
| :--- | :--- | :-: | :--- |
| **1 khuôn mặt rõ (`face_single`)** | `img_01` – `img_04` | 4 ảnh | Xác minh độ chính xác tọa độ & padding `8%` trên chân dung đơn |
| **Nhiều khuôn mặt (`face_group`)** | `img_05` – `img_08` | 4 ảnh | Kiểm thử ảnh đông người (tối đa `9` khuôn mặt/ảnh), khuôn mặt nhỏ nền sau |
| **Xe có biển số (`plate_car`)** | `img_09` – `img_12` | 4 ảnh | Kiểm thử bộ lọc biển số thông minh, biển nghiêng (`JSP-257`), đa biển số (`330 P4`, `MO-36`) |
| **Đường phố hỗn hợp (`street_mixed`)** | `img_13` – `img_15` | 3 ảnh | Kiểm thử cảnh rộng nhiều biển báo (`E 180 St`, `BOSTON RD`) & chữ xe tải (`AXXION`), đối tượng xa `< 15 px` |
| **Biên không mục tiêu (`edge_no_target`)** | `img_16` – `img_18` | 3 ảnh | **Bắt buộc trả về rỗng (`0` mặt, `0` biển số)** để chống False Positive |
| **Video 720p (`videos`)** | `vid_01_faces_conference.mp4`, `vid_02_cars_plates.mp4` | 2 video | Video `1280×720`, `20 fps`, `6.0 s` (`120 frames`), chuẩn `H.264 (yuv420p)` kiểm thử FFmpeg keyframe sampling `2.0 fps` |

### 1.4. Đối chiếu tuân thủ 100% ràng buộc AWS Academy Learner Lab (`constraints.md`)

| Ràng buộc bắt buộc | Thực tế triển khai trong dự án | Trạng thái |
| :--- | :--- | :-: |
| Chỉ triển khai tại `us-east-1` hoặc `us-west-2` | 100% tài nguyên tại **`us-east-1` (N. Virginia)** | Đạt 100% |
| **KHÔNG** tạo IAM User / IAM Role mới; chỉ dùng `LabRole` | 100% 5 Lambda Functions & Step Functions dùng `arn:aws:iam::981887418173:role/LabRole` | Đạt 100% |
| **KHÔNG** sử dụng GPU / EC2 chạy ngầm tốn tiền | 100% Serverless (S3, Lambda, Rekognition, Step Functions, CloudWatch); `0` EC2/EBS | Đạt 100% |
| Quản lý toàn bộ hạ tầng bằng IaC | AWS CloudFormation `iac/template.yaml` + `iac/deploy.ps1` + `iac/destroy.ps1` | Đạt 100% |
| Gắn đủ Tags `Project` & `Owner` cho mọi tài nguyên hỗ trợ | `Project=Automatic-Face-Blurring`, `Owner=24110162` (tất cả tài nguyên IaC) | Đạt 100% |
| Bảo mật dữ liệu: S3 Block Public Access = ON, mã hóa SSE-S3 | Bật đủ 4 cờ Block Public Access, `AES256`, truy cập web qua Presigned URL giới hạn thời gian | Đạt 100% |
| Dọn sạch tài nguyên sau demo & tổng chi phí trong `$50` | Đã chạy `.\iac\destroy.ps1` (`DELETE_COMPLETE`), **Chi phí cuối khóa: `$1.59` / `$50.00` (`3.18%`)** | Đạt 100% |

---

## Chương 2. Kiến Trúc Hệ Thống Serverless-First & Lựa Chọn Dịch Vụ AWS

### 2.1. Sơ đồ kiến trúc tổng thể End-to-End (Phase 1)

![Sơ đồ Kiến trúc AWS Serverless End-to-End – Phase 1](../architecture/diagram.png)

Luồng dữ liệu và điều khiển chi tiết giữa các thành phần được mô tả trực quan qua sơ đồ Mermaid dưới đây:

```mermaid
flowchart LR
    User["Người dùng / Trình duyệt<br/>web/index.html"]
    API["Lambda: face-blurring-api-viewer<br/>(Function URL + Presigned GET 15m / PUT 5m)"]
    S3In["Amazon S3 (Private, AES256)<br/>input/ (prefix filter)"]
    Trigger["Lambda: face-blurring-trigger<br/>(S3 Event -> StartExecution)"]
    SFN_Route["Step Functions: ValidateAndRoute<br/>Lambda: face-blurring-router"]
    Choice{"RouteByMediaType<br/>Choice State"}
    ImgFn["Lambda: face-blurring-image-processor<br/>(1024 MB, 60s, Pillow Layer, Pad 8%)"]
    VidFn["Lambda: face-blurring-video-processor<br/>(2048 MB, /tmp 2048 MB, 300s,<br/>Pillow + FFmpeg Layer, 2 fps, Pad 15%)"]
    Rek["Amazon Rekognition<br/>DetectFaces / DetectLabels / DetectText"]
    S3Out["Amazon S3 (Private, AES256)<br/>output/ & metadata/"]
    ErrFn["MarkFailureAction -> RecordFailure<br/>metadata/*.error.json + Fail State"]
    CW["Amazon CloudWatch<br/>5 Log Groups (14d) + Dashboard (4 widgets)<br/>+ 2 Alarms"]

    User -- "POST /upload-url" --> API
    API -- "Presigned PUT (5m)" --> User
    User -- "PUT trực tiếp" --> S3In
    S3In -- "s3:ObjectCreated:* (prefix input/)" --> Trigger
    Trigger -- "StartExecution (tên duy nhất)" --> SFN_Route
    SFN_Route --> Choice
    Choice -- "IMAGE (<= 15 MB)" --> ImgFn
    Choice -- "VIDEO (<= 50 MB)" --> VidFn
    Choice -- "UNSUPPORTED / Size lỗi" --> ErrFn
    ImgFn -- "Retry (3x exp) / Catch" --> ErrFn
    VidFn -- "Retry (2x exp) / Catch" --> ErrFn
    ImgFn <--> Rek
    VidFn <--> Rek
    ImgFn --> S3Out
    VidFn --> S3Out
    ErrFn --> S3Out
    API -- "Đọc metadata/ & ký Presigned GET (15m)" --> S3Out
    User -- "GET /items & Xem Before/After" --> API
    Trigger -. "JSON Logs" .-> CW
    SFN_Route -. "JSON Logs" .-> CW
    ImgFn -. "JSON Logs" .-> CW
    VidFn -. "JSON Logs" .-> CW
    API -. "JSON Logs" .-> CW
```

### 2.2. Bảng lựa chọn dịch vụ AWS & cấu hình triển khai

| Dịch vụ AWS | Tài nguyên thực tế (Physical ID) | Cấu hình cốt lõi | Lý do lựa chọn & vai trò |
| :--- | :--- | :--- | :--- |
| **Amazon S3** | `face-blurring-media-24110162-2026` | Block Public Access (4/4 ON), SSE-S3 `AES256`, CORS (`GET`/`PUT`/`HEAD`), Lifecycle `temp/` 1 ngày, Event `prefix: input/` | Lưu trữ tập trung bền vững, chi phí cực thấp, tách biệt rõ prefix `input/`, `output/`, `metadata/`, `temp/`, `artifacts/` để tránh kích hoạt đệ quy |
| **AWS Lambda (Trigger)** | `face-blurring-trigger` | Python `3.12`, `256 MB`, `30 s`, `LabRole` | Tiếp nhận S3 Event từ `input/`, bỏ qua folder marker (`/`), giải mã URL key và gọi `stepfunctions.start_execution` |
| **AWS Lambda (Router)** | `face-blurring-router` | Python `3.12`, `256 MB`, `30 s`, `LabRole` | Gọi `s3.head_object` kiểm tra giới hạn kích thước (ảnh `≤ 15 MB`, video `≤ 50 MB`), phân loại `IMAGE`/`VIDEO`/`UNSUPPORTED`; kiêm nhánh `action="record_failure"` ghi `metadata/*.error.json` |
| **AWS Lambda (Image)** | `face-blurring-image-processor` | Python `3.12`, `1024 MB`, `60 s`, `PillowLayer`, `LabRole` | Gọi 3 API Rekognition, lọc biển số, làm mờ Pillow (padding `8%`, EXIF-safe), lưu ảnh `output/` & JSON `metadata/` |
| **AWS Lambda (Video)** | `face-blurring-video-processor` | Python `3.12`, `2048 MB`, `/tmp 2048 MB`, `300 s`, `PillowLayer` + `FfmpegLayer`, `LabRole` | Tách frame FFmpeg, lấy mẫu `2.0 fps` (`-89.2%` API), làm mờ padding `15%`, mã hóa lại `H.264` giữ audio (nếu có) |
| **AWS Lambda (API Viewer)** | `face-blurring-api-viewer` + Function URL | Python `3.12`, `256 MB`, `30 s`, `AuthType: NONE` + `InvokedViaFunctionUrl`, `LabRole` | Cung cấp 3 route nhẹ (`GET /health`, `GET /items`, `POST /upload-url`) sinh S3 Presigned URL không cần dựng API Gateway tốn thêm cấu hình phức tạp |
| **AWS Step Functions** | `face-blurring-pipeline` | `STANDARD`, 7 states, `LabRole`, `Retry` exponential backoff + `Catch` | Điều phối trực quan luồng xử lý Ảnh/Video, tự động thử lại lỗi mạng/throttle Rekognition và cô lập lỗi vào `RecordFailure` |
| **Amazon Rekognition** | Managed AI API (`us-east-1`) | `DetectFaces`, `DetectLabels`, `DetectText` | Dịch vụ AI quản lý sẵn, không cần huấn luyện/duy trì máy chủ GPU, chi phí `$1.00 / 1.000` calls |
| **Amazon CloudWatch** | 5 Log Groups (`14d`), Dashboard `face-blurring-operations`, 2 Alarms | 4 Widgets + 2 Alarms (`Errors >= 1`, `ExecutionsFailed >= 1`) | Quan sát toàn bộ độ trễ, số lượt gọi, tỷ lệ lỗi và cảnh báo tức thời khi pipeline thất bại |
| **AWS CloudFormation** | Stack `face-blurring-phase1` | **21 Resources, 21 Outputs**, `iac/template.yaml` | Quản lý vòng đời hạ tầng lặp lại (`deploy.ps1` / `destroy.ps1`), tương thích 100% SCP Learner Lab |

### 2.3. Hai quyết định kiến trúc thực chiến từ giới hạn AWS Learner Lab
1. **Chuyển từ Terraform sang AWS CloudFormation (Tuần 1, commit `102acc2` & `db89046`):** Khi chạy thử `Terraform v1.17.2 (AWS Provider v5.100.0)` để khởi tạo S3 bucket, Organization SCP của AWS Academy Learner Lab từ chối quyền `s3:GetBucketObjectLockConfiguration` (hàm Provider tự động gọi sau khi tạo bucket), khiến `terraform apply` thất bại. Chuyển toàn bộ IaC sang **AWS CloudFormation (`iac/template.yaml`)** giải quyết triệt để lỗi SCP, vẫn quản lý 100% 21 tài nguyên và tự động gắn thẻ `Project`/`Owner`.
2. **Xử lý chính sách bảo mật mới `InvokedViaFunctionUrl` trên Lambda Function URL (Tuần 3, commit `7de87fe`):** Theo cập nhật bảo mật mới của AWS cho Lambda Function URL chế độ `AuthType: NONE`, ngoài quyền `lambda:InvokeFunctionUrl`, tài nguyên bắt buộc phải bổ sung thêm quyền `lambda:InvokeFunction` có điều kiện `InvokedViaFunctionUrl: true` (`ApiViewerInvokeViaUrlPermission`), nếu thiếu sẽ trả về HTTP `403 Forbidden`. Đồng thời, đặt `INCLUDE_CORS_HEADERS=false` trong biến môi trường hàm để tránh trùng lặp header `Access-Control-Allow-Origin` với cấu hình CORS của Function URL.

---

## Chương 3. Chi Tiết Cài Đặt Kỹ Thuật

### 3.1. Chuyển đổi tọa độ Rekognition (Padding `8%` chống IEEE-754) & làm mờ thích ứng
Amazon Rekognition trả về `BoundingBox` dạng tỉ lệ chuẩn hóa `[0, 1]` gồm `Left` ($L$), `Top` ($T$), `Width` ($W_b$), `Height` ($H_b$). Với ảnh kích thước $(W, H)$ và hệ số lề an toàn $p = 0.08$ (ảnh) hoặc $p = 0.15$ (video), công thức quy đổi sang tọa độ pixel $(x_1, y_1, x_2, y_2)$ trong `src/image_processor/blur_utils.py` là:

$$x_1 = \max\Big(0,\; \lfloor \operatorname{round}((L - p \cdot W_b) \cdot W,\; 9) \rfloor\Big)$$
$$y_1 = \max\Big(0,\; \lfloor \operatorname{round}((T - p \cdot H_b) \cdot H,\; 9) \rfloor\Big)$$
$$x_2 = \min\Big(W,\; \lceil \operatorname{round}((L + (1 + p) \cdot W_b) \cdot W,\; 9) \rceil\Big)$$
$$y_2 = \min\Big(H,\; \lceil \operatorname{round}((T + (1 + p) \cdot H_b) \cdot H,\; 9) \rceil\Big)$$

- **Xử lý lỗi số học IEEE-754:** Phép nhân nhị phân như `(0.2 + 1.08 * 0.25) * 1000` cho ra `470.00000000000006`, khiến `math.ceil` làm tròn thừa thành `471`. Việc áp dụng `round(..., 9)` trước `floor`/`ceil` triệt tiêu hoàn toàn sai số dấu phẩy động.
- **Chuẩn hóa EXIF Orientation:** Trước khi làm mờ, ảnh luôn đi qua `ImageOps.exif_transpose(image)` để đồng bộ hệ trục tọa độ với Rekognition khi ảnh chụp từ điện thoại có thẻ xoay EXIF.
- **Làm mờ thích ứng (Adaptive GaussianBlur / Pixelate):** Bán kính mờ Gaussian tự tính theo kích thước vùng mục tiêu: `radius = max(12.0, min(40.0, min(box_w, box_h) * 0.22))` (hỗ trợ tùy chọn `blur_method="pixelate"`), đảm bảo khuôn mặt nhỏ hay cận cảnh đều bị che kín không thể nhận diện lại.

### 3.2. Thuật toán lọc biển số thông minh & Cổng chống nhận nhầm (Anti-False-Positive Gate)
Nếu chỉ dựa vào `DetectText`, hệ thống sẽ làm mờ nhầm biển báo giao thông, số nhà hoặc chữ quảng cáo. Ngược lại, nếu chỉ dựa vào `DetectLabels("License Plate")`, một số biển số nghiêng hoặc nhỏ sẽ bị bỏ sót. Giải pháp kết hợp hai lớp trong `extract_license_plate_detections()`:
1. **Cổng bối cảnh phương tiện (Anti-FP Gate):** Kiểm tra `DetectLabels` có tồn tại nhãn `License Plate` hoặc nhóm phương tiện (`Car`, `Vehicle`, `Truck`, `Motorcycle`, `Automobile`, `Bus`, `Van`, `Pickup Truck`) với ngưỡng `confidence >= 70%` hay không. Nếu **không có bất kỳ xe hay nhãn biển số nào**, hàm lập tức trả về danh sách rỗng — đảm bảo **0% False Positive** trên các ảnh phong cảnh/văn bản (`edge_no_target`).
2. **Hợp nhất đa tín hiệu & Regex biển số:**
   - **Tín hiệu 1 (`detect_labels+detect_text`):** Lấy box từ `License Plate`, mở rộng hợp nhất với các dòng `DetectText` (`LINE`, `confidence >= 70%`) giao cắt trực tiếp (khắc phục trường hợp tiêu đề phụ `"Alberta"` trên đỉnh biển số nghiêng `JSP-257` của `img_09_plate_car.jpg` — commit `0249395`).
   - **Tín hiệu 2 (`detect_text+vehicle_label`):** Với các dòng chữ nằm gọn bên trong bounding box của phương tiện (`Car`/`Vehicle`), áp dụng bộ lọc định dạng regex biển số (độ dài 4–12 ký tự, chứa cả chữ cái và chữ số, loại trừ số điện thoại dạng `516.676.`, tên đường `E 180 St`, `BOSTON RD` và khẩu hiệu quảng cáo `AXXION`), rồi gộp trùng bằng IoU.

### 3.3. Nhánh xử lý Video FFmpeg (Keyframe Sampling `2.0 fps` & chuẩn hóa H.264)
Trong `src/video_processor/handler.py` (kết hợp `FfmpegLayer` chứa static binary `bin/ffmpeg` & `bin/ffprobe` đóng gói chuẩn Linux x86_64):
- **Tối ưu chi phí API bằng Keyframe Sampling (`2.0 fps`):** Thay vì gọi Rekognition cho toàn bộ `120 frames` của video `6.0 s` (`20 fps`), hàm chỉ trích xuất và gọi Rekognition trên **`13 keyframes`** (cứ `0.5 s` lấy 1 frame + frame cuối), rồi lan truyền (carry-forward) vùng bounding box cho các frame kề nhau với **padding tăng lên `15%`** nhằm bù trừ chuyển động giữa hai keyframe. Chiến lược này cắt giảm **`89.2%`** số lượt gọi Rekognition (`13` so với `120` frames).
- **Tương thích trình duyệt HTML5 (`H.264` + `faststart`):** Quá trình ghép frame sử dụng bộ mã `libx264` (`-pix_fmt yuv420p -movflags +faststart`) giữ nguyên kênh audio gốc (nếu có). Ở Tuần 4 (commit `4f0d34e`), toàn bộ video đầu vào `test_data/videos/*.mp4` (ban đầu mã hóa `mp4v` khiến Chrome `<video>` bị màn hình đen) cũng được chuẩn hóa sang `H.264` và bổ sung `.load()` trong `web/index.html`, giúp trình phát **Before / After đồng bộ** chạy mượt trên trình duyệt.

### 3.4. Điều phối AWS Step Functions, Presigned URL API & Giao diện `web/index.html`
- **State Machine `face-blurring-pipeline` (`STANDARD`, 7 states):**
  `ValidateAndRoute` (`router`) → `RouteByMediaType` (`Choice`: `IMAGE` / `VIDEO` / Default) → `ProcessImage` (Retry 3 lần, `IntervalSeconds: 2`, `BackoffRate: 2.0`) hoặc `ProcessVideo` (Retry 2 lần, `IntervalSeconds: 3`, `BackoffRate: 2.0`) → nhánh `Catch` & `Default` đi qua `MarkFailureAction` (`Pass`) → `RecordFailure` (`router` với `action="record_failure"` ghi `metadata/<stem>.error.json` và log `level=ERROR`) → `PipelineFailed` (`Fail`).
- **Presigned URL API (`src/api_viewer/handler.py`):**
  - `GET /health`: Trả trạng thái dịch vụ, cấu hình bucket, thời hạn chữ ký (`900 s` GET, `300 s` PUT) và whitelist phần mở rộng (`.jpg`, `.jpeg`, `.png`, `.mp4`, `.mov`, `.avi`, `.mkv`).
  - `GET /items`: Tổng hợp KPI từ `metadata/*.json` & `metadata/*.error.json`, tạo **Presigned GET URL có hạn 15 phút** cho cả ảnh/video gốc (`input/`) và bản đã làm mờ (`output/`).
  - `POST /upload-url`: Làm sạch tên tệp (chống path traversal), kiểm tra whitelist phần mở rộng (từ chối `.exe`/`.txt` bằng HTTP `400`), và cấp **Presigned PUT URL có hạn 5 phút** để trình duyệt đẩy trực tiếp lên `s3://<bucket>/input/`.
- **Giao diện tĩnh `web/index.html`:** Chạy trực tiếp trên trình duyệt không cần backend server hay AWS credentials phía client; tích hợp thẻ KPI tổng quan, form Upload trực tiếp kèm polling tự động chờ Step Functions hoàn tất, thanh trượt so sánh **Before / After Slider** mượt mà cho ảnh, bộ phát **Video Before/After đồng bộ (Play/Pause/Seek/Speed)** và thẻ hiển thị chi tiết JSON metadata hoặc thông báo lỗi từ `RecordFailure`.

---

## Chương 4. Bảo Mật, Giám Sát CloudWatch & Hạ Tầng Dưới Dạng Mã (IaC)

### 4.1. Kiến trúc bảo mật nhiều lớp
1. **Kho lưu trữ riêng tư tuyệt đối:** Amazon S3 bucket `face-blurring-media-24110162-2026` bật đủ 4 cờ `PublicAccessBlockConfiguration` (`BlockPublicAcls`, `IgnorePublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets`) và mã hóa phía máy chủ **SSE-S3 (`AES256`)**. Kết quả kiểm chứng trực tiếp ở Tuần 3 (`e2e_stepfunctions_results.json`) cho thấy:
   - Truy cập qua **Presigned GET URL** của `api_viewer`: HTTP **`200 OK`** (`493,163 bytes`).
   - Truy cập trực tiếp URL S3 (`https://face-blurring-media-24110162-2026.s3.us-east-1.amazonaws.com/output/e2e_img_09.jpg`): HTTP **`403 Forbidden (AccessDenied)`**.
2. **Không lưu AWS credentials trên client hay Git:** Trình duyệt chỉ giao tiếp qua Presigned URL ngắn hạn (`5 phút` PUT / `15 phút` GET); toàn bộ khóa phiên AWS nằm ngoài repo (`~/.aws/credentials`), đã loại trừ bằng `.gitignore`.
3. **Tuân thủ IAM tối thiểu của Learner Lab:** Mọi Lambda và Step Functions chỉ gán `LabRole` có sẵn, không tạo bất kỳ IAM User/Access Key mới nào.
4. **Kiểm soát đầu vào & quản trị vòng đời:** Chặn phần mở rộng lạ ngay ở tầng API (`400`) và tầng `router` (`UNSUPPORTED` → `RecordFailure`), giới hạn dung lượng `≤ 15 MB` ảnh / `≤ 50 MB` video, Lifecycle rule tự xóa thư mục tạm `temp/` sau `1 ngày`.

### 4.2. Hệ thống giám sát CloudWatch (Structured Logs, Dashboard & Alarms)
- **5 CloudWatch Log Groups** (`RetentionInDays: 14`): `/aws/lambda/face-blurring-trigger`, `.../router`, `.../image-processor`, `.../video-processor`, `.../api-viewer`. Mỗi lần xử lý xuất đúng một dòng **Structured JSON Log** chuẩn hóa chứa `event`, `level`, `request_id`, `source_key`, `faces_detected`, `plates_detected`, `metrics_ms` giúp truy vấn tức thời bằng CloudWatch Logs Insights.
- **CloudWatch Dashboard `face-blurring-operations`:** Gồm **4 widgets** theo dõi thời gian thực: (1) Tổng lượt gọi 5 Lambda Functions, (2) Độ trễ xử lý Ảnh/Video (`Average` & `p95`), (3) Tỷ lệ lỗi & Throttle của 5 Lambda, và (4) Thống kê thực thi Step Functions (`ExecutionsStarted`, `ExecutionsSucceeded`, `ExecutionsFailed`).
- **2 CloudWatch Alarms:**
  1. `face-blurring-image-processor-errors`: Kích hoạt khi lỗi hàm `image_processor >= 1` trong 5 phút.
  2. `face-blurring-sfn-executions-failed`: Kích hoạt khi `ExecutionsFailed >= 1` trong 5 phút. Trong bài kiểm thử E2E tệp `e2e_invalid.txt` (Tuần 3), Alarm này đã **chuyển thực tế từ `OK` → `ALARM` (`1.0 >= 1.0`) rồi tự phục hồi về `OK`**, chứng minh cơ chế cảnh báo hoạt động thật 100%.

### 4.3. Quản trị hạ tầng CloudFormation (`iac/template.yaml`) & Giải pháp Zero Circular Dependency
File `iac/template.yaml` triển khai trọn gói **21 Resources** và xuất **21 Outputs** qua một lệnh duy nhất `.\iac\deploy.ps1` (tự động build zip, tải lên `artifacts/` kèm hash SHA-256 ép cập nhật phiên bản mới, sau đó chạy `aws cloudformation deploy`).
- **Giải pháp triệt tiêu Circular Dependency (Tuần 3, commit `85132ea`):** Trong CloudFormation, nếu `MediaBucket` cấu hình `NotificationConfiguration` trỏ tới `!GetAtt TriggerFunction.Arn`, trong khi `TriggerS3InvokePermission` và các Lambda lại `!Ref MediaBucket`, CloudFormation sẽ báo lỗi phụ thuộc vòng. Đồ án giải quyết gọn bằng cách: (a) sử dụng tên bucket xác định `!Sub "face-blurring-media-${BucketSuffix}"` cho biến môi trường Lambda và `SourceArn` dạng literal trên `TriggerS3InvokePermission`; (b) dùng `!Select [0, [!GetAtt TriggerFunction.Arn, !Ref TriggerS3InvokePermission]]` trong nhánh điều kiện `!If [DeployOrchestration, ...]` để đảm bảo Permission luôn tạo xong trước khi S3 gắn Event Notification.

---

## Chương 5. Tổng Hợp Kết Quả Kiểm Thử & Thực Nghiệm Định Lượng

> Toàn bộ số liệu dưới đây được đối chiếu chính xác từng chữ số với các tệp JSON kết quả chạy thật trên AWS (`us-east-1`, Account `981887418173`) lưu tại thư mục `evidence/`.

### 5.1. Kiểm thử Đơn vị Tự động (Unit Testing – `pytest -v`)
Bộ kiểm thử gồm **29 ca kiểm thử** chạy hoàn toàn offline với mock `boto3` (`tests/test_image_processor.py`: 15 tests; `tests/test_week3_components.py`: 14 tests), đạt **`29 / 29 PASS` (100%, 0 regression)** xuyên suốt Tuần 2 đến Tuần 4:
- Kiểm chứng công thức tọa độ padding `8%` (gồm cả test sai số IEEE-754 và clamp biên `[0, W] × [0, H]`), làm mờ Gaussian/Pixelate & xoay EXIF.
- Kiểm chứng lọc biển số (`DetectLabels` + `DetectText` + regex), hợp nhất chữ phụ biển nghiêng và trả về rỗng với `edge_no_target`.
- Kiểm chứng `router` (phân loại Ảnh/Video/Unsupported, quá dung lượng `> 15 MB` / `> 50 MB`, chế độ `record_failure`), `trigger` (lọc prefix `input/`, bỏ qua folder marker `/`, giải mã URL có dấu cách), và `api_viewer` (`/health`, `/items` Presigned GET, `/upload-url` Presigned PUT, chặn `.exe` trả `400`, path traversal, `404` route lạ).

### 5.2. Kết quả Batch Test 18 Ảnh (Live AWS Lambda – `evidence/week2/batch_results_18_images.json`)
- **Tổng quan:** **`18 / 18 SUCCEEDED`** (`100%`), tổng **`30` khuôn mặt**, **`5` biển số** (`35` vùng mờ), **`3 / 3` ảnh `edge_no_target` trả về rỗng (`0` mặt, `0` biển số)**.
- **Phân bố độ trễ (`total_ms`):** `min = 991.2 ms`, **`avg = 1579.42 ms`**, **`p50 = 1532.59 ms`**, **`p95 = 1908.72 ms`**, `max = 2074.37 ms`.

| # | Tệp ảnh | Nhóm kịch bản | Kích thước (px) | Mặt | Biển số | Vùng mờ | Rekognition (ms) | Blur (ms) | Tổng (ms) | Ghi chú biển số / kết quả |
| :-: | :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| 1 | `img_01_face_single.jpg` | 1 khuôn mặt rõ | `1024×1280` | 1 | 0 | 1 | `1499.01` | `242.02` | `1826.43` | Confidence `100.0%` |
| 2 | `img_02_face_single.jpg` | 1 khuôn mặt rõ | `1280×1280` | 1 | 0 | 1 | `1200.56` | `157.51` | `1425.29` | Confidence `100.0%` |
| 3 | `img_03_face_single.jpg` | 1 khuôn mặt rõ | `1024×1235` | 1 | 0 | 1 | `1295.94` | `112.29` | `1478.39` | Confidence `100.0%` |
| 4 | `img_04_face_single.jpg` | 1 khuôn mặt rõ | `1024×1279` | 1 | 0 | 1 | `1251.07` | `112.35` | `1437.93` | Confidence `100.0%` |
| 5 | `img_05_face_group.jpg` | Nhiều khuôn mặt | `1280×850` | 9 | 0 | 9 | `1900.04` | `118.25` | `2074.37` | 9/9 khuôn mặt (`99.96%`–`100%`) |
| 6 | `img_06_face_group.jpg` | Nhiều khuôn mặt | `1280×752` | 3 | 0 | 3 | `1236.29` | `94.00` | `1421.46` | 3/3 khuôn mặt (`100%`) |
| 7 | `img_07_face_group.jpg` | Nhiều khuôn mặt | `1280×638` | 3 | 0 | 3 | `1757.84` | `73.60` | `1908.72` | 3/3 khuôn mặt (`100%`) |
| 8 | `img_08_face_group.jpg` | Nhiều khuôn mặt | `1280×852` | 5 | 0 | 5 | `1316.25` | `93.40` | `1484.03` | 5/5 khuôn mặt (`94.3%`–`100%`) |
| 9 | `img_09_plate_car.jpg` | Xe có biển số rõ | `1280×960` | 4 | 1 | 5 | `1691.31` | `127.19` | `1902.26` | Biển `JSP-257` (`93.68%`) + 4 mặt nền |
| 10 | `img_10_plate_car.jpg` | Xe có biển số rõ | `1280×824` | 2 | 2 | 4 | `1709.44` | `108.92` | `1886.99` | Biển `330 P4`, `MO-36` + 2 mặt nền |
| 11 | `img_11_plate_car.jpg` | Xe có biển số rõ | `1280×594` | 0 | 2 | 2 | `1432.12` | `96.10` | `1571.46` | Biển `330 P4` (`99.06%`), `MO-36` (`98.68%`) |
| 12 | `img_12_plate_car.jpg` | Xe có biển số rõ | `1280×2140` | 0 | 0 | 0 | `1453.77` | `197.96` | `1742.72` | Góc hông xe không lộ biển số |
| 13 | `img_13_street_mixed.jpg` | Đường phố hỗn hợp | `1280×960` | 0 | 0 | 0 | `1234.27` | `100.59` | `1422.92` | Không mờ nhầm biển báo `E 180 St`, `BOSTON RD` |
| 14 | `img_14_street_mixed.jpg` | Đường phố hỗn hợp | `1280×960` | 0 | 0 | 0 | `1470.50` | `82.33` | `1630.76` | Không mờ nhầm chữ xe tải `AXXION`, `516.676.` |
| 15 | `img_15_street_mixed.jpg` | Đường phố hỗn hợp | `1280×960` | 0 | 0 | 0 | `1333.56` | `90.31` | `1493.72` | Không mờ nhầm biển báo phố |
| 16 | `img_16_edge_no_target.jpg` | Không mục tiêu | `1280×853` | **0** | **0** | **0** | `1422.72` | `72.56` | `1582.20` | **PASS** — Trả về rỗng tuyệt đối |
| 17 | `img_17_edge_no_target.jpg` | Không mục tiêu | `1280×312` | **0** | **0** | **0** | `855.99` | `68.63` | `991.20` | **PASS** — Trả về rỗng tuyệt đối |
| 18 | `img_18_edge_no_target.jpg` | Không mục tiêu | `1280×823` | **0** | **0** | **0** | `991.65` | `85.12` | `1148.71` | **PASS** — Trả về rỗng tuyệt đối |

### 5.3. Kết quả Xử lý Video 2 Clip (Live AWS Lambda + FFmpeg – `evidence/week2/video_results_2_videos.json`)

| Tệp video | Thông số đầu vào | Frames / Keyframes | Tiết kiệm API | Đối tượng phát hiện | Extract (ms) | Rekognition (ms) | Blur (ms) | Encode (ms) | Tổng (ms) |
| :--- | :--- | :-: | :-: | :--- | :-: | :-: | :-: | :-: | :-: |
| `vid_01_faces_conference.mp4` | `1280×720`, `20 fps`, `6.0 s`, `2,360,514 B` | `120` / `13` (`2.0 fps`) | **`89.2%`** | Max **`9`** khuôn mặt/frame (`120` frames đã làm mờ) | `1908.11` | `21376.75` | `2363.34` | `5484.76` | **`31382.02`** |
| `vid_02_cars_plates.mp4` | `1280×720`, `20 fps`, `6.0 s`, `2,434,830 B` | `120` / `13` (`2.0 fps`) | **`89.2%`** | Max **`2`** biển số/frame (`16 AP`, `330 P4`, `JSP-257`, `MO-36`; `110` frames mờ) | `1643.39` | `14588.61` | `1519.95` | `4995.28` | **`22990.18`** |

### 5.4. Kết quả Kiểm thử End-to-End Step Functions & Bảo mật Presigned URL (`evidence/week3/e2e_stepfunctions_results.json`)

| Ca kiểm thử E2E | Đầu vào S3 | Step Functions Execution ARN | Trạng thái & Thời gian | Kết quả xác minh thực tế |
| :--- | :--- | :--- | :-: | :--- |
| **Case 1 – Nhánh Ảnh tự động** | `input/e2e_img_09.jpg` (`495,072 B`) | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_img_09-20261221T134447Z-c3421ad0` | `SUCCEEDED` (`4996.0 ms`) | Qua `ValidateAndRoute` → `RouteByMediaType` → `ProcessImage`; `faces=4`, `plates=1 (JSP-257)`, `output_bytes=493,163` |
| **Case 2 – Nhánh Video tự động** | `input/e2e_vid_01.mp4` (`2,360,514 B`) | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_vid_01-20261221T134458Z-6d975097` | `SUCCEEDED` (`28569.0 ms`) | Qua `ValidateAndRoute` → `RouteByMediaType` → `ProcessVideo`; `max_faces=9`, tiết kiệm `89.2%` API, `output_bytes=1,367,275` |
| **Case 3 – File lỗi (Catch/Fail)** | `input/e2e_invalid.txt` (`93 B`) | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_invalid-20261221T134531Z-5a34911b` | `FAILED` có kiểm soát (`690.0 ms`) | Qua `MarkFailureAction` → `RecordFailure` → `PipelineFailed`; ghi `metadata/e2e_invalid.error.json`; kích hoạt Alarm `ALARM → OK` |
| **Case 4 – Presigned PUT & Bảo mật API** | `input/e2e_presigned_img_01.jpg` (`274,119 B`) | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_presigned_img_01-20261221T134547Z-592a35fe` | `SUCCEEDED` (`1907.0 ms`) | `GET /health` `200`, `GET /items` `200` (`23` mục), **Presigned GET `200` vs Direct S3 `403`**, chặn `.exe` `400`, Presigned PUT `200` → `faces=1` |

### 5.5. Thực nghiệm Mở rộng Multi-Scale / Tiled Detection (`evidence/week3/multiscale_experiment_results.json`)
Theo nhận xét Tuần 2 của GVHD về các ảnh phố góc rộng `img_13`–`img_15`, dự án thực nghiệm so sánh **3 cấu hình** trên AWS Rekognition (`tile_grid=2×2`, `overlap=20%`, `NMS IoU >= 0.35`):

| Tập ảnh & Cấu hình | Mặt | Biển số | Tổng mục tiêu (`< 80 px`) | Độ trễ TB (ms) | Số API calls / ảnh | Chi phí ước tính / 1.000 ảnh | Đối chứng `img_16` (FP) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **Nhóm phố góc rộng (`img_13`–`15`) — Config A (Baseline)** | 0 | 0 | 0 (`0`) | `3052.16` | `3` | `$3.00` | `0` |
| **Nhóm phố góc rộng (`img_13`–`15`) — Config B (Tiled 2×2 + NMS)** | 0 | 0 | 0 (`0`) | `6654.24` | `12` | `$12.00` | `0` |
| **Nhóm phố góc rộng (`img_13`–`15`) — Config C (Tiled 2×2 + 2× Lanczos + NMS)** | 0 | 0 | 0 (`0`) | `9256.26` | `12` | `$12.00` | `0` |
| **Nhóm mục tiêu nhỏ thật (`img_08` & `img_09`) — Config A (Baseline)** | 9 | 1 (`JSP-257`) | 10 (`6`) | `2024.43` | `3` | `$3.00` | — |
| **Nhóm mục tiêu nhỏ thật (`img_08` & `img_09`) — Config B (Tiled 2×2 + NMS)** | **9** | **2 (`16 AP`, `JSP-257`)** | **11 (`7`)** | **`6516.61`** | `12` | `$12.00` | — |
| **Nhóm mục tiêu nhỏ thật (`img_08` & `img_09`) — Config C (Tiled 2×2 + 2× Lanczos)** | 8 | 2 (`16 AP`, `JSP-257`) | 10 (`6`) | `8271.73` | `12` | `$12.00` | — |

**Kết luận khoa học từ thực nghiệm Multi-Scale:**
1. **Ngưỡng giới hạn quang học (`< 15 px`):** Trên `img_13`–`15`, người đi bộ và biển số ở xa nhỏ dưới `15 px`, không còn thông tin đặc trưng nên chia tile hay phóng đại Lanczos không thể tái tạo chi tiết — nhưng bộ lọc thông minh vẫn giữ **`0%` False Positive** trước hàng loạt biển báo (`E 180 St`, `BOSTON RD`) và chữ xe tải (`AXXION`, `516.676.`), kể cả trên ảnh đối chứng `img_16`.
2. **Hiệu quả thực ở dải `20–80 px`:** Trên `img_09_plate_car.jpg`, **Config B (Tiled 2×2 Overlap 20% + NMS)** phát hiện thêm biển số xe nền xa **`16 AP`** (`27×11 px`, confidence `82.04%`) mà Baseline bỏ sót (**tăng `+100%` plate recall trên `img_09`: `1 → 2` biển số**), trong khi giữ nguyên `9` khuôn mặt (vượt trội hơn Config C bị suy giảm nhẹ `9 → 8` mặt do nội suy 2× trên mặt siêu nhỏ).
3. **Đánh đổi chi phí (`4×`):** Vì Tiled 2×2 nhân số API Rekognition lên `4×` (`$12.00` vs `$3.00` / 1.000 ảnh) và tăng độ trễ `~2.2×–3.2×`, trong Phase 3 nên áp dụng chiến lược **Selective Hybrid Multi-Scale** (chỉ kích hoạt Pass 2 khi Pass 1 phát hiện có `Vehicle`/`Person` nhưng `faces == 0` hoặc `plates == 0`).

### 5.6. Thực nghiệm Benchmark 3 Mức RAM AWS Lambda (`512` / `1024` / `2048 MB`)
Theo yêu cầu trọng tâm Tuần 4 của GVHD, script `scripts/run_week4_ram_benchmark.py` đo trực tiếp hàm `face-blurring-image-processor` trên AWS Learner Lab (`us-east-1`, `2026-12-28T06:04:53Z`). Mỗi mức RAM chạy `1` lượt **Cold Start** (`img_01_face_single.jpg`) + `5` lượt **Warm Runs** đại diện 5 kịch bản (`img_01`, `img_05`, `img_09`, `img_13`, `img_16`), đọc trực tiếp dòng **`REPORT`** của AWS Lambda Runtime (`evidence/week4/ram_benchmark_results.json`):

![Biểu đồ so sánh 3 mức RAM Lambda 512 / 1024 / 2048 MB](../evidence/week4/ram_benchmark_chart.png)

| Mức RAM Lambda | Cold Init (ms) | Cold Duration (ms) | Cold Billed (ms) | Warm Avg (ms) | Warm p50 (ms) | Warm p95 (ms) | Warm Avg Billed (ms) | Avg Rekognition (ms) | Avg Pillow Blur (ms) | Peak RAM (MB / %) | GB-s / ảnh | Lambda Cost / 10k ảnh | Tổng Cost (Lambda + Rek) / 10k ảnh |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`512 MB`** | `359.85` | `2536.54` | `2897.0` | `1871.71` | `2055.51` | `2093.16` | `1872.2` | `1554.17` (`83.0%`) | `174.03` (`9.3%`) | `122 MB` (`23.8%`) | `0.9361` | **`$0.1580`** | **`$30.1580`** |
| **`1024 MB`** *(mặc định)* | `417.14` | `1976.00` | `2394.0` | **`1643.57`** | `1828.38` | **`1977.61`** | `1644.0` | `1363.15` (`82.9%`) | `145.53` (`8.9%`) | `122 MB` (`11.9%`) | `1.6440` | `$0.2760` | `$30.2760` |
| **`2048 MB`** | `410.15` | **`1883.89`** | **`2295.0`** | `1647.95` | **`1723.85`** | `2053.83` | `1648.2` | `1441.57` (`87.5%`) | **`85.52`** (`5.2%`) | `122 MB` (`6.0%`) | `3.2964` | `$0.5514` | `$30.5514` |

**Phân tích kỹ thuật & Khuyến nghị mức RAM tối ưu:**
1. **Bản chất I/O-Bound áp đảo:** Thời gian gọi mạng tới 3 API Amazon Rekognition chiếm **`82.9%` – `87.5%`** tổng thời gian thực thi. Phần CPU thực sự (làm mờ Pillow) chỉ chiếm `5.2%` – `9.3%`: nâng RAM từ `512 MB → 2048 MB` giúp CPU tăng tốc làm mờ giảm một nửa (`174.03 ms → 85.52 ms`, tức `-50.9%`), nhưng tổng thời gian Warm Avg gần như bão hòa từ `1024 MB` (`1643.57 ms` vs `1647.95 ms` ở `2048 MB`, do biến động độ trễ mạng Rekognition lớn hơn mức lợi CPU).
2. **Dư thừa bộ nhớ lớn ở `2048 MB`:** Mức tiêu thụ RAM đỉnh thực tế luôn ổn định ở **`122 MB`** (kể cả ảnh đông người `img_05` và ảnh đường phố `img_13`), tức `512 MB` vẫn còn biên an toàn gấp **`4.2×`** (`23.8%` utilization), trong khi `2048 MB` chỉ dùng `6.0%` nhưng khiến chi phí Lambda Compute tăng **`3.49×`** (`$0.5514` vs `$0.1580` / 10k ảnh).
3. **Khuyến nghị sản xuất:**
   - Chọn **`512 MB`** để tối ưu tuyệt đối chi phí compute (`$0.1580` / 10.000 ảnh, tiết kiệm **`42.8%`** chi phí Lambda so với `1024 MB` và **`71.3%`** so với `2048 MB`) cho luồng chạy nền bất đồng bộ qua S3/Step Functions.
   - Chọn **`1024 MB`** (mức mặc định hiện tại của Phase 1, đã khôi phục sau benchmark) nếu ưu tiên phản hồi tương tác tốt nhất trên `web/index.html` (`Warm Avg` nhanh hơn `228.14 ms`, `Cold Total` nhanh hơn `503.25 ms`, chi phí tổng chỉ tăng `$0.118` trên mỗi 10.000 ảnh).
   - **Không khuyến nghị `2048 MB`** cho `image_processor` vì không mang lại lợi ích độ trễ tổng thể tương xứng với mức tăng giá `3.49×` (chỉ giữ `2048 MB` cho `video_processor` nơi FFmpeg tách/mã hóa 120 frames thực sự cần CPU & RAM lớn).

---

## Chương 6. Báo Cáo Chi Phí Cuối Khóa, Dự Toán Mở Rộng & Minh Chứng Dọn Dẹp

### 6.1. Chi phí thực tế cả đợt trên AWS Academy Learner Lab (Tuần 1 – Tuần 4)
Bằng chứng chụp trực tiếp tại AWS Console Home lúc `30/12/2026` sau khi hoàn tất toàn bộ 4 tuần (`evidence/week4/04-final-cost-end-of-course.png`):

| Mốc thời gian | Hoạt động AWS chính | Chi phí cộng dồn thực tế | Tỷ lệ trên ngân sách `$50.00` | Minh chứng ảnh |
| :--- | :--- | :-: | :-: | :--- |
| Cuối Tuần 1 (`07/12/2026`) | Triển khai S3 bucket nền tảng CloudFormation | `$0.00` | `0.00%` | `evidence/week1/01-console-home-cost.png` |
| Cuối Tuần 2 (`16/12/2026`) | Smoke test + Batch 18 ảnh + 2 Video FFmpeg | `$0.15` | `0.30%` | `evidence/week2/05-console-cost-usage.png` |
| Cuối Tuần 3 (`22/12/2026`) | Step Functions E2E 4 ca + Multi-Scale 6 ảnh × 3 config + Dashboard/Alarms | `$0.31` | `0.62%` | `evidence/week3/07-cost-usage-end-of-session.png` |
| **Cuối khóa (`30/12/2026`)** | **RAM Benchmark 18 lượt + Live Demo + Dashboard 9 ngày + Destroy toàn bộ** | **`$1.59`** *(Learner Lab: `Used $1.5 of $50`)* | **`3.18%`** | **`evidence/week4/04-final-cost-end-of-course.png`** |

> **Phân tích cấu trúc chi phí cuối khóa (`$1.59`):** Chi phí phát sinh chủ yếu từ **Amazon CloudWatch** (`~$0.95` — phí Dashboard `face-blurring-operations` & 2 Alarms duy trì liên tục 9 ngày từ 21/12 đến 30/12) và **Amazon Rekognition** (`~$0.64` — toàn bộ các đợt kiểm thử 18 ảnh, 2 video, E2E, Multi-Scale, RAM Benchmark và Live Demo). Chi phí **AWS Lambda, Amazon S3, Step Functions và EC2 đều xấp xỉ `$0.00`**. Bài học quan trọng: trên môi trường học tập, việc destroy cả CloudWatch Dashboard ngay sau khi chốt demo giúp cắt triệt để chi phí cố định theo ngày.

### 6.2. Bảng dự toán chi phí khi mở rộng quy mô `10.000 ảnh / tháng` (`us-east-1`, chưa trừ Free Tier)

| Thành phần dịch vụ | Định mức sử dụng (10.000 ảnh/tháng) | Đơn giá tham chiếu `us-east-1` | Chi phí cấu hình `512 MB` | Chi phí cấu hình `1024 MB` | Tỷ trọng (`512 MB`) |
| :--- | :--- | :--- | :-: | :-: | :-: |
| **Amazon Rekognition** | `30,000` calls (`3` calls/ảnh: Faces + Labels + Text) | `$1.00 / 1,000` calls | `$30.0000` | `$30.0000` | **`85.64%`** |
| **AWS Lambda (`image_processor`)** | `10,000` invokes (`0.9361` vs `1.6440 GB-s/ảnh` đo thực tế) | `$0.0000166667 / GB-s` + `$0.20 / 1M` req | `$0.1580` | `$0.2760` | `0.45%` |
| **AWS Lambda (`trigger` + `router`)** | `20,000` invokes (`256 MB`, `~200 ms`) | `$0.0000166667 / GB-s` + `$0.20 / 1M` req | `$0.0207` | `$0.0207` | `0.06%` |
| **AWS Step Functions (`STANDARD`)** | `50,000` state transitions (`5` transitions/ảnh) | `$0.025 / 1,000` transitions | `$1.2500` | `$1.2500` | `3.57%` |
| **Amazon S3 (Storage + Requests)** | `~10.05 GB` lưu trữ + `30k PUT` + `30k GET` | `$0.023/GB`, `$0.005/1k PUT`, `$0.0004/1k GET` | `$0.3932` | `$0.3932` | `1.12%` |
| **Amazon CloudWatch** | `1` Dashboard + `2` Alarms + `~20 MB` JSON logs | `$3.00/dash`, `$0.10/alarm`, `$0.50/GB` | `$3.2100` | `$3.2100` | `9.16%` |
| **TỔNG CỘNG (Full Pipeline)** | **10.000 ảnh / tháng** | — | **`$35.0319`** (`$0.00350/ảnh`) | **`$35.1499`** (`$0.00351/ảnh`) | **`100.0%`** |

- *Ghi chú tối ưu chi phí quy mô lớn:* Nếu chuyển sang Step Functions **Express Workflows** cho nhánh ảnh (không cần giữ lịch sử 90 ngày) và tận dụng CloudWatch Free Tier (`3` dashboards, `10` alarms), tổng chi phí giảm xuống còn **`~$30.65 / 10.000 ảnh`**, trong đó Amazon Rekognition chiếm trên **`97.8%`**. Khi kích hoạt **Selective Hybrid Multi-Scale** trên `10%` ảnh khó (`1.000` ảnh × `12` calls), chi phí tăng thêm chỉ `$12.00` thay vì `+$90.00` nếu chạy Tiled 2×2 đại trà trên 100% ảnh.

### 6.3. Minh chứng dọn dẹp 100% tài nguyên sau Video Demo (`evidence/week4/cleanup_verification.json`)
Ngay sau khi hoàn tất và kiểm chứng đạt chuẩn Video Demo (`06:30`, Phase 4.3), sinh viên đã chạy **`.\iac\destroy.ps1`** (commit `c70f713`) để xóa sạch S3 bucket và xóa toàn bộ stack CloudFormation:
- **Thời điểm hoàn tất xóa stack:** `2026-12-30T14:03:43.682000+00:00` — Trạng thái **`DELETE_COMPLETE`** (`arn:aws:cloudformation:us-east-1:981887418173:stack/face-blurring-phase1/fef5c4a0-f224-11f1-a649-0affdbdc2721`).
- **Kết quả kiểm chứng tự động (`verified_at_utc: 2026-12-30T14:05:34.053263+00:00` — `all_project_resources_cleaned: true`):**
  - CloudFormation active stacks dự án: **`0`** (`[]`)
  - S3 bucket `face-blurring-media-24110162-2026`: **`false`** (không còn tồn tại)
  - Lambda Functions (`face-blurring-*`): **`0`** (`[]`)
  - Step Functions (`face-blurring-pipeline`): **`0`** (`[]`)
  - CloudWatch Dashboards / Alarms / Log Groups dự án: **`0`** (`[]`)
  - EC2 Instances & EBS Volumes: **`0`** (`[]`)
- **Ảnh minh chứng Console (hiển thị rõ Account ID `9818-8741-8173`, Region `us-east-1` & đồng hồ hệ thống):**
  - `evidence/week4/02-destroy-cloudformation-deleted.png`
  - `evidence/week4/03-cleanup-s3-lambda-empty.png`
  - `evidence/week4/04-final-cost-end-of-course.png`

---

## Chương 7. Đánh Giá Hạn Chế & Lộ Trình Mở Rộng (Phase 2, Phase 3 & Research)

Kiến trúc và bộ mã CloudFormation Phase 1 đã được mô-đun hóa sẵn để mở rộng trực tiếp mà vẫn tuân thủ ràng buộc AWS Learner Lab (`us-east-1`, `LabRole`, IaC, Tags):

| Giai đoạn mở rộng | Bài toán giải quyết từ hạn chế Phase 1 | Kiến trúc AWS đề xuất | Điểm kế thừa từ Phase 1 |
| :--- | :--- | :--- | :--- |
| **Phase 2 – Xử lý Video dài & hàng loạt (Batch Scale)** | Lambda `video_processor` bị giới hạn timeout `15 phút` và `/tmp` tối đa `10 GB`, không phù hợp video HD dài 30–60 phút | Cắt video thành các chunk `30–60 s` đẩy vào **Amazon SQS**; dùng **Step Functions Distributed Map** hoặc **AWS Batch (Fargate / Spot)** xử lý song song các phân đoạn rồi ghép lại bằng FFmpeg; kết hợp **Amazon Rekognition Video Async (`StartFaceDetection`)** | Giữ nguyên S3 bucket, `trigger`, `router` (thêm nhánh `LONG_VIDEO`), `blur_utils.py`, CloudWatch Dashboard & CloudFormation IaC |
| **Phase 3 – Kiểm duyệt Bán tự động & Selective Multi-Scale** | Đối tượng nhỏ `20–80 px` hoặc bị che khuất một phần đôi khi cần hậu kiểm; chạy Tiled 2×2 đại trà tốn `4×` chi phí | Tích hợp **Selective Hybrid Multi-Scale** (chỉ chạy Config B Tiled 2×2 + NMS khi Pass 1 thấy `Vehicle`/`Person` nhưng `0` mục tiêu); bổ sung hàng đợi **Human-in-the-loop Review** trên `web/index.html` cho phép vẽ/xóa box thủ công và xuất báo cáo kiểm toán (Audit Trail) lưu DynamoDB | Tái sử dụng `api_viewer`, `web/index.html`, thuật toán NMS từ `scripts/run_week3_multiscale_experiment.py` |
| **Hướng Nghiên cứu (Privacy Research)** | Làm mờ Gaussian có thể còn rò rỉ thông tin nhân dạng với mô hình khôi phục ảnh (deblurring / re-identification) | So sánh định lượng khả năng chống re-identification giữa **Gaussian Blur**, **Pixelation**, **Solid Mask** và **Inpainting/Synthetic Face Replacement** trên tập dữ liệu công khai, cân bằng giữa mức độ bảo mật PII và tính hữu dụng thị giác (Visual Utility) | Tận dụng sẵn khung tùy chọn `blur_method` trong `blur_utils.py` và bộ 18 ảnh + 2 video chuẩn hóa |

---

## Chương 8. Phụ Lục: Video Demo, Lịch Sử GitHub, Worklog 4 Tuần & Khai Báo AI

### 8.1. Video Demo Thực Tế (≤ 10 phút)
- **Đường dẫn xem công khai (Google Drive):** https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing
- **Tệp gốc:** `24110162-Trần Thiên Bảo_VidDemo.mp4` (`36.92 MB`)
- **Thông số kỹ thuật kiểm chứng (`ffmpeg`):** Thời lượng **`06:30`** (`00:06:29.93` — đạt chuẩn ≤ 10 phút), Video `1920×1080` Full HD (`H.264 Main`, `30 fps`), Audio `AAC LC` `48 kHz` stereo `192 kb/s`, quay live ngày `30/12/2026` trên AWS Account `9818-8741-8173` (`us-east-1`).
- **Nội dung trình diễn:** (1) Giới thiệu & Sơ đồ kiến trúc End-to-End; (2) Tour CloudFormation 21 Resources & bảo mật S3; (3) Live Upload `demo_live_car.jpg` qua Presigned PUT → Step Functions Graph xanh mượt → Kéo Slider Before/After → Phát đồng bộ Video Before/After → Ca lỗi `e2e_invalid.txt` qua `Catch/RecordFailure`; (4) CloudWatch Dashboard/Alarms + Kết quả Multi-Scale & RAM Benchmark; (5) Chi phí thực tế & Kế hoạch Destroy.

### 8.2. Bảng tổng hợp toàn bộ GitHub Commits (4 Tuần – Nhánh `main`)

| Tuần | Commit | Ngày | Nội dung chính |
| :-: | :--- | :-: | :--- |
| **1** | [`4dd9f63`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/4dd9f63) | `2026-12-06` | Khởi tạo cấu trúc dự án, `plan.md`, `constraints.md` và nền tảng Terraform ban đầu |
| **1** | [`102acc2`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/102acc2) | `2026-12-07` | Triển khai S3 Foundation bằng CloudFormation, sơ đồ kiến trúc, 18 ảnh + 2 video & minh chứng Tuần 1 |
| **1** | [`c6b3494`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c6b3494) | `2026-12-09` | Cập nhật thông tin sinh viên và khai báo vai trò AI minh bạch |
| **1** | [`f480393`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/f480393) | `2026-12-09` | Hoàn thiện báo cáo tổng hợp Tuần 1 (`docs/week1_report.md`) |
| **2** | [`db89046`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/db89046) | `2026-12-14` | Sửa góp ý GVHD Tuần 1 (`Terraform v1.17.2 (AWS Provider v5.100.0)`) |
| **2** | [`a5a7be4`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/a5a7be4) | `2026-12-14` | Hiện thực lõi xử lý ảnh (`blur_utils.py`, `handler.py`) và 15 unit tests |
| **2** | [`2e0ed69`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/2e0ed69) | `2026-12-16` | Script đóng gói Pillow Lambda Layer (`py3.12 x86_64`) & CloudFormation Lambda stack |
| **2** | [`0249395`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/0249395) | `2026-12-16` | Tinh chỉnh hợp nhất chữ phụ biển số nghiêng (`img_09`) & kiểm chứng Lambda sống trên AWS |
| **2** | [`59a7fde`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/59a7fde) | `2026-12-16` | Chạy Batch test 18 ảnh trên AWS, xuất 5 ảnh ghép Before/After, CloudWatch logs & Console |
| **2** | [`7876e05`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7876e05) | `2026-12-16` | Bổ sung FFmpeg static Lambda Layer, `video_processor` (`2.0 fps`, padding `15%`) & test 2 video |
| **2** | [`b1b11ed`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/b1b11ed) | `2026-12-16` | Hoàn thiện báo cáo Tuần 2 (`docs/week2_report.md`), worklog & AI usage |
| **3** | [`693b9c9`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/693b9c9) | `2026-12-21` | Hiện thực 3 Lambda (`trigger`, `router`, `api_viewer`), giao diện `web/index.html` & 14 unit tests (**29/29 PASS**) |
| **3** | [`85132ea`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/85132ea) | `2026-12-21` | Mở rộng CloudFormation: Step Functions, S3 Event/CORS, Presigned API, Dashboard & 2 Alarms |
| **3** | [`7de87fe`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7de87fe) | `2026-12-21` | Sửa `InvokedViaFunctionUrl`, triển khai sống & kiểm thử E2E Step Functions 4/4 ca PASS |
| **3** | [`949b67f`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/949b67f) | `2026-12-22` | Thí nghiệm Multi-Scale Tiled Detection (`img_13`–`15`, `img_16`, `img_08`–`09`) trên AWS Rekognition |
| **3** | [`c7ef3ff`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c7ef3ff) | `2026-12-22` | Bộ 7 ảnh minh chứng Console/Web UI/Cost (`$0.31`) & 23 CloudWatch logs Tuần 3 |
| **3** | [`f781f16`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/f781f16) | `2026-12-22` | Hoàn thiện báo cáo Tuần 3 (`docs/week3_report.md`), worklog & AI usage |
| **4** | [`7cc9a66`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7cc9a66) | `2026-12-27` | Script benchmark RAM (`512/1024/2048 MB`), cập nhật sơ đồ kiến trúc End-to-End, `destroy.ps1` & `demo_script.md` |
| **4** | [`892ad02`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/892ad02) | `2026-12-28` | Chạy thực tế Benchmark 3 mức RAM trên AWS Lambda, xuất JSON + biểu đồ PNG + ảnh Console |
| **4** | [`4f0d34e`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/4f0d34e) | `2026-12-30` | Hoàn tất Video Demo `06:30` Full HD, chuẩn hóa video `H.264`, đồng bộ `21 Resources` trên sơ đồ |
| **4** | [`c70f713`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c70f713) | `2026-12-30` | Chạy `.\iac\destroy.ps1` xóa sạch stack, kiểm chứng `cleanup_verification.json` & chụp chi phí cuối khóa (`$1.59`) |

*(Các commit kế tiếp hoàn thiện `docs/final_report.md`, `docs/defense_qa.md`, `docs/week4_report.md`, `docs/worklog/week4.md` và cập nhật `README.md` được ghi nhận bổ sung trong `docs/week4_report.md`.)*

### 8.3. Tổng hợp Worklog 4 Tuần (Đạt chuẩn ≥ 8 giờ/tuần)

| Tuần | Giai đoạn | Hạng mục trọng tâm hoàn thành | Số giờ thực tế | Tài liệu chi tiết |
| :-: | :--- | :--- | :-: | :--- |
| **Tuần 1** | `06/12` – `07/12/2026` | Ràng buộc Learner Lab, CloudFormation S3 foundation, sơ đồ kiến trúc, 18 ảnh + 2 video | **`9.5 giờ`** | `docs/worklog/week1.md` |
| **Tuần 2** | `14/12` – `16/12/2026` | Sửa góp ý Tuần 1, lõi `image_processor` + Pillow Layer, batch 18 ảnh, `video_processor` + FFmpeg Layer | **`11.5 giờ`** | `docs/worklog/week2.md` |
| **Tuần 3** | `21/12` – `22/12/2026` | Step Functions E2E, `trigger`/`router`/`api_viewer`, `web/index.html`, Dashboard/Alarms, Multi-Scale | **`11.5 giờ`** | `docs/worklog/week3.md` |
| **Tuần 4** | `27/12` – `30/12/2026` | RAM Benchmark (`512/1024/2048 MB`), cập nhật sơ đồ, Video Demo `06:30`, Destroy stack & Final Report | **`11.0 giờ`** | `docs/worklog/week4.md` |
| **Tổng cộng** | **4 tuần Phase 1** | **Hoàn thành 100% MVP + Thực nghiệm định lượng + Demo + Dọn dẹp** | **`43.5 giờ`** | — |

### 8.4. Khai báo sử dụng Công cụ AI minh bạch (4 Tuần)
Sinh viên **Trần Thiên Bảo (`24110162`)** khai báo minh bạch việc sử dụng **Google Antigravity IDE (AI Agent / Gemini)** như một công cụ hỗ trợ kỹ thuật xuyên suốt 4 tuần (chi tiết từng tệp lưu tại `docs/ai_usage.md`):
- **Sinh viên đảm nhận (Quản lý, Thiết kế, Vận hành & Kiểm duyệt):** Định hướng kiến trúc Serverless-First; quản lý toàn bộ tài khoản GitHub, cổng HCMUTE và phiên AWS Academy Learner Lab; phê duyệt các quyết định kỹ thuật quan trọng (chuyển sang CloudFormation do SCP, tinh chỉnh lọc biển số, cấu trúc Step Functions, thí nghiệm Multi-Scale & RAM Benchmark); tự phát hiện lỗi thực tế (chênh lệch `20` vs `21` resources trên sơ đồ, lỗi màn hình đen codec `mp4v` trên Chrome `<video>`); trực tiếp thuyết trình và quay Video Demo `06:30`; rà soát từng con số JSON, ảnh Console, chi phí cuối khóa và nắm vững mã nguồn cho buổi bảo vệ vấn đáp.
- **Công cụ AI hỗ trợ:** Sinh khung mã Python/HTML/YAML/PowerShell theo đặc tả của sinh viên, viết unit tests và script thực nghiệm/vẽ biểu đồ, hỗ trợ kiểm tra lỗi kỹ thuật và tổng hợp tài liệu/đóng gói bài nộp dưới sự phê duyệt của sinh viên.

### 8.5. Danh mục Minh chứng (`evidence/week1` – `evidence/week4`)
- **Tuần 1 (`evidence/week1/`):** 5 ảnh AWS Console (`01-console-home-cost.png` đến `05-iam-labrole.png`).
- **Tuần 2 (`evidence/week2/`):** 6 ảnh AWS Console (`01`–`06`), 6 ảnh ghép Before/After (`before_after/01`–`06`), `batch_results_18_images.json`, `video_results_2_videos.json`, `cloudwatch_logs_week2.json`, `cloudwatch_logs_video_week2.json`.
- **Tuần 3 (`evidence/week3/`):** 7 ảnh AWS Console & Web UI (`01`–`07`), `before_after/multiscale_img13_15_comparison.jpg`, `e2e_stepfunctions_results.json`, `multiscale_experiment_results.json`, `cloudwatch_logs_week3.json`.
- **Tuần 4 (`evidence/week4/`):** 4 ảnh AWS Console (`01-lambda-ram-benchmark-metrics.png`, `02-destroy-cloudformation-deleted.png`, `03-cleanup-s3-lambda-empty.png`, `04-final-cost-end-of-course.png`), `ram_benchmark_chart.png`, `ram_benchmark_results.json`, `cleanup_verification.json`.
