# Báo Cáo Tổng Hợp & Worklog Tuần 4 (Tuần Cuối) – Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)

## 1. Thông tin chung

| Thông tin | Chi tiết |
| :--- | :--- |
| **Tên đề tài** | Automatic Face Blurring to Protect Privacy in Images/Video (Group: AI/ML) |
| **Môn học** | Điện toán Đám mây (Cloud Computing) – Đợt 2, HK1 2026–2027 (HCMUTE) |
| **Giảng viên hướng dẫn (GVHD)** | Huỳnh Xuân Phụng |
| **Sinh viên thực hiện** | **Trần Thiên Bảo** – MSSV `24110162` (`24110162@student.hcmute.edu.vn`) |
| **Quy mô nhóm** | 1 sinh viên (đạt quy định ≤ 2 sinh viên) |
| **GitHub Repository** | https://github.com/thienbao184841-debug/Automatic-Face-Blurring (nhánh `main`) |
| **Báo cáo Tổng kết Cuối kỳ** | `docs/final_report.md` (8 chương hoàn chỉnh; đặt thêm bản sao `FINAL_REPORT_24110162.md` ngay thư mục gốc ZIP) |
| **Video Demo Thực tế (`06:30` ≤ 10 phút)** | https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing (`1920×1080` Full HD, H.264 30fps, AAC stereo, công khai HTTP `200`) |
| **Tệp đính kèm Tuần 4** | `24110162_TranThienBao_Tuan4.zip` (`< 5 MB`; đặt `WEEK4_SUMMARY_24110162.md` và `FINAL_REPORT_24110162.md` ngay thư mục gốc, 100% file byte-identical với repo `main`) |
| **Thời gian thực hiện Tuần 4** | 27/12/2026 – 30/12/2026 (**Tổng Tuần 4: `11.0 giờ`**, đạt ≥ 8 giờ/tuần; **Tổng 4 tuần: `43.5 giờ`**) |

---

## 2. Đối chiếu 100% 4 yêu cầu Tuần 4 từ nhận xét GVHD (`nhận xét/week3.md`) & Ràng buộc AWS Learner Lab

### 2.1. Checklist đối chiếu 4/4 yêu cầu bắt buộc Tuần 4 của GVHD
- [x] **Yêu cầu (1) – Benchmark 3 mức RAM Lambda (`512 MB`, `1024 MB`, `2048 MB`) kèm số liệu đo thực tế trên AWS Learner Lab:**
  - Viết và chạy thực tế `scripts/run_week4_ram_benchmark.py` trên hàm `face-blurring-image-processor` tại `us-east-1` (`2026-12-28T06:04:53Z`). Mỗi mức RAM chạy `1` lượt Cold Start (`img_01_face_single.jpg`) + `5` lượt Warm Runs (`img_01`, `img_05`, `img_09`, `img_13`, `img_16`), đọc trực tiếp dòng `REPORT` của AWS Lambda Runtime (`LogType="Tail"`), sau đó khôi phục lại `1024 MB`.
  - Xuất đầy đủ JSON `evidence/week4/ram_benchmark_results.json`, biểu đồ trực quan `evidence/week4/ram_benchmark_chart.png` và ảnh AWS Console `evidence/week4/01-lambda-ram-benchmark-metrics.png` (Commits [`7cc9a66`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7cc9a66), [`892ad02`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/892ad02)).
- [x] **Yêu cầu (2) – Hoàn thiện Final Report (`docs/final_report.md`) + Video Demo thực tế (≤ 10 phút):**
  - Cập nhật sơ đồ kiến trúc End-to-End `architecture/diagram.png` & `.drawio` (đồng bộ đúng `21 Resources, 21 Outputs`), chuẩn hóa video `test_data/videos/*.mp4` sang `H.264` để trình phát đồng bộ Before/After trên Chrome chạy mượt không bị màn hình đen.
  - Quay và kiểm chứng **Video Demo sống trên AWS**: `24110162-Trần Thiên Bảo_VidDemo.mp4` (`36.92 MB`, thời lượng **`06:30`** = `00:06:29.93` ≤ 10 phút, `1920×1080` H.264 + AAC stereo), đăng tải công khai trên Google Drive và ghi chi tiết mục lục vào `docs/demo_script.md` (Commit [`4f0d34e`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/4f0d34e)).
  - Viết trọn bộ **Báo cáo Tổng kết Cuối kỳ 8 chương (`docs/final_report.md`)** khớp 100% từng chữ số JSON cả 4 tuần + **Tài liệu Ôn thi Vấn đáp 12 câu trọng tâm (`docs/defense_qa.md`)** cho buổi bảo vệ `12/01/2027` (Commit [`6fea044`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/6fea044)).
- [x] **Yêu cầu (3) – Sau khi quay xong Demo, destroy toàn bộ stack & chụp bằng chứng chi phí cuối khóa:**
  - Chạy `.\iac\destroy.ps1` làm rỗng sạch S3 bucket `face-blurring-media-24110162-2026` và xóa toàn bộ stack `face-blurring-phase1` (`DELETE_COMPLETE` lúc `2026-12-30T14:03:43.682000+00:00`).
  - Xác minh `0` tài nguyên tồn đọng qua AWS CLI lưu tại `evidence/week4/cleanup_verification.json` (`all_project_resources_cleaned: true`), chụp đủ 3 ảnh Console (`02-destroy-cloudformation-deleted.png`, `03-cleanup-s3-lambda-empty.png`, `04-final-cost-end-of-course.png`) chốt **Chi phí cuối khóa: `$1.59` / `$50.00` (`3.18%`)** (Commit [`c70f713`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c70f713)).
- [x] **Yêu cầu (4) – Mỗi hạng mục kèm link Commit GitHub cụ thể & Unit Tests 100% PASS:**
  - Đủ 6 commit riêng biệt cho 6 phase Tuần 4 trên `origin/main`, toàn bộ **`29 / 29` unit tests (`pytest -v`) PASS 100%** (0 regression).

### 2.2. Tuân thủ 100% ràng buộc AWS Academy Learner Lab
| Ràng buộc | Trạng thái thực tế cuối khóa | Minh chứng |
| :--- | :--- | :--- |
| Region `us-east-1` / `us-west-2` | **`us-east-1`** (N. Virginia) xuyên suốt 4 tuần | `ram_benchmark_results.json`, `cleanup_verification.json`, 4 ảnh Console Tuần 4 |
| IAM chỉ dùng `LabRole`, không tạo User/Role mới | 100% sử dụng `arn:aws:iam::981887418173:role/LabRole` | `iac/template.yaml` (0 resource `AWS::IAM::*`) |
| Không GPU / EC2 chạy ngầm tốn tiền | `0` EC2, `0` EBS Volumes, 100% Serverless | `cleanup_verification.json` (`ec2_instances: []`, `ebs_volumes: []`) |
| Dọn sạch tài nguyên sau Demo & Chi phí trong `$50` | Stack `DELETE_COMPLETE`, S3/Lambda/SFN/CW = `0`, **Final Cost: `$1.59` (`3.18%`)** | `evidence/week4/02..04*.png` & `cleanup_verification.json` |
| Ảnh Console rõ Account ID, Region, Thời gian | Đủ 4/4 ảnh Console Tuần 4 rõ `9818-8741-8173`, `United States (N. Virginia)` & đồng hồ hệ thống | `evidence/week4/01..04*.png` |

---

## 3. Kết quả Benchmark 3 Mức RAM AWS Lambda (`evidence/week4/ram_benchmark_results.json`)

Thực nghiệm chạy thực tế trên AWS Learner Lab (`us-east-1`, `executed_at_utc: 2026-12-28T06:04:53.774332+00:00`) cho hàm **`face-blurring-image-processor`** (`1` Cold Start + `5` Warm Runs/mức RAM = `18` lượt chạy thật, khôi phục về `1024 MB` sau đo):

### 3.1. Bảng tổng hợp số liệu khớp 100% `evidence/week4/ram_benchmark_results.json`
| Mức RAM Lambda | Cold Init (ms) | Cold Duration (ms) | Cold Total (ms) | Cold Billed (ms) | Warm Avg (ms) | Warm p50 (ms) | Warm p95 (ms) | Warm Avg Billed (ms) | Avg Rekognition (ms) | Avg Blur (ms) | Peak RAM (MB / %) | GB-s / ảnh | Lambda Cost / 10k ảnh | Tổng Cost (Lambda + Rek) / 10k ảnh |
| :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **`512 MB`** | `359.85` | `2536.54` | `2896.39` | `2897.0` | `1871.71` | `2055.51` | `2093.16` | `1872.2` | `1554.17` | `174.03` | `122 MB` (`23.8%`) | `0.9361` | **`$0.1580`** | **`$30.1580`** |
| **`1024 MB`** | `417.14` | `1976.00` | `2393.14` | `2394.0` | **`1643.57`** | `1828.38` | **`1977.61`** | `1644.0` | `1363.15` | `145.53` | `122 MB` (`11.9%`) | `1.6440` | `$0.2760` | `$30.2760` |
| **`2048 MB`** | `410.15` | **`1883.89`** | **`2294.04`** | **`2295.0`** | `1647.95` | **`1723.85`** | `2053.83` | `1648.2` | `1441.57` | **`85.52`** | `122 MB` (`6.0%`) | `3.2964` | `$0.5514` | `$30.5514` |

### 3.2. Trích dẫn dòng `REPORT` thực tế từ AWS Lambda Runtime (Cold Start `img_01_face_single.jpg`)
```text
[512 MB]  REPORT RequestId: f1e07b99-f3a3-4c96-9d7d-f05b83984e05	Duration: 2536.54 ms	Billed Duration: 2897 ms	Memory Size: 512 MB	Max Memory Used: 120 MB	Init Duration: 359.85 ms
[1024 MB] REPORT RequestId: e9e85793-24a9-4135-aba1-4358e557fe55	Duration: 1976.00 ms	Billed Duration: 2394 ms	Memory Size: 1024 MB	Max Memory Used: 119 MB	Init Duration: 417.14 ms
[2048 MB] REPORT RequestId: d8b85599-8c05-4afb-991e-9d26b1f9f184	Duration: 1883.89 ms	Billed Duration: 2295 ms	Memory Size: 2048 MB	Max Memory Used: 119 MB	Init Duration: 410.15 ms
```

### 3.3. Kết luận kỹ thuật từ RAM Benchmark (`evidence/week4/ram_benchmark_chart.png`)
1. **Bản chất I/O-Bound áp đảo:** Thời gian chờ mạng gọi 3 API Amazon Rekognition (`DetectFaces`, `DetectLabels`, `DetectText`) chiếm **`82.9%` – `87.5%`** tổng thời gian thực thi. Tăng RAM lên `2048 MB` giúp tăng tốc phần CPU làm mờ Pillow giảm **`50.9%`** (`174.03 ms → 85.52 ms`), nhưng Warm Avg tổng thể bão hòa ngay từ `1024 MB` (`1643.57 ms` vs `1647.95 ms`).
2. **Đỉnh sử dụng RAM rất thấp (`122 MB`):** Ngay cả ở `512 MB`, mức sử dụng bộ nhớ chỉ là `23.8%` (dư `4.2×` biên an toàn), trong khi `2048 MB` chỉ dùng `6.0%` nhưng làm chi phí compute tăng **`3.49×`** (`$0.5514` vs `$0.1580` / 10k ảnh).
3. **Khuyến nghị triển khai:**
   - Chọn **`512 MB`** cho luồng xử lý nền bất đồng bộ qua S3/Step Functions để tối ưu tuyệt đối chi phí compute (`$0.1580` / 10k ảnh, giảm **`42.8%`** chi phí Lambda so với `1024 MB`).
   - Giữ **`1024 MB`** nếu ưu tiên độ trễ tương tác nhanh nhất trên `web/index.html` (`Warm Avg` nhanh hơn `228.14 ms`, `Cold Total` nhanh hơn `503.25 ms`, chênh lệch tổng chi phí chỉ `$0.118` / 10k ảnh).

---

