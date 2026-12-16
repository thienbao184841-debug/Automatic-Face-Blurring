# Worklog Tuần 2

- **Đề tài:** Automatic Face Blurring to Protect Privacy in Images/Video (Phase 1)
- **Sinh viên thực hiện:** Trần Thiên Bảo – MSSV `24110162` (`24110162@student.hcmute.edu.vn`)
- **Vai trò:** Quản lý tiến độ, thiết kế chi tiết Tuần 2, kiểm duyệt thuật toán & kết quả thực tế trên AWS Learner Lab, quản lý GitHub & minh chứng (Solo)
- **Tuần thực hiện:** Tuần 2 (14/12/2026 – 16/12/2026)
- **Tổng số giờ thực tế:** **11.5 giờ** *(Đạt yêu cầu ≥ 8 giờ/tuần)*

---

## Nhật ký công việc chi tiết

| Ngày | Công việc đã thực hiện | Kết quả / Minh chứng (Commit / File / Ảnh) | Số giờ |
| :--- | :--- | :--- | :-: |
| 14/12/2026 | Tiếp nhận nhận xét Tuần 1 của GVHD; rà soát repo và sửa chính xác phiên bản `Terraform v1.17.2 (AWS Provider v5.100.0)` | Commit [`db89046`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/db89046) | 0.5h |
| 14/12/2026 | Hiện thực lõi xử lý ảnh `src/image_processor/blur_utils.py` (công thức padding 8% chống sai số IEEE-754, GaussianBlur thích ứng + Pixelate + EXIF, lọc biển số `DetectLabels`+`DetectText`+regex), `handler.py` (direct invoke + S3 Event + structured JSON log) và 15 unit tests (`15/15 PASS`) | Commit [`a5a7be4`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/a5a7be4), `tests/test_image_processor.py` | 2.5h |
| 16/12/2026 | Tạo `scripts/build_week2_artifacts.py` build Pillow Lambda Layer (Linux x86_64 Python 3.12, quyền `0755` cho 23 `.so` libs) & `image-processor.zip`; cập nhật CloudFormation `iac/template.yaml` (`PillowLayer`, `ImageProcessorLogGroup`, `ImageProcessorFunction` dùng `LabRole`) và `iac/deploy.ps1` | Commit [`2e0ed69`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/2e0ed69), `iac/template.yaml` | 2.0h |
| 16/12/2026 | Khởi động phiên AWS Learner Lab (`Account: 981887418173`, `us-east-1`), deploy stack `face-blurring-phase1`, smoke test 3 ảnh đại diện (`img_01`, `img_09`, `img_16`); phát hiện chữ phụ `"Alberta"` trên biển số nghiêng `img_09` hơi lộ mép → tinh chỉnh hợp nhất text box giao với `License Plate`, re-deploy & kiểm chứng pass 3/3 | Commit [`0249395`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/0249395) | 1.5h |
| 16/12/2026 | Viết và chạy `scripts/run_week2_batch_test.py` trên toàn bộ **18 ảnh** trong `test_data/images/`: **18/18 SUCCEEDED** (`30` mặt, `5` biển số, `avg=1579 ms`, `p95=1909 ms`), xác nhận **3/3 `edge_no_target` = 0**; tạo 5 ảnh ghép Before/After, xuất 18 CloudWatch logs thật & chụp 5 ảnh Console | Commit [`59a7fde`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/59a7fde), `evidence/week2/` | 2.0h |
| 16/12/2026 | Mở rộng nhánh Video: tải & đóng gói FFmpeg static Linux amd64 Layer (`bin/ffmpeg`), viết & deploy `face-blurring-video-processor` (`2048 MB` RAM, `2048 MB` `/tmp`, `300s`, 2 fps sampling tiết kiệm **89.2%** API, padding 15%), chạy thật 2 video, tạo ảnh ghép 4 cặp keyframe Before/After, xuất CloudWatch logs & chụp Console | Commit [`7876e05`](https://github.com/thienbao184841-debug/Automatic-Face-Blurring/commit/7876e05), `src/video_processor/handler.py`, `evidence/week2/06-lambda-video-ffmpeg.png` | 2.0h |
| 16/12/2026 | Viết báo cáo tổng hợp chi tiết `docs/week2_report.md`, cập nhật `docs/ai_usage.md` & `README.md`, đóng gói `24110162_TranThienBao_Tuan2.zip` (< 5 MB) và nộp bài Tuần 2 | `docs/week2_report.md`, `24110162_TranThienBao_Tuan2.zip` | 1.0h |

---

## Khó khăn & Hướng xử lý trong Tuần 2
1. **Sai số dấu phẩy động IEEE-754 trong công thức `ceil`:** `(0.2 + 1.08 * 0.25) * 1000` cho ra `470.00000000000006` khiến `math.ceil` nhảy lên `471`. → **Khắc phục:** Áp dụng `round(..., 9)` trước `floor`/`ceil`.
2. **Mép chữ phụ trên biển số nghiêng (`img_09_plate_car.jpg`):** Chữ `"Alberta"` nằm trên đỉnh biển số nghiêng không khớp regex biển số nên ban đầu chưa gộp vào vùng mờ. → **Khắc phục:** Hợp nhất cả các dòng text giao trực tiếp với nhãn `License Plate` (vẫn giữ đúng padding 8%).
3. **PowerShell 5.1 `ErrorActionPreference = "Stop"` với `aws s3api head-object` 404:** Khi kiểm tra Layer đã tồn tại trên S3 chưa, 404 bị PowerShell xem là lỗi dừng script. → **Khắc phục:** Viết hàm helper `Test-AwsCliSuccess` tạm hạ `ErrorActionPreference` khi probe tồn tại object.

## Kế hoạch Tuần 3
- Xây dựng AWS Step Functions State Machine (`trigger` + `router` + `Choice` Ảnh/Video + `Retry`/`Catch`).
- Xây dựng `api_viewer` Lambda (Presigned URL 15 phút) và trang web so sánh Before/After dạng thanh trượt (Image Slider + Video Player).
- Dựng CloudWatch Dashboard + Error Alarm và cập nhật trọn bộ vào `iac/template.yaml`.
