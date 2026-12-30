# Kịch Bản Quay Video Demo Thực Tế (≤ 10 Phút) – Phase 1

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML)
- **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (HCMUTE – Điện toán Đám mây Đợt 2, HK1 2026–2027)
- **Thời lượng mục tiêu:** **7 phút 30 giây – 8 phút 30 giây** *(bắt buộc ≤ 10:00 theo quy định môn học)*
- **Độ phân giải khuyến nghị:** `1920×1080` (hoặc `2560×1600` scale 125–150% cho dễ đọc chữ), `30 fps`, định dạng `.mp4` (H.264 + AAC).
- **Công cụ quay gợi ý trên Windows:** OBS Studio (ưu tiên, ghi sạch thanh taskbar có đồng hồ + micro rõ) hoặc Xbox Game Bar (`Win + Alt + R`).

---

## Thông Tin Video Demo (Đã hoàn tất & Kiểm chứng – Phase 4.3)

| Thông tin | Giá trị đã kiểm chứng |
| :--- | :--- |
| **Tên tệp video** | `24110162-Trần Thiên Bảo_VidDemo.mp4` (`36.92 MB`) |
| **Link xem công khai (Google Drive)** | https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing |
| **Trạng thái chia sẻ** | Công khai (`Anyone with the link can view` — kiểm chứng HTTP `200`, không yêu cầu đăng nhập) |
| **Thời lượng thực tế (`ffmpeg`)** | **`06:30`** (`00:06:29.93` — **đạt chuẩn ≤ 10:00**) |
| **Chất lượng hình ảnh & âm thanh** | Video `1920×1080` Full HD (`H.264 Main`, `30 fps`, `yuv420p`) + Audio `AAC LC`, `48 kHz`, `stereo`, `192 kb/s` |
| **Ngày quay live trên AWS** | `30/12/2026` — Account ID `9818-8741-8173`, Region `us-east-1` (N. Virginia) |

### Mục lục nội dung đã trình bày trong Video Demo (`06:30`)
1. **Phần 1 – Giới thiệu & Sơ đồ kiến trúc End-to-End:** Trình bày bài toán bảo vệ quyền riêng tư, kiến trúc 100% Serverless trên `us-east-1` dùng `LabRole`, luồng S3 Event → `trigger` → Step Functions → `image_processor` (8%) / `video_processor` (2 fps `-89.2%` API, 15%) → `api_viewer` Presigned URL → Web UI.
2. **Phần 2 – Tour Hạ tầng CloudFormation & Bảo mật S3:** Trình diễn stack `face-blurring-phase1` (`UPDATE_COMPLETE`, **21 Resources, 21 Outputs**), lý do chuyển từ Terraform sang CloudFormation do SCP, S3 bucket bật đủ 4 cờ **Block all public access**, SSE-S3 `AES256`, Lifecycle `temp/` 1 ngày và Event prefix `input/`.
3. **Phần 3 – Live Demo End-to-End (`web/index.html` ↔ Step Functions):** Upload trực tiếp ảnh `demo_live_car.jpg` qua Presigned PUT URL → xem Step Functions tự động kích hoạt Graph view xanh mượt (`ValidateAndRoute` → `RouteByMediaType` → `ProcessImage`) → kéo thanh trượt **Before / After Slider** trên mặt & biển số `JSP-257` → phát song song đồng bộ **Video Before / After** (`H.264`) → kiểm chứng ca lỗi `e2e_invalid.txt` qua nhánh `Catch / RecordFailure`.
4. **Phần 4 – Giám sát CloudWatch & 2 Thực nghiệm định lượng:** Tour CloudWatch Dashboard `face-blurring-operations` (4 widgets) & 2 CloudWatch Alarms; trình bày kết quả **Multi-Scale (`img_13`–`15`, `img_16` = 0 FP, `img_09` bắt thêm biển nền xa `16 AP`)** và **RAM Benchmark (`512 / 1024 / 2048 MB`, Peak `122 MB`)**.
5. **Phần 5 – Chi phí thực tế & Kế hoạch Destroy cuối khóa:** Hiển thị chi phí thực tế cả đợt trên AWS Console & Learner Lab (`~$1.5 / $50`), kế hoạch chạy `.\iac\destroy.ps1` ngay sau khi quay demo và hướng mở rộng Phase 2–3.

---

## 1. Checklist Chuẩn Bị Trước Khi Bấm Quay (Pre-flight)

