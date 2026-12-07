# Danh Mục Nguồn Dữ Liệu Thử Nghiệm (Test Data Sources)

> **Quy định bắt buộc:** 100% hình ảnh và video trong thư mục `test_data/` đều thuộc **Public Domain / Creative Commons (Wikimedia Commons)**, không sử dụng dữ liệu cá nhân chưa có sự đồng ý.

## 1. Hình ảnh thử nghiệm (18 ảnh)

| STT | Tên file | Kịch bản kiểm thử | Kích thước | Giấy phép | Nguồn Wikimedia Commons |
| :-: | :--- | :--- | :-: | :--- | :--- |
| 01 | `images/img_01_face_single.jpg` | 1 khuôn mặt rõ | 1024x1280 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Chris_Cassidy_-_Official_NASA_Astronaut_Portrait_in_EMU.jpg) |
| 02 | `images/img_02_face_single.jpg` | 1 khuôn mặt rõ | 1280x1280 | CC BY-SA 4.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:Bangladeshi_four_years_old_girl_smiling_(01).jpg) |
| 03 | `images/img_03_face_single.jpg` | 1 khuôn mặt rõ | 1024x1235 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Chris_Cassidy_-_Official_NASA_Astronaut_Portrait_in_EMU_(cropped).jpg) |
| 04 | `images/img_04_face_single.jpg` | 1 khuôn mặt rõ | 1024x1279 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Frank_Borman_NASA_Portrait_(S64-31455).jpg) |
| 05 | `images/img_05_face_group.jpg` | Nhiều khuôn mặt | 1280x850 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Expedition_37_in-flight_crew_portrait_(3)_with_Expedition_38_crew.jpg) |
| 06 | `images/img_06_face_group.jpg` | Nhiều khuôn mặt | 1280x752 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Expedition_49_Press_Conference_(NHQ201609020019).jpg) |
| 07 | `images/img_07_face_group.jpg` | Nhiều khuôn mặt | 1280x638 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Expedition_68_Press_Conference_(NHQ202209200023).jpg) |
| 08 | `images/img_08_face_group.jpg` | Nhiều khuôn mặt | 1280x852 | Public domain | [Link nguồn](https://commons.wikimedia.org/wiki/File:Grinning_law_enforcement_explorer_wears_a_vest.jpg) |
| 09 | `images/img_09_plate_car.jpg` | Xe có biển số rõ | 1280x960 | CC BY 2.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:1957_Morgan_Plus_4_rear_(5967278330).jpg) |
| 10 | `images/img_10_plate_car.jpg` | Xe có biển số rõ | 1280x824 | CC BY-SA 3.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:1967_Ferrari_P3slash4_rear_view,_Glickenhaus_(Lime_Rock).jpg) |
| 11 | `images/img_11_plate_car.jpg` | Xe có biển số rõ | 1280x594 | CC BY-SA 3.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:1967_Ferrari_P3slash4_rear_view,_Glickenhaus_(Lime_Rock)_(cropped).jpg) |
| 12 | `images/img_12_plate_car.jpg` | Xe có biển số rõ | 1280x2140 | CC BY-SA 2.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:Brand_new_UPS_Package_Car_-_Rear_(6348635687).jpg) |
| 13 | `images/img_13_street_mixed.jpg` | Người và xe trên phố | 1280x960 | CC BY-SA 4.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:180th_Street%E2%80%93Bronx_Park;_IRT_WPR_Site-3.jpg) |
| 14 | `images/img_14_street_mixed.jpg` | Người và xe trên phố | 1280x960 | CC BY-SA 4.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:180th_Street%E2%80%93Bronx_Park;_IRT_WPR_Site-5.jpg) |
| 15 | `images/img_15_street_mixed.jpg` | Người và xe trên phố | 1280x960 | CC BY-SA 4.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:180th_Street%E2%80%93Bronx_Park;_IRT_WPR_Site-6.jpg) |
| 16 | `images/img_16_edge_no_target.jpg` | Không có mặt/biển số | 1280x853 | CC BY-SA 4.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:002_Wild_Alpine_Ibex_Swiss_Alps_and_Creux_du_Van_Photo_by_Giles_Laurent.jpg) |
| 17 | `images/img_17_edge_no_target.jpg` | Không có mặt/biển số | 1280x312 | CC BY 2.0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:Altm%C3%BCnster_-_Cloudy_sunset_panorama.jpg) |
| 18 | `images/img_18_edge_no_target.jpg` | Không có mặt/biển số | 1280x823 | CC0 | [Link nguồn](https://commons.wikimedia.org/wiki/File:Altm%C3%BCnster_-_Pink_mountain_sunset.jpg) |

## 2. Video thử nghiệm (2 video ngắn, 6 giây, 720p, 20 fps)

| STT | Tên file | Thời lượng & Độ phân giải | Nguồn & Cách tạo | Giấy phép | Mục đích kiểm thử |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 01 | `videos/vid_01_faces_conference.mp4` | 6s, 1280x720, 20 fps (~2.3 MB) | Video chuyển động pan ngang tạo từ 2 ảnh họp báo NASA (`img_05`, `img_06`) | Public domain (NASA) | Kiểm thử FFmpeg tách/ghép frame + làm mờ nhiều khuôn mặt di chuyển |
| 02 | `videos/vid_02_cars_plates.mp4` | 6s, 1280x720, 20 fps (~2.4 MB) | Video chuyển động pan ngang tạo từ 2 ảnh xe có biển số (`img_09`, `img_10`) | CC BY 2.0 / CC BY-SA 3.0 | Kiểm thử FFmpeg + nhận diện & làm mờ biển số xe di chuyển |
