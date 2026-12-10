# NV18 – Phân tích độ phủ thời gian (offline)

Ngày phân tích: **11/10/2026**, múi giờ Việt Nam UTC+07. Không gọi YouTube API, không đọc API key, không sửa dữ liệu gốc/checkpoint/cache, không commit/push. Báo cáo là thay đổi duy nhất được tạo trong lần phân tích này.

## 1. Phạm vi và cách tính

Đã đọc `videos.csv`, toàn bộ `raw.json` có manifest nguồn `YOUTUBE_DATA_API_V3` trong `outputs/`, hai checkpoint và response cache của chúng; đối chiếu `collector/api.py`, `collector/batch.py`, `collector/ultra.py` và bộ lọc hiện tại. JSON gốc là nguồn tính, tránh cộng lặp các bản CSV/Excel/filtered của cùng phiên.

Danh sách nguồn gồm 3 ID hợp lệ, không trùng: `abPmZCZZrFA`, `5N68E2IrRIM`, `ptN7aBIijms`.

| Tệp dữ liệu thật | Số dòng raw |
|---|---:|
| `outputs/live_20261011T104756_512855Z/raw.json` | 0 (phiên lỗi mạng) |
| `outputs/live_20261011T104810_538925Z/raw.json` | 100 |
| `outputs/live_readable_v2/raw.json` | 100 (xuất lại) |
| `outputs/batch_trial/export_20261011T113918_890435Z/raw.json` | 101 |
| `outputs/batch_trial/export_20261011T114047_923925Z/raw.json` | 101 (resume không request mới) |
| `outputs/ultra/export_20261011T121110_463528Z/raw.json` | 100 |

502 dòng raw qua các bản xuất **không phải** 502 bình luận khác nhau. Hợp nhất theo comment ID có **125 bình luận thật duy nhất**, gồm **100 top-level và 25 replies**. Dữ liệu giữa các phiên có phần chồng lặp; đây là tập hợp phân tích trong RAM, không phải một dataset mới đã ghi đè dữ liệu.

Các thư mục `sample_20261011T090144_587945Z`, `sample_20261011T090220_239054Z`, `sample_verified` được kiểm tra nguồn manifest và loại khỏi thống kê thật. Fixture không được dùng để lấp năm thiếu.

Năm tính từ `published_at` của **từng bình luận**, quy đổi UTC+07; chỉ tính khoảng 11/10/2021–11/10/2026 bao gồm cả hai ngày. “Có viết tắt” nghĩa là khớp bộ token trong `abbreviations.json` hiện tại, không phải kết luận ngôn ngữ học về nghĩa. “Bình luận cũ” trong báo cáo được định nghĩa là bình luận trong phạm vi nhưng đăng **trước 01/01/2026**. Không dùng ngày video hoặc ngày chỉnh sửa để xác định năm bình luận.

## 2. Phân bố theo năm

| Năm | Dataset ULTRA hiện tại | Có viết tắt (ULTRA) | Hợp nhất toàn cache thật | Có viết tắt (toàn cache) |
|---|---:|---:|---:|---:|
| 2021 | 0 | 0 | 0 | 0 |
| 2022 | 1 | 0 | 1 | 0 |
| 2023 | 0 | 0 | 0 | 0 |
| 2024 | 0 | 0 | 0 | 0 |
| 2025 | 0 | 0 | 0 | 0 |
| 2026 | 99 | 24 | 124 | 28 |
| **Tổng** | **100** | **24** | **125** | **28** |

Toàn cache: 99,2% bình luận thuộc năm 2026; tỷ lệ khớp viết tắt là 28/125 = **22,4%**. ULTRA: 99% thuộc năm 2026, 24% có viết tắt. Không có ngày thiếu/sai hoặc bình luận ngoài phạm vi trong 125 ID này. Chưa có bình luận chứa viết tắt cho bất kỳ năm nào từ 2021 đến 2025.

## 3. Phân bố theo từng video