- [ ] **AWS Learner Lab** đang ở trạng thái xanh (`Ready`) và đã đăng nhập AWS Management Console (`us-east-1`, hiển thị rõ **Account ID `9818-8741-8173`** ở góc trên phải).
- [ ] Mở sẵn **5 tab Chrome** gọn gàng theo đúng thứ tự trình bày:
  1. **Tab 1:** GitHub repo `https://github.com/thienbao184841-debug/Automatic-Face-Blurring` + ảnh sơ đồ `architecture/diagram.png`.
  2. **Tab 2:** AWS Console — **CloudFormation Stack `face-blurring-phase1`** (`Resources` / `Outputs`) và S3 Bucket `face-blurring-media-24110162-2026`.
  3. **Tab 3:** AWS Console — **Step Functions `face-blurring-pipeline`** (danh sách Executions).
  4. **Tab 4:** Giao diện Web sống **`web/index.html?api=https://oo33zmi5wluqd5r7d53apmuaz40vyzsw.lambda-url.us-east-1.on.aws`** (đã kết nối `Online • us-east-1`).
  5. **Tab 5:** AWS Console — **CloudWatch Dashboard `face-blurring-operations`**, **CloudWatch Alarms** và **Console Home Cost & Usage**.
- [ ] Chuẩn bị sẵn 1 ảnh thử nghiệm trên máy: `test_data/images/demo_live_car.jpg` (bản sao của `img_09_plate_car.jpg`, có cả khuôn mặt & biển số xe `JSP-257`) để upload trực tiếp trên `web/index.html` trong lúc quay!
- [ ] Mở sẵn 2 ảnh biểu đồ thực nghiệm (`evidence/week3/before_after/multiscale_img13_15_comparison.jpg` & `evidence/week4/ram_benchmark_chart.png`) để chuyển nhanh ở phút 6:00.
- [ ] Tắt thông báo Windows (Do Not Disturb), đảm bảo thanh đồng hồ Windows góc dưới phải hiển thị rõ ràng.

---

## 2. Timeline Chi Tiết & Lời Thuyết Minh (~8 Phút 00 Giây)

### Đoạn 1 (`0:00 – 1:15` | 1p15s): Giới thiệu Đề tài & Kiến trúc Serverless-First
- **Màn hình:** Tab 1 — `architecture/diagram.png` (zoom vừa màn hình) & GitHub repo.
- **Thao tác:** Trỏ chuột lần lượt theo luồng dữ liệu trên sơ đồ từ trái sang phải (User → S3 → Trigger → Step Functions → Image/Video Lambda → Rekognition → API Viewer Presigned URL → Web UI + CloudWatch + CloudFormation).
- **Lời thoại gợi ý:**
  > *"Em chào thầy và hội đồng. Em là Trần Thiên Bảo, MSSV 24110162. Hôm nay em xin demo đồ án môn Điện toán Đám mây với đề tài **Automatic Face Blurring to Protect Privacy in Images/Video – Phase 1**.*
  > *Hệ thống được thiết kế hoàn toàn theo kiến trúc **Serverless-First** trên AWS Learner Lab tại Region `us-east-1`, chỉ sử dụng duy nhất **`LabRole`** có sẵn, không tạo IAM User/Role mới, không dùng EC2 chạy ngầm và gắn đầy đủ tags `Project`/`Owner` bằng **AWS CloudFormation**.*
  > *Khi người dùng upload ảnh hoặc video vào thư mục `input/` của S3, sự kiện S3 tự động kích hoạt Lambda `trigger` khởi chạy **AWS Step Functions**. Lambda `router` kiểm tra dung lượng, rẽ nhánh `Choice` sang nhánh Ảnh (`Pillow Layer`, padding 8%) hoặc nhánh Video (`FFmpeg Layer`, lấy mẫu 2 fps giúp giảm 89,2% số lượt gọi Rekognition, padding 15%). Ảnh và video kết quả được lưu riêng tư trong `output/`, và trang web so sánh Before/After truy cập an toàn thông qua **S3 Presigned URL** trong khi bucket luôn bật **Block Public Access**."*

---

### Đoạn 2 (`1:15 – 2:45` | 1p30s): Tour Hạ tầng IaC & Bảo mật trên AWS Console
- **Màn hình:** Tab 2 — AWS CloudFormation (`face-blurring-phase1`) → Amazon S3 (`face-blurring-media-24110162-2026`).
- **Thao tác:**
  1. Chỉ rõ góc trên phải **Account ID `9818-8741-8173`**, **Region `us-east-1` (N. Virginia)**.
  2. Trên CloudFormation stack `face-blurring-phase1`, cho xem trạng thái `UPDATE_COMPLETE` và danh sách **21 Resources** (5 Lambda Functions, 2 Layers Pillow & FFmpeg, Step Functions, Lambda Function URL, CloudWatch Dashboard & 2 Alarms).
  3. Mở nhanh S3 bucket `face-blurring-media-24110162-2026`: tab **Permissions** (4 cờ **Block all public access = On**), tab **Properties** (mã hóa **SSE-S3 AES256**, **Event Notification** chỉ lọc `prefix: input/` tránh vòng lặp vô hạn) và tab **Management** (Lifecycle dọn `temp/` sau 1 ngày).