## 4. Tóm tắt Báo cáo Tổng kết Cuối kỳ (`docs/final_report.md`) & Video Demo (`06:30`)

### 4.1. Báo cáo Tổng kết Cuối kỳ (`docs/final_report.md` – 8 Chương) & Tài liệu Vấn đáp (`docs/defense_qa.md`)
- **`docs/final_report.md`:** Tổng hợp trọn vẹn 4 tuần Phase 1 gồm 8 chương: (1) Giới thiệu bài toán, dữ liệu công khai hợp pháp & ràng buộc Learner Lab; (2) Kiến trúc Serverless-First End-to-End (sơ đồ PNG cập nhật `21 Resources, 21 Outputs` + sơ đồ Mermaid + 2 bài học SCP Terraform & `InvokedViaFunctionUrl`); (3) Chi tiết thuật toán padding `8%` chống IEEE-754 + EXIF, lọc biển số Anti-FP Gate, tối ưu Video `2.0 fps` (`-89.2%` API) + H.264, Step Functions & Presigned URL; (4) Bảo mật `Block Public Access = ON`, CloudWatch Dashboard/Alarms & CloudFormation Zero Circular Dependency; (5) Toàn bộ 6 kết quả định lượng (29/29 unit tests, 18/18 ảnh, 2/2 video, 4/4 E2E ARNs, Multi-Scale, RAM Benchmark); (6) Chi phí cuối khóa `$1.59`, dự toán scale `10.000 ảnh/tháng` (`$35.03` ở `512 MB` — Rekognition chiếm `85.64%`), minh chứng dọn sạch 100% tài nguyên; (7) Định hướng Phase 2 (AWS Batch/SQS), Phase 3 (Human-in-the-loop + Selective Multi-Scale) & Research; (8) Phụ lục Video Demo, toàn bộ 21+ GitHub Commits, Worklog 4 tuần (`43.5h`) và Khai báo AI minh bạch.
- **`docs/defense_qa.md`:** Bộ **12 câu hỏi & đáp án vấn đáp ngắn gọn, trúng kỹ thuật** bám sát mã nguồn và cấu hình thật phục vụ buổi bảo vệ `12/01/2027`.

### 4.2. Video Demo Thực Tế (≤ 10 phút – `docs/demo_script.md`)
| Thông số kiểm chứng | Giá trị thực tế |
| :--- | :--- |
| **Tên tệp video** | `24110162-Trần Thiên Bảo_VidDemo.mp4` (`36.92 MB`) |
| **Link xem công khai (Google Drive)** | https://drive.google.com/file/d/1Cl_RI0Kdd6bIAaLS_HNvMviZgQ1jPeLa/view?usp=sharing *(HTTP `200`, Anyone with the link can view)* |
| **Thời lượng thực tế (`ffmpeg`)** | **`06:30`** (`00:06:29.93` — đạt chuẩn ≤ 10 phút) |
| **Chất lượng hình ảnh & âm thanh** | `1920×1080` Full HD (`H.264 Main`, `30 fps`, `yuv420p`) + Audio `AAC LC` `48 kHz` stereo `192 kb/s` |
| **Nội dung đã quay live trên AWS (`30/12/2026`)** | (1) Kiến trúc End-to-End; (2) CloudFormation `face-blurring-phase1` (`21 Resources`) & S3 Block Public Access; (3) Upload trực tiếp `demo_live_car.jpg` trên `web/index.html` → Step Functions chạy xanh mượt → Kéo Slider Before/After → Phát đồng bộ Video Before/After (`H.264`) → Ca lỗi `e2e_invalid.txt` qua `Catch/RecordFailure`; (4) CloudWatch Dashboard/Alarms + kết quả Multi-Scale & RAM Benchmark; (5) Chi phí thực tế & kế hoạch `destroy.ps1` |

---

## 5. Minh chứng Dọn dẹp Toàn bộ Stack (`.\iac\destroy.ps1`) & Chi phí Cuối khóa

Ngay sau khi quay và kiểm chứng đạt chuẩn Video Demo, sinh viên đã chạy **`.\iac\destroy.ps1`** (commit `c70f713`) để phá hủy toàn bộ tài nguyên dự án trên AWS:

