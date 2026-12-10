# NV18 – Báo cáo dataset hợp nhất và chất lượng

Ngày xử lý: 11/10/2026. Thực hiện hoàn toàn offline: **0 YouTube API requests, 0 quota phát sinh**. Không đọc API key, không sửa/xóa dataset hoặc checkpoint cũ, không commit/push.

## Kết quả đã kiểm chứng

| Chỉ tiêu | Giá trị |
|---|---:|
| Bình luận duy nhất theo comment ID | **525** |
| Top-level / replies đã có từ các phiên trước | 500 / 25 |
| Bình luận khớp bộ viết tắt hiện tại | **102** (19,43%) |
| Từ viết tắt khác nhau / tổng lần khớp | **33 / 142** |
| Nguồn đã xử lý / nguồn có dữ liệu | **6 / 5** |
| Quan sát đầu vào qua export/checkpoint/cache | 2.523 |
| Quan sát ID lặp đã bỏ khi hợp nhất | **1.998** |
| ID khác nhau có mặt nhiều lần trong đầu vào | 525 |
| ID trùng trong dataset cuối | **0** |
| Ngày sai/thiếu hoặc ngoài phạm vi | **0 / 0** |
| Bình luận đã được trợ lý rà soát / con người xác nhận | **30 / 0** |

102 là kết quả **phát hiện token tự động**, không phải 102 bình luận được người kiểm tra xác nhận là chứa viết tắt đúng ngữ cảnh. Không loại các trường hợp nghi vấn khỏi filtered một cách âm thầm.

## Phân bố năm đăng bình luận

Phạm vi từ đầu ngày 11/10/2021 đến trước đầu ngày 12/10/2026 theo UTC+07. Dùng publishedAt, không dùng ngày video hoặc ngày chỉnh sửa.

| Năm | Bình luận duy nhất | Khớp viết tắt tự động |
|---|---:|---:|
| 2021 | 25 | 4 |
| 2022 | 9 | 2 |
| 2023 | 203 | 42 |
| 2024 | 151 | 24 |
| 2025 | 8 | 1 |
| 2026 | 129 | 29 |
| **Tổng** | **525** | **102** |

Đã có dữ liệu thật cho cả sáu năm nhưng độ phủ không cân bằng, đặc biệt 2022/2025 rất ít. Dataset chưa đạt mục tiêu dài hạn 5.000 bình luận và không đại diện cho toàn YouTube tiếng Việt.

## Nguồn

| Video ID | Nội dung | Bình luận | Khớp tự động |
|---|---|---:|---:|
| `21gJw1KQsDc` | Buffet Brazil – Schannel | 26 | 4 |
| `DulZm90ZVM4` | Thả thính theo tên – Schannel | 200 | 33 |
| `yl3idf7wFhc` | Phiên bản Mâng – Schannel | 174 | 37 |
| `abPmZCZZrFA` | Đừng Làm Trái Tim Anh Đau – Sơn Tùng M-TP | 124 | 28 |
| `5N68E2IrRIM` | Album nhạc Việt – Automatic Khắc Trí | 1 | 0 |
| `ptN7aBIijms` | Official music – POPS MUSIC VÕ VĂN TUẤN | 0 | 0 |

Sheet source_summary và CSV/JSON tương ứng giữ URL, tiêu đề, kênh, số lượng/tỷ lệ và phân bố năm theo từng video. Nguồn đã thử nhưng không có bình luận vẫn được giữ trong summary; không tạo bản ghi comment rỗng cho nguồn đó.

## Tần suất viết tắt

Tần suất là số **lần xuất hiện**, có tính lặp trong một bình luận; số bình luận có mỗi từ được lưu riêng trong statistics và sheet abbreviations. Đây là tần suất token, có thể bao gồm tên riêng, chữ cái hoặc đơn vị số.