- **Lời thoại gợi ý:**
  > *"Toàn bộ hạ tầng 20 tài nguyên được quản lý 100% bằng CloudFormation trong `iac/template.yaml` thay vì Terraform sau khi em phát hiện SCP của Learner Lab chặn API `GetBucketObjectLockConfiguration`. Trên S3 bucket `face-blurring-media-24110162-2026`, cả 4 cờ Block Public Access đều đang bật, mã hóa AES-256 và Event Notification chỉ lắng nghe prefix `input/` nên hoàn toàn không có nguy cơ đệ quy vô hạn."*

---

### Đoạn 3 (`2:45 – 5:30` | 2p45s): Demo Chạy Thật End-to-End (Upload → Step Functions → Before/After Slider & Video Sync → Error Catch)
- **Màn hình:** Tab 4 (`web/index.html`) ↔ Tab 3 (AWS Step Functions).
- **Thao tác:**
  1. Trên **`web/index.html`**, chỉ badge xanh `Online • us-east-1`, `S3 Block Public Access: ON`, và 5 thẻ KPI tổng quan.
  2. Ở mục **2. Upload trực tiếp qua Presigned PUT URL**, chọn file `demo_live_car.jpg` → nhấn **Upload & Xử lý** → cho thấy trạng thái xin Presigned PUT URL và upload thẳng lên S3 `input/demo_live_car.jpg`.
  3. Chuyển nhanh sang **Tab 3 (Step Functions `face-blurring-pipeline`)**, nhấn **Refresh** → mở execution mới vừa chạy xong (`blur-demo_live_car-...`) → zoom **Graph view** xanh mượt: `ValidateAndRoute` → `RouteByMediaType (IMAGE)` → `ProcessImage (Succeeded)`.
  4. Quay lại **Tab 4 (`web/index.html`)**: ảnh `demo_live_car.jpg` đã tự động xuất hiện và chọn sẵn! **Kéo thanh trượt Before / After Slider** qua lại trên khuôn mặt và biển số xe `JSP-257` (chỉ rõ padding 8% che kín cả chữ `"Alberta"` trên đỉnh biển nghiêng, không làm mờ nhầm nền).
  5. Chọn **`e2e_vid_01.mp4`** trong danh sách bên trái → nhấn **Play / Pause đồng bộ** → cho thấy trình phát song song Before/After cùng thông số `120 frames / 13 keyframes (-89.2% Rekognition API)`, `Padding 15%`.
  6. Chọn **`e2e_invalid.txt` (`FAILED`)** → cho thấy giao diện hiển thị lý do lỗi đọc từ `metadata/e2e_invalid.error.json` do nhánh **`Catch / RecordFailure`** của Step Functions ghi lại, đồng thời mở nhanh Tab 3 chỉ execution `blur-e2e_invalid-...` (`Failed` có kiểm soát).
- **Lời thoại gợi ý:**
  > *"Bây giờ em demo luồng chạy thực tế từ giao diện web tĩnh `web/index.html`, hoàn toàn không nhúng AWS credentials trên trình duyệt. Em chọn ảnh `demo_live_car.jpg` và nhấn Upload — trình duyệt xin Presigned PUT URL 5 phút từ Lambda `api_viewer`, đẩy thẳng file lên S3 `input/`. Ngay lập tức trên AWS Step Functions, một Execution mới tự động khởi chạy, rẽ đúng nhánh `IMAGE` và hoàn tất trong vài giây.*
  > *Quay lại giao diện web, ảnh đã sẵn sàng với Presigned GET URL 15 phút. Khi kéo thanh trượt Before/After, ta thấy cả khuôn mặt và biển số `JSP-257` đều được làm mờ mượt mà theo padding 8%. Tương tự với video `e2e_vid_01.mp4`, hệ thống tách 120 frame bằng FFmpeg nhưng chỉ gọi Rekognition 13 keyframe ở 2 fps, tiết kiệm 89,2% chi phí API mà vẫn che kín cả 9 khuôn mặt. Còn với file không hợp lệ `e2e_invalid.txt`, Step Functions định tuyến an toàn sang `RecordFailure` ghi log lỗi có cấu trúc và tệp `e2e_invalid.error.json`."*

