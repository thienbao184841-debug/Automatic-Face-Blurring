# Báo Cáo Tổng Hợp & Worklog Tuần 1 – Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)

## 1. Thông tin chung & Phạm vi thực hiện

| Thông tin | Chi tiết |
| :--- | :--- |
| **Tên đề tài** | Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML) |
| **Môn học** | Điện toán Đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027 |
| **Giảng viên hướng dẫn (GVHD)** | Huỳnh Xuân Phụng |
| **Sinh viên thực hiện** | **Trần Thiên Bảo** – MSSV `24110162` (`24110162@student.hcmute.edu.vn`) |
| **Quy mô nhóm** | 1 sinh viên (đáp ứng quy định ≤ 2 sinh viên) |
| **Phạm vi môn học (4 tuần)** | **Phase 1**: Phiên bản chạy thực tế trên AWS Learner Lab (pipeline ảnh/video + so sánh Before/After) kèm báo cáo, IaC và minh chứng |
| **GitHub Repository** | https://github.com/thienbao184841-debug/Automatic-Face-Blurring (nhánh `main`) |
| **Tệp đính kèm Tuần 1** | `24110162_TranThienBao_Tuan1.zip` (toàn bộ mã nguồn IaC, sơ đồ kiến trúc, ghi chú kỹ thuật, bộ dữ liệu test công khai, 5 ảnh minh chứng Console, Worklog & Khai báo AI) |
| **Thời gian thực hiện Tuần 1** | 06/12/2026 – 07/12/2026 (**Tổng: 9.5 giờ**, đạt yêu cầu ≥ 8 giờ/tuần) |

---

## 2. Mục tiêu Tuần 1 & Bảng kiểm tuân thủ ràng buộc AWS Learner Lab