Số trong bảng là **bình luận gốc / bình luận có viết tắt** của tập hợp toàn cache, bao gồm replies đã thu ở phiên trước.

| Video ID | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | Tổng | Tỷ lệ cũ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `abPmZCZZrFA` | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 124/28 | 124/28 | 0% |
| `5N68E2IrRIM` | 0/0 | 1/0 | 0/0 | 0/0 | 0/0 | 0/0 | 1/0 | 100% |
| `ptN7aBIijms` | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | Không xác định (không có comment) |

Trong riêng dataset ULTRA, video đầu có 99/24, video thứ hai có 1/0 và video thứ ba có 0/0. Dataset batch trước có 100/21 ở video đầu và 1/0 ở video thứ hai.

| Video | Thông tin từ metadata/cache đã lưu |
|---|---|
| `abPmZCZZrFA` | **ĐỪNG LÀM TRÁI TIM ANH ĐAU**, Sơn Tùng M-TP Official. Video đăng 08/06/2024. 124 bình luận đã biết trải từ 01/10/2026 đến 11/10/2026; 25 là replies. Metadata trước đó ghi `commentCount=254270`. |
| `5N68E2IrRIM` | **ALBUM Nhạc Việt … KHẮC TRÍ OFFICIAL**, Automatic Khắc Trí Official. Video đăng 03/03/2021. Một bình luận đăng 05/05/2022, `commentCount=1`. |
| `ptN7aBIijms` | **Official music l nhạc Việt Nam**, POPS MUSIC VÕ VĂN TUẤN. Video đăng 19/04/2021 theo UTC+07; `commentCount=0`. |

`5N68E2IrRIM` đứng đầu về **tỷ lệ** bình luận cũ, nhưng mẫu chỉ có một dòng, không có viết tắt và nguồn đã duyệt hết. Không nên xem đây là nguồn có hiệu suất cao hoặc còn khả năng bổ sung lịch sử. Video không có bình luận không được gán tỷ lệ cũ bằng 0% để xếp hạng.

Các commentCount là snapshot cũ, có thể gồm replies; không phải số top-level hoặc số bình luận còn lấy được. Không xác minh trạng thái hiện tại qua mạng.

## 4. Checkpoint và cache

| Checkpoint | Rows | Pending rows | Task còn lại | Cache phản hồi |
|---|---:|---:|---|---:|
| `outputs/batch_trial/checkpoint.json` | 101 (81 top-level, 20 replies) | 1 reply | 1 commentThreads + 4 comments | 0 |
| `outputs/ultra/checkpoint.json` | 100 (toàn top-level) | 0 | 1 commentThreads + 5 comments | 1 |

Reply pending của batch đã có trong một bản xuất cũ, nên không tạo ID mới cho tập hợp toàn cache. 19 comment trong response cache ULTRA cũng đã nằm trong raw/rows. Các task chưa gọi API **không phải bình luận đã thu** và không được tính vào thống kê.

Nguồn đầu đang `paused`, có token trang commentThreads kế tiếp. Hai nguồn còn lại `complete`, không có token; gọi lại chúng chỉ để tìm lịch sử theo cùng luồng hiện tại sẽ không giúp ích. ULTRA giữ reply tasks trì hoãn, không thực hiện chúng trong phiên vừa qua.

Phản hồi ULTRA đã lưu: `commentThreads`, `order=time`, `maxResults=19`, 19 items và có `nextPageToken`. Giới hạn còn cần là 100−81=19; vì vậy trang cuối không sử dụng 100 items. Cơ chế giảm trang đúng với giới hạn tổng.

## 5. Vì sao dữ liệu lệch về năm 2026?

