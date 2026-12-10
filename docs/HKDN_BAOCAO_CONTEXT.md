# Bàn giao viết báo cáo Word – HKDN NV18

Ngày kiểm tra: **10/12/2026**, Asia/Saigon. Trạng thái tổng thể **CHECK**: công cụ và dữ liệu offline đạt kiểm tra kỹ thuật, còn GitHub, ảnh minh chứng và xác minh nhãn cần hoàn thiện. Đây là nội dung bàn giao có căn cứ, không phải tuyên bố đã nộp bài.

## Thông tin nhiệm vụ

Đề bài: “Nhóm 1 kết hợp với nhóm 2, nhóm 2 kết hợp với nhóm 3,... Thực hiện nhiệm vụ 18: Thu thập comment trên YouTube/Facebook/TikTok/Shopee/Threads (lấy những comment có từ viết tắt như 'ngta, m, cx,...'), càng nhiều trường thông tin càng tốt. Mỗi nhóm chọn một nền tảng, thu thập trong thời gian 5 năm gần nhất.” Quy ước NV18.

Mục tiêu: xây dựng tập bình luận có viết tắt tiếng Việt, giữ metadata phục vụ học tập và phân tích. Nền tảng thực tế: **YouTube**, phương pháp **YouTube Data API v3**, không dùng scraping hay mô hình AI. Chưa có căn cứ tên nhóm, thành viên hoặc hoạt động phối hợp thực tế; không tự gán thông tin này.

## Audit và công việc thực hiện

Đã đọc trực tiếp api.py, core.py, quality.py, export.py, __main__.py, reexport.py, submission.py, management_excel.py, consolidate.py; đối chiếu test và dataset. Công nghệ: Python, requests, pandas, openpyxl, python-dotenv; requirements quy định khoảng phiên bản, chưa khóa toàn bộ dependency. Python audit 3.12.14; thư viện quan sát được pandas 3.0.6, requests 2.34.2. Venv cũ trỏ Python312 đã mất; sửa pyvenv.cfg trỏ runtime Python 3.12 hiện có, sau đó lệnh .venv hoạt động và toàn bộ test qua.

Thu thập: URL/ID thủ công hoặc file nguồn; batch hỗ trợ keyword/topics và Search. videos.list lấy metadata; commentThreads.list với order=time và nextPageToken lấy top-level; comments.list(parentId) phân trang replies. CLI không dừng ở parent cũ vì replies có thể mới. Khử trùng theo comment_id; process chọn bản ghi cuối trong cùng đầu vào. Consolidation cũ chọn snapshot theo mtime file đầu vào, không bảo đảm snapshot API mới nhất; lưu provenance/variants. API lỗi và retry có ngân sách; tối đa 4 lần với lỗi mạng/429/5xx. Batch/Ultra có checkpoint/cache/resume, CLI thường xử lý trong RAM.

Luồng: nguồn → API → chuẩn hóa 27 trường → raw → lọc published_at theo UTC+07 → Matcher → filtered → thống kê và CSV/JSON/XLSX. JSON giữ nội dung gốc; CSV/Excel escape công thức. Không bổ sung hệ thống mới và không gọi API live trong lần audit.