| Token | Lần khớp | Token | Lần khớp | Token | Lần khớp |
|---|---:|---|---:|---|---:|
| ko | 19 | a | 17 | vs | 11 |
| hqua | 9 | r | 9 | k | 7 |
| m | 7 | e | 7 | v | 7 |
| j | 6 | cj | 5 | trc | 3 |
| đc | 3 | hok | 3 | lun | 3 |
| t | 3 | ny | 3 | ae | 3 |
| ok | 2 | hông | 2 | cx | 1 |
| z | 1 | mik | 1 | dc | 1 |
| mn | 1 | ad | 1 | vl | 1 |
| lm | 1 | dt | 1 | nv | 1 |
| h | 1 | iu | 1 | ah | 1 |

`bt` không xuất hiện trong tập khớp hiện tại; không tạo trường hợp giả để rà token này.

## Quy trình và bảo toàn dữ liệu

1. Đọc 8 bản raw export có manifest nguồn thật, 4 checkpoint (gồm bản sao trước resume), rows/pending và 3 nhóm response cache comment. Không tính lại CSV/XLSX/filtered của cùng bản xuất. Không tính metadata video/Search cache như comment. Loại ba thư mục mẫu `sample_*`/`sample_verified` khỏi thống kê. Các bản tổng hợp của chính quy trình này được loại khi chạy lại.
2. Đầu vào gồm 1.102 quan sát raw export, 802 rows/pending và 619 quan sát comment trong cache API. Hợp nhất theo comment ID; 2.523 − 525 = 1.998 quan sát lặp. Con số này phụ thuộc số snapshot/export lưu trên đĩa, **không có nghĩa API đã trả 1.998 comment trùng trong một lần thu**.
3. Chọn một bản ghi nguyên vẹn cho mỗi ID theo mtime tệp đầu vào mới nhất, hòa thì ưu tiên nhiều trường non-null. Không ghép từng trường giữa các snapshot hoặc sửa nội dung gốc. Mtime là thời điểm tệp, không bảo đảm là lần đo API mới nhất; không khẳng định số likes trong canonical là mới nhất trên YouTube.
4. 96 ID có nhiều phiên bản record (khác metadata hoặc snapshot); **không có ID nào khác nội dung text** trong đầu vào. Giữ tất cả quan sát nguyên bản trong input_observations.json; provenance.json chỉ rõ đường dẫn được chọn và tất cả đường dẫn nguồn; record_variants.json ghi ID có biến thể. Như vậy không mất các snapshot metadata khác dù raw có một dòng/ID.
5. Chạy lại Matcher hiện tại: NFC/casefold để so khớp, ranh giới Unicode, dùng dictionary hiện có. Raw không bị chuẩn hóa chữ hoặc thêm trường review. Filtered bổ sung trạng thái phát hiện, rà soát trợ lý và xác nhận con người.
6. Xuất JSON gốc, CSV UTF-8 BOM, Excel v2. CSV/Excel chống công thức bằng dấu nháy khi cần; JSON bảo toàn text. Ngày trình bày UTC+07 và timestamp gốc vẫn được giữ. Từ đa nghĩa/chưa có nghĩa không được tự chọn để thay thế.
7. SHA-256 các tệp nguồn được so trước/sau xử lý, kết quả không thay đổi. Không gọi lại API để xuất hoặc kiểm tra.

## Rà soát 30 trường hợp thật

Ưu tiên toàn bộ các trường hợp có m/t/k/r trong tập lọc, rồi các trường hợp nhiều token khác. Đây là mẫu có chủ đích, không phải mẫu ngẫu nhiên để ước tính precision. File quality_review.csv/json lưu đầy đủ comment ID, text gốc, tokens, ghi chú và trạng thái từng trường hợp.

| Kết quả rà soát của trợ lý | Số bình luận |
|---|---:|
| Có vẻ là viết tắt nhưng nghĩa cần ngữ cảnh | 21 |
| Token ghép có dấu chấm, cần xem lại | 2 |
| Có token tên riêng và token có vẻ hợp lệ cùng lúc | 1 |
| Có khả năng khớp nhầm | 4 |
| Token là đơn vị số | 1 |
| Không đủ ngữ cảnh | 1 |
| **Tổng** | **30** |

