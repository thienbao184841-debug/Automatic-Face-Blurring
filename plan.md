# Kế Hoạch Chi Tiết 4 Tuần (Solo – Mục Tiêu Xuất Sắc)

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Thực hiện:** 1 sinh viên (khuyến nghị **10–12 giờ/tuần**, vượt mức tối thiểu 8 giờ/tuần để đạt chất lượng xuất sắc)
- **Tài liệu liên quan:** [project.md](./project.md) | [constraints.md](./constraints.md)

---

## 1. Chiến Lược Kiến Trúc Tối Ưu Cho Nhóm 1 Người Trên AWS Learner Lab

Vì bạn làm một mình và bị giới hạn quyền IAM (`LabRole` – không được tạo Role mới), kiến trúc **Serverless-first** là lựa chọn thông minh nhất: **ổn định, chi phí gần như $0–$2 cho cả 4 tuần, không lo quên tắt EC2 làm cháy budget, nhưng vẫn phủ đủ 100% dịch vụ bắt buộc.**

### Luồng hệ thống đề xuất
```text
[Người dùng / Web Demo]
        │  Upload ảnh (.jpg/.png) hoặc video (.mp4)
        ▼
[Amazon S3 - input/]  ──(S3 Event Notification)──▶  [Lambda Trigger]
                                                            │ StartExecution
                                                            ▼
                                               [AWS Step Functions]
                                                ├── State 1: Validate & Route (Lambda)
                                                ├── State 2: Choice (Image vs Video)
                                                │     ├── Nhánh Image: [Lambda Image Processor]
                                                │     │    • Rekognition DetectFaces + DetectText
                                                │     │    • (Điểm cộng) DetectLabels để lọc vùng Vehicle/License Plate
                                                │     │    • Làm mờ bằng Pillow/OpenCV → lưu S3 output/
                                                │     └── Nhánh Video: [Lambda Video Processor (FFmpeg)]
                                                │          • FFmpeg tách frames + giữ audio
                                                │          • Nhận diện & làm mờ (tối ưu bằng frame sampling/tracking)
                                                │          • FFmpeg ghép lại video MP4 → lưu S3 output/
                                                │          • (Tùy chọn Tuần 3) Dockerfile sẵn sàng cho AWS Batch
                                                ├── State 3: Save Metadata (JSON trên S3 hoặc DynamoDB)
                                                └── Error Handling: Retry + Catch → Log lỗi / Failed state
                                                            │
                                                            ▼
                                     [Amazon S3 - output/ & metadata/]
                                                            │
                                                            ▼
                        [Giao diện So sánh Before / After (HTML/JS + Presigned URL)]
```

### Dịch vụ & Công cụ chốt sử dụng
| Hạng mục | Lựa chọn đề xuất | Lý do |
| :--- | :--- | :--- |
| **Region** | `us-east-1` | Hỗ trợ đầy đủ Rekognition, Step Functions, Lambda, giá rẻ nhất |
| **IAM** | `LabRole` (có sẵn) | Đúng ràng buộc Learner Lab, không tạo Role mới |
| **Storage** | Amazon S3 (Block Public Access ON) | An toàn bảo mật; xem ảnh/video bằng **Presigned URL** |
| **Orchestration** | AWS Step Functions | Rẽ nhánh ảnh/video, có `Retry`/`Catch`, dễ demo luồng trực quan |
| **AI/CV** | Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`) + Pillow/OpenCV | Đáp ứng đề bài + giảm nhận diện nhầm biển số xe |
| **Video** | FFmpeg (qua Lambda Layer hoặc Lambda Container Image) | Nhẹ, dễ kiểm soát trên Learner Lab; giữ Docker sẵn nếu muốn mở rộng AWS Batch |
| **Monitoring** | CloudWatch Logs + CloudWatch Dashboard + Alarm | Dễ lấy minh chứng vận hành và đo hiệu năng |
| **IaC** | **Terraform** hoặc **AWS SAM / CloudFormation** | Dễ gắn tag hàng loạt (`Project`, `Owner`), tái sử dụng cho Phase 2–3, dọn tài nguyên bằng 1 lệnh |

---

## 2. Cấu Trúc Thư Mục Git Đề Xuất

Tạo repo Git ngay từ Tuần 1 theo cấu trúc sạch sẽ để giảng viên chấm điểm cao về tính chuyên nghiệp:

```text
face-blurring-aws/
├── README.md                  # Tổng quan, kiến trúc, hướng dẫn deploy & chạy thử
├── architecture/              # Sơ đồ kiến trúc (.drawio, .png)
├── iac/                       # Terraform hoặc AWS SAM / CloudFormation templates
├── src/
│   ├── trigger/               # Lambda nhận S3 event → gọi Step Functions
│   ├── router/                # Lambda kiểm tra định dạng/kích thước file
│   ├── image_processor/       # Lambda xử lý ảnh (Rekognition + Pillow/OpenCV)
│   ├── video_processor/       # Lambda/Docker xử lý video (FFmpeg + Rekognition)
│   └── api_viewer/            # Lambda tạo Presigned URL + trả metadata cho web Before/After
├── web/                       # Trang HTML/CSS/JS so sánh Before/After (slider ảnh + video song song)
├── test_data/                 # Bộ dữ liệu mẫu public (ghi rõ nguồn/license trong DATA_SOURCES.md)
├── scripts/                   # Script benchmark hiệu năng, upload batch test, dọn rác S3
├── evidence/                  # Ảnh chụp màn hình Console/CLI theo từng tuần
└── docs/
    ├── worklog/               # week1.md, week2.md, week3.md, week4.md
    ├── ai_usage.md            # Khai báo rõ ràng các phần có AI hỗ trợ
    └── report.md              # Bản nháp nội dung báo cáo cuối kỳ