1. `collector/api.py` và `collector/batch.py` tạo request top-level với **`order=time`**: luồng duyệt ưu tiên phần bình luận mới. Những trang đã lấy của nguồn chính hiện chỉ bao phủ đầu tháng 10/2026; chưa đi sâu tới 2025/2024.
2. MVP lấy trang 100; batch thường khởi tạo trang 20 và giới hạn 100 comment/video (gồm replies). ULTRA ghi đè page size thành `min(100, còn cần)` nhưng giới hạn dataset 100 dừng sau 19 dòng mới. Giới hạn đúng giúp tiết kiệm quota nhưng không đảm bảo phủ thời gian.
3. Nguồn chính có nhiều bình luận tiếp tục phát sinh; hai nguồn đăng năm 2021 chỉ có tổng một bình luận. Search theo năm video ở giai đoạn trước chỉ xác định nguồn video, không lọc năm comment; kết quả tìm được ít bình luận nên không cân bằng dataset.
4. Video chính đăng năm 2024 nên không thể cung cấp bình luận đăng trong 2021–2023. Bình luận 2024/2025 có thể tồn tại nhưng cache hiện chưa chứng minh điều đó. Đổi bộ lọc không làm xuất hiện dữ liệu chưa tải.
5. Hàng đợi FIFO luôn tiêu thụ pending trước task tiếp theo; có luân phiên task nhưng **không có hạn ngạch cân bằng năm** hay chia đều comment giữa các nguồn. Nguồn đang có nhiều rows dễ chiếm trần tổng. Những replies đã thu không bổ sung năm cũ trong mẫu này.
6. Resume bảo toàn token và không lấy lại đầu danh sách. Tuy nhiên `max_comments` là trần **tích lũy**, nên chạy lại ULTRA với trần 100 khi đã có 100 rows sẽ không gọi API. Chỉ khi được phê duyệt tăng trần hoặc một thiết kế tiếp tục khảo sát khác mới đi sâu hơn. Không thay đổi checkpoint trong lần phân tích này.

Không thấy lỗi phân trang làm mất token hoặc lọc theo ngày video trong luồng thu comment đang dùng. Lệch năm chủ yếu là **cách chọn nguồn, thứ tự duyệt và giới hạn**, không phải Excel sắp xếp sai.

## 6. Khả năng API và chiến lược quota thấp

Phần này dựa trên mã hiện tại và khả năng endpoint đã dùng; không mở tài liệu qua mạng trong lần phân tích offline. Các đường dẫn tài liệu ở cuối là tham chiếu để kiểm tra khi triển khai tiếp, không phải nguồn vừa được truy cập.

`commentThreads.list` không có bộ lọc publishedBefore/publishedAfter cho ngày comment; không có tham số order oldest-first, reverse hoặc offset theo năm. `order` hỗ trợ time/relevance. `nextPageToken` là token opaque; không thể tự tạo token để nhảy tới 2021 hoặc lấy trang cuối. `search.list` lọc ngày **video**, không giải quyết vấn đề này và không cần dùng cho chiến lược đề xuất.

`order=relevance` là cách lấy thread nổi bật, **không phải** cách chọn comment cũ và không bảo đảm ngày. Có thể thử một trang riêng trên một nguồn đã chọn nếu được phê duyệt, nhưng phải dùng cursor/cache tách với order=time; không đổi order rồi tiếp tục bằng token cũ. Tỷ lệ cũ và tỷ lệ có viết tắt phải được đo từ phản hồi thật trước khi quyết định đầu tư thêm quota.

### Phương án ưu tiên

