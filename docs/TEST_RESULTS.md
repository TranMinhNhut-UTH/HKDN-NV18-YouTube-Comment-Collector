# Kiểm thử triển khai – 11/10/2026

- Python 3.12.10; đã tạo `.venv` và cài dependencies trong dự án.
- 9 unittest pass: URL/ID, token Unicode/case, ranh giới ngày UTC+07, dedup/thống kê, phân trang parent/replies, giới hạn comment/request, quota, retry mạng, dữ liệu một phần và CSV/Excel.
- CLI fixture: 6 bản ghi đầu vào → 5 ID duy nhất → 2 bình luận hợp lệ; 1 ngày thiếu bị loại, 1 bản ghi trùng bị loại.
- Kiểm tra xuất: CSV có BOM, workbook mở được bằng OpenPyXL, nội dung nguy cơ công thức được giữ dưới dạng text; JSON gốc không thêm dấu nháy. Xuất tập rỗng cũng thành công.
- Đã sửa encoding console Windows sang UTF-8.
- Sandbox chặn thao tác thư mục tạm Python; cài đặt và test đã hoàn tất khi chạy với quyền bổ sung, tất cả đường dẫn vẫn trong dự án.
- Chưa gọi API thật: `.env` chưa có khóa. Mock API và fixture **không phải dữ liệu thu thập thực tế**.

## Giai đoạn 3 – batch thực tế (11/10/2026)

- 16 unittest pass, thêm batch pagination, checkpoint/resume, dedup xuyên batch, cache Search, quota budget và thống kê năm.
- Trial: trần 3 nguồn / 300 comment / 100 mỗi video / 60 request / 150 quota bảo thủ / 1 Search.
- 3 nguồn được xử lý, 2 nguồn có comment; 101 comment gốc (không trùng), 21 hợp lệ, tỷ lệ 20,79%; 13 viết tắt khác nhau, 31 lần xuất hiện.
- Phân bố comment trong phạm vi: 2021=0, 2022=1, 2023=0, 2024=0, 2025=0, 2026=100. Hợp lệ: 2026=21, các năm còn lại=0.
- Chỉ 101 vì video thủ công đạt per-video=100, hai nguồn Search có tổng 1 comment. Không bổ sung nguồn vượt trần 3 và không tạo dữ liệu để lấp năm.
- 28 HTTP requests: Search=1, videos=3, commentThreads=6, comments=18. Weighted quota estimate=127 (Search=100, list=1), không phải quota thực tế đo từ Cloud.
- CSV/XLSX 6 sheet, ID, thống kê và schema ưu tiên STT đã kiểm tra PASS. File: `outputs/batch_trial/export_20261011T113918_890435Z/comments.xlsx`.
- Resume cùng giới hạn giữ 101/21 và dùng 0 API requests. Checkpoint: `outputs/batch_trial/checkpoint.json`.
- API key không ghi vào log/checkpoint. Không chạy 5.000 comment, không commit/push.

## ULTRA-LOW – kiểm thử offline (11/10/2026)

- 24 unittest pass; thêm 8 test CSV BOM/ID/dedup, metadata bulk cache, bỏ replies, bật lại replies trên resume, page size còn cần, giới hạn requests/quota kể cả retry, chặn Search, dry-run không key/mạng/ghi file, export offline và từ chối trần lớn hơn cho phép.
- Dry-run `videos.csv`: 3 URL nguồn thật từ phiên trước, tối đa 5 nguồn/200 comment/10 requests/10 units; replies=false, page_size=100, search_allowed=false, api_requests=0.
- Không gọi API thật hoặc tự chạy nhiều phiên. Output workbook trong test chỉ chứa fixture được tạo tại thư mục test tạm và được xóa sau test, không phải dữ liệu nghiên cứu.