Tài liệu API chính thức đã đối chiếu: [khởi tạo API](https://developers.google.com/youtube/data/getting-started), [commentThreads.list](https://developers.google.com/youtube/data/reference/rest/v3/commentThreads/list), [comments.list](https://developers.google.com/youtube/data/reference/rest/v3/comments/list). Những điều mô tả về budget Search=100 trong code là ước tính bảo thủ nội bộ, không phải quota đo thực tế từ Cloud.

## Kết quả dữ liệu kiểm đếm trực tiếp

Dataset dùng làm chuẩn: `outputs/submission_quality_20261011T140043_726546Z/`. Raw đối chiếu tập hợp nhất trước đó `outputs/final_dataset_20261011T133818_035693Z/`. Mọi số bên dưới là ID duy nhất, không cộng các bản raw/filtered hoặc các lần reexport.

| Chỉ tiêu | Kết quả |
|---|---:|
| Raw duy nhất | 525 |
| ID trùng trong raw chuẩn | 0 |
| Ngày hợp lệ, trong khoảng lịch sử | 525 |
| Ngày sai/thiếu hoặc ngoài khoảng lịch sử | 0 |
| Bình luận có khớp viết tắt giữ lại | 96 (18,29%) |
| Bình luận không có khớp giữ lại | 429 |
| Token khác nhau phát hiện | 32 |
| Tổng lần xuất hiện giữ lại | 127 |
| Lần khớp bị quy tắc loại | 15 |
| Trường raw | 27 |
| Video có dữ liệu / nguồn đã thử | 5 / 6 |
| Nhãn con người xác nhận | 0 |

“Hợp lệ” trong valid_comments của công cụ có nghĩa **đúng ngày và có token khớp**, không đồng nghĩa mọi bình luận còn lại sai ngày hoặc vô giá trị. 429 là bình luận không đạt tiêu chí có khớp; vẫn bảo toàn trong raw. Tổng hợp cũ ghi 2.523 quan sát, loại 1.998 bản lặp giữa export/checkpoint/cache; không gọi đó là tỷ lệ trùng API. Thống kê này có căn cứ lịch sử; lần audit trực tiếp kiểm lại raw chuẩn, không tái thu thập hoặc thay cách chọn snapshot cũ.

Top 10 theo số lần: ko=19, a=13, vs=11, hqua=9, r=9, e=7, k=6, j=6, cj=5, v=4. Toàn bộ tần suất, danh sách từ điển, số null từng trường, từng file/dung lượng và từng dataset trong **HKDN_DATASET_AUDIT.json**. Không cộng các bản reexport; fixture SAMPLE_NOT_REAL tách riêng.

| Năm đăng UTC+07 | Raw | Khớp giữ lại |
|---|---:|---:|
| 2021 | 25 | 4 |
| 2022 | 9 | 2 |
| 2023 | 203 | 40 |
| 2024 | 151 | 23 |
| 2025 | 8 | 1 |
| 2026 | 129 | 26 |

Khoảng cấu hình lịch sử: **11/10/2021–11/10/2026**; manifest và tên phiên ghi ngày thu thập 11/10/2026, không được coi là chứng thực độc lập thời gian server. published_at sớm nhất **2021-12-14T11:45:56Z**, muộn nhất **2026-10-11T10:07:04Z** (UTC+07: 14/12/2021 18:45:56 đến 11/10/2026 17:07:04). Cả 525 dòng cũng thuộc khoảng tham chiếu hôm nay **10/12/2021–10/12/2026**; kết quả lọc vẫn 96. Không có dữ liệu thu mới từ sau 11/10/2026 đến 10/12/2026, không khẳng định phủ trọn 5 năm. Filter dùng đầu ngày bắt đầu đến trước đầu ngày sau kết thúc; timestamp thiếu timezone bị loại khỏi filtered và đếm invalid_dates.

## Nhận diện và kiểm tra chất lượng

Matcher chuẩn hóa NFC/casefold, regex có ranh giới Unicode để tránh khớp chuỗi con; tìm nhiều token/lặp trong cùng comment. Từ điển cố định ở abbreviations.json, bao gồm ngta/m/cx/ko/k/dc/đc/mn/mik/t/j... nhưng **chưa có b**. Không mở rộng từ điển trong audit.

Quy tắc quality loại M-TP, đánh vần dấu +, m.n/m.ng/a.c, emoticon :v/;v, k/m/h sau số. Lịch sử trước cải tiến: 102 comment, 33 token, 142 lần; sau cải tiến 96/32/127. quality_review có 136 cặp, gồm cả token bị loại; dự đoán comment 60 cần ngữ cảnh/36 độ tin cậy cao, không phải xác nhận người dùng.

Đã xem trực tiếp 5 mẫu filtered: k trong câu hỏi cuối câu, cx đứng riêng, vs/hqua/trc trong cập nhật số liệu; một mẫu có m.ng bị loại trong khi k/trc/z vẫn giữ. Kết quả mẫu phù hợp cơ chế đã mô tả; không đo precision/recall từ 5 mẫu. Token ngắn/đa nghĩa vẫn có thể khớp nhầm. Những chuỗi dính chữ/số và viết tắt ngoài từ điển có thể bỏ sót. Chưa có nhãn chuẩn và không tự tạo xác nhận.

Danh sách đầy đủ 27 trường và ý nghĩa trong **HKDN_FIELDS.md**. Không có thời gian thu thập từng comment riêng; metadata thời gian phiên nằm trong manifest tùy chế độ. Không khẳng định có trường chưa triển khai. Raw cũ chứa tên/ID/URL tác giả và payload công khai, được giữ cục bộ; ZIP không kèm các file này.

## Kiểm thử và lỗi đã xử lý

**35 unittest PASS**, exit code 0, log **HKDN_TEST_RESULTS.txt**: URL, Unicode/ranh giới, ngày, dedup, API mock/retry/quota, pagination/replies, checkpoint/cache/resume, CSV/Excel, quality và workbook quản lý. Mock/fixture không phải bình luận thật.

Audit offline: raw/filtered khớp kết quả tính lại, tần suất khớp thống kê đã lưu; mọi CSV BOM và số dòng JSON tương ứng khớp; 7 sheet workbook nguồn khớp số dòng CSV. Kiểm tra 253 file outputs/submission trước audit giữ nguyên SHA-256. Không có timestamp sai; chi tiết text rỗng/ký tự thay thế và thiếu trường trong audit JSON. Không có ký tự U+FFFD không chứng minh tuyệt đối không có mọi loại lỗi encoding.

Smoke thực chạy: fixture → 5 ID duy nhất/2 khớp; reexport dữ liệu thật → `outputs/hkdn_audit_reexport_20261210`; Ultra dry-run dùng checkpoint mới → 0 request. Dry-run ban đầu dùng checkpoint mặc định đã có nên từ chối; truyền checkpoint mới giải quyết, không sửa dữ liệu cũ. README hướng dẫn tương ứng.

Lỗi xử lý trong phiên: đường dẫn Python venv cũ mất; README có đường dẫn máy cá nhân và mô tả nhiều phiên Excel mâu thuẫn; thiếu tài liệu bàn giao/thống kê kiểm lại và quy tắc bỏ qua submission chứa nhận dạng. Không phát hiện lỗi thuật toán mới đủ căn cứ để cần sửa code thu thập. Không bổ sung test chỉ để lặp implementation; dùng bộ 35 test hiện có và script đối chiếu dataset thật.

## Khó khăn, bài học và giới hạn

Có căn cứ từ code/dataset: order=time và ngân sách nhỏ thiên về dữ liệu mới; năm/nguồn không cân bằng; quota/retry và phân trang cần checkpoint; bản export/cache lặp không được cộng như bình luận mới; ngôn ngữ mạng nhiều nghĩa cần người xác minh. Lỗi môi trường venv cho thấy cần hướng dẫn dựng môi trường tái lập. Không có minh chứng sự cố quota live mới trong phiên này.

Bài học áp dụng doanh nghiệp: quản lý nguồn và provenance, làm sạch có thể truy vết, giữ raw bất biến, kiểm soát thống kê chéo, phân biệt nhãn tự động và nhãn chuẩn, tối thiểu hóa thông tin chia sẻ. Dataset có thể phục vụ nghiên cứu NLP/phản hồi khách hàng/AI sau kiểm tra nhãn và phạm vi sử dụng; chưa có mô hình NLP/AI nào được xây dựng hoặc đánh giá trong project.

## Minh chứng, GitHub và điều kiện bàn giao

Danh mục file và lệnh chụp: **HKDN_EVIDENCE.md**. Chưa có ảnh thực tế trong workspace, chưa kiểm chứng mở bằng Microsoft Excel thật. Gói có README, hướng dẫn, thống kê, schema, mẫu chiếu dữ liệu thật đã bỏ văn bản/ID/tác giả/URL, log test, danh mục minh chứng và thông tin Git. Không có ảnh giả hoặc dữ liệu giả để tăng số lượng.

GitHub: **chưa xác minh URL/branch/commit**, thiếu `.git`; tìm qua GitHub kết nối không có kết quả. **Chưa commit/push**; xem HKDN_GIT_STATUS.md. Không bịa link hoặc init lịch sử mới. .gitignore đã bổ sung quy tắc nhưng không thể kiểm tra tracked files/lịch sử bí mật khi thiếu Git.

**Đủ nội dung để viết báo cáo trung thực về công cụ và kết quả thực tế. Chưa xác nhận hoàn tất nộp bài**: cần ảnh thật, kiểm tra Excel trực quan, thông tin nhóm, URL/branch Git đúng để push; nếu yêu cầu bao phủ đầy đủ mọi thời điểm trong 5 năm hoặc nhãn đúng đã xác minh thì dataset hiện chưa chứng minh được. Mốc 5.000 trong tài liệu cũ là mục tiêu dài hạn, không phải số tối thiểu của đề bài người dùng cung cấp.


## Ho?n thi?n h? s? theo y?u c?u cu?i

T?n nhi?m v? d?ng th?ng nh?t NV18. G?i m?i: `HKDN-NV18-BaoCao.zip`; g?i t?n c? gi? c?c b? ?? b?o to?n l?ch s?. Kh?ng thu th?p th?m d? li?u, kh?ng ph?t tri?n t?nh n?ng v? kh?ng m? r?ng/ch?y l?i b? ki?m th? trong l??t ho?n thi?n t?i li?u n?y; d?ng log 35 PASS v? smoke offline ?? c?. H??ng d?n t?i ?a 4 ?nh ? HKDN_EVIDENCE.md.

?? t?m ba metadata Git d??i C:/Code, ??u thu?c project kh?c; HKDN-Agentic-AI c? l?ch s? NV13?NV15, kh?ng ph?i repository n?y. K?t n?i GitHub ch? tr? v? hai project kh?ng li?n quan; truy v?n ???ng d?n ?ng vi?n c?ng t?n d??i ch? t?i kho?n quan s?t t? c?c remote l?n c?n tr? 404, kh?ng ch?ng minh repo ri?ng t? kh?ng t?n t?i. Kh?ng ?? c?n c? k?t lu?n metadata b? x?a hay th? m?c ???c copy/t?i ZIP. Kh?ng c? URL/branch/commit g?c ???c x?c minh, ch?a commit/push. H??ng d?n t?m/t?o v? k?t n?i ? HKDN_GIT_STATUS.md; kh?ng t? kh?i t?o repository.


## C?p nh?t xu?t b?n GitHub ? thay th? tr?ng th?i ch?a push ? tr?n

?? x?c minh t?n c?n tr?ng v? t?o repository Private m?i theo quy?n ng??i d?ng: https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector. Branch main; commit ??u ti?n 62a9c5c ?? push th?nh c?ng. Ch? xu?t b?n source/t?i li?u ?? r? so?t, kh?ng c? .env, key, venv hay dataset ch?a nh?n d?ng t?c gi?. Xem HKDN_GIT_STATUS.md v? l?ch s? Git cho HEAD cu?i c?ng. G?i ZIP ?? b?n giao tr??c ?? l? snapshot tr??c xu?t b?n, kh?ng t? c?p nh?t theo commit m?i.

## Trạng thái xuất bản mới nhất

Repository đã chuyển **Public** sau khi người dùng cho phép công khai nếu khóa chưa từng lên GitHub. Kiểm tra lại toàn bộ ref/lịch sử và mọi Git object không tìm thấy khóa cục bộ hoặc chuỗi dạng Google API key. Không phát hiện thông tin nhận dạng tác giả trong Git. Không xóa hay thu hồi khóa cục bộ. Trạng thái Public này thay thế các mô tả Private ở những mục lịch sử phía trên.

Repository: https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector
