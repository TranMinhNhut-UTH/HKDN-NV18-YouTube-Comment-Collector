# GitHub và trạng thái bàn giao NV18

## Kết quả tìm kiếm có căn cứ

Ngày kiểm tra: 10/12/2026, Asia/Saigon. Thư mục hiện tại và hai cấp cha không có .git. Các lệnh status/remote/log báo `not a git repository`.

Đã tìm metadata Git dưới C:/Code: computer-store-management, news-management-api và HKDN-Agentic-AI. Hai repository đầu không liên quan. HKDN-Agentic-AI trỏ remote cùng tên, lịch sử HEAD có “Initial commit: HKDN NV13 NV14 NV15 AI News Intelligence System”, không chứa collector của NV18. Không dùng repository này để push NV18.

Kết nối GitHub hiện liệt kê hai repository Travel và ev-dealer-management, không có project NV18. Tìm tên project không có kết quả. Đường dẫn ứng viên cùng tên dưới chủ tài khoản thấy trong remote các project lân cận trả 404; đây không phải link đã xác minh, cũng không loại trừ repo riêng tư/chưa cấp quyền app. Không tìm thấy URL trong README/docs/source. Không truy cập được thư mục gốc hồ sơ người dùng để rà soát rộng hơn; kết quả tìm kiếm có giới hạn, không tuyên bố đã tìm toàn bộ ổ đĩa.

**Chưa xác định được nguyên nhân mất/thiếu .git**: có thể chưa init, tải source ZIP, sao chép thư mục hoặc metadata đã mất; không có chứng cứ phân biệt. Chưa xác minh URL gốc, branch hoặc commit. **Chưa commit/push**, không init repository và không tạo GitHub repository mới.

## Nếu tìm thấy repository cũ

Đăng nhập đúng tài khoản GitHub, tìm trong Your repositories với “NV18”, “YouTube”, “Comment”; kiểm tra cả private và tổ chức. Nếu thấy repo đúng, clone ra thư mục mới rồi so sánh source, không chép .git qua bản workspace này hoặc ghi đè dữ liệu cũ. Dùng branch hiện có sau khi xác minh; chỉ đồng bộ source/docs hợp lệ, giữ outputs/submission và .env cục bộ. Không dùng một repository chỉ vì tên gần giống. Có thể gửi URL chính xác để tiếp tục commit/push trong phiên sau.

## Chỉ khi đã xác nhận chưa từng có repository

1. Trên GitHub → New repository, chọn tài khoản đúng, tên `HKDN-NV18-YouTube-Comment-Collector`, ưu tiên Private. Không tạo kèm README, .gitignore hay license để tránh lịch sử song song. Đây là thao tác người dùng thực hiện sau khi kiểm tra repo cũ; chưa được tự động thực hiện.
2. Tại thư mục gốc hiện tại, khởi tạo và nối URL do GitHub vừa cung cấp. Các chuỗi giữ chỗ bên dưới phải được thay bằng URL thật; không chứa token trong URL.

```powershell
git init -b main
git remote add origin <URL-HTTPS-repository-vua-tao>
git remote -v
```

3. Chỉ stage danh sách cho phép, không dùng `git add .`:

```powershell
git add .gitignore README.md requirements.txt collector tests tools
# Các file docs đã rà soát, không đưa ảnh/dataset cũ chưa kiểm tra
git add docs/HKDN_BAOCAO_CONTEXT.md docs/HKDN_FIELDS.md docs/HKDN_EVIDENCE.md docs/HKDN_GIT_STATUS.md
git add docs/HKDN_DATASET_AUDIT.json docs/HKDN_SAMPLE_MINIMIZED.json docs/HKDN_REJECTION_INDEX.json docs/HKDN_TEST_RESULTS.txt
git add docs/SETUP.md docs/WORKFLOW.md
# Hai từ điển và topics là cấu hình công khai, không phải API key
git add abbreviations.json abbreviation_meanings.json batch_topics.json
git status --short
git diff --cached --stat
git diff --cached
```

Kiểm tra nội dung diff trước commit: không có key/token, .env, .venv, outputs, submission, raw hoặc thông tin nhận dạng tác giả. Nếu có file nhạy cảm staged, dùng `git restore --staged -- <file>` khi đã có HEAD; với repo mới chưa có commit dùng `git rm --cached -- <file>` (giữ file trên máy). Không dùng lệnh xóa file.

```powershell
git commit -m "docs: finalize HKDN NV18 collection guide and evidence"
git push -u origin main
git status --short
git log -1 --oneline
```

GitHub có thể yêu cầu đăng nhập trình duyệt/Git Credential Manager; không gửi token vào chat hoặc tài liệu. Nếu push báo remote có commit, dừng và clone/đối chiếu repository đó, không force push. Chỉ báo thành công khi push và remote HEAD được xác minh.

## Bảo vệ dữ liệu

.gitignore bỏ qua .env, .env.* trừ .env.example, .venv, outputs, submission và các ZIP báo cáo. Quy tắc ignore không bảo vệ file đã tracked từ trước; kiểm tra `git ls-files` và diff nếu khôi phục repository cũ. Mẫu báo cáo đã bỏ văn bản/ID/tác giả/URL/payload. Gói ZIP không chứa raw hay workbook cũ. Hai website WordPress đã nộp riêng, ngoài phạm vi repository và báo cáo NV18.


## Tr?ng th?i sau khi ng??i d?ng cho ph?p t?o m?i

?? x?c minh t?i kho?n k?t n?i TranMinhNhut-UTH. Ng??i d?ng ??ng ? t?o repository m?i n?u t?n ch?a d?ng. ?? kh?i t?o Git c?c b? branch main; ch?a x?c minh ??y ?? t?n tr?ng v? tr?nh duy?t y?u c?u ??ng nh?p v? Git Credential Manager kh?ng truy c?p kho Windows trong sandbox. Ch?a t?o remote, ch?a push. N?i dung thi?u .git ph?a tr?n l? l?ch s? ?i?u tra tr??c kh?i t?o, kh?ng ph?i tr?ng th?i hi?n t?i. ?? l?m tr?ng .env.example sau khi ph?t hi?n gi? tr? c? d?ng API key; c?n thu h?i/t?o l?i kh?a c? trong Google Cloud. Kh?ng ??a gi? tr? kh?a v?o commit.
