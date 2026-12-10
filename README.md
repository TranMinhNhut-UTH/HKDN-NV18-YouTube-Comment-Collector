# HKDN NV18 – YouTube Comment Collector

CLI Python thu thập bình luận công khai có từ viết tắt tiếng Việt trên **YouTube**, sử dụng **YouTube Data API v3**. Công nghệ: Requests, Pandas, OpenPyXL, python-dotenv. Luồng: URL/ID → metadata video → commentThreads phân trang → replies qua comments → dedup comment_id → lọc ngày đăng UTC+07 → nhận diện viết tắt → JSON/CSV/Excel và thống kê.

## Kết quả và tài liệu

Đã kiểm đếm lại ngày 10/12/2026: **525 bình luận duy nhất**, 5 nguồn có dữ liệu/6 nguồn đã thử; **96 bình luận khớp tự động**, 32 token, 127 lần xuất hiện; 429 bình luận không có khớp giữ lại. Raw có 27 trường. **35 unittest PASS**. Chưa có nhãn do con người xác nhận; không coi số khớp là độ chính xác.

Khoảng lịch sử trong code: **11/10/2021–11/10/2026**, bao gồm hai ngày theo UTC+07. Khoảng tham chiếu ngày 10/12/2026: **10/12/2021–10/12/2026**. Toàn bộ 525 dòng đều nằm trong cả hai khoảng. Phạm vi thực tế: 14/12/2021–11/10/2026; không khẳng định bao phủ đầy đủ 5 năm hoặc lấy hết mọi comment.

- [Bàn giao viết báo cáo và hạn chế](docs/HKDN_BAOCAO_CONTEXT.md)
- [Số liệu kiểm đếm lại và từng dataset](docs/HKDN_DATASET_AUDIT.json)
- [27 trường và ý nghĩa](docs/HKDN_FIELDS.md)
- [Minh chứng và ảnh cần chụp](docs/HKDN_EVIDENCE.md)
- [Kết quả kiểm thử mới](docs/HKDN_TEST_RESULTS.txt)
- [Thiết lập API](docs/SETUP.md), [quy trình và batch/Ultra](docs/WORKFLOW.md)

Các báo cáo cũ trong docs/ mô tả lịch sử 11/10/2026; dùng tài liệu HKDN cho lần audit này. Bản Excel quản lý hiện tại: `submission/management_20261011T150848_394708Z/NV18_dataset_management.xlsx`, 6 sheet OVERVIEW, FILTERED, ABBREVIATIONS, QUALITY_REVIEW, SOURCES, RAW. Những bản 10 sheet cũ được giữ để truy vết.

## Cài đặt từ thư mục gốc dự án

Python 3.10+ (audit: 3.12.14). Repository Private: [https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector](https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector). C?n quy?n truy c?p b?ng t?i kho?n GitHub ???c c?p ph?p.

