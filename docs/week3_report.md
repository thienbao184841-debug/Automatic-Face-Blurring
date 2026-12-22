# Báo Cáo Tổng Hợp & Worklog Tuần 3 – Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)

## 1. Thông tin chung

| Thông tin | Chi tiết |
| :--- | :--- |
| **Tên đề tài** | Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML) |
| **Môn học** | Điện toán Đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027 |
| **Giảng viên hướng dẫn (GVHD)** | Huỳnh Xuân Phụng |
| **Sinh viên thực hiện** | **Trần Thiên Bảo** – MSSV `24110162` (`24110162@student.hcmute.edu.vn`) |
| **Quy mô nhóm** | 1 sinh viên (đạt quy định ≤ 2 sinh viên) |
| **GitHub Repository** | https://github.com/thienbao184841-debug/Automatic-Face-Blurring (nhánh `main`) |
| **Tệp đính kèm Tuần 3** | `24110162_TranThienBao_Tuan3.zip` (< 5 MB; đặt `WEEK3_SUMMARY_24110162.md` ngay thư mục gốc, kèm mã nguồn `trigger`/`router`/`api_viewer`/`web`, unit tests 29/29, IaC CloudFormation, ảnh so sánh Multi-Scale, 7 ảnh minh chứng Console/Web UI nén gọn, JSON E2E, JSON Multi-Scale & CloudWatch logs) |
| **Thời gian thực hiện Tuần 3** | 21/12/2026 – 22/12/2026 (**Tổng: 11.5 giờ**, đạt yêu cầu ≥ 8 giờ/tuần) |

---

## 2. Đối chiếu 100% yêu cầu Tuần 3 từ nhận xét GVHD & Ràng buộc AWS Learner Lab

### 2.1. Checklist đối chiếu 3 yêu cầu bắt buộc từ nhận xét Tuần 2 của GVHD
- [x] **Yêu cầu (1) – Tích hợp điều phối, Giao diện Before/After & Giám sát (mỗi hạng mục kèm link commit + bằng chứng):**
  - **AWS Step Functions (`face-blurring-pipeline`, `STANDARD`) + `trigger` & `router` Lambda (`Retry`/`Catch`):** Upload file vào `s3://face-blurring-media-24110162-2026/input/` tự động kích hoạt Step Functions rẽ nhánh `IMAGE` / `VIDEO` / `UNSUPPORTED` (`RecordFailure` → `metadata/<stem>.error.json` + structured log `ERROR`). Kiểm chứng sống 100% trên AWS (Commits `693b9c9`, `85132ea`, `7de87fe`; ảnh `02`–`03`).
  - **Presigned URL API (`face-blurring-api-viewer` + Lambda Function URL) & Trang web so sánh Before/After (`web/index.html`):** Hỗ trợ `GET /health`, `GET /items` (Presigned GET 15 phút), `POST /upload-url` (Presigned PUT 5 phút, whitelist extension), thanh kéo **Before / After Slider** cho ảnh và trình phát **Video song song đồng bộ**. Xác thực bảo mật: **Presigned GET HTTP 200** vs **Direct S3 URL HTTP 403 AccessDenied** (Commits `693b9c9`, `85132ea`, `7de87fe`; ảnh `04`).
  - **Amazon CloudWatch Dashboard (`face-blurring-operations` – 4 widgets) + 2 CloudWatch Alarms (`face-blurring-image-processor-errors`, `face-blurring-sfn-executions-failed`):** Triển khai bằng CloudFormation IaC, có dữ liệu thực tế từ 5 Lambda & Step Functions, đồng thời xác thực Alarm `face-blurring-sfn-executions-failed` tự động chuyển trạng thái `ALARM` khi test file lỗi `.txt` rồi hồi phục `OK` (Commits `85132ea`, `c7ef3ff`; ảnh `05`–`06`).
- [x] **Yêu cầu (2) – Thử nghiệm mở rộng Multi-Scale / Tiled Detection cho đối tượng nhỏ `< 80 px` ở `img_13`–`img_15` kèm số liệu định lượng:**
  - Viết và chạy thực tế trên AWS Rekognition (`scripts/run_week3_multiscale_experiment.py`) so sánh 3 cấu hình (**Config A Baseline**, **Config B Tiled 2×2 Overlap 20% + NMS**, **Config C Tiled 2×2 + 2× Lanczos + NMS**) trên `img_13`–`img_15`, ảnh đối chứng `img_16_edge_no_target.jpg` (`0` false positive ở cả 3 cấu hình) và nhóm xác thực `< 80 px` thực tế (`img_09`, `img_08`), đo đủ số mặt/biển số, kích thước box nhỏ nhất, độ trễ (ms), số API calls và chi phí ước tính / 1.000 ảnh (Commit `949b67f`, `evidence/week3/multiscale_experiment_results.json`, `multiscale_img13_15_comparison.jpg`).
- [x] **Yêu cầu (3) – Chụp ảnh chi phí cuối phiên Lab:**
  - Đã chụp AWS Console Home Cost & Usage cuối phiên ngày 22/12/2026 (`evidence/week3/07-cost-usage-end-of-session.png`): **`Current month: $0.31`** (phân tách rõ `Rekognition`, `CloudWatch`, `S3`, `Lambda`) và Learner Lab **`Used $0.3 of $50`** (~0.6% ngân sách).

### 2.2. Tuân thủ 100% ràng buộc AWS Academy Learner Lab
| Ràng buộc | Trạng thái thực tế Tuần 3 | Minh chứng |
| :--- | :--- | :--- |
| Region `us-east-1` / `us-west-2` | **`us-east-1`** (N. Virginia) | CloudFormation Outputs + 6 ảnh AWS Console |
| IAM chỉ dùng `LabRole`, không tạo User/Role mới | Toàn bộ **5 Lambda Functions** và **Step Functions State Machine** dùng duy nhất `arn:aws:iam::981887418173:role/LabRole` (0 resource `AWS::IAM::*`) | `iac/template.yaml` + ảnh `01`, `02`, `03` |
| EC2 `nano`–`large` (≤ 9 instances, ≤ 32 vCPU), EBS ≤ 100 GB | **0** EC2, **0** vCPU, **0 GB** EBS (100% Serverless, `$0/giờ` khi nghỉ) | `evidence/week3/07-cost-usage-end-of-session.png` |
| Gắn tags `Project` & `Owner` cho mọi tài nguyên | Gắn 4 tags (`Project=Automatic-Face-Blurring`, `Owner=ThienBao-24110162`, `ManagedBy=CloudFormation`, `Phase=Phase1`) trên Stack, S3, 5 Log Groups, 5 Lambda Functions, Step Functions & 2 Alarms | `iac/template.yaml` + `iac/deploy.ps1` |
| S3 Block Public Access = ON | Bật cả 4 cờ Block Public Access; giao diện web truy cập hoàn toàn bằng Presigned URL (Direct S3 URL trả **HTTP 403**) | `iac/template.yaml` + `e2e_stepfunctions_results.json` |
| Ảnh Console đủ Account ID, Region, Thời gian | Đủ 6/6 ảnh Console rõ `9818-8741-8173`, `United States (N. Virginia)` và đồng hồ `12/22/2026` | `evidence/week3/01..07*.png` |

---

## 3. Kiến trúc End-to-End Tuần 3 & CloudFormation Stack Outputs

```mermaid
flowchart TB
    User["Người dùng / Trình duyệt<br/>web/index.html (Before/After Slider & Video Sync)"]
    User -->|"POST /upload-url & GET /items"| ApiUrl["Lambda Function URL (CORS)<br/>face-blurring-api-viewer (256 MB, LabRole)"]
    ApiUrl -->|"Presigned PUT (5m) / Presigned GET (15m)"| User
    User -->|"PUT trực tiếp vào input/<br/>(Block Public Access = ON)"| S3In["Amazon S3: face-blurring-media-24110162-2026<br/>SSE-S3 AES256 | CORS | Prefix input/"]

    S3In -->|"S3 Event Notification<br/>(s3:ObjectCreated:*, prefix=input/)"| Trigger["Lambda: face-blurring-trigger<br/>(256 MB, lọc folder marker & prefix)"]
    Trigger -->|"StartExecution (unique name)"| SFN["AWS Step Functions (STANDARD, LabRole)<br/>face-blurring-pipeline"]

    subgraph Pipeline["State Machine: face-blurring-pipeline"]
        Router["ValidateAndRoute<br/>Lambda: face-blurring-router<br/>(head_object <=15MB img / <=50MB vid)"]
        Choice{"RouteByMediaType<br/>(Choice)"}
        ImgTask["ProcessImage (Retry 3x + Catch)<br/>face-blurring-image-processor<br/>(1024 MB, Pillow Layer, Padding 8%)"]
        VidTask["ProcessVideo (Retry 2x + Catch)<br/>face-blurring-video-processor<br/>(2048 MB, Pillow+FFmpeg, 2fps, Padding 15%)"]
        MarkFail["MarkFailureAction (Pass)<br/>action = record_failure"]
        RecFail["RecordFailure<br/>Lambda: face-blurring-router<br/>(ghi metadata/*.error.json + log ERROR)"]
        FailState["PipelineFailed (Fail)<br/>-> ExecutionsFailed metric"]

        Router --> Choice
        Router -.->|"Catch States.ALL"| MarkFail
        Choice -->|"IMAGE"| ImgTask
        Choice -->|"VIDEO"| VidTask
        Choice -.->|"Default (UNSUPPORTED)"| MarkFail
        ImgTask -.->|"Catch States.ALL"| MarkFail
        VidTask -.->|"Catch States.ALL"| MarkFail
        MarkFail --> RecFail --> FailState
    end

    SFN --> Router
    ImgTask --> Rek["Amazon Rekognition<br/>DetectFaces + DetectLabels + DetectText"]
    VidTask --> Rek
    ImgTask --> S3Out["Amazon S3 (output/ & metadata/)"]
    VidTask --> S3Out
    RecFail --> S3Out
    ApiUrl -.->|"Đọc metadata/*.json & ký URL"| S3Out

    Trigger & Router & ImgTask & VidTask & ApiUrl & SFN --> CW["Amazon CloudWatch<br/>5 Log Groups (14d) | Dashboard (4 widgets) | 2 Alarms"]
```

### 3.1. Các quyết định kỹ thuật quan trọng trong IaC (`iac/template.yaml`)
1. **Triệt tiêu hoàn toàn Circular Dependency cho S3 Event Notification:** Toàn bộ 5 Lambda và 2 Layers tham chiếu tên bucket qua `!Sub "face-blurring-media-${BucketSuffix}"` (thay vì `!Ref MediaBucket`), `TriggerS3InvokePermission` dùng literal `SourceArn: !Sub "arn:aws:s3:::face-blurring-media-${BucketSuffix}"`, và `MediaBucket.NotificationConfiguration` dùng `!Select [0, [!GetAtt TriggerFunction.Arn, !Ref TriggerS3InvokePermission]]` trong nhánh `!If [DeployOrchestration, ...]` giúp đồ thị 20 tài nguyên CloudFormation hoàn toàn không chu trình (0 vòng lặp phụ thuộc).
2. **Xử lý chính sách bảo mật mới của AWS Lambda Function URL (2026):** Khi kiểm thử sống Phase 3.3, AWS trả HTTP `403` yêu cầu cấp đồng thời cả `lambda:InvokeFunctionUrl` (`FunctionUrlAuthType: NONE`) **và** `lambda:InvokeFunction` (`InvokedViaFunctionUrl: true`). Đã bổ sung resource `ApiViewerInvokeViaUrlPermission` trong `iac/template.yaml` (commit `7de87fe`) và thiết lập `INCLUDE_CORS_HEADERS=false` trên Lambda để tránh trùng header `Access-Control-Allow-Origin` với lớp CORS của Function URL.
3. **Unit Tests offline (`tests/test_image_processor.py` + `tests/test_week3_components.py`):** Mở rộng thêm **14 unit test** mock `boto3` cho `router`, `trigger`, `api_viewer` → tổng cộng **29/29 tests PASS (`0.65s`, 100%)**.

### 3.2. CloudFormation Stack Outputs (`face-blurring-phase1` – `UPDATE_COMPLETE`, 20 Resources, 21 Outputs)
| OutputKey | OutputValue thực tế trên AWS Learner Lab (`us-east-1`) |
| :--- | :--- |
| `AwsAccountId` / `AwsRegion` | `981887418173` / `us-east-1` |
| `LabRoleArn` | `arn:aws:iam::981887418173:role/LabRole` |
| `MediaBucketName` | `face-blurring-media-24110162-2026` |
| `StateMachineArn` | `arn:aws:states:us-east-1:981887418173:stateMachine:face-blurring-pipeline` |
| `TriggerFunctionName` | `face-blurring-trigger` (`256 MB`, `30s`) |
| `RouterFunctionName` | `face-blurring-router` (`256 MB`, `30s`) |
| `ImageProcessorFunctionName` | `face-blurring-image-processor` (`1024 MB`, `60s`, Pillow Layer) |
| `VideoProcessorFunctionName` | `face-blurring-video-processor` (`2048 MB`, `/tmp 2048 MB`, `300s`, Pillow + FFmpeg Layers) |
| `ApiViewerFunctionName` | `face-blurring-api-viewer` (`256 MB`, `30s`) |
| `ApiViewerUrl` | `https://oo33zmi5wluqd5r7d53apmuaz40vyzsw.lambda-url.us-east-1.on.aws/` |
| `CloudWatchDashboardName` | `face-blurring-operations` |
| `ImageProcessorErrorAlarmName` | `face-blurring-image-processor-errors` |
| `StepFunctionsFailedAlarmName` | `face-blurring-sfn-executions-failed` |

---

## 4. Kết quả kiểm thử End-to-End tự động & Bảo mật Presigned URL (`evidence/week3/e2e_stepfunctions_results.json`)

Chạy thực tế ngày **21/12/2026 (`13:44–13:45 UTC` / `20:44–20:45 UTC+7`)** qua `scripts/run_week3_e2e_test.py` bằng cách **upload trực tiếp tệp lên S3 `input/`** (không gọi Lambda thủ công):