Các điểm đáng chú ý:

- `m` trong **M-TP** là thành phần tên nghệ sĩ; ranh giới dấu gạch nối vẫn làm bộ lọc khớp. Comment chỉ có token này có khả năng false positive.
- **M+a+n+g+a+a** là chuỗi đánh vần, không nên diễn giải m/a thành đại từ.
- `m` trong **m.n/m.ng** là thành phần viết tắt ghép; regex token đơn không nhận đủ cấu trúc. Không gán m=mình/mày.
- `k` trong **Tăng 61 k** có vẻ là đơn vị nghìn, không phải không; tùy phạm vi nghiên cứu có thể cần loại đơn vị số khỏi tập viết tắt hội thoại.
- `v` trong **:v** là emoticon; comment đó vẫn có các token khác có vẻ phù hợp.
- `t`, `r`, `k`, `dc`, `vs`, `a`, `h`, `nv` cần ngữ cảnh; các nhận xét “có vẻ” không được chuyển thành nghĩa chắc chắn.
- **CCYLĐ** không có trong bộ từ hiện tại nên bị bỏ sót tiềm năng, chưa kết luận nghĩa hoặc bổ sung tự động.

Trong 30 comment đã xem có toàn bộ 7 trường hợp chứa m, 7 chứa k, 3 chứa t và 9 chứa r (có chồng lặp). Không có bt để rà. **0 bình luận đã được con người xác nhận.** human_review_status=NOT_REVIEWED ở mọi dòng filtered; human_confirmed_meanings trống trong hồ sơ rà soát. Ghi chú trợ lý không thay thế nhãn human-reviewed. Không tính precision/recall hoặc tỷ lệ “đúng nghĩa” khi chưa có tập gán nhãn của người.

## Đầu ra và kiểm tra

Bản cuối: `outputs/final_dataset_20261011T133818_035693Z/`.

- `comments.xlsx`: raw (525), filtered (102), abbreviation_details (136 cặp comment–token), abbreviations (33 token), by_year (6), source_summary (6). 136 cặp có tổng 142 lần xuất hiện.
- Bảy CSV được mở và đối chiếu số dòng với JSON: sáu bảng dữ liệu + quality_review (30). BOM đã kiểm tra; text và thứ tự ID raw/filtered được đối chiếu với JSON.
- Workbook mở lại bằng OpenPyXL; số dòng cả sáu sheet, freeze/filter, ID raw/filtered và **mọi giá trị metadata/text ở raw** được đối chiếu. Không có ô bị cắt do giới hạn 32.767 ký tự.
- ID cuối không trùng; ngày đăng đầy đủ timezone, nằm trong phạm vi; tổng theo năm và tổng tần suất khớp. Các snapshot gốc được giữ trong archive.
- `validation.json`: PASS, input_hashes_unchanged=true, invalid_dates=0, out_of_range_raw=0, api_requests=0.
- Toàn bộ **25 unit tests pass**, gồm kiểm tra cột review và không chuẩn hóa nghĩa đa nghĩa tự động.

## Giới hạn và hướng cải thiện

Dataset thiên về Schannel/âm nhạc và năm 2023–2024/2026, không ngẫu nhiên hoặc đại diện theo chủ đề. Comments bị xóa/ẩn hoặc chưa đi hết trang không xuất hiện. Phân bố 2022/2025 còn ít. Snapshot metadata không được làm mới trong xử lý offline.

Bước chất lượng tiếp theo nên là gán nhãn bởi người cho các trường hợp m/t/k/r/a/v và các cụm chấm; tách tên riêng/đánh vần/đơn vị số khỏi token hội thoại; đánh giá trên mẫu ngẫu nhiên có nhãn trước khi thay đổi dictionary/regex. Lần hợp nhất này chỉ ghi nhận vấn đề, giữ nguyên bộ lọc và dữ liệu để dễ kiểm chứng, không tự coi các nghĩa dự kiến là ground truth.
