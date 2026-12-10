# Danh sách trường dữ liệu NV18

Đối chiếu trực tiếp normalize() trong collector/api.py, COLUMNS trong collector/export.py và 525 bản ghi raw: 27 trường. Không có cột thời gian thu thập riêng từng comment; thời gian phiên có thể nằm trong manifest/checkpoint. Trường không có giá trị API trả về giữ null, không phải 0.

| Trường | Ý nghĩa |
|---|---|
| comment_id | ID bình luận; khóa khử trùng |
| video_id | ID video nguồn |
| parent_id | ID parent nếu là reply |
| is_reply | Cờ reply |
| text | Văn bản gốc (ưu tiên textOriginal) |
| text_display | Văn bản hiển thị API |
| author | Tên hiển thị tác giả công khai |
| author_channel_id | ID kênh tác giả |
| author_channel_url | URL kênh tác giả |
| author_profile_image_url | URL ảnh đại diện công khai |
| published_at | Ngày đăng gốc có múi giờ; trường dùng lọc |
| updated_at | Ngày cập nhật |
| like_count | Số lượt thích tại snapshot |
| total_reply_count | Tổng reply parent; reply có thể null |
| can_reply | Khả năng trả lời thread |
| is_public | Trạng thái công khai thread |
| viewer_rating | Đánh giá do API trả về |
| can_rate | Khả năng đánh giá |
| comment_url | URL video kèm ID comment, được dựng từ ID |
| video_title | Tiêu đề video |
| channel_id | ID kênh đăng video |
| channel_title | Tên kênh đăng video |
| video_published_at | Ngày video đăng, không dùng lọc comment |
| comment_kind | Loại resource API |
| comment_etag | ETag API |
| api_comment_json | Toàn bộ resource comment dạng chuỗi JSON |
| api_video_json | Resource metadata video dạng chuỗi JSON |

Filtered thêm matched_abbreviations (token khác nhau, ngăn bởi dấu phẩy), abbreviation_occurrences (tổng lần kể cả lặp), confidence, human_review_status, automatic_detection_status và human_confirmed_meanings ở bộ quality. Các cột trình bày tiếng Việt/nghĩa/chuẩn hóa là suy ra theo từ điển, không phải dữ liệu API xác nhận. Xem header workbook cho schema trình bày từng chế độ.

Các trường author/URL/ID/payload có khả năng nhận dạng; chỉ lưu trong dữ liệu cũ cục bộ. Mẫu báo cáo HKDN_SAMPLE_MINIMIZED.json chỉ chiếu năm, lượt thích, cờ reply, token và số lần; bỏ cả văn bản gốc để tránh thông tin cá nhân trong nội dung. Không coi mẫu này là minh chứng ngữ nghĩa.