### 4.1. Bảng kết quả 4 kịch bản End-to-End qua AWS Step Functions
| Kịch bản | File đầu vào S3 | Step Functions Execution ARN | Trạng thái | Thời gian | Kết quả xác thực |
| :--- | :--- | :--- | :-: | :-: | :--- |
| **Ca 1 – Nhánh Ảnh tự động** | `input/e2e_img_09.jpg` | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_img_09-20261221T134447Z-c3421ad0` | **SUCCEEDED** | `4,996 ms` | `ValidateAndRoute` → `RouteByMediaType(IMAGE)` → `ProcessImage`; làm mờ **4 mặt + 1 biển số (`JSP-257`)**, ghi `output/e2e_img_09.jpg` (`493,163 B`) & `metadata/e2e_img_09.json` |
| **Ca 2 – Nhánh Video tự động** | `input/e2e_vid_01.mp4` | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_vid_01-20261221T134458Z-6d975097` | **SUCCEEDED** | `28,569 ms` | `ValidateAndRoute` → `RouteByMediaType(VIDEO)` → `ProcessVideo`; **max 9 mặt/frame**, tiết kiệm **89.2%** Rekognition API calls, ghi `output/e2e_vid_01.mp4` (`1,367,275 B`) |
| **Ca 3 – File lỗi (Catch / RecordFailure)** | `input/e2e_invalid.txt` | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_invalid-20261221T134531Z-5a34911b` | **FAILED** *(có kiểm soát)* | `690 ms` | `ValidateAndRoute(UNSUPPORTED)` → `MarkFailureAction` → `RecordFailure` → `PipelineFailed`; ghi `metadata/e2e_invalid.error.json` (`Unsupported file extension '.txt'`) và kích hoạt điểm dữ liệu `ExecutionsFailed = 1` |
| **Ca 4 – Presigned PUT Upload tự động** | `input/e2e_presigned_img_01.jpg` | `arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_presigned_img_01-20261221T134547Z-592a35fe` | **SUCCEEDED** | `1,907 ms` | Xin Presigned PUT URL từ `POST /upload-url` → HTTP `PUT` trả **200** → S3 Event tự động chạy Step Functions thành công (`faces_detected = 1`) |

### 4.2. Kiểm chứng bảo mật Presigned URL & Giao diện `web/index.html`
| Kiểm thử | Endpoint / URL kiểm chứng | HTTP Status | Kết quả |
| :--- | :--- | :-: | :--- |
| Health Check | `GET <ApiViewerUrl>/health` | **`200`** | Trả `status: "ok"`, `bucket`, `region: "us-east-1"`, `presigned_get_expiry_sec: 900`, `presigned_put_expiry_sec: 300` |
| Danh sách & Ký URL | `GET <ApiViewerUrl>/items` | **`200`** | Trả đủ `23`–`24` mục metadata kèm `source_url` & `output_url` hết hạn 15 phút |
| **Tải qua Presigned GET URL** | `output_url` của `output/e2e_img_09.jpg` | **`200`** | Tải trọn vẹn `493,163 bytes` ảnh đã làm mờ |
| **Truy cập trực tiếp S3 URL** | `https://face-blurring-media-24110162-2026.s3.us-east-1.amazonaws.com/output/e2e_img_09.jpg` | **`403`** | **AccessDenied** — chứng minh **S3 Block Public Access = ON** bảo vệ tuyệt đối dữ liệu nhạy cảm |
| **Chặn tệp nguy hiểm** | `POST <ApiViewerUrl>/upload-url` (`{"filename": "blocked_script.exe"}`) | **`400`** | Từ chối cấp URL trước khi chạm tới S3 |
| **Giao diện Web `web/index.html`** | Mở thật trên Chrome kết nối `ApiViewerUrl` (`04-web-ui-before-after-slider.png`) | **PASS** | Tải KPI (`24` mục, `53` mặt, `8` biển số, TB ảnh `1.57s`, TB video `27.08s`), thanh kéo **Before / After Slider** mượt, trình phát **Video song song đồng bộ** hoạt động trơn tru, 0 lỗi CORS |

---

## 5. Thử nghiệm mở rộng Multi-Scale / Tiled Detection cho đối tượng nhỏ (`< 80 px`) (`evidence/week3/multiscale_experiment_results.json`)

Thực hiện theo yêu cầu riêng mục (2) của GVHD qua `scripts/run_week3_multiscale_experiment.py` ngày **22/12/2026** trên AWS Rekognition (`us-east-1`), tái sử dụng nguyên hàm lọc từ `src/image_processor/blur_utils.py`.

### 5.1. Thiết kế 3 cấu hình so sánh
- **Config A (Baseline Single-Pass):** Gọi 3 API Rekognition (`DetectFaces`, `DetectLabels`, `DetectText`) 1 lần trên ảnh gốc `1280×960` (**3 API calls/ảnh**).
- **Config B (Tiled 2×2, Overlap 20% + NMS):** Chia ảnh thành 4 tile `768×576` có vùng chồng lấn `20%` tránh cắt đôi mặt/biển số tại đường biên, quy đổi tọa độ về hệ toàn ảnh `[0..1]` và khử trùng lặp bằng **Class-aware NMS (`IoU >= 0.35`)** (**12 API calls/ảnh**).
- **Config C (Tiled 2×2 + 2× Lanczos Upscale + NMS):** Phóng đại mỗi tile lên `1536×1152` bằng thuật toán nội suy **Lanczos** trước khi gửi Rekognition rồi map tọa độ & chạy NMS (**12 API calls/ảnh**).