```

---

## 3. Lộ Trình Chi Tiết 4 Tuần

### TUẦN 1: Nghiên Cứu, Thiết Kế Kiến Trúc & Dựng Nền Tảng (~10 giờ)
> **Mục tiêu:** Chốt kiến trúc, kiểm chứng giới hạn thực tế trên AWS Learner Lab, dựng xong khung hạ tầng cơ bản và bộ dữ liệu test hợp pháp.

| STT | Công việc chi tiết | Giờ | Đầu ra (Deliverable) |
| :-: | :--- | :-: | :--- |
| 1.1 | Khởi động AWS Learner Lab, lấy `Account ID`, `Region` (`us-east-1`), và ARN của `LabRole`. Cấu hình AWS CLI trên máy để test nhanh (`aws sts get-caller-identity`). | 1.5h | CLI kết nối thành công; ảnh chụp minh chứng đầu tiên |
| 1.2 | Nghiên cứu nhanh API Amazon Rekognition (`DetectFaces`, `DetectText`, `DetectLabels`), giới hạn kích thước ảnh/Lambda (`/tmp`, timeout, memory) và cách đóng gói Pillow/OpenCV/FFmpeg. | 2.0h | Ghi chú giới hạn kỹ thuật & phương án đóng gói |
| 1.3 | Vẽ **Sơ đồ kiến trúc (Architecture Diagram)** chi tiết bằng draw.io (dùng icon AWS chuẩn), thể hiện rõ luồng Image, luồng Video, IAM `LabRole`, CloudWatch, Before/After UI. | 2.0h | File `architecture/diagram.png` & `.drawio` |
| 1.4 | Khởi tạo Git repo, tạo S3 bucket (`input/`, `output/`, `metadata/`) có bật **Block Public Access**, versioning/lifecycle xóa file tạm, và gắn đầy đủ tag `Project` + `Owner`. | 2.0h | S3 bucket hoạt động + repo Git có khung thư mục |
| 1.5 | Thu thập bộ **Test Dataset hợp pháp** (public license như Unsplash/Pexels/Wikimedia hoặc ảnh tự chụp của bản thân): 15–20 ảnh (1 mặt, nhiều mặt, góc nghiêng, có biển số xe, ảnh phong cảnh không có mặt/biển số) + 2–3 video ngắn (5–15 giây, 720p). Ghi rõ nguồn & license. | 1.5h | Thư mục `test_data/` + file `DATA_SOURCES.md` |
| 1.6 | Chụp ảnh minh chứng Tuần 1 (S3, Tags, LabRole, Billing) + viết **Worklog Tuần 1**. | 1.0h | `evidence/week1/` + `docs/worklog/week1.md` |

---

### TUẦN 2: Hiện Thực Chức Năng Lõi (Core Pipeline) (~12 giờ)
> **Mục tiêu:** Xử lý ảnh và video chạy thật 100% trên AWS Lambda + Rekognition, làm mờ chính xác khuôn mặt và biển số xe.

| STT | Công việc chi tiết | Giờ | Đầu ra (Deliverable) |
| :-: | :--- | :-: | :--- |
| 2.1 | Viết & test cục bộ (hoặc trực tiếp trên AWS) hàm làm mờ ảnh bằng **Pillow/OpenCV**: nhận tọa độ `BoundingBox` (dạng tỷ lệ 0–1 từ Rekognition), quy đổi ra pixel, áp dụng Gaussian Blur hoặc Pixelation (có padding nhẹ 5–10% quanh khuôn mặt để không sót rìa). | 2.5h | Module blur ảnh chạy chuẩn, không lỗi biên ảnh |
| 2.2 | Tích hợp **Rekognition `DetectFaces`** + **`DetectText`** vào `image_processor` Lambda: <br>• Lọc mặt theo `Confidence >= 80%`.<br>• Lọc biển số xe thông minh: kết hợp `DetectLabels` (`License Plate` / `Car`) hoặc regex biển số xe + confidence để tránh làm mờ nhầm chữ bảng hiệu/áo quần.<br>• Lưu ảnh đã làm mờ vào `s3://.../output/` và file JSON kết quả (`faces_count`, `plates_count`, `boxes`, `processing_ms`) vào `s3://.../metadata/`. | 3.5h | Lambda xử lý ảnh chạy thật trên AWS |
| 2.3 | Đóng gói dependency (**Pillow / OpenCV / FFmpeg**) bằng Lambda Layer hoặc Docker Container Image (ECR → Lambda) và deploy lên AWS với `LabRole`. | 2.0h | Layer/Image hoạt động ổn định trên AWS |
| 2.4 | Hiện thực `video_processor` Lambda với **FFmpeg**:<br>• Tải video từ `input/` về `/tmp`.<br>• Dùng FFmpeg tách frames (và giữ nguyên track âm thanh).<br>• Gọi Rekognition xử lý từng frame (để tiết kiệm chi phí & tăng tốc: có thể phân tích mỗi N frame hoặc 2–3 fps rồi nội suy/giữ vùng mờ giữa các frame kề nhau, đồng thời giải thích kỹ thuật tối ưu này trong báo cáo!).<br>• Ghép frames + audio thành video `.mp4` và upload lên `output/`. | 3.0h | Lambda xử lý video ngắn chạy thành công |
| 2.5 | Kiểm thử đơn vị từng Lambda với ảnh/video mẫu, chụp ảnh minh chứng + viết **Worklog Tuần 2**. | 1.0h | `evidence/week2/` + `docs/worklog/week2.md` |

