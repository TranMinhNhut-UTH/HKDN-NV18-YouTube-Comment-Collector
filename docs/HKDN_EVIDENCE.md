# Minh chứng NV18 – tối đa 4 ảnh

Chạy các lệnh từ thư mục gốc project. Hai website WordPress đã nộp riêng, không chụp/đưa vào báo cáo NV18. Không mở .env, không chụp API key, tên/ID/URL/ảnh đại diện tác giả hay nội dung có thông tin cá nhân.

## 1. Kết quả 35 test PASS

Mở `docs/HKDN_TEST_RESULTS.txt` trong VS Code, chụp phần có ngày audit, Python, Exit code: 0 và cuối log `Ran 35 tests ... OK` (có thể thu nhỏ font/chia editor để thấy hai phần). Đây là log thực đã chạy, không cần chạy thêm test. Chú thích: “35 kiểm thử tự động thành công; API được mock trong kiểm thử.”

## 2. Kết quả chạy chương trình offline

Mở terminal PowerShell tại thư mục gốc và chạy một lần:

```powershell
.\.venv\Scripts\python.exe -m collector --sample tests/fixtures/sample.json
```

Chụp câu lệnh và dòng kết quả `SAMPLE_NOT_REAL | Tổng: 5 | Hợp lệ: 2 | Kết quả: ...`. Đây là fixture tự tạo để minh chứng khả năng chạy, không phải dữ liệu YouTube thật và không cộng vào 525 bình luận. Không gọi API/thu thập dữ liệu mới. Nếu có log smoke cũ, có thể dùng log đó thay cho chạy lại.

## 3. Excel chứa bình luận có viết tắt và metadata

Mở `submission/management_20261011T150848_394708Z/NV18_dataset_management.xlsx`, sheet **FILTERED**. Chọn 2–3 dòng, hiển thị nội dung, token, nghĩa dự kiến, ngày đăng, lượt thích hoặc nguồn video nếu các cột đó có trong sheet. Ẩn cột comment_id, video_id, author, URL bình luận/nguồn, metadata nhận dạng và ô người kiểm tra; chọn dòng không có thông tin cá nhân trong nội dung. Không sửa dữ liệu gốc; dùng bản sao workbook nếu cần thay bố cục. Chụp cả tên sheet để phân biệt với RAW. Chú thích: “Bình luận YouTube khớp viết tắt tự động; nghĩa dự kiến cần xác minh ngữ cảnh.”

## 4. Thống kê dataset thật

Mở workbook trên, sheet **OVERVIEW**; chụp khu vực có 525 raw, 96 khớp, 32 token, 127 lần và phân bố năm. Nếu không vừa màn hình, dùng `docs/HKDN_DATASET_AUDIT.json`, tìm total_comments, valid_comments, abbreviation_frequency; chỉ cần một ảnh rõ. Chú thích: “Dataset hợp nhất 525 ID duy nhất; 96 comment khớp tự động; không cộng trùng các lần export.”

## File bằng chứng đã có

- `docs/HKDN_DATASET_AUDIT.json`: số liệu kiểm lại, khoảng ngày, từng dataset/file/dung lượng, null và đối chiếu CSV/XLSX.
- `docs/HKDN_FIELDS.md`: ý nghĩa 27 trường raw và trường suy ra.
- `docs/HKDN_TEST_RESULTS.txt`: 35 test PASS đã chạy thực tế.
- `docs/HKDN_REJECTION_INDEX.json`: 429 dòng raw không có token khớp giữ lại; chỉ số dòng không công khai ID.
- `outputs/submission_quality_20261011T140043_726546Z/`: raw, filtered, statistics, manifest và excluded_matches (giữ cục bộ).
- `outputs/submission_quality_20261011T140043_726546Z/layout_preview.png`: preview bảng cũ đã mở kiểm tra; có URL/ID comment, không phải ảnh chụp Excel/live; giữ cục bộ, không đưa ZIP/GitHub.

Ảnh chụp mới chưa có trong ZIP vì cần người dùng chụp. Gói hiện chỉ chứa tài liệu/log/minh chứng file và mẫu metadata tối giản. Chưa có ảnh phiên thu thập live; không gọi API chỉ để tạo ảnh. Chưa kiểm chứng mở workbook bằng Microsoft Excel thực tế. Giữ nguyên nhãn “chưa được con người xác minh”.