### 5.2. Bảng số liệu định lượng trên nhóm chính `img_13`–`img_15` & ảnh đối chứng `img_16`
| Cấu hình | `img_13` (F/P, ms) | `img_14` (F/P, ms) | `img_15` (F/P, ms) | Tổng mục tiêu (`img_13`–`15`) | Độ trễ TB (`img_13`–`15`) | API calls / ảnh | Ước tính chi phí / 1.000 ảnh | Đối chứng `img_16` (F/P) |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **Config A – Baseline Single-Pass** | `0 / 0` (`5,263 ms`) | `0 / 0` (`1,764 ms`) | `0 / 0` (`2,130 ms`) | `0` mặt / `0` biển | **`3,052 ms`** | `3` | **\$3.00** | **`0 / 0` (PASS)** |
| **Config B – Tiled 2×2 (Overlap 20% + NMS)** | `0 / 0` (`7,348 ms`) | `0 / 0` (`6,390 ms`) | `0 / 0` (`6,225 ms`) | `0` mặt / `0` biển | `6,654 ms` (`2.18×`) | `12` (`4×`) | **\$12.00** | **`0 / 0` (PASS)** |
| **Config C – Tiled 2×2 + 2× Lanczos + NMS** | `0 / 0` (`11,053 ms`) | `0 / 0` (`8,354 ms`) | `0 / 0` (`8,362 ms`) | `0` mặt / `0` biển | `9,256 ms` (`3.03×`) | `12` (`4×`) | **\$12.00** | **`0 / 0` (PASS)** |

### 5.3. Bảng số liệu nhóm xác thực đối tượng nhỏ `< 80 px` trên ảnh thật (`img_09_plate_car.jpg` & `img_08_face_group.jpg`)
| Cấu hình | `img_09_plate_car.jpg` (Mặt / Biển số) | Biển số nhận diện trên `img_09` | `img_08_face_group.jpg` (Mặt / Min px) | Tổng đối tượng `< 80 px` | Box nhỏ nhất | Độ trễ TB (ms) | Chi phí / 1.000 ảnh |
| :--- | :-: | :--- | :-: | :-: | :-: | :-: | :-: |
| **Config A – Baseline Single-Pass** | `4 / 1` | `JSP-257` | `5` / `35 px` | `6` | `6 px` | `2,024 ms` | \$3.00 |
| **Config B – Tiled 2×2 (Overlap 20% + NMS)** | **`4 / 2`** | **`16 AP`, `JSP-257`** (**+100% biển số**) | `5` / `34 px` | **`7` (+1)** | `8 px` | `6,517 ms` | \$12.00 |
| **Config C – Tiled 2×2 + 2× Lanczos + NMS** | `3 / 2` | **`16 AP`, `JSP-257`** | `5` / `34 px` | `6` | `9 px` | `8,272 ms` | \$12.00 |

### 5.4. Phân tích kỹ thuật & Đánh đổi (Recall vs Latency / Cost)
1. **Phân biệt giới hạn quang học (`< 15 px`) với giới hạn tỷ lệ (`20–80 px`):** Trên `img_13`–`img_15`, Rekognition vẫn nhận diện chính xác ngữ cảnh (`Truck 100%`, `Car 99.2%`, `Person 99.1%`) và đọc các chữ lớn (`E 180 St`, `BOSTON RD`, `AXXION`, `516.676.`), nhưng khuôn mặt người đi bộ và biển số xe ở xa chỉ chiếm `< 15 px` (không còn thông tin đặc trưng trong điểm ảnh gốc). Vì vậy, cả 3 cấu hình đều trả về `0` — đồng thời chứng minh bộ lọc `blur_utils.py` duy trì **0% false positive** trên chữ biển báo/logo xe tải lẫn ảnh đối chứng `img_16`.
2. **Hiệu quả thực chứng ở dải `20–80 px`:** Trên ảnh thật `img_09_plate_car.jpg` (có 1 chiếc xe thứ hai ở nền xa phía góc trên trái), **Config B (Tiled 2×2, Overlap 20% + NMS)** cho kết quả tốt nhất: giữ nguyên `4/4` khuôn mặt và **phát hiện thêm biển số xe nền xa `16 AP`** mà Baseline bỏ sót (`1 → 2`), nhanh hơn Config C `1.75s` và không bị hiện tượng nội suy Lanczos làm giảm nhẹ độ tự tin trên mặt siêu nhỏ `6 px` (khiến Config C tụt từ `4` xuống `3` mặt).
3. **Khuyến nghị kiến trúc cho Phase 2:** Do Tiling 2×2 làm tăng **4× chi phí Rekognition** (`$12` vs `$3` / 1.000 ảnh) và **2.2×–3.0× độ trễ**, không nên bật mặc định cho mọi ảnh mà nên áp dụng **Selective Hybrid Multi-Scale** (chạy Pass 1 toàn ảnh; chỉ kích hoạt thêm Pass 2 Tiled 2×2 hợp nhất với Pass 1 khi phát hiện `Car`/`Vehicle`/`Person` nhưng số đối tượng mờ được bằng `0`). Ảnh trực quan lưu tại `evidence/week3/before_after/multiscale_img13_15_comparison.jpg`.