### 2.1. Checklist hoàn thành kế hoạch Tuần 1
- [x] **Nghiên cứu dịch vụ AWS:** Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`), AWS Lambda, Amazon S3, AWS Step Functions, FFmpeg / AWS Batch (optional), Amazon CloudWatch, AWS CloudFormation.
- [x] **Thiết kế kiến trúc & Vẽ sơ đồ:** Hoàn thiện kiến trúc **Serverless-first**, vẽ sơ đồ chuẩn (`architecture/diagram.drawio`, `architecture/diagram.png`) và nhúng sơ đồ luồng trực tiếp trong báo cáo.
- [x] **Thiết lập nền tảng trên AWS Learner Lab & Gắn tag:** Khởi động lab, xác thực `LabRole`, triển khai S3 Foundation bằng IaC (**AWS CloudFormation**), bật bảo mật (Block Public Access, SSE-S3), Lifecycle tối ưu chi phí và gắn đầy đủ tags `Project`/`Owner`.
- [x] **Chuẩn bị dữ liệu test hợp pháp:** Thu thập 18 ảnh + 2 video công khai (Public Domain / Creative Commons từ Wikimedia Commons) có bảng ghi rõ URL nguồn và giấy phép (`test_data/DATA_SOURCES.md`).
- [x] **Thu thập minh chứng & Lập Worklog:** Lưu 5 ảnh chụp AWS Console hiển thị đầy đủ **Account ID, Region, thời gian thực**, ghi Worklog 9.5 giờ và khai báo sử dụng AI minh bạch.

### 2.2. Đối chiếu 100% ràng buộc bắt buộc của AWS Academy Learner Lab
| Ràng buộc đề bài | Trạng thái thực tế Tuần 1 | Minh chứng kiểm chứng |
| :--- | :--- | :--- |
| **Region** chỉ `us-east-1` hoặc `us-west-2` | Đang triển khai tại **`us-east-1`** (N. Virginia) | CLI `aws configure get region` + ảnh Console |
| **IAM** chỉ dùng `LabRole`/`LabInstanceProfile`, không tạo User/Role mới | Sử dụng duy nhất **`arn:aws:iam::981887418173:role/LabRole`**, **0** IAM User/Role mới được tạo | `iac/template.yaml` (regex khóa cứng `LabRole`) + `05-iam-labrole.png` |
| **EC2** `nano`–`large`, ≤ 9 instances, ≤ 32 vCPU/region | **0** EC2 instance, **0** vCPU (chọn kiến trúc Serverless tối ưu) | `01-console-home-cost.png` |
| **EBS** ≤ 100 GB (`gp2`/`gp3`) | **0 GB** EBS | Kiến trúc Serverless không dùng EBS |
| **Gắn tag** `Project` và `Owner` cho mọi tài nguyên | Đã gắn 4 tags: `Project=Automatic-Face-Blurring`, `Owner=ThienBao-24110162`, `ManagedBy=CloudFormation`, `Phase=Phase1` trên cả Stack và S3 Bucket | `04-s3-properties-tags.png` |
| **Quản lý chi phí & dọn dẹp** sau phiên | Chi phí hiện tại: **`$0.00` / `$50.00`**; chỉ lưu S3 bucket rỗng (0 byte) + có sẵn script `iac/destroy.ps1` xóa sạch bằng 1 lệnh | `01-console-home-cost.png` + `iac/destroy.ps1` |
| **Dữ liệu có sự đồng ý hoặc công khai** | 100% ảnh/video thuộc **Public Domain (NASA) / Creative Commons** từ Wikimedia Commons | `test_data/DATA_SOURCES.md` |

---

## 3. Kết quả nghiên cứu dịch vụ AWS & Phân tích kỹ thuật (`docs/week1_tech_notes.md`)

| Dịch vụ AWS | Vai trò trong Pipeline Phase 1 | Giới hạn kỹ thuật & Ghi chú thiết kế | Ước tính chi phí |
| :--- | :--- | :--- | :--- |
| **Amazon S3** | Lưu trữ ảnh/video gốc (`input/`), kết quả đã làm mờ (`output/`), thống kê JSON (`metadata/`) và file tạm (`temp/`). | Bật **Block All Public Access**, mã hóa **SSE-S3 (`AES256`)**, Lifecycle tự động xóa `temp/` sau 1 ngày & hủy multipart upload lỗi. Truy cập xem ảnh/video an toàn qua **Presigned URL** (hết hạn 15 phút). | ~$0.023 / GB-tháng (gần $0 trong phạm vi lab) |
| **Amazon Rekognition** | `DetectFaces` tìm bounding box khuôn mặt; `DetectText` tìm vùng văn bản biển số xe; kết hợp `DetectLabels` (`License Plate`, `Vehicle`, `Car`) để giảm nhận diện nhầm chữ bảng hiệu/áo quần. | Ảnh qua S3 tối đa **15 MB** (`.jpg`, `.png`), qua Bytes tối đa **5 MB**. Lọc ngưỡng `Confidence >= 80%`, mở rộng padding **8–10%** quanh bounding box để tránh lộ viền mặt. | ~$0.001 / ảnh ($1 / 1.000 ảnh) |
| **AWS Lambda** | Thực thi các hàm `trigger`, `router`, `image_processor` (Pillow/OpenCV), `video_processor` (FFmpeg Layer) và `api_viewer` (tạo Presigned URL). | Timeout tối đa **15 phút**, RAM 128 MB–10.240 MB, `/tmp` tối đa **10 GB** (đủ tách/ghép video ngắn). Dùng sẵn `LabRole`. Đóng gói Pillow & FFmpeg Linux x86_64 qua Lambda Layer. | Free Tier / < $0.05 cho cả 4 tuần |
| **AWS Step Functions** | Điều phối luồng (`STANDARD` State Machine): kiểm tra định dạng (`Validate & Route`) → `Choice` rẽ nhánh Ảnh/Video → xử lý lỗi bằng `Retry` (exponential backoff khi Rekognition throttling) và `Catch` (file lỗi/sai định dạng). | Hiển thị biểu đồ thực thi trực quan từng trạng thái trên AWS Console, thuận tiện kiểm thử và demo. | ~$0.025 / 1.000 state transitions |
| **FFmpeg & AWS Batch (Optional)** | Tách frame video + giữ nguyên track audio (`-c:a copy`) → làm mờ từng frame → ghép lại MP4. | **Tối ưu Phase 1 (giảm ~10x chi phí):** Video 6–15s 20–30 fps thay vì gọi Rekognition tất cả frame sẽ lấy mẫu **2–3 fps** rồi áp dụng bounding box (có padding ~15% bù chuyển động) lên các frame trung gian. **AWS Batch** để ở trạng thái optional, định hướng mở rộng song song cho video dài ở **Phase 2**. | Tiết kiệm ~90% phí Rekognition Video |
| **Amazon CloudWatch** | Ghi structured JSON logs cho toàn bộ Lambda, dựng Operations Dashboard (Invocations, Duration, Errors) và Error Alarm (Tuần 3). | Hỗ trợ đo đạc hiệu năng p50/p95 và so sánh cấu hình RAM Lambda ở Tuần 4. | Free Tier |
| **AWS CloudFormation (IaC)** | Quản lý hạ tầng dưới dạng mã (`iac/template.yaml`), tái sử dụng trực tiếp cho Phase 2–3. | Tương thích 100% với chính sách SCP của AWS Learner Lab; hỗ trợ deploy/destroy tự động. | Miễn phí |

### Công thức chuyển đổi tọa độ Rekognition sang pixel (Pillow/OpenCV)
Với ảnh kích thước `W × H` và `BoundingBox = {Left, Top, Width, Height}` (tỷ lệ `0.0–1.0`), hệ số padding `p = 0.08`:
- `x1 = max(0, floor((Left - p * Width) * W))`
- `y1 = max(0, floor((Top - p * Height) * H))`
- `x2 = min(W, ceil((Left + (1 + p) * Width) * W))`
- `y2 = min(H, ceil((Top + (1 + p) * Height) * H))`

---

## 4. Thiết kế kiến trúc & Sơ đồ hệ thống

### 4.1. Lý do lựa chọn kiến trúc Serverless-First
- **Phù hợp nhóm 1 sinh viên trong 4 tuần:** Loại bỏ chi phí quản trị server, không phải cấu hình cụm EC2/NAT Gateway phức tạp (dễ tiêu hao nhanh budget `$50`).
- **Tuân thủ tuyệt đối `LabRole`:** Không phát sinh nhu cầu tạo Service-linked IAM Role tùy chỉnh như một số cấu hình AWS Batch phức tạp trên Learner Lab.
- **Chi phí cực thấp & dễ tái sử dụng:** Tài nguyên chỉ tính tiền theo lượt gọi; toàn bộ hạ tầng định nghĩa bằng CloudFormation IaC nên dễ mở rộng sang **Phase 2** (xử lý song song video dài với Step Functions Map/AWS Batch) và **Phase 3** (Human-in-the-loop review).

### 4.2. Sơ đồ kiến trúc hệ thống (Mermaid – đồng bộ với `architecture/diagram.png` & `diagram.drawio`)

```mermaid
flowchart LR
    User["User / Client<br/>(Public / Consented<br/>Images & Videos)"]
    WebUI["Before / After Web UI<br/>(Image Slider +<br/>Side-by-side Video)"]

    subgraph AWS["AWS Cloud (AWS Academy Learner Lab | us-east-1 | IAM: LabRole | Tags: Project, Owner)"]
        S3In["Amazon S3 (input/)<br/>face-blurring-media-24110162-2026<br/>Block Public Access + SSE-S3 AES256"]
        Trig["AWS Lambda: trigger<br/>(StartExecution)"]

        subgraph SFN["AWS Step Functions – STANDARD State Machine (Retry & Catch)"]
            Router["1. Validate & Route<br/>(Lambda: router)"]
            Choice{"Choice<br/>Image vs Video"}
            ImgProc["2A. Lambda: image_processor<br/>Rekognition + Plate Filter + Pillow Blur"]
            VidProc["2B. Lambda: video_processor<br/>FFmpeg Layer (2–3 fps sampling) + Blur"]
            Err["Error Handler (Catch)<br/>Log failure metadata"]
        end

        Rek["Amazon Rekognition<br/>DetectFaces / DetectText / DetectLabels"]
        S3Out["Amazon S3 (output/ & metadata/)<br/>Blurred Media + JSON Stats<br/>Lifecycle: temp/ expire 1d"]
        ApiView["AWS Lambda: api_viewer<br/>Generate 15-min Presigned URLs"]
        CW["Amazon CloudWatch<br/>Structured Logs | Dashboard | Alarm"]
        CFN["AWS CloudFormation (IaC)<br/>Stack: face-blurring-phase1"]
    end

    User -->|"1. Upload"| S3In
    S3In -->|"S3 Event"| Trig
    Trig -->|"Start"| Router
    Router --> Choice
    Choice -->|"Image (.jpg/.png)"| ImgProc
    Choice -->|"Video (.mp4)"| VidProc
    Choice -.->|"Unsupported / Error"| Err
    ImgProc -->|"API Calls"| Rek
    VidProc -->|"API Calls"| Rek
    ImgProc -->|"Save blurred + JSON"| S3Out
    VidProc -->|"Save blurred + JSON"| S3Out
    S3Out -->|"Read & Presign"| ApiView
    ApiView -->|"Presigned URLs"| WebUI
    User -->|"Compare Before/After"| WebUI