### 5.1. Kết quả kiểm chứng tự động (`evidence/week4/cleanup_verification.json`)
- **Stack xóa hoàn tất:** `face-blurring-phase1` (`arn:aws:cloudformation:us-east-1:981887418173:stack/face-blurring-phase1/fef5c4a0-f224-11f1-a649-0affdbdc2721`) → Trạng thái **`DELETE_COMPLETE`** lúc **`2026-12-30T14:03:43.682000+00:00`**.
- **Thời điểm xác minh AWS CLI:** `2026-12-30T14:05:34.053263+00:00` → **`all_project_resources_cleaned: true`**:
  - `cloudformation_active_stacks`: `[]` (`0`)
  - `s3_media_bucket_exists` (`face-blurring-media-24110162-2026`): **`false`**
  - `project_lambda_functions`: `[]` (`0`)
  - `project_step_functions`: `[]` (`0`)
  - `project_cloudwatch_dashboards` / `alarms` / `log_groups`: `[]` (`0`)
  - `ec2_instances` / `ebs_volumes`: `[]` (`0`)

### 5.2. Báo cáo Chi phí Cuối khóa (`evidence/week4/04-final-cost-end-of-course.png`)
- **AWS Console Home Cost & Usage (`30/12/2026`):** **`Current month: $1.59`** (`Forecasted month end: $1.72`).
- **AWS Academy Learner Lab Budget:** **`Used $1.5 of $50`** (**`3.18%`** ngân sách — tiết kiệm `96.82%` ngân sách được cấp).
- **Cơ cấu chi phí:** Amazon CloudWatch (`~$0.95` từ Dashboard `face-blurring-operations` & 2 Alarms chạy 9 ngày từ 21/12 đến 30/12) + Amazon Rekognition (`~$0.64` cho toàn bộ 4 tuần batch test 18 ảnh, 2 video, E2E, Multi-Scale, RAM Benchmark và Live Demo); AWS Lambda, S3, Step Functions và EC2 đều xấp xỉ `$0.00`.

---

## 6. Bảng Link Commit GitHub từng bước Tuần 4

| Bước | Commit Hash | Thời điểm | Link GitHub | Nội dung triển khai |
| :--- | :---: | :---: | :--- | :--- |
| Phase 4.1 – Script RAM Benchmark, Sơ đồ & Demo Script | `7cc9a66` | 27/12/2026 10:08 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7cc9a66 | Viết `scripts/run_week4_ram_benchmark.py`, cập nhật `architecture/diagram.png` & `.drawio`, nâng cấp `iac/destroy.ps1` và soạn `docs/demo_script.md` |
| Phase 4.2 – Chạy thật RAM Benchmark trên AWS | `892ad02` | 28/12/2026 13:06 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/892ad02 | Đo thực tế 3 mức RAM (`512/1024/2048 MB`) trên `face-blurring-image-processor`, xuất `ram_benchmark_results.json`, biểu đồ PNG & ảnh Console `01` |
| Phase 4.3 – Video Demo `06:30` & Fix H.264 | `4f0d34e` | 30/12/2026 21:02 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/4f0d34e | Hoàn tất Video Demo `06:30` Full HD (link Google Drive công khai), chuẩn hóa video `H.264` + `.load()` cho `web/index.html`, đồng bộ `21 Resources` trên sơ đồ |
| Phase 4.4 – Destroy Stack & Chi phí cuối khóa | `c70f713` | 30/12/2026 21:07 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c70f713 | Chạy `.\iac\destroy.ps1` xóa sạch stack (`DELETE_COMPLETE`), sửa null-safe `.Trim()`, xuất `cleanup_verification.json` & chụp 3 ảnh Console `02`–`04` (`$1.59`) |
| Phase 4.5 – Báo cáo Cuối kỳ & Ôn thi Vấn đáp | `6fea044` | 30/12/2026 21:12 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/6fea044 | Viết `docs/final_report.md` (8 chương khớp 100% JSON) & `docs/defense_qa.md` (12 câu hỏi vấn đáp) |
| Phase 4.6 – Báo cáo Tuần 4, Worklog & README | *(commit mới nhất trên `main`)* | 30/12/2026 | https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commits/main | Hoàn thiện `docs/week4_report.md`, `docs/worklog/week4.md`, `docs/ai_usage.md` (đủ 4 tuần) & `README.md` (4/4 tuần) |