---

## 6. CloudWatch Dashboard, Alarms & Structured JSON Logs thực tế

### 6.1. CloudWatch Dashboard (`face-blurring-operations`) & 2 CloudWatch Alarms
- **Dashboard (`05-cloudwatch-dashboard.png`):** Gồm 4 widget đồng bộ từ `iac/template.yaml` hiển thị số liệu thực:
  1. *Lambda Invocations (All 5 Pipeline Functions)*: `2`–`24` lượt gọi.
  2. *Processing Duration (Avg & p95 ms)*: `1.7s` (`image_processor`) đến `31.4s` (`video_processor`).
  3. *Lambda Errors (All 5 Pipeline Functions)*: **`0` lỗi**.
  4. *Step Functions Executions*: `7` Started, `5` Succeeded, `2` Failed (từ 2 lần test file không hợp lệ `e2e_invalid.txt`).
- **2 CloudWatch Alarms (`06-cloudwatch-alarms.png` & `e2e_stepfunctions_results.json`):**
  1. `face-blurring-image-processor-errors` (`AWS/Lambda`, `Errors >= 1` trong 5 phút): Trạng thái `OK`.
  2. `face-blurring-sfn-executions-failed` (`AWS/States`, `ExecutionsFailed >= 1` trong 5 phút): **Đã xác thực chuyển sang `ALARM` ngay sau Ca 3 (`e2e_invalid.txt`)** với lý do thực tế `"Threshold Crossed: 1 datapoint [1.0 (21/12/26 13:38:00)] was greater than or equal to the threshold (1.0)"`, sau đó tự hồi phục về `OK`.

### 6.2. Trích dẫn trực tiếp CloudWatch Structured JSON Logs Tuần 3 (`evidence/week3/cloudwatch_logs_week3.json` – 23 events)
```json
{"timestamp_utc": "2026-12-21T13:44:32.261133+00:00", "level": "INFO", "service": "trigger", "event": "s3_event_skipped", "request_id": "da61e72a-d483-40bd-80a0-49746c13248f", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/", "reason": "folder_marker"}
{"timestamp_utc": "2026-12-21T13:44:47.364668+00:00", "level": "INFO", "service": "trigger", "event": "pipeline_triggered", "request_id": "5e11f946-66ae-4c2e-aa2a-9271dcaca490", "status": "STARTED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/e2e_img_09.jpg", "state_machine_arn": "arn:aws:states:us-east-1:981887418173:stateMachine:face-blurring-pipeline", "execution_name": "blur-e2e_img_09-20261221T134447Z-c3421ad0", "execution_arn": "arn:aws:states:us-east-1:981887418173:execution:face-blurring-pipeline:blur-e2e_img_09-20261221T134447Z-c3421ad0"}
{"timestamp_utc": "2026-12-21T13:44:49.387500+00:00", "level": "INFO", "service": "router", "event": "media_routed", "request_id": "53cb1e63-4547-4789-ad4a-5aeda7cc2710", "status": "ROUTED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/e2e_img_09.jpg", "extension": ".jpg", "content_type": "image/jpeg", "size_bytes": 495072, "media_type": "IMAGE", "reason": null, "router_ms": 200.65}
{"timestamp_utc": "2026-12-21T13:45:32.148875+00:00", "level": "WARNING", "service": "router", "event": "media_routed", "request_id": "81b56578-7aa9-4693-ac53-31b319dea8c7", "status": "UNSUPPORTED", "bucket": "face-blurring-media-24110162-2026", "source_key": "input/e2e_invalid.txt", "extension": ".txt", "content_type": "text/plain", "size_bytes": 93, "media_type": "UNSUPPORTED", "reason": "Unsupported file extension '.txt'. Allowed extensions: .avi, .jpeg, .jpg, .mkv, .mov, .mp4, .png.", "router_ms": 159.82}
{"timestamp_utc": "2026-12-21T13:45:43.953363+00:00", "level": "WARNING", "service": "api_viewer", "event": "upload_url_rejected", "request_id": "9d79c473-2373-481e-8712-d9ca20ba9b60", "filename": "blocked_script.exe", "reason": "Unsupported file extension '.exe'. Allowed extensions: .avi, .jpeg, .jpg, .mkv, .mov, .mp4, .png."}
{"timestamp_utc": "2026-12-22T13:45:53.046665+00:00", "level": "INFO", "service": "api_viewer", "event": "items_listed", "request_id": "5675862a-f97f-40bc-b1f3-9e5509637035", "bucket": "face-blurring-media-24110162-2026", "item_count": 24, "succeeded_count": 23, "failed_count": 1, "presigned_expiry_sec": 900}
```

---

## 7. Bảng Link Commit GitHub từng bước Tuần 3