1. **Không tốn quota:** khai thác toàn cache và pending trước, dedup, rà nguồn thủ công và phân tầng danh sách video theo năm/chủ đề. Không làm mới hai nguồn đã complete chỉ để xuất báo cáo. Không mặc định đầu tư thêm vào MV rất phổ biến để tìm 2021–2023.
2. **Chọn nguồn ít bình luận mới:** video Việt đăng trước hoặc trong năm cần khảo sát, còn công khai, mức comment vừa phải và ít hoạt động gần đây. Video đăng trước giai đoạn vẫn có thể chứa comment trong giai đoạn. Video cũ không bảo đảm comment cũ; đây chỉ là tiêu chí sàng lọc. Ưu tiên nguồn có đủ bình luận để hữu ích nhưng có thể duyệt hết trong 1–vài trang.
3. **Metadata gộp:** tối đa 50 video/`videos.list` theo khả năng API; với trần thử 3–5 nguồn vẫn chỉ cần một request nếu chưa có cache. Dùng snapshot commentCount để bỏ qua nguồn 0 bình luận và ước lượng chi phí, không coi commentCount là số top-level. Mỗi lệnh list đang được client tính bảo thủ 1 unit/request, kể cả retry.
4. **Một trang sàng lọc/nguồn:** `commentThreads.list`, order=time, maxResults=100, replies tắt. Đo tỷ lệ comment trước 2026, số comment hợp lệ theo từng năm và ngày cũ nhất. Dành request cho nguồn có hiệu suất phù hợp; tránh tiếp tục đào một nguồn vẫn chỉ có comment 2026 khi các nguồn khác chưa được thử.
5. **Duyệt tiếp có chọn lọc:** nguồn có token và dấu hiệu đang tiến vào năm cần thì resume cursor, dùng trang 100 và cache. Không bỏ các comment 2026 khỏi raw để “nhường chỗ”: giữ nguyên raw, đặt ngân sách request/khối khảo sát riêng nếu được duyệt. Chỉ cân bằng ở tập phân tích bằng mẫu phân tầng có ghi rõ cách chọn.
6. **Replies sau cùng:** chỉ bật khi cần khảo sát replies của parent cũ và có ngân sách riêng; mỗi parent có thể cần một hoặc nhiều request. Mặc định bỏ replies là tiết kiệm nhất, nhưng phải ghi giới hạn độ phủ.

Với budget **5 requests/5 units** và 3 nguồn mới, phương án thông thường là **1 metadata gộp + 3 trang sàng lọc + 1 trang tiếp tục nguồn tốt nhất** (trường hợp không retry/lỗi). Nếu đã có metadata/cache hợp lệ, có thể dành cả 5 request cho comment pages. Tối đa lý thuyết là 100 items/request, không phải cam kết số unique, số trong ngày hoặc số chứa viết tắt.

Đề xuất chỉ tiêu đánh giá phiên sau: **comment cũ duy nhất/unit**, **comment có viết tắt trong năm thiếu/unit**, ngày cũ nhất đã đạt theo nguồn và số request để tiến thêm một năm. Tỷ lệ cũ đơn lẻ không đủ: nguồn 1/1 hiện tại là minh chứng.

Với snapshot 254.270 comment ở MV chính, không thể lấy số đó chia 100 rồi coi là chi phí chính xác tới một năm: tổng có thể gồm replies, thứ tự/khả dụng thay đổi và chưa biết phân bố các năm. Khả năng duyệt sâu bằng vài requests rất hạn chế. Chiến lược rẻ nhất để bổ sung 2021–2025 là **chọn thêm nguồn phù hợp thủ công**, không giả lập bộ lọc ngày mà API không có.

## 7. Kết luận và bước cần được duyệt

Toàn cache có thêm 25 replies thật so với dataset ULTRA, nhưng không cải thiện độ phủ năm cũ: chỉ 1 comment năm 2022, không có viết tắt. Không nên tăng quy mô nguồn chính trước khi sàng lọc nguồn cho các năm thiếu.

Trước khi triển khai tiếp, đề xuất duyệt: danh sách nguồn thủ công phân tầng theo năm; chiến lược một trang 100/source; budget request/unit cố định; và cách quản lý trần comment tích lũy để resume không bị chặn ở 100. Thử relevance chỉ là phương án phụ có kiểm chứng, không là giải pháp bảo đảm lịch sử. Lần này chưa thay đổi source code, checkpoint, danh sách video hoặc dữ liệu; chưa chạy phiên thu thập mới.

Tham chiếu khả năng API (không truy cập trong lần offline): [commentThreads.list](https://developers.google.com/youtube/v3/docs/commentThreads/list), [comments.list](https://developers.google.com/youtube/v3/docs/comments/list), [videos.list](https://developers.google.com/youtube/v3/docs/videos/list).
