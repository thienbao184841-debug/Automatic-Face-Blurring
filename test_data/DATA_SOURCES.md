# Danh Mục Nguồn Dữ Liệu Thử Nghiệm (Test Data Sources)

> **Quy định bắt buộc:** Chỉ sử dụng hình ảnh và video **có sự đồng ý (with consent)** hoặc **dữ liệu công khai hợp pháp (public data / royalty-free license)**.

## 1. Hình ảnh thử nghiệm (Mục tiêu: 15–20 ảnh)

| Tên file | Loại kịch bản | Nguồn (URL) | Giấy phép / Consent | Ghi chú kiểm thử |
| :--- | :--- | :--- | :--- | :--- |
| `img_01_single_face.jpg` | 1 khuôn mặt rõ | *(Dán link Unsplash/Pexels/Wikimedia hoặc "Ảnh tự chụp")* | CC0 / Unsplash License | Kiểm tra cơ bản `DetectFaces` |
| `img_02_group_faces.jpg` | Nhiều khuôn mặt | | | Kiểm tra làm mờ đồng loạt nhiều mặt |
| `img_03_car_plate.jpg` | Xe có biển số rõ | | | Kiểm tra `DetectText` + lọc biển số |
| `img_04_face_and_plate.jpg` | Có cả người và biển số xe | | | Kiểm tra kết hợp cả 2 loại |
| `img_05_no_target.jpg` | Ảnh phong cảnh / vật thể | | | Edge case: không được làm mờ nhầm |

## 2. Video thử nghiệm (Mục tiêu: 2–3 video ngắn, 5–15 giây, 720p)

| Tên file | Thời lượng & Độ phân giải | Nguồn (URL) | Giấy phép / Consent | Ghi chú kiểm thử |
| :--- | :--- | :--- | :--- | :--- |
| `vid_01_person_walking.mp4` | ~10s, 720p | *(Dán link Pexels/Pixabay hoặc tự quay)* | Pexels License | Kiểm tra tách frame FFmpeg + blur mặt |
| `vid_02_street_traffic.mp4` | ~10s, 720p | | | Kiểm tra mặt người & biển số di chuyển |