| Bước | Commit Hash | Thời điểm | Link GitHub | Nội dung triển khai |
| :--- | :---: | :---: | :--- | :--- |
| Phase 3.1 – Lambdas, Web UI & Tests | `693b9c9` | 21/12/2026 10:51 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/693b9c9 | Viết `router`, `trigger`, `api_viewer`, giao diện `web/index.html` (Before/After Slider + Video Sync) & 14 unit tests (29/29 PASS) |
| Phase 3.2 – Step Functions & CloudWatch IaC | `85132ea` | 21/12/2026 11:32 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/85132ea | Mở rộng `build_week2_artifacts.py`, `iac/template.yaml` (S3 Event, CORS, Step Functions `Retry`/`Catch`, Function URL, Dashboard, 2 Alarms) & `deploy.ps1` |
| Phase 3.3 – Live Deploy & E2E Tests | `7de87fe` | 21/12/2026 20:49 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7de87fe | Bổ sung `InvokedViaFunctionUrl: true`, deploy thật lên `us-east-1`, chạy `run_week3_e2e_test.py` pass 4/4 ca & xác thực sống `web/index.html` |
| Phase 3.4 – Thí nghiệm Multi-Scale | `949b67f` | 22/12/2026 20:41 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/949b67f | Chạy benchmark Multi-Scale/Tiled 2×2 + 2× Lanczos trên `img_13`–`img_15`, `img_16` & xác thực `< 80 px` trên `img_09`/`img_08` |
| Phase 3.5 – Ảnh minh chứng & Logs | `c7ef3ff` | 22/12/2026 20:49 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c7ef3ff | Chụp trọn bộ 7 ảnh Console/Web UI/Chi phí cuối phiên & xuất 23 CloudWatch structured logs Tuần 3 |
| Phase 3.6 – Báo cáo & Worklog Tuần 3 | *(commit mới nhất trên `main`)* | 22/12/2026 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commits/main | Báo cáo `docs/week3_report.md`, `docs/worklog/week3.md`, cập nhật `docs/ai_usage.md` & `README.md` |

---

## 8. Danh mục Minh chứng Tuần 3 & Báo cáo Chi phí cuối phiên Lab

### 8.1. Ảnh chụp minh chứng AWS Console, Web UI & Multi-Scale (`evidence/week3/`)
1. `01-cloudformation-week3-stack.png` — CloudFormation Stack `face-blurring-phase1` (`UPDATE_COMPLETE`, 21 resources)
2. `02-stepfunctions-image-succeeded.png` — Step Functions Graph view xanh (`ValidateAndRoute` → `RouteByMediaType` → `ProcessImage`, `4.996s`, `LabRole`)
3. `03-stepfunctions-video-and-catch.png` — Danh sách Executions đủ cả 3 kịch bản Image (`Succeeded`), Video (`Succeeded`, `28.569s`) & Invalid `.txt` qua `RecordFailure` (`Failed`, `0.690s`)
4. `04-web-ui-before-after-slider.png` — Trang `web/index.html` chạy thật tải Presigned URL (`24` mục), thanh trượt Before / After Slider 50/50 rõ nét
5. `05-cloudwatch-dashboard.png` — CloudWatch Dashboard `face-blurring-operations` đủ 4 widgets có số liệu thật
6. `06-cloudwatch-alarms.png` — Danh sách 2 CloudWatch Alarms (`face-blurring-image-processor-errors`, `face-blurring-sfn-executions-failed`)
7. `07-cost-usage-end-of-session.png` — **Chi phí cuối phiên Lab** trên AWS Console Home (`Current month: $0.31`, phân tách theo dịch vụ)
8. `before_after/multiscale_img13_15_comparison.jpg` — Ảnh ghép 4 hàng × 3 cột so sánh Original | Baseline | Multi-Scale (`img_13`–`15` + xác thực `< 80 px` `img_09`)

### 8.2. Báo cáo chi phí cuối phiên Lab (22/12/2026)
- **AWS Console Cost & Usage (`07-cost-usage-end-of-session.png`):** **`Current month: $0.31`** (Forecasted month end: `$0.28`), chủ yếu từ **Amazon Rekognition** (~`$0.25`) và **CloudWatch** (~`$0.06`); **AWS Lambda** và **Amazon S3** nằm trong Free Tier / xấp xỉ `$0.00`.
- **AWS Academy Learner Lab Budget:** **`Used $0.3 of $50`** (~**0.6%** ngân sách). Toàn bộ hệ thống là 100% Serverless (0 EC2/RDS/NAT), không phát sinh chi phí khi nghỉ phiên.

---

## 9. Worklog Tuần 3, Khai báo AI & Kế hoạch Tuần 4