```powershell
git clone https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector.git
cd HKDN-NV18-YouTube-Comment-Collector
```

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Chỉ sao chép khi chưa có .env
Copy-Item .env.example .env
```

Live: điền `YOUTUBE_API_KEY` trong `.env`. Tại [Google Cloud Console](https://console.cloud.google.com/), tạo/chọn project, bật YouTube Data API v3, tạo API key ở Credentials và giới hạn key cho API này; xem SETUP. Không gửi khóa trong ảnh/Git/báo cáo. Offline không cần key. Nếu venv báo `No Python at ...`, tạo môi trường mới bằng Python đang cài, giữ nguyên outputs/.

## Chạy nhanh offline và xem kết quả

```powershell
# Fixture tự tạo để kiểm thử, không phải dữ liệu thu thập thật
.\.venv\Scripts\python.exe -m collector --sample tests/fixtures/sample.json
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
# Xuất lại dataset thật đã lưu; output phải chưa tồn tại
.\.venv\Scripts\python.exe -m collector.reexport outputs/submission_quality_20261011T140043_726546Z --output outputs/hkdn_reexport
# Tạo workbook quản lý mới, offline
.\.venv\Scripts\python.exe -m collector.management_excel --source outputs/submission_quality_20261011T140043_726546Z
# Tái kiểm đếm dataset và lưu log kiểm thử, không đọc key hay gọi mạng
.\.venv\Scripts\python.exe tools/hkdn_audit.py
```

Kịch bản hoàn chỉnh: chạy lệnh fixture → tìm đường dẫn `outputs/sample_...` in trên console → mở `statistics.json` và `comments.xlsx` trong thư mục đó → so sánh raw và filtered. Với dữ liệu thật, mở `outputs/submission_quality_20261011T140043_726546Z/comments.xlsx` hoặc workbook quản lý phía trên. Đọc OVERVIEW trước, rồi FILTERED, ABBREVIATIONS và QUALITY_REVIEW; chỉ điền ô người kiểm tra, không sửa RAW.

`reexport` giữ nguyên kết quả lọc cũ. Để lọc lại raw thật theo khoảng ngày mới, CLI hỗ trợ đọc JSON qua `--sample`:

```powershell
.\.venv\Scripts\python.exe -m collector --sample outputs/submission_quality_20261011T140043_726546Z/raw.json --start 2021-12-10 --end 2026-12-10
```

Chế độ này luôn ghi `SAMPLE_NOT_REAL` trong manifest dù đầu vào là raw thật. Vì vậy dùng manifest gốc để chứng minh nguồn; không diễn giải đây là lần thu thập live mới. Không trộn fixture vào số liệu dataset.

## Thu thập live và giới hạn

```powershell
.\.venv\Scripts\python.exe -m collector "https://www.youtube.com/watch?v=VIDEO_ID" --start 2021-12-10 --end 2026-12-10 --max-comments 100 --max-requests 20
.\.venv\Scripts\python.exe -m collector --help
.\.venv\Scripts\python.exe -m collector.ultra --dry-run --checkpoint outputs/hkdn_dryrun_new/checkpoint.json
.\.venv\Scripts\python.exe -m collector.batch --help
```

Thay VIDEO_ID bằng ID thật dài 11 ký tự. Truyền nhiều URL/ID cách nhau bằng khoảng trắng; hoặc `--videos-file videos.txt`, mỗi dòng một nguồn (không phải CSV). `--max-comments` là tổng ID parent/reply trước lọc; `--max-requests` gồm retry. Không đặt giới hạn có thể tiêu nhiều quota. `--abbreviations abbreviations.json` chọn từ điển, `--output outputs/ten-moi` chọn thư mục mới bên trong dự án. `--start`, `--end` thuộc CLI thường, không phải reexport.

API dùng order=time và nextPageToken cho cả parent/reply. Không dừng ở parent cũ vì reply có thể mới. Lỗi mạng/429/5xx retry tối đa 4 lần, chờ tăng dần. Các trần request/quota tính cả retry. CLI thường không có checkpoint; Batch/Ultra có checkpoint/cache/resume, xem WORKFLOW và --help. Ultra chặn Search, giới hạn 5 video/200 comment tích lũy/10 request/10 units mỗi phiên; replies mặc định tắt. Không chạy hai tiến trình trên cùng checkpoint.

Lỗi API giữ phần dữ liệu đã lấy và ghi manifest. Exit code CLI: 0 thành công, 1 lỗi cấu hình/đầu ra, 2 API lỗi/dữ liệu một phần. Lần audit này không gọi API live.

## Đọc các file kết quả

| File | Nội dung |
|---|---|
| raw.json / raw.csv | Bản ghi chuẩn hóa trước lọc; JSON giữ văn bản và payload API gốc; không phải toàn bộ comment YouTube |
| filtered.json / filtered.csv | Đúng ngày và có ít nhất một khớp sau quy tắc loại trừ |
| statistics.json | total_comments: ID duy nhất; comments_in_date_range: đúng ngày; valid_comments: vừa đúng ngày vừa có khớp |
| manifest.json | Nguồn, cấu hình, giới hạn, lỗi; schema tùy chế độ |
| by_year.*, abbreviations.* | Tổng theo năm và token |
| abbreviation_details.* | Một cặp comment-token với số lần lặp |
| source_summary.* | Tổng theo nguồn nếu chế độ có hỗ trợ |
| quality_review.* | Cặp token cần xem xét và ô người kiểm tra trong bộ quality |
| excluded_matches.json | Những lần khớp bị quy tắc loại, không phải mọi comment bị loại |
| comments.xlsx | Workbook, số sheet tùy chế độ |

Không có file riêng chứa toàn bộ comment bị loại ở export thường. Lấy hiệu raw/filtered theo comment_id; audit có `docs/HKDN_REJECTION_INDEX.json` tham chiếu số dòng raw, không công khai ID. Không cộng raw + filtered vì filtered là tập con. `abbreviation_frequency` đếm lần xuất hiện, `abbreviation_comment_count` đếm số comment có token, không phải cùng đại lượng.

CSV có UTF-8 BOM. Excel: Data → From Text/CSV → chọn UTF-8; JSON mở bằng VS Code UTF-8 hoặc `Get-Content -Encoding UTF8 <file.json>`. CSV/Excel escape nội dung nguy cơ công thức; JSON giữ nguyên. Excel giới hạn 32.767 ký tự/ô, dùng JSON cho văn bản dài. Ý nghĩa mọi cột raw ở HKDN_FIELDS; cột khớp/nghĩa/độ tin cậy là suy ra, không phải metadata API.

## Xử lý lỗi và hạn chế

- keyInvalid/accessNotConfigured: kiểm tra key/API; quotaExceeded: dừng và xem quota trong Console; commentsDisabled: chọn nguồn khác.
- Mạng: kiểm tra kết nối/manifest, không tự lặp vô hạn. Output tồn tại: chọn tên mới.
- Thiếu dependency: dùng pip của chính venv. Tiếng Việt lỗi: đọc UTF-8, tránh encoding mặc định PowerShell cũ.
- Matcher NFC/casefold và ranh giới Unicode tránh khớp chuỗi con; loại M-TP, đánh vần, emoticon, đơn vị số và một số cụm dấu chấm. Có thể sai/bỏ sót; token một ký tự, đa nghĩa cần con người xác minh. `b` chưa có trong từ điển, không tự mở rộng danh sách. Toàn bộ danh sách hiện có trong audit JSON.
- Không có precision/recall vì chưa có nhãn chuẩn. API không trả comment bị xóa/ẩn/riêng tư. Nguồn/năm chưa cân bằng và không đại diện cộng đồng; 5.000 là mục tiêu cũ, không phải mức tối thiểu trong đề bài được cung cấp.
- Không commit .env, venv, raw, checkpoint hoặc thông tin tác giả. Gói báo cáo dùng số liệu tổng hợp và mẫu chiếu metadata không có văn bản, ID, tác giả, URL. Dữ liệu gốc luôn giữ nguyên trong máy.


## G?i b?n giao cu?i

`HKDN-NV18-BaoCao.zip` ch?a t?i li?u, th?ng k?, schema, log 35 PASS v? m?u metadata t?i gi?n. H??ng d?n t?i ?a 4 ?nh n?m trong HKDN_EVIDENCE. Repository GitHub m?i ?? t?o v? push branch main; xem HKDN_GIT_STATUS. G?i t?n c? gi? c?c b? ?? b?o to?n l?ch s?, d?ng g?i NV18 cho b?o c?o.

D? li?u outputs/submission c? ch? gi? c?c b?, kh?ng c? tr?n GitHub. Sau clone, l?nh fixture ch?y ??c l?p; reexport, workbook qu?n l?, script audit v? c?c test ??i chi?u dataset th?t c?n b?n d? li?u c?c b? t??ng ?ng. Log 35 PASS ph?n ?nh workspace c? dataset, kh?ng cam k?t to?n b? 35 test ch?y tr?n clone kh?ng c? d? li?u.

Ki?m tra b?o m?t v? ?i?u ki?n chuy?n Public: [HKDN_SECURITY_REVIEW](docs/HKDN_SECURITY_REVIEW.md). Repository ti?p t?c Private trong khi ch? x?c nh?n x? l? kh?a c?; kh?ng g?i kh?a qua chat/Git.
