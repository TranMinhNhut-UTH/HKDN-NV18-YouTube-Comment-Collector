# Chuẩn bị nguồn video lịch sử – 11/10/2026

Đã tìm kiếm web công khai, trang kết quả YouTube (gồm Shorts), oEmbed và metadata microformat của trang watch. **Không gọi YouTube Data API, không đọc API key, không lấy nội dung comment hoặc mở luồng comment.** Chỉ xác minh nguồn, không chạy collector. `videos.csv` và mọi checkpoint/cache cũ giữ nguyên.

## Danh sách đã xác minh

URL/ID, tiêu đề, kênh Schannel và ngày đăng được xác minh trực tiếp bằng oEmbed HTTP 200 + watch metadata; playability status OK ở thời điểm kiểm tra. Ngày trong bảng quy đổi UTC+07. Danh tính và ngày đăng được xác minh, không đồng nghĩa đã xác minh tình trạng bật comments hoặc phân bố ngày của comments.

| Ngày đăng | Video | ID | Comment snapshot |
|---|---|---|---:|
| 14/12/2021 | [Khám phá Buffet Brazil giá 1 triệu/người](https://www.youtube.com/watch?v=21gJw1KQsDc) | `21gJw1KQsDc` | 24 |
| 14/11/2022 | [Thả thính theo tên: Các thánh nhạt nhẽo Schannel tỏ tình như nào??](https://www.youtube.com/watch?v=DulZm90ZVM4) | `DulZm90ZVM4` | 486 |
| 18/12/2022 | [Các thành viên Schannel phiên bản Mâng](https://www.youtube.com/watch?v=yl3idf7wFhc) | `yl3idf7wFhc` | 357 |
| 01/01/2025 | [Dự đoán năm 2025 của Schannel theo emoji](https://www.youtube.com/watch?v=mOfBzITXEAk) | `mOfBzITXEAk` | Chưa xác minh |
| 06/01/2025 | [Năm mới kiểm tra bài cũ: Ai là người tối cổ của Schannel?!](https://www.youtube.com/watch?v=UrPd1PCCEwU) | `UrPd1PCCEwU` | Chưa xác minh |

Các số comment là [snapshot từ Youtubers.me](https://us.youtubers.me/schannel/youtube-videos-stats), không phải số hiện tại, không biết chính xác thời điểm đo. Không suy ra số top-level từ những số này. Trang watch trả về không có header tổng comment trong phần dữ liệu đọc được; vì vậy không gán giá trị 0 cho nguồn 2025.

Ưu tiên sàng lọc nguồn 2021 (quy mô snapshot nhỏ) và hai nguồn đầu năm 2025 (nội dung theo mùa, xem như giả thuyết ít tương tác mới). Hai nguồn 2022 có quy mô snapshot vài trăm. Chưa xác minh được tốc độ tương tác mới của bất kỳ nguồn nào; không thu comment để đo. Không thể cam kết các nguồn này vẫn có vài chục–vài trăm comments hoặc chứa viết tắt trong năm mong muốn.

## Nguồn còn thiếu ID

| Ngày do ứng viên cung cấp, được snapshot đối chiếu | Tiêu đề | Comment snapshot | Trạng thái |
|---|---|---:|---|
| 22/09/2023 | Chi 200 triệu mua hết tất cả các màu của iPhone 15 Pro Max | 287 | Có tiêu đề/ngày; chưa có URL/ID đúng |
| 04/07/2024 | Team Quang Linh thăm văn phòng Schannel: Sếp Huy tặng Lôi Con điện thoại! | 52 | Có tiêu đề/ngày; chưa có URL/ID đúng |

Hai ứng viên này được ghi riêng trong candidates với ID/URL trống. Trang thống kê chỉ có tên dạng văn bản, không có liên kết ID; các lần tìm kiếm web/YouTube không trả kết quả đúng đủ để xác minh. Không lấy ID của video tương tự, không kết luận video đã bị xóa hoặc riêng tư chỉ vì không tìm ra. Chưa thêm nguồn 2026 mới vì nhiệm vụ ưu tiên nguồn lịch sử và 2025; nguồn 2026 trong dataset hiện có đã dư tương đối.

## Tệp đã lưu

- `sources/videos_historical_verified.csv`: chỉ 5 URL/ID xác minh thành công; format tương thích `--videos-csv`, chưa được đưa vào chạy.
- `sources/historical_candidates.csv` và `.json`: đủ 7 ứng viên, trạng thái danh tính/ngày, số comment snapshot, bằng chứng, ưu tiên và giới hạn.
- `sources/public_metadata_verification.json`: metadata công khai đã đọc và kết quả tìm kiếm cuối, không có nội dung comment/key.
- `sources/verify_public_metadata.py`: script xác minh công khai đã dùng; chỉ results/watch/oEmbed. Không chạy tự động.
- `sources/build_historical_list.py`: tạo danh sách từ metadata đã lưu hoàn toàn offline.

5 nguồn bao phủ năm đăng video 2021, 2022 và 2025; nguồn 2023/2024 vẫn chờ URL đúng. Năm đăng video là tiêu chí chọn nguồn, **không phải năm đăng bình luận**. Khi được phê duyệt thu comment sau này, vẫn cần lọc từng publishedAt trong 11/10/2021–11/10/2026, không tạo dữ liệu để lấp năm.
