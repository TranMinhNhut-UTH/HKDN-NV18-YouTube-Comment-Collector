# Báo cáo tổng kết NV18 – YouTube Comment Collector

## Mục tiêu và công nghệ
Thu thập bình luận công khai có viết tắt tiếng Việt trong 11/10/2021–11/10/2026. Python, YouTube Data API v3, Requests, Pandas, OpenPyXL, python-dotenv; CLI và unit test. API key lưu ngoài sản phẩm nộp. Đợt hoàn thiện này xử lý offline, 0 request API.

## Phương pháp và quy trình
Các đợt trước lấy commentThreads và replies có phân trang. Ultra-Low Quota đọc danh sách nguồn thủ công, order=time, thường tắt replies, giới hạn requests/quota kể cả retry, lưu cache/checkpoint để resume. Phạm vi thời gian dựa trên ngày đăng bình luận ở UTC+07, không dựa trên ngày video.
Hợp nhất raw/cache/checkpoint theo comment ID. Bản tổng hợp trước có 2523 quan sát và loại 1998 bản lặp do export/cache; đây không phải tỷ lệ trùng thực tế của API. Chọn toàn bộ một bản ghi theo thời gian sửa file đầu vào; không đảm bảo là snapshot API mới nhất. Các phiên bản đã được lưu trong provenance/record_variants của bộ tổng hợp trước.
Đợt này đọc outputs/final_dataset_20261011T133818_035693Z/raw.json, giữ nguyên từng bản ghi và sheet raw. Unicode NFC, không phân biệt hoa/thường, ranh giới token giúp tránh chuỗi con. Bộ lọc áp dụng quy tắc loại trừ có thể kiểm tra: tên M-TP, chuỗi đánh vần bằng dấu +, cụm m.n/m.ng/a.c (không diễn giải từng chữ), emoticon :v/;v, k/m/h đứng sau số. Đây là quy tắc hẹp, có thể loại nhầm khi ngữ cảnh bất thường.

## Kết quả đã kiểm chứng
- 525 bình luận duy nhất, 6 nguồn đã thử, 5 nguồn có dữ liệu.
- Trước cải tiến: 102 bình luận, 33 token, 142 lần xuất hiện.
- Sau loại trừ: 96 bình luận (18.29%), 32 token, 127 lần xuất hiện.
- Loại 15 lần khớp theo quy tắc: {"DOTTED_COMPOUND": 4, "NUMERIC_UNIT": 1, "ARTIST_NAME": 3, "SPELLED_LETTERS": 4, "EMOTICON": 3}. Comment mất mọi token chỉ ra khỏi filtered, vẫn nằm nguyên trong raw.
- Phân loại comment retained: {"Cần xác minh ngữ cảnh": 60, "Khớp có độ tin cậy cao": 36}.
- quality_review có 136 cặp comment/token, gồm cả token bị loại để kiểm tra. Phân loại từng cặp: {"Cần xác minh ngữ cảnh": 69, "Khớp có độ tin cậy cao": 54, "Có dấu hiệu khớp nhầm": 13}.
- Số trường hợp được con người xác nhận: **0**. Các mức độ tin cậy là dự đoán theo quy tắc, không phải điểm xác suất hay độ chính xác đo được.

| Năm đăng thực tế | Raw | Có viết tắt sau lọc |
|---|---:|---:|
| 2021 | 25 | 4 |
| 2022 | 9 | 2 |
| 2023 | 203 | 40 |
| 2024 | 151 | 23 |
| 2025 | 8 | 1 |
| 2026 | 129 | 26 |

| Video ID | Raw | Có viết tắt sau lọc |
|---|---:|---:|
| 21gJw1KQsDc | 26 | 4 |
| 5N68E2IrRIM | 1 | 0 |
| DulZm90ZVM4 | 200 | 32 |
| abPmZCZZrFA | 124 | 25 |
| ptN7aBIijms | 0 | 0 |
| yl3idf7wFhc | 174 | 35 |

## Chất lượng và xác minh
Các từ một ký tự, mục từ đa nghĩa/chưa có nghĩa, và ok/ad/ib được đưa vào nhóm cần ngữ cảnh. Token dài có nghĩa đơn trong từ điển được xếp độ tin cậy cao nhưng vẫn chưa được người xác nhận. Nghĩa dự kiến không phải nhãn đúng chắc chắn. m/t/k/r/bt và các nghĩa đa nghĩa không tự chuẩn hóa thành một nghĩa chắc chắn. Chuỗi ghép bị loại chưa được thay bằng token mới để tránh tự mở rộng dữ liệu.
Người dùng mở quality_review và điền các ô vàng: kết luận, nghĩa xác nhận, người kiểm tra, ngày và ghi chú. Sheet có danh sách chọn kết luận. Trạng thái gốc vẫn là chưa xác minh; không tự đổi nhãn khi mới điền một ô. Sau rà soát cần thống nhất đầy đủ thông tin và tổng hợp riêng nhãn người xác nhận. Không chỉnh nội dung raw.

## Minh chứng và kiểm thử
comments.xlsx có raw, filtered, by_year, abbreviations, abbreviation_details, source_summary, quality_review. File validation.json ở bộ output ghi các kiểm tra CSV BOM, số dòng 7 sheet, ID duy nhất, ngày hợp lệ/trong phạm vi, tổng năm/tần suất đối chiếu, sheet raw giống workbook trước, 203 file output trước không đổi SHA-256. Unit test được ghi riêng trong TEST_RESULTS.md của bộ nộp. Bộ raw vẫn giữ metadata/API JSON công khai, không có API key hay cache request trong submission.

## Hạn chế và kết luận
Dữ liệu chỉ 525/5.000 bình luận mục tiêu dài hạn, chưa cân bằng năm/chủ đề và không đại diện cộng đồng YouTube Việt Nam. Nguồn thiên về Schannel và âm nhạc; năm 2022 ít dữ liệu. order=time ưu tiên bình luận mới, API không hỗ trợ lọc khoảng ngày trực tiếp cho commentThreads. Không có nhãn chuẩn do người xác nhận nên chưa tính precision/recall. Có thể bỏ sót viết tắt ngoài từ điển và khớp nhầm còn lại. Định dạng CSV/Excel dùng escape để ngăn nội dung thành công thức, JSON giữ nguyên văn bản. Mốc kết thúc chỉ tính dữ liệu thực tế đã thu thập đến thời điểm chạy, không đảm bảo bao phủ mọi bình luận đến cuối ngày 11/10/2026.
MVP và quy trình dữ liệu đã hoàn thành; bộ nộp là dataset thực tế có khả năng truy nguồn và kiểm tra, cần người dùng xác minh các nhãn ngữ cảnh trước khi sử dụng như dữ liệu đã gán nhãn chuẩn.
