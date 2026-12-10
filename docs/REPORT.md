# Báo cáo NV18 – mẫu điền kết quả

## Mục tiêu
Thu thập bình luận công khai YouTube đăng từ 11/10/2021 đến 11/10/2026, nhận diện viết tắt tiếng Việt và thống kê dữ liệu.

## Công nghệ
Python, YouTube Data API v3, Requests, Pandas, OpenPyXL, python-dotenv; CLI và unittest.

## Kết quả
- Nguồn dữ liệu: [SAMPLE_NOT_REAL / YOUTUBE_DATA_API_V3].
- Video đã xử lý: [điền ID/URL].
- Tổng bình luận duy nhất: [statistics.total_comments].
- Bình luận trong khoảng ngày: [comments_in_date_range].
- Bình luận hợp lệ: [valid_comments].
- Theo năm và tần suất từ: [đính kèm thống kê].
- Giới hạn/lỗi và thời điểm thu thập: [manifest.json].

**Chưa có kết quả thu thập thực tế khi chưa cấu hình API key và chạy API. Không sử dụng fixture như dữ liệu nghiên cứu.**

## Khó khăn
Quota, video tắt bình luận, replies phân trang, bình luận bị xóa/ẩn, từ một ký tự mơ hồ, dữ liệu lớn vượt RAM. Bộ lọc theo token chưa đánh giá ngữ cảnh nên cần rà soát thủ công mẫu kết quả.

## Minh chứng
[Ảnh CLI, kết quả unittest, CSV/Excel và manifest của phiên chạy]. Che API key; không công bố thông tin cá nhân không cần thiết.

## Kết luận
[Tóm tắt số liệu thật và đánh giá]. Hướng mở rộng: checkpoint/resume, lưu DB, đánh giá precision/recall trên mẫu gán nhãn, chuẩn hóa ngữ cảnh.