> **Mẹo chuyên nghiệp cho phần Video:** Nếu bạn xử lý video 10 giây ở 30fps = 300 frames, gọi Rekognition cả 300 lần sẽ tốn khoảng $0.30/video và chậm (~60–90s). Nếu bạn lấy mẫu **2–3 fps** (~25–30 frames) rồi áp dụng cùng bounding box (có nới rộng nhẹ 15%) cho các frame ở giữa (hoặc dùng OpenCV tracker), chi phí giảm **10 lần** và tốc độ tăng **5–8 lần** — đây là điểm cộng cực lớn về tư duy tối ưu Cloud!

---

### TUẦN 3: Tích Hợp Step Functions, Bảo Mật, Giám Sát, UI & IaC (~12 giờ)
> **Mục tiêu:** Hệ thống chạy hoàn toàn tự động End-to-End, có giao diện so sánh Before/After đẹp mắt, có CloudWatch Dashboard và IaC hoàn chỉnh.

| STT | Công việc chi tiết | Giờ | Đầu ra (Deliverable) |
| :-: | :--- | :-: | :--- |
| 3.1 | Xây dựng **AWS Step Functions State Machine**:<br>• Tạo `trigger` Lambda (nhận S3 Event từ `input/` → gọi `start_execution`).<br>• Tạo `router` Lambda (kiểm tra extension `.jpg/.png/.mp4`, kiểm tra dung lượng).<br>• Cấu hình `Choice` state rẽ nhánh Image / Video / Unsupported.<br>• Cấu hình `Retry` (khi Rekognition bị throttling) và `Catch` (ghi log lỗi sạch sẽ khi file hỏng). | 3.0h | Pipeline End-to-End tự động hoàn toàn |
| 3.2 | Xây dựng giao diện **So sánh Before / After**:<br>• Tạo `api_viewer` Lambda (gắn Function URL hoặc API Gateway) trả về danh sách file đã xử lý kèm **Presigned URL** (hết hạn sau 15 phút) cho ảnh/video gốc & ảnh/video đã mờ + JSON metadata.<br>• Tạo trang web tĩnh (`web/index.html`) có thanh kéo **Before / After Slider** cho ảnh, trình phát song song cho video, nút upload trực tiếp (qua Presigned PUT URL) và bảng hiển thị số mặt/biển số đã làm mờ. | 3.0h | Demo trực quan, ấn tượng khi quay video và vấn đáp |
| 3.3 | **Bảo mật & Giám sát (CloudWatch):**<br>• Đảm bảo S3 bucket chặn public access, bật mã hóa SSE-S3, kiểm tra không hardcode credentials trong code.<br>• Viết structured JSON logging cho tất cả Lambda.<br>• Tạo **CloudWatch Dashboard** (Lambda Invocations, Duration, Errors; Step Functions Executions Succeeded/Failed) + ít nhất 1 **CloudWatch Alarm** khi Lambda có lỗi. | 2.0h | Dashboard + Alarm + checklist bảo mật |
| 3.4 | **Tự động hóa / IaC (Terraform hoặc AWS SAM):**<br>• Chuyển toàn bộ hạ tầng (S3, Lambda, Step Functions, CloudWatch Alarm, Tags `Project`/`Owner`) vào template IaC, nhận `lab_role_arn` làm biến đầu vào.<br>• Test deploy sạch từ template trên môi trường mới (hoặc verify `plan`/`validate`).<br>• *(Tùy chọn nếu còn sức)*: Chuẩn bị thêm `Dockerfile` + định nghĩa Job cho AWS Batch để trình bày hướng mở rộng Phase 2. | 3.0h | Thư mục `iac/` triển khai được tự động |
| 3.5 | Chụp ảnh minh chứng Step Functions graph (xanh mượt), CloudWatch Dashboard, UI Before/After + viết **Worklog Tuần 3**. | 1.0h | `evidence/week3/` + `docs/worklog/week3.md` |