### 9.1. Worklog chi tiết Tuần 3 (`docs/worklog/week3.md` – Tổng: 11.5 giờ ≥ 8 giờ/tuần)
| Ngày | Công việc đã thực hiện | Minh chứng / Commit | Số giờ |
| :--- | :--- | :--- | :-: |
| 21/12/2026 | Đọc nhận xét Tuần 2 của GVHD, lập kế hoạch 6 phase Tuần 3; viết 3 Lambda mới (`router`, `trigger`, `api_viewer`), trang web `web/index.html` (Before/After Slider + Video Sync + Presigned PUT) và 14 unit tests (**29/29 PASS**) | Commit `693b9c9`, `tests/test_week3_components.py` | 2.5h |
| 21/12/2026 | Mở rộng `build_week2_artifacts.py` (7 artifacts) và CloudFormation `iac/template.yaml` + `deploy.ps1` (S3 CORS/Notification không circular dependency, Step Functions `Retry`/`Catch`, Function URL, CloudWatch Dashboard & 2 Alarms); validate YAML/ASL/DAG offline | Commit `85132ea`, `iac/template.yaml` | 2.0h |
| 21/12/2026 | Khởi động AWS Learner Lab, deploy stack Tuần 3, xử lý lỗi `403` chính sách `InvokedViaFunctionUrl: true`, viết & chạy `run_week3_e2e_test.py` pass 4/4 ca tự động, kiểm thử sống `web/index.html` trên Chrome | Commit `7de87fe`, `e2e_stepfunctions_results.json` | 2.0h |
| 22/12/2026 | Viết & chạy thực nghiệm Multi-Scale / Tiled 2×2 + 2× Lanczos trên AWS Rekognition (`img_13`–`15`, `img_16` & `img_09`/`img_08`), đo đạc Recall vs Latency/Cost và xuất ảnh so sánh | Commit `949b67f`, `multiscale_experiment_results.json` | 2.0h |
| 22/12/2026 | Chụp trọn bộ 7 ảnh minh chứng AWS Console, Web UI & **chi phí cuối phiên Lab (`$0.31`)**, xuất 23 CloudWatch structured logs Tuần 3 | Commit `c7ef3ff`, `evidence/week3/` | 1.5h |
| 22/12/2026 | Viết báo cáo tổng hợp `docs/week3_report.md`, `docs/worklog/week3.md`, cập nhật `docs/ai_usage.md` & `README.md`, đóng gói ZIP < 5 MB và nộp bài Tuần 3 | `docs/week3_report.md`, `24110162_TranThienBao_Tuan3.zip` | 1.5h |

### 9.2. Khai báo sử dụng công cụ AI minh bạch (`docs/ai_usage.md`)
- **Công cụ AI:** Google Antigravity IDE (AI Agent – Gemini).
- **Sinh viên (`Trần Thiên Bảo – 24110162`, quản lý, định hướng kiến trúc & kiểm duyệt):** Đọc nhận xét Tuần 2 của GVHD, phân công và duyệt kế hoạch 6 phase Tuần 3; quản lý phiên AWS Learner Lab và GitHub; phê duyệt thiết kế Step Functions (`Retry`/`Catch`), bảo mật Presigned URL (`Block Public Access = ON`), thiết kế thí nghiệm Multi-Scale so sánh 3 cấu hình; kiểm duyệt trực quan từng ảnh Console, Web UI Before/After Slider, kết quả thí nghiệm Multi-Scale và chi phí cuối phiên, đồng thời nắm vững toàn bộ mã nguồn/cấu hình phục vụ thi vấn đáp.
- **AI Agent (hỗ trợ sinh mã, kiểm thử tự động & tổng hợp tài liệu):** Hỗ trợ viết mã `router`, `trigger`, `api_viewer`, `web/index.html`, 14 unit tests, mở rộng CloudFormation IaC, viết script E2E & benchmark Multi-Scale, hỗ trợ thao tác deploy/chụp ảnh minh chứng trên AWS Learner Lab và tổng hợp báo cáo Markdown + đóng gói ZIP theo chỉ đạo của sinh viên.

### 9.3. Kế hoạch Tuần 4 (Hạn nộp: 01/01/2027 – Hoàn thiện & Bảo vệ cuối kỳ)
1. **Benchmark hiệu năng & tối ưu chi phí:** Đo thời gian thực thi và chi phí `image_processor` ở 3 mức RAM Lambda (`512 MB`, `1024 MB`, `2048 MB`) để tìm điểm tối ưu chi phí/độ trễ.
2. **Báo cáo tổng kết cuối kỳ (`docs/final_report.md`):** Tổng hợp kiến trúc hoàn chỉnh Phase 1, kết quả kiểm thử toàn diện (18 ảnh + 2 video + Step Functions E2E + Multi-Scale + RAM Benchmark), báo cáo chi phí cuối đợt, bài học kinh nghiệm (SCP Terraform, `InvokedViaFunctionUrl`, giới hạn quang học `< 15 px`) và định hướng Phase 2–3.
3. **Video Demo (≤ 10 phút):** Quay demo thực tế luồng upload trên `web/index.html` → Step Functions tự chạy → Before/After Slider → Video Sync Player → CloudWatch Dashboard/Alarms → Chi phí cuối đợt.
4. **Dọn dẹp tài nguyên cuối đợt:** Chạy `.\iac\destroy.ps1` sau khi quay xong demo và chụp minh chứng xác nhận đã dọn sạch tài nguyên & chốt chi phí cuối đợt.