```

---

## 5. Kết quả triển khai nền tảng trên AWS Learner Lab & Xử lý sự cố thực tế

### 5.1. Sự cố thực tế về SCP trên Learner Lab & Quyết định kỹ thuật
- Ban đầu nhóm cài đặt **Terraform v1.17.2** (AWS Provider `v5.100.0`) và chạy `terraform apply` để tạo S3 bucket.
- **Lỗi gặp phải thực tế:** Terraform tạo bucket thành công nhưng thất bại ở bước đọc lại trạng thái với thông báo:
  `AccessDenied: User arn:aws:sts::981887418173:assumed-role/voclabs/... is not authorized to perform: s3:GetBucketObjectLockConfiguration ... with an explicit deny in a service control policy: arn:aws:organizations::953348734861:policy/o-ltupnvxsqt/service_control_policy/p-b6sbea9w`.
- **Nguyên nhân:** Organization Service Control Policy (SCP) của AWS Academy Learner Lab chặn tường minh quyền `s3:GetBucketObjectLockConfiguration`.
- **Hướng khắc phục:** Xóa bucket tạo dở và chuyển sang **AWS CloudFormation** (`iac/template.yaml`, `iac/deploy.ps1`, `iac/destroy.ps1`). CloudFormation là dịch vụ IaC gốc của AWS, không gọi API bị chặn bởi SCP, triển khai thành công 100% (`CREATE_COMPLETE`).

### 5.2. Kết quả xác thực thực tế qua AWS CLI & CloudFormation Outputs

**Kết quả `aws sts get-caller-identity` & `aws iam get-role --role-name LabRole`:**
```json
{
    "UserId": "AROA6JHIM746XPWIMKUCH:user5721896=24110162@student.hcmute.edu.vn",
    "Account": "981887418173",
    "Arn": "arn:aws:sts::981887418173:assumed-role/voclabs/user5721896=24110162@student.hcmute.edu.vn"
}
Region: us-east-1
LabRole ARN: arn:aws:iam::981887418173:role/LabRole
```

**Kết quả triển khai Stack CloudFormation `face-blurring-phase1` (`CREATE_COMPLETE` – 2026-12-07 17:00:13 UTC+0700):**

| OutputKey | OutputValue | Mô tả |
| :--- | :--- | :--- |
| `AwsAccountId` | `981887418173` | AWS Account ID đang triển khai |
| `AwsRegion` | `us-east-1` | AWS Region đang triển khai |
| `MediaBucketName` | `face-blurring-media-24110162-2026` | S3 Bucket chính (đã tạo sẵn `input/`, `output/`, `metadata/`, `temp/`) |
| `MediaBucketArn` | `arn:aws:s3:::face-blurring-media-24110162-2026` | ARN S3 Bucket |
| `LabRoleArn` | `arn:aws:iam::981887418173:role/LabRole` | ARN LabRole sẵn có dùng cho Lambda & Step Functions |

**Cấu hình bảo mật, Lifecycle & Tagging trong `iac/template.yaml`:**
- `PublicAccessBlockConfiguration`: bật toàn bộ 4 cờ chặn truy cập công khai (`true`).
- `BucketEncryption`: bật mặc định `SSEAlgorithm: AES256` (SSE-S3).
- `LifecycleConfiguration`: quy tắc `CleanupTempAndIncompleteUploads` tự xóa `temp/` sau **1 ngày** và hủy multipart upload dở dang sau **1 ngày**.
- `Tags`: `Project=Automatic-Face-Blurring`, `Owner=ThienBao-24110162`, `ManagedBy=CloudFormation`, `Phase=Phase1`.

---

## 6. Bộ dữ liệu thử nghiệm công khai hợp pháp (`test_data/DATA_SOURCES.md`)

Toàn bộ dữ liệu thử nghiệm được thu thập từ **Wikimedia Commons** (100% Public Domain / Creative Commons), không dùng dữ liệu cá nhân chưa có sự đồng ý:

| Nhóm kịch bản | Số lượng | File tiêu biểu | Giấy phép | Mục đích kiểm thử |
| :--- | :-: | :--- | :--- | :--- |
| 1 khuôn mặt rõ | 4 ảnh | `img_01_face_single.jpg` – `img_04_face_single.jpg` (chân dung phi hành gia NASA & ảnh chân dung CC) | Public domain (NASA), CC BY-SA 4.0 | Kiểm thử cơ bản `DetectFaces` |
| Nhiều khuôn mặt | 4 ảnh | `img_05_face_group.jpg` – `img_08_face_group.jpg` (ảnh họp báo/phi hành đoàn NASA) | Public domain (NASA) | Kiểm thử làm mờ đồng loạt nhiều mặt |
| Xe có biển số rõ | 4 ảnh | `img_09_plate_car.jpg` – `img_12_plate_car.jpg` | CC BY 2.0 / CC BY-SA 3.0 | Kiểm thử `DetectText` + lọc biển số |
| Người & xe trên phố | 3 ảnh | `img_13_street_mixed.jpg` – `img_15_street_mixed.jpg` | CC BY-SA 4.0 | Kiểm thử kết hợp khuôn mặt + biển số |
| Không có mục tiêu (Edge case) | 3 ảnh | `img_16_edge_no_target.jpg` – `img_18_edge_no_target.jpg` (phong cảnh núi/hoàng hôn) | CC0 / CC BY 2.0 / CC BY-SA 4.0 | Đảm bảo hệ thống không làm mờ nhầm |
| Video ngắn (6s, 720p, 20fps) | 2 video | `vid_01_faces_conference.mp4` (~2.3 MB), `vid_02_cars_plates.mp4` (~2.4 MB) | Public domain / CC (tạo pan ngang từ ảnh NASA & ảnh xe CC ở trên) | Kiểm thử FFmpeg tách/ghép frame + blur đối tượng di chuyển |

---

## 7. Danh mục ảnh minh chứng AWS Console (`evidence/week1/`)

Tất cả 5 ảnh chụp màn hình trong gói nộp bài và GitHub đều hiển thị rõ **Account ID (`9818-8741-8173`)**, **Region (`us-east-1` / Global cho IAM)** và **đồng hồ hệ thống (`12/7/2026`, `5:02–5:04 PM`)**:

| STT | Tên file minh chứng | Nội dung xác thực trên màn hình |
| :-: | :--- | :--- |
| 1 | `evidence/week1/01-console-home-cost.png` | AWS Console Home (`us-east-1`), Account ID `9818-8741-8173`, mục Cost and Usage hiển thị **$0.00** |
| 2 | `evidence/week1/02-cloudformation-stack.png` | CloudFormation Stacks: stack `face-blurring-phase1` trạng thái **`CREATE_COMPLETE`** (`2026-12-07 17:00:13 UTC+0700`) |
| 3 | `evidence/week1/03-s3-bucket-objects.png` | S3 Bucket `face-blurring-media-24110162-2026` với 4 thư mục `input/`, `metadata/`, `output/`, `temp/` |
| 4 | `evidence/week1/04-s3-properties-tags.png` | S3 Properties: bảng 4 User-defined tags (`Project`, `Owner`, `ManagedBy`, `Phase`) & Default encryption **SSE-S3** |
| 5 | `evidence/week1/05-iam-labrole.png` | IAM Roles: xác nhận sử dụng `LabRole` có sẵn của Learner Lab |

---

## 8. Worklog chi tiết Tuần 1 (06/12/2026 – 07/12/2026)

- **Sinh viên:** Trần Thiên Bảo – MSSV `24110162`
- **Vai trò:** Quản lý dự án, định hướng kiến trúc & lựa chọn công cụ, quản lý tài khoản AWS Learner Lab & GitHub, kiểm duyệt kết quả/minh chứng & rà soát mã nguồn (Solo)
- **Tổng số giờ:** **9.5 giờ** *(đạt chuẩn ≥ 8 giờ/tuần)*

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (File / Commit) | Số giờ |
| :--- | :--- | :--- | :-: |
| 06/12/2026 | Đọc phân tích đề bài, trích xuất toàn bộ ràng buộc bắt buộc của AWS Learner Lab, xây dựng kế hoạch chi tiết 4 tuần cho nhóm 1 người | `constraints.md`, `plan.md`, commit `4dd9f63` | 1.5h |
| 06/12/2026 | Tạo GitHub repo, khởi tạo cấu trúc thư mục chuẩn, cấu hình `.gitignore` chặn lộ secrets, cài đặt AWS CLI v2 (`2.43.3`) và Terraform (`1.17.2`) | `README.md`, `.gitignore`, GitHub repo | 1.5h |
| 07/12/2026 | Khởi động AWS Academy Learner Lab (`Account: 981887418173`, `Region: us-east-1`), nạp AWS CLI credentials, kiểm chứng `aws sts get-caller-identity` và ARN `LabRole` | `evidence/week1/01-console-home-cost.png`, `05-iam-labrole.png` | 1.5h |
| 07/12/2026 | Nghiên cứu giới hạn API Amazon Rekognition, Lambda, Step Functions, FFmpeg; thiết kế kiến trúc Serverless-first và vẽ sơ đồ kiến trúc | `docs/week1_tech_notes.md`, `architecture/diagram.drawio`, `architecture/diagram.png` | 2.0h |
| 07/12/2026 | Triển khai S3 Foundation bằng IaC: gặp lỗi SCP Learner Lab chặn `s3:GetBucketObjectLockConfiguration` trên Terraform `v1.17.2` (AWS Provider `v5.100.0`) → chuyển sang **AWS CloudFormation**, deploy thành công stack `face-blurring-phase1` kèm S3 bucket, SSE-S3, Block Public Access, Lifecycle và tags `Project`/`Owner` | `iac/template.yaml`, `iac/deploy.ps1`, `iac/destroy.ps1`, `evidence/week1/02-04*.png`, commit `102acc2` | 1.5h |
| 07/12/2026 | Thu thập bộ 18 ảnh + 2 video công khai hợp pháp từ Wikimedia Commons, rà soát thay thế ảnh chân dung phù hợp môi trường học thuật, lập bảng bản quyền & cập nhật Worklog/AI disclosure | `test_data/`, `test_data/DATA_SOURCES.md`, `docs/worklog/week1.md`, `docs/ai_usage.md`, commit `c6b3494` | 1.5h |

---

## 9. Khai báo sử dụng công cụ AI minh bạch (`docs/ai_usage.md`)

- **Công cụ AI đã sử dụng:** Google Antigravity IDE (AI Agent – Gemini).
- **Phân công vai trò minh bạch:**
  - **Sinh viên (Trần Thiên Bảo – vai trò quản lý, định hướng & kiểm duyệt):** Xác định yêu cầu đề bài và giới hạn Phase 1; tự tạo & quản lý GitHub repository, tài khoản trường và phiên làm việc AWS Academy Learner Lab; đánh giá và phê duyệt phương án kiến trúc Serverless-first cùng quyết định chuyển IaC sang AWS CloudFormation khi gặp giới hạn SCP; rà soát kết quả triển khai thực tế trên AWS Console (stack, bucket, tags, mã hóa, chi phí `$0.00`), kiểm duyệt tính học thuật/hợp pháp của bộ dữ liệu test, chỉnh sửa thông tin cá nhân/worklog và đọc hiểu toàn bộ cấu hình/mã nguồn để giải thích khi thi vấn đáp.
  - **AI Agent (vai trò hỗ trợ triển khai kỹ thuật & soạn thảo):** Tổng hợp checklist ràng buộc, đề xuất lộ trình 4 tuần và ghi chú kỹ thuật; hỗ trợ cài đặt AWS CLI/Terraform, sinh file sơ đồ kiến trúc (`.drawio`, script xuất `diagram.png`), viết template CloudFormation (`iac/template.yaml`, `deploy.ps1`, `destroy.ps1`) và script tải dữ liệu Wikimedia Commons; hỗ trợ thao tác cấu hình môi trường, chạy lệnh triển khai trên AWS Learner Lab, chụp ảnh minh chứng và đóng gói bài nộp theo chỉ đạo của sinh viên.

---

## 10. Kế hoạch thực hiện Tuần 2 (Core Pipeline Implementation)
1. Hiện thực hàm làm mờ ảnh (Gaussian Blur / Mosaic với padding biên) bằng **Pillow/OpenCV** và tích hợp **Amazon Rekognition** (`DetectFaces` + `DetectText` + lọc biển số xe kết hợp `DetectLabels` & regex) trong `src/image_processor/`.
2. Đóng gói **Lambda Layer** (Pillow + FFmpeg static binary Linux x86_64) và hiện thực `src/video_processor/` với kỹ thuật lấy mẫu **2–3 fps** nhằm giảm ~10x chi phí Rekognition.
3. Mở rộng `iac/template.yaml` để triển khai các Lambda function (gắn `LabRole` + tags `Project`/`Owner`), chạy kiểm thử thực tế trên 18 ảnh + 2 video mẫu và lưu ảnh minh chứng Before/After Tuần 2.
