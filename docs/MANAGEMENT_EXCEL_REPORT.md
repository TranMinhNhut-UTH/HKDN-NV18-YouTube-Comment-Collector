# NV18 – Báo cáo nghiệm thu dữ liệu

Workbook mới tạo hoàn toàn offline từ outputs/submission_quality_20261011T140043_726546Z. Không sửa dataset/checkpoint cũ.
525 bình luận duy nhất; 6 nguồn đã thử, 5 nguồn có dữ liệu. 96 bình luận khớp tự động, 32 token, 127 lần xuất hiện, tỷ lệ 18,29%. Không coi 96 là số trường hợp xác nhận đúng. Con người xác nhận: 0.

Workbook có đúng 6 sheet theo thứ tự: OVERVIEW, FILTERED, ABBREVIATIONS, QUALITY_REVIEW, SOURCES, RAW.
OVERVIEW giữ đủ 24 dòng tổng quan của bản trước, gồm thống kê năm và các nhóm thu thập/nhận diện/chất lượng/hạn chế; thêm 8 hướng dẫn xác minh. FILTERED có 18 cột, mỗi dòng một bình luận; nghĩa dự kiến và ghi chú ngữ cảnh tách riêng. ABBREVIATIONS có 32 token, nghĩa dự kiến, ghi chú, số lần và số bình luận chứa token. RAW giữ nguyên 27 trường, nội dung và metadata; comment_id giúp liên kết các sheet.
QUALITY_REVIEW gộp 136 cặp comment-token gồm 123 cặp giữ lại (127 lần) và 13 cặp chỉ bị loại; tổng số lần bị loại 15. Số lần giữ/Số lần loại/Tổng lần nhận diện phân biệt lần xuất hiện với số dòng. Số lần xuất hiện trong bình luận là số lần giữ, tương ứng bảng details trước. Giữ nội dung, ngày, nguồn, URL, mức tin cậy, lý do loại, trạng thái, cờ token ngắn, thêm video_id và các ô người kiểm tra. Hướng dẫn xác minh nằm trong từng dòng và 8 mục OVERVIEW. Không tạo nhãn người xác nhận.
SOURCES có một dòng mỗi video (6 dòng), giữ thông tin nguồn/tổng/tỷ lệ/trạng thái và các cột Raw/Khớp tự động/Người xác nhận cho từng năm 2021–2026, thay JSON và bảng video-năm riêng. Đối chiếu từng năm với bản trước: tổng raw 525, khớp 96, người xác nhận 0. Metadata API chi tiết ở RAW.

Rà soát token ngắn: {"a": {"retained_comments": 11, "retained_occurrences": 13, "review_pairs": 13}, "e": {"retained_comments": 6, "retained_occurrences": 7, "review_pairs": 6}, "m": {"retained_comments": 0, "retained_occurrences": 0, "review_pairs": 7}, "t": {"retained_comments": 3, "retained_occurrences": 3, "review_pairs": 3}, "k": {"retained_comments": 6, "retained_occurrences": 6, "review_pairs": 7}, "r": {"retained_comments": 9, "retained_occurrences": 9, "review_pairs": 9}}. Tất cả token một ký tự còn giữ đều yêu cầu xác minh ngữ cảnh, kể cả e dù từ điển dự kiến em. Nghĩa/các nghĩa ứng viên chỉ nằm ở Nghĩa dự kiến, cảnh báo nằm ở Ghi chú ngữ cảnh; QUALITY_REVIEW giữ cờ cần xem xét token một ký tự. m chỉ nằm ở các trường hợp bị loại. Quy tắc nhận diện giữ nguyên; 15 lần khớp bị loại vẫn kiểm tra được trong QUALITY_REVIEW.

Phân bố raw/khớp tự động theo năm: {"2021": [25, 4], "2022": [9, 2], "2023": [203, 40], "2024": [151, 23], "2025": [8, 1], "2026": [129, 26]}.
Nhãn độ tin cậy tự động: 36 bình luận độ tin cậy cao, 60 cần ngữ cảnh; 0 người xác nhận. Nguồn/năm chưa cân bằng, 525 chưa đạt mục tiêu dài hạn 5.000; chưa có bộ nhãn chuẩn để đo precision/recall.

Kiểm tra từng giá trị ô, số dòng, tổng thống kê, ngày, ID, XML/ZIP/styles/relationships: PASS. Raw giống bản fixed trước. 248 file cũ giữ SHA-256. Không Tables, hyperlinks tự động, công thức, conditional formatting hoặc validation. Giữ autoFilter, freeze A2, font/header/wrap text và dd/mm/yyyy. URL là văn bản.
**Chưa kiểm chứng mở bằng Microsoft Excel thực tế**, không bảo đảm cảnh báo trước đây đã hết. Kết quả unit test được ghi trong TEST_RESULTS.md.