---

### TUẦN 4: Kiểm Thử Toàn Diện, Tối Ưu Chi Phí, Báo Cáo & Demo (~10–12 giờ)
> **Mục tiêu:** Có số liệu đo đạc thuyết phục, báo cáo mạch lạc, video demo dưới 10 phút chất lượng cao, dọn sạch tài nguyên và sẵn sàng thi vấn đáp.

| STT | Công việc chi tiết | Giờ | Đầu ra (Deliverable) |
| :-: | :--- | :-: | :--- |
| 4.1 | **Kiểm thử tổng thể (End-to-End & Edge Cases):**<br>• Chạy toàn bộ 20 ảnh + 2–3 video mẫu.<br>• Test các ca khó (edge cases): ảnh không có mặt/biển số, ảnh nhiều người, mặt đeo khẩu trang/nghiêng, file sai định dạng (`.txt`/`.pdf`) để chứng minh Step Functions bắt lỗi đúng.<br>• Ghi lại bảng số liệu: Độ chính xác phát hiện mặt/biển số, thời gian xử lý trung bình (p50/p95). | 2.5h | Bảng kết quả kiểm thử & đánh giá định lượng |
| 4.2 | **Tối ưu chi phí & Benchmark:**<br>• Thử nghiệm 2–3 mức RAM Lambda (ví dụ 512MB vs 1024MB vs 2048MB) để tìm điểm cân bằng tốc độ/chi phí.<br>• Tính toán chi phí thực tế từ AWS Billing / Cost Explorer và ước lượng chi phí khi scale lên 10.000 ảnh/tháng.<br>• Bật S3 Lifecycle tự xóa file tạm sau 1–7 ngày. | 1.5h | Mục Phân tích & Tối ưu chi phí trong báo cáo |
| 4.3 | **Viết Báo cáo cuối kỳ hoàn chỉnh:**<br>1. Giới thiệu bài toán & yêu cầu quyền riêng tư.<br>2. Kiến trúc hệ thống & lý do chọn từng dịch vụ AWS.<br>3. Chi tiết cài đặt (kèm luồng Step Functions, thuật toán lọc biển số & xử lý video).<br>4. Bảo mật, Giám sát (CloudWatch) & IaC.<br>5. Kết quả kiểm thử (ảnh Before/After + số liệu đo đạc).<br>6. Báo cáo chi phí & Kế hoạch dọn dẹp tài nguyên.<br>7. Đề xuất mở rộng Phase 2, Phase 3 và hướng nghiên cứu.<br>8. Phụ lục: Worklog 4 tuần + **Khai báo sử dụng AI** + Bộ ảnh minh chứng (đủ Account ID, Region, Time). | 3.5h | File báo cáo PDF/DOCX hoàn chỉnh |
| 4.4 | **Quay Video Demo (tối đa 8–9 phút để an toàn dưới mốc 10 phút):**<br>• 0:00–1:30: Giới thiệu đề tài & sơ đồ kiến trúc.<br>• 1:30–3:30: Tour nhanh AWS Console (S3, Step Functions, Lambda, Tags, CloudWatch — thấy rõ Account ID & Region).<br>• 3:30–7:00: Demo chạy thật! Upload 1 ảnh (có mặt + biển số) và 1 video ngắn → mở Step Functions xem luồng chạy real-time → mở giao diện Before/After kéo slider so sánh → xem CloudWatch Log/Dashboard.<br>• 7:00–8:30: Demo xử lý lỗi (file không hợp lệ) + báo cáo chi phí & hướng mở rộng. | 2.0h | Video demo `.mp4` rõ nét, âm thanh rõ, ≤ 10 phút |
| 4.5 | **Dọn dẹp tài nguyên & Chuẩn bị Vấn đáp:**<br>• Chụp ảnh tổng chi phí cuối kỳ (Final Cost).<br>• Dọn dẹp toàn bộ tài nguyên (xóa file S3, chạy `destroy` IaC, kiểm tra lại Console đảm bảo không còn gì phát sinh tiền), chụp ảnh minh chứng đã dọn dẹp.<br>• Đẩy toàn bộ code, IaC, README lên Git.<br>• Tự ôn trả lời 10 câu hỏi vấn đáp trọng tâm (về IAM `LabRole`, S3 Presigned URL, Step Functions, Rekognition bounding box, tối ưu video FFmpeg, chi phí). | 1.5h | Repo sạch, tài nguyên đã dọn, sẵn sàng vấn đáp |

