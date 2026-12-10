# Thiết lập

1. Mở [Google Cloud Console](https://console.cloud.google.com/), tạo/chọn project.
2. Trong APIs & Services → Library, bật **YouTube Data API v3**.
3. Trong Credentials → Create credentials → API key, tạo khóa.
4. Restrict key: giới hạn API tới YouTube Data API v3. Với CLI có IP cố định có thể giới hạn IP; không dùng HTTP referrer cho CLI.
5. Sao chép `.env.example` thành `.env` và điền `YOUTUBE_API_KEY=...`. Không gửi khóa trong báo cáo, ảnh minh chứng hoặc GitHub.
6. Tạo `.venv`, cài `requirements.txt` theo README. Python 3.10+.

Kiểm thử với `--max-comments 100 --max-requests 20`. Theo dõi quota thực tế tại Google Cloud; retry cũng tính request. Lỗi `quotaExceeded`: dừng và thử lại khi quota được cấp lại hoặc điều chỉnh quota trong Console. `commentsDisabled`: đổi video. `keyInvalid`/`accessNotConfigured`: kiểm tra khóa và API đã bật. Lỗi mạng/429/5xx được thử lại tối đa 4 lần với thời gian chờ tăng dần.

Tham khảo: [commentThreads.list](https://developers.google.com/youtube/v3/docs/commentThreads/list), [comments.list](https://developers.google.com/youtube/v3/docs/comments/list), [quota](https://developers.google.com/youtube/v3/determine_quota_cost).
