# Worklog Tuần 4 (Tuần Cuối – Hoàn Thiện, Demo & Dọn Dẹp)

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (`24110162@student.hcmute.edu.vn`)
- **Vai trò:** Quản lý tiến độ tuần cuối, kiểm duyệt RAM Benchmark, trực tiếp thuyết trình & quay Video Demo thực tế, phê duyệt dọn dẹp tài nguyên AWS, rà soát Báo cáo Tổng kết Cuối kỳ & ôn thi vấn đáp (Solo)
- **Tuần thực hiện:** Tuần 4 (27/12/2026 – 30/12/2026)
- **Tổng số giờ thực tế Tuần 4:** **11.0 giờ** *(Đạt yêu cầu ≥ 8 giờ/tuần; tổng 4 tuần Phase 1: **43.5 giờ**)*

---

## Nhật ký công việc chi tiết

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (Commit / File / Ảnh) | Số giờ |
| :--- | :--- | :--- | :-: |
| 27/12/2026 | Tiếp nhận nhận xét Tuần 3 của GVHD (4 hạng mục bắt buộc); viết `scripts/run_week4_ram_benchmark.py` (parse trực tiếp AWS Lambda `REPORT` line cho 3 mức `512/1024/2048 MB`), cập nhật `architecture/diagram.png` & `.drawio`, nâng cấp `iac/destroy.ps1` và soạn kịch bản `docs/demo_script.md` | Commit [`7cc9a66`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7cc9a66), `scripts/run_week4_ram_benchmark.py`, `architecture/diagram.png` | 2.0h |
| 28/12/2026 | Khởi động AWS Academy Learner Lab (`Account: 981887418173`, `us-east-1`), chạy thật benchmark 3 mức RAM (`18` lượt chạy thật, khôi phục về `1024 MB`), kiểm chứng `ram_benchmark_results.json` (`Peak 122 MB`, I/O Rekognition `83–88%`), kiểm tra biểu đồ PNG & chụp ảnh Console `01` | Commit [`892ad02`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/892ad02), `evidence/week4/ram_benchmark_results.json`, `ram_benchmark_chart.png`, `01-lambda-ram-benchmark-metrics.png` | 1.5h |
| 30/12/2026 | Chuẩn bị demo sống trên AWS; tự phát hiện & yêu cầu sửa 2 lỗi thực tế (đếm thiếu `20` vs `21 Resources` trên sơ đồ và video gốc codec `mp4v` bị màn hình đen trên Chrome → chuyển mã `H.264` + thêm `.load()` trong `web/index.html`); trực tiếp thuyết trình, quay **Video Demo `06:30` Full HD (`1080p`, AAC stereo)**, kiểm chứng link xem công khai trên Google Drive và cập nhật `docs/demo_script.md` | Commit [`4f0d34e`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/4f0d34e), Video Demo Google Drive (`06:30`), `docs/demo_script.md` | 2.5h |
| 30/12/2026 | Xác nhận Video Demo đạt chuẩn rồi chạy `.\iac\destroy.ps1` xóa sạch S3 bucket `face-blurring-media-24110162-2026` và stack `face-blurring-phase1` (`DELETE_COMPLETE`), sửa lỗi null-safe `.Trim()` trong `destroy.ps1`, xác minh `0` tài nguyên tồn đọng (`cleanup_verification.json`) và chụp đủ 3 ảnh Console `02`–`04` chốt **Chi phí cuối khóa `$1.59` / `$50.00`** | Commit [`c70f713`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/c70f713), `evidence/week4/cleanup_verification.json`, `02..04*.png` | 1.0h |
| 30/12/2026 | Viết hoàn chỉnh Báo cáo Tổng kết Cuối kỳ 8 chương `docs/final_report.md` (đối chiếu 100% từng chữ số JSON cả 4 tuần, bảng scale `10.000 ảnh/tháng`, lộ trình Phase 2–3) và bộ 12 câu hỏi/đáp án vấn đáp `docs/defense_qa.md` cho buổi bảo vệ `12/01/2027` | Commit [`6fea044`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/6fea044), `docs/final_report.md`, `docs/defense_qa.md` | 2.5h |
| 30/12/2026 | Viết báo cáo Tuần 4 `docs/week4_report.md`, `docs/worklog/week4.md`, hoàn thiện `docs/ai_usage.md` (4 tuần) & `README.md`, chạy `pytest -v` (`29/29 PASS`), đóng gói `24110162_TranThienBao_Tuan4.zip` (`< 5 MB`, byte-identical) và nộp bài cuối đợt | `docs/week4_report.md`, `24110162_TranThienBao_Tuan4.zip` | 1.5h |

---

## Khó khăn & Hướng xử lý trong Tuần 4
1. **Lỗi video gốc `BEFORE` bị màn hình đen trên Chrome `<video>` khi quay Demo:** Hai video kiểm thử `test_data/videos/*.mp4` tạo bằng OpenCV từ Tuần 1 dùng codec `mp4v` (MPEG-4 Part 2) không được HTML5 `<video>` của Chrome giải mã, trong khi video `AFTER` từ FFmpeg dùng `H.264`.  
   → **Khắc phục:** Chuyển mã chuẩn hóa cả file cục bộ và trên S3 `input/` sang `H.264 (libx264, yuv420p, +faststart)` kèm bổ sung `.load()` trong `web/index.html` (commit `4f0d34e`), giúp phát đồng bộ Before/After trơn tru.
2. **Chênh lệch số lượng tài nguyên hiển thị trên CloudFormation Console (`21` vs `20`):** Nhờ bổ sung `ApiViewerInvokeViaUrlPermission` ở Phase 3.3, stack thực tế có đúng **21 Resources** và **21 Outputs**.  
   → **Khắc phục:** Sinh viên tự phát hiện khi đối chiếu Console và cập nhật đồng bộ lại `scripts/render_architecture.py`, `architecture/diagram.png` và `architecture/diagram.drawio` (commit `4f0d34e`).
3. **Lỗi PowerShell `InvokeMethodOnNull` trên `iac/destroy.ps1` khi danh sách Lambda đã rỗng:** Sau khi xóa stack thành công, `aws lambda list-functions --output text` trả về `$null` khiến gọi `.Trim()` bị lỗi.  
   → **Khắc phục:** Dùng cú pháp null-safe `((aws ...) -join " ").Trim()` (commit `c70f713`) giúp script kết thúc gọn gàng với exit code `0`.

## Tổng kết 4 Tuần Phase 1
- **Tổng thời gian thực hiện:** **`43.5 giờ`** (Tuần 1: `9.5h`, Tuần 2: `11.5h`, Tuần 3: `11.5h`, Tuần 4: `11.0h` — tất cả đều ≥ 8 giờ/tuần).
- **Trạng thái AWS cuối khóa:** Đã xóa sạch 100% tài nguyên (`DELETE_COMPLETE`), **Chi phí cuối khóa: `$1.59` / `$50.00` (`3.18%`)**, sẵn sàng cho phản biện (`04/01/2027`) và bảo vệ hội đồng (`12/01/2027`).