---

## 4. Checklist Các Điểm "Ăn Điểm Xuất Sắc" (Phân Biệt Bài 9.5–10 Với Bài 7–8)

- [ ] **Không chỉ che mặt mà lọc biển số xe có chọn lọc** (không làm mờ bừa toàn bộ chữ trong ảnh nhờ kết hợp `DetectText` + regex / `DetectLabels`).
- [ ] **Có cả nhánh Ảnh và nhánh Video chạy thật**, đặc biệt có giải thích kỹ thuật tối ưu frame sampling cho video để giảm chi phí Rekognition.
- [ ] **Step Functions có `Choice`, `Retry`, `Catch`** — demo được cả trường hợp thành công lẫn trường hợp file lỗi.
- [ ] **Giao diện Before/After trực quan** (có thanh trượt so sánh ảnh, dùng Presigned URL thay vì mở public S3 bucket).
- [ ] **Có IaC (Terraform/SAM)** gắn tag `Project` & `Owner` tự động cho mọi tài nguyên.
- [ ] **Có CloudWatch Dashboard + Alarm** và số liệu đo đạc định lượng (latency, accuracy ước lượng, so sánh mức RAM Lambda, bảng tính chi phí).
- [ ] **Tuân thủ 100% ràng buộc** trong [constraints.md](./constraints.md): mọi screenshot rõ Account ID + Region + Time, worklog đủ 4 tuần, khai báo AI minh bạch.

---

## 5. Mẫu Worklog & Khai Báo AI (Dùng Hàng Tuần)

### Mẫu Worklog (`docs/worklog/weekX.md`)
```markdown
# Worklog Tuần X (DD/MM/2026 – DD/MM/2026)
- **Sinh viên:** [Họ và tên] – [MSSV]
- **Vai trò:** Thiết kế kiến trúc, phát triển backend/IaC, kiểm thử & tài liệu (Solo)
- **Tổng số giờ:** XX giờ (yêu cầu ≥ 8 giờ)

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng | Số giờ |
| :--- | :--- | :--- | :-: |
| DD/MM | ... | Commit `#...`, ảnh `evidence/weekX/...` | 2.5h |
```

### Mẫu Khai báo sử dụng AI (`docs/ai_usage.md`)
```markdown
# Khai Báo Sử Dụng Công Cụ AI
| Thành phần | Công cụ AI | Mức độ hỗ trợ | Sinh viên tự thực hiện & kiểm chứng |
| :--- | :--- | :--- | :--- |
| Lập kế hoạch & kiến trúc | Gemini / ChatGPT | Tham khảo phương án kiến trúc serverless | Tự quyết định luồng, vẽ sơ đồ, tự cấu hình trên AWS Learner Lab |
| Code Python làm mờ ảnh | ... | Gợi ý hàm Pillow & regex biển số | Tự chỉnh sửa tọa độ, test trên 20 ảnh thực tế, hiểu rõ từng dòng code |
| IaC Terraform/SAM | ... | Sinh khung template ban đầu | Tự điều chỉnh gắn `LabRole`, gắn tags, tự chạy deploy & kiểm lỗi |
```
