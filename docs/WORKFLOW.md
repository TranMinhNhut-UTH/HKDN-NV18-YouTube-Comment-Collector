# Quy trình

1. Kiểm tra URL/ID, loại ID video trùng; đọc khóa từ `.env` hoặc môi trường.
2. Lấy metadata video từ `videos.list`. Duyệt `commentThreads.list` bằng `nextPageToken`.
3. Với thread có replies, gọi `comments.list(parentId=...)` và duyệt hết trang. Không dùng replies nhúng vì API có thể chỉ trả một phần.
4. Lưu các trường công khai trong comment snippet và metadata video: ID, parent, nội dung, tác giả/kênh/ảnh đại diện, ngày đăng/chỉnh sửa, lượt thích, số replies, khả năng reply/rate, trạng thái công khai, URL bình luận, tiêu đề và kênh video. Trường không được API trả về để trống; reply không có tổng replies riêng.
5. Loại trùng comment ID. Lọc `publishedAt`, quy đổi phạm vi ngày UTC+07: từ đầu 11/10/2021 đến trước đầu 12/10/2026. Không lọc `video_published_at` hay `updated_at`. Ngày thiếu/sai bị loại khỏi tập lọc và đếm trong thống kê.
6. Chuẩn hóa NFC/casefold cho phép so khớp; dùng ranh giới ký tự Unicode, tránh `k` khớp trong `không`. Nội dung JSON gốc không bị chuẩn hóa.
7. Xuất raw (mọi ngày đã thu thập) và filtered (đúng ngày và ít nhất một viết tắt). Thống kê theo năm là số **bình luận hợp lệ**; tần suất là tổng số lần xuất hiện, `abbreviation_comment_count` là số bình luận có từ đó.

Mỗi thư mục đầu ra có manifest gồm nguồn, thời điểm UTC, phạm vi, danh sách video, bộ từ, số request và lỗi. Giới hạn hoặc lỗi API có thể khiến thống kê chỉ phản ánh một phần. Thứ tự thu thập là từng video, từng parent rồi replies; giới hạn nhỏ không tạo mẫu ngẫu nhiên hoặc mẫu đại diện.

MVP xử lý trong RAM, chưa có resume/checkpoint hay lưu cơ sở dữ liệu. Khi API lỗi thông thường dữ liệu phần đã lấy được vẫn xuất; tắt tiến trình hoặc mất điện trước xuất có thể mất phiên. Dữ liệu công khai vẫn có thể chứa thông tin cá nhân: chỉ lưu/chia sẻ phần cần cho nghiên cứu, bảo vệ thư mục kết quả.

`api_comment_json` giữ toàn bộ resource comment; `api_video_json` giữ metadata trả về từ các part snippet/contentDetails/statistics/status (mô tả, tags, ảnh, thời lượng, số lượt xem và các trường công khai khác nếu có). Các cột này là chuỗi JSON; không chứa API key.

## Batch và checkpoint

Batch dùng `collector.batch`, tái sử dụng client, bộ lọc và Excel v2. ID nguồn được dedup trước; comment ID được dedup xuyên toàn batch. Hàng đợi FIFO luân phiên các nguồn, lưu cả top-level/replies, phản hồi trang dư và nextPageToken. Giới hạn per-video tạm dừng nguồn nhưng giữ task để tiếp tục. Nguồn hết trang là complete; không khả dụng là unavailable; còn việc là paused.

Checkpoint JSON được cập nhật atomically sau từng phản hồi/bản ghi, giữ lịch sử lỗi và bộ lọc. Quota/request được ghi nhận **trước** request nên kể cả retry/lỗi đều tính ngân sách. Lỗi quota/mạng giữ task cho resume; lỗi nguồn tắt bình luận ghi vào source_summary. Nếu tiến trình mất ngay giữa request và ghi response, resume có thể phải gọi lại request cuối; dedup vẫn ngăn dòng trùng. Page token lâu ngày có thể hết hạn; MVP giữ task và báo lỗi, chưa tự restart toàn bộ nguồn. Không có refresh bình luận mới trên nguồn complete; cần phiên mới khi muốn khảo sát lại.

Search có cache và pagination, bị chặn bởi max-search/quota. Ưu tiên năm ít comment; kết quả theo relevanceLanguage=vi/regionCode=VN vẫn có thể chứa ngôn ngữ khác, cần rà soát thủ công. Thứ tự chủ đề là thứ tự JSON; giới hạn Search nhỏ có thể chỉ khám phá chủ đề đầu. Dùng --keyword để chủ động chọn chủ đề phiên sau.

Output batch: raw, filtered, abbreviation_details, abbreviations, by_year, source_summary trong Excel; CSV BOM/JSON tương ứng. `in_range_by_year` là số comment thực tế trong khoảng, `by_year` là số hợp lệ; zero không được thay thế bằng dữ liệu giả. source_summary chứa URL/tên kênh/ngày video, nguồn khám phá, trạng thái và lỗi. Thống kê còn có source_count, collected_source_count, valid_ratio, quota_estimate và request_counts.

Batch hiện giữ dataset trong RAM và viết toàn bộ checkpoint; phù hợp mục tiêu 5.000 nhưng có thể chậm khi lớn hơn nhiều. Không có đảm bảo lấy hết dữ liệu công khai lịch sử: comment đã xóa/ẩn, video riêng tư/tắt comment, token và quota đều giới hạn khả năng thu thập. Với lệnh resume, cấu hình start/end từ checkpoint được ưu tiên. Xem README để chạy batch và tăng trần sau giai đoạn thử.

## ULTRA-LOW

Đọc `videos.csv` và dedup nguồn → dry-run (nếu chọn) → một request metadata gộp → top-level comment pages tối đa 100 → lọc/dedup → checkpoint/export. Tuyệt đối không Search. Trần 10 requests/10 units được kiểm tra ở client trước từng HTTP attempt, kể cả retry. Replies tắt mặc định và được trì hoãn; bật `--include-replies` để xử lý các task đó.

Cache ghi phản hồi thành công nguyên bản trước khi tiêu thụ rows; checkpoint atomically chứa nguồn, metadata, rows, pending, task/page token và trạng thái. Resume không tự mở phiên tiếp theo; không re-fetch trang chỉ để xuất Excel. `--export-only` chỉ đọc dữ liệu lưu, không khởi tạo API client hoặc đọc `.env`. `--dry-run` không thay đổi checkpoint hay cache và không cần key.

Khi gián đoạn đúng giữa HTTP response và ghi checkpoint có thể phải tải lại request cuối; dedup vẫn ngăn trùng. Retry/hỏng mạng cũng tính ngân sách bảo thủ dù chưa biết server có nhận request. Cache không refresh tự động; token cũ có thể lỗi. Dừng 200 comment là trần dataset, không phải 200 mới mỗi resume. Dữ liệu thiên về bình luận mới do order=time; không thể đảm bảo đủ cả 5 năm với 10 requests.