---

## 7. Danh mục Minh chứng Tuần 4 (`evidence/week4/`)

1. `evidence/week4/ram_benchmark_results.json` — Số liệu đo thô 18 lượt chạy thật (`3` mức RAM × `1` Cold + `5` Warm) kèm từng dòng `REPORT` của AWS Lambda Runtime.
2. `evidence/week4/ram_benchmark_chart.png` — Biểu đồ 2 cột so sánh Latency Breakdown (Cold Init / Rekognition / Blur) và Peak RAM vs Lambda Cost / 10k ảnh.
3. `evidence/week4/01-lambda-ram-benchmark-metrics.png` — Ảnh AWS Console Lambda Monitor ghi nhận đợt benchmark (rõ Account `9818-8741-8173`, `us-east-1`, đồng hồ).
4. `evidence/week4/cleanup_verification.json` — Kết quả xác minh tự động qua AWS CLI sau khi chạy `.\iac\destroy.ps1` (`all_project_resources_cleaned: true`, `0` tài nguyên tồn đọng).
5. `evidence/week4/02-destroy-cloudformation-deleted.png` — Ảnh CloudFormation Console chứng minh `face-blurring-phase1` đã `DELETE_COMPLETE`.
6. `evidence/week4/03-cleanup-s3-lambda-empty.png` — Ảnh AWS Console chứng minh S3 / Lambda không còn tài nguyên `face-blurring-*`.
7. `evidence/week4/04-final-cost-end-of-course.png` — Ảnh AWS Console Home **Chi phí cuối khóa (`Current month: $1.59`)**.

---

## 8. Worklog Tuần 4 (`docs/worklog/week4.md` – Tổng: `11.0 giờ` ≥ 8 giờ/tuần) & Khai báo AI minh bạch

### 8.1. Worklog chi tiết Tuần 4
| Ngày | Công việc đã thực hiện | Minh chứng / Commit | Số giờ |
| :--- | :--- | :--- | :-: |
| 27/12/2026 | Đọc nhận xét Tuần 3 của GVHD, lập kế hoạch 6 phase Tuần 4; viết `scripts/run_week4_ram_benchmark.py`, cập nhật sơ đồ kiến trúc `architecture/diagram.png` & `.drawio`, nâng cấp `iac/destroy.ps1` và soạn kịch bản `docs/demo_script.md` | Commit `7cc9a66` | 2.0h |
| 28/12/2026 | Khởi động AWS Learner Lab (`Account 981887418173`, `us-east-1`), chạy thật benchmark 3 mức RAM (`512/1024/2048 MB`, 18 lượt chạy) trên `face-blurring-image-processor`, kiểm tra biểu đồ & chụp ảnh Console `01` | Commit `892ad02`, `ram_benchmark_results.json` | 1.5h |
| 30/12/2026 | Chuẩn bị môi trường demo sống; phát hiện và xử lý triệt để 2 lỗi thực tế (chênh lệch nhãn `20` vs `21 Resources` trên sơ đồ và lỗi codec `mp4v` gây đen video gốc trên Chrome → chuyển mã `H.264` + `.load()`); trực tiếp thuyết trình, quay và kiểm chứng **Video Demo `06:30` Full HD** công khai trên Google Drive | Commit `4f0d34e`, `docs/demo_script.md` | 2.5h |
| 30/12/2026 | Chạy `.\iac\destroy.ps1` dọn sạch S3 bucket & xóa stack `face-blurring-phase1` (`DELETE_COMPLETE`), xác minh 0 tài nguyên tồn đọng (`cleanup_verification.json`) và chụp 3 ảnh minh chứng dọn dẹp + **Chi phí cuối khóa (`$1.59`)** | Commit `c70f713`, `evidence/week4/02..04*.png` | 1.0h |
| 30/12/2026 | Viết Báo cáo Tổng kết Cuối kỳ 8 chương `docs/final_report.md` (đối chiếu 100% số liệu JSON 4 tuần) và tài liệu ôn thi vấn đáp `docs/defense_qa.md` (12 câu trọng tâm) | Commit `6fea044`, `docs/final_report.md`, `docs/defense_qa.md` | 2.5h |
| 30/12/2026 | Viết báo cáo Tuần 4 `docs/week4_report.md`, `docs/worklog/week4.md`, hoàn thiện `docs/ai_usage.md` (4 tuần) & `README.md`, chạy `pytest -v` (`29/29 PASS`), đóng gói `24110162_TranThienBao_Tuan4.zip` (`< 5 MB`, byte-identical) và nộp bài cuối đợt | `docs/week4_report.md`, `24110162_TranThienBao_Tuan4.zip` | 1.5h |