---

### Đoạn 4 (`5:30 – 7:00` | 1p30s): Giám sát CloudWatch & Kết quả 2 Thực nghiệm Định lượng (Multi-Scale & RAM Benchmark)
- **Màn hình:** Tab 5 (CloudWatch Dashboard & Alarms) → 2 ảnh thực nghiệm (`multiscale_img13_15_comparison.jpg`, `ram_benchmark_chart.png`).
- **Thao tác:**
  1. Mở **CloudWatch Dashboard `face-blurring-operations`**: chỉ đủ 4 widget có số liệu thật (Lambda Invocations 5 hàm, Processing Duration Avg/p95, Lambda Errors = 0, Step Functions Started/Succeeded/Failed).
  2. Mở **CloudWatch Alarms**: chỉ 2 alarm (`face-blurring-image-processor-errors`, `face-blurring-sfn-executions-failed`) — nêu việc alarm Step Functions đã thực sự kích hoạt `ALARM` khi test file lỗi `.txt` rồi tự hồi phục `OK`.
  3. Chuyển nhanh sang **`multiscale_img13_15_comparison.jpg`**: giải thích ngắn kết quả Multi-Scale (`img_13`–`15` bị giới hạn quang học `< 15 px`, `img_16` giữ `0` false positive, còn trên `img_09` Config B Tiled 2×2 bắt thêm biển số nền xa `16 AP` tăng `1 → 2` biển số với đánh đổi `4×` chi phí API).
  4. Chuyển sang **`ram_benchmark_chart.png`**: trình bày nhanh kết quả đo thực tế 3 mức RAM `512 / 1024 / 2048 MB` trên AWS Learner Lab (tác vụ phụ thuộc ~85% I/O mạng Rekognition, nên mức RAM tối ưu chi phí/tốc độ là gì).
- **Lời thoại gợi ý:**
  > *"Về giám sát vận hành, CloudWatch Dashboard `face-blurring-operations` tổng hợp trực tiếp cả 5 hàm Lambda và Step Functions, kết hợp 2 CloudWatch Alarms và structured JSON logs lưu 14 ngày. Ngoài kiểm thử 18 ảnh (3/3 ảnh phong cảnh `edge_no_target` trả về rỗng) và 29/29 unit tests pass, em đã thực hiện 2 thực nghiệm định lượng theo góp ý của thầy: thử nghiệm Multi-Scale cho đối tượng nhỏ dưới 80 px và benchmark 3 mức RAM Lambda 512, 1024, 2048 MB để định lượng rõ sự đánh đổi giữa độ chính xác, độ trễ và chi phí."*

---

### Đoạn 5 (`7:00 – 8:00` | 1p00s): Chi phí Thực tế, Dọn dẹp Tài nguyên & Kết luận
- **Màn hình:** Tab 5 — AWS Console Home (`Cost and usage`) → VS Code mở nhanh `iac/destroy.ps1`.
- **Thao tác:**
  1. Hiển thị **Cost and usage** trên AWS Console Home (`Current month: ~$0.3x`, phần lớn là Amazon Rekognition, Lambda/S3 xấp xỉ `$0.00`, tổng ngân sách Learner Lab mới dùng < 1% của `$50`).
  2. Giới thiệu script `iac/destroy.ps1` sẽ được chạy ngay sau khi kết thúc quay video để xóa sạch toàn bộ stack và bucket S3.
  3. Chốt hướng mở rộng Phase 2 (AWS Batch song song cho video dài), Phase 3 (Human-in-the-loop + Selective Multi-Scale) và lời cảm ơn.
- **Lời thoại gợi ý:**
  > *"Tổng chi phí thực tế cho toàn bộ 4 tuần triển khai và kiểm thử chỉ khoảng vài chục cent trên ngân sách 50 USD của Learner Lab, nhờ thiết kế 100% Serverless không có tài nguyên chạy ngầm. Ngay sau buổi demo này, em sẽ chạy lệnh `.\iac\destroy.ps1` để dọn sạch toàn bộ stack và S3 bucket, đồng thời chụp bằng chứng chi phí cuối khóa. Kiến trúc và IaC của Phase 1 đã sẵn sàng để mở rộng sang Phase 2 dùng AWS Batch cho video dài và Phase 3 kiểm duyệt bán tự động. Em xin cảm ơn thầy đã theo dõi!"*
