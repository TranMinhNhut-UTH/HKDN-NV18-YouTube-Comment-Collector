# Kiểm tra và tái dựng Excel NV18

## File được xử lý

Bản nộp hiện tại theo submission/README.md: `submission/submission_quality_20261011T140043_726546Z/NV18_dataset.xlsx`.
Bản tái dựng: `NV18_dataset_fixed.xlsx` cùng thư mục. File cũ và toàn bộ dataset/checkpoint được giữ nguyên.

## Kết quả chẩn đoán

File cũ đọc được bằng openpyxl. ZIP kiểm tra CRC đạt; mọi XML/rels đọc được bằng trình phân tích XML. Không tìm thấy ký tự XML 1.0 không hợp lệ trong XML hoặc giá trị ô, entry ZIP trùng, relationship nội bộ bị thiếu đích, ID relationship trùng, chỉ số style ngoài giới hạn, header Table trùng hoặc không khớp header sheet. Không có công thức hay conditional formatting trong dataset.

File cũ có 7 Excel Tables, 355 hyperlink ngoài, 7 cell styles và một danh sách chọn xác minh. Các thành phần này không bị chứng minh là sai bằng kiểm tra hiện có. Worksheet có đồng thời autoFilter và Table autoFilter; đây không tự động là lỗi. Không có bằng chứng về bùng nổ styles hoặc quá giới hạn hyperlink. Wrap text trên nhiều cột metadata chứa JSON dài có thể tăng chi phí hiển thị, nhưng chưa xác minh đây là nguyên nhân treo.

**Chưa xác định được nguyên nhân chính xác khiến Microsoft Excel báo sửa nội dung.** XML hợp lệ và openpyxl mở được không đảm bảo Microsoft Excel chấp nhận mọi thuộc tính OOXML. Chưa có log phục hồi của Excel để chỉ ra phần bị loại/sửa.

## Phương pháp khắc phục

Tạo Workbook hoàn toàn mới từ JSON của `outputs/submission_quality_20261011T140043_726546Z`, không load-save hay đổi tên file lỗi. Raw/filtered lấy từ dữ liệu đã lưu, tái dựng cột trình bày từ từ điển snapshot. Các sheet thống kê/chi tiết/kiểm tra lấy từ JSON, source_summary lấy từ manifest để giữ độ chính xác tỷ lệ trước khi serialize Excel. Dùng file cũ làm schema và đối chiếu giá trị; không dùng file cũ làm workbook nền. Nếu dữ liệu xác minh đã bị người dùng sửa khác bản JSON, chương trình dừng thay vì ghi đè.

Bản mới bỏ Table parts, hyperlinks tự động, conditional formatting, data validation và print names. URL vẫn giữ nguyên dạng văn bản. Giữ header nổi bật, freeze A2, autoFilter, ngày dd/mm/yyyy, wrap cho các cột đọc chính và ô xác minh màu vàng. Giảm wrap metadata dài. Người dùng nhập kết luận trực tiếp thay cho danh sách chọn.

## Kiểm chứng

| Sheet | Dòng dữ liệu | Cột |
|---|---:|---:|
| raw | 525 | 27 |
| filtered | 96 | 50 |
| by_year | 6 | 4 |
| abbreviations | 32 | 3 |
| abbreviation_details | 123 | 8 |
| quality_review | 136 | 17 |
| source_summary | 6 | 10 |

Mở lại file mới sau khi lưu và đối chiếu **mọi giá trị ô của cả 7 sheet** với file cũ: giống nhau. Giữ ngày kiểu datetime và dữ liệu số/boolean; có 525 ID raw duy nhất. Kiểm tra CRC/XML/relationship/style của bản mới đạt. Không có Table parts hoặc hyperlink relationship ở bản mới. SHA-256 của các file trước đó trong outputs/submission không đổi, bỏ qua file khóa tạm Excel `~$`. Kết quả chi tiết: `XLSX_REPAIR_VALIDATION.json` cùng thư mục bản nộp.

**32/32 unit test PASS**, gồm test workbook đơn giản hợp lệ và test từ chối XML chứa ký tự điều khiển không hợp lệ. Lệnh: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Giới hạn và sử dụng

**Chưa mở kiểm chứng bằng Microsoft Excel thực tế.** Vì vậy chưa thể khẳng định cảnh báo/treo đã hết; kết quả xác nhận được là bản tái dựng có dữ liệu tương đương và cấu trúc đơn giản, đạt kiểm tra offline. Nên mở `NV18_dataset_fixed.xlsx` để kiểm tra trực tiếp trước khi nộp. Nếu Excel tiếp tục báo lỗi, log phục hồi do Excel tạo sẽ giúp xác định phần OOXML bị sửa.

Đợt xử lý này không gọi YouTube API, không đọc/hiển thị API key, không sửa dữ liệu gốc và không commit/push.