### 8.2. Khai báo sử dụng Công cụ AI minh bạch (`docs/ai_usage.md`)
- **Công cụ AI:** Google Antigravity IDE (AI Agent – Gemini).
- **Vai trò của sinh viên (`Trần Thiên Bảo – 24110162` — Quản lý, Thiết kế, Vận hành, Thuyết trình Demo & Kiểm duyệt):** Đọc nhận xét Tuần 3 của GVHD và phê duyệt lộ trình 6 phase Tuần 4; quản lý tài khoản AWS Academy Learner Lab, Google Drive và GitHub; trực tiếp kiểm tra môi trường demo và phát hiện 2 lỗi thực tế quan trọng (chênh lệch `20` vs `21 Resources` và lỗi Chrome không phát được codec `mp4v` của video gốc); tự biên tập lời nói, trực tiếp quay và thuyết trình **Video Demo `06:30`** trên hệ thống AWS sống; xác nhận lệnh chạy `destroy.ps1` dọn sạch tài nguyên sau demo; kiểm duyệt đối chiếu toàn bộ số liệu JSON, chi phí cuối khóa (`$1.59`), nội dung `docs/final_report.md` và ôn tập 12 câu hỏi trong `docs/defense_qa.md` cho buổi bảo vệ `12/01/2027`.
- **Vai trò của AI Agent (Hỗ trợ lập trình, đo đạc, chụp minh chứng & tổng hợp tài liệu):** Hỗ trợ viết `scripts/run_week4_ram_benchmark.py`, cập nhật `scripts/render_architecture.py` & `iac/destroy.ps1`, chạy benchmark RAM và chuyển mã video `H.264`, hỗ trợ chạy `destroy.ps1`/kiểm chứng `cleanup_verification.json`/chụp ảnh Console Tuần 4, soạn thảo `docs/demo_script.md`, `docs/final_report.md`, `docs/defense_qa.md`, `docs/week4_report.md`, đóng gói ZIP `< 5 MB` byte-identical và hỗ trợ nộp bài theo chỉ đạo của sinh viên.

---

## 9. Tổng kết hoàn thành Phase 1 (4 / 4 Tuần)
- **Tiến độ:** Hoàn thành **100% (4/4 tuần)** đúng hạn trước `01/01/2027`, tổng thời gian thực hiện **`43.5 giờ`** (`9.5h` + `11.5h` + `11.5h` + `11.0h`).
- **Chất lượng kiểm chứng:** `29/29` unit tests PASS, `18/18` ảnh SUCCEEDED (`3/3` `edge_no_target` = `0`), `2/2` video SUCCEEDED (`-89.2%` API), `4/4` E2E Step Functions PASS, hoàn thành 2 thực nghiệm định lượng (Multi-Scale + RAM Benchmark `512/1024/2048 MB`), Video Demo sống `06:30` Full HD, dọn sạch 100% tài nguyên AWS và tổng chi phí cuối khóa chỉ **`$1.59` / `$50.00` (`3.18%`)**.
- **Sẵn sàng cho các mốc kế tiếp:** Báo cáo phản biện (`04/01/2027`) và Bảo vệ hội đồng / Vấn đáp (`12/01/2027`).
