# Trạng thái GitHub NV18

Đã xác minh tài khoản TranMinhNhut-UTH và tên repository còn trống trước khi tạo mới theo quyền người dùng. Repository **Private**:
https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector

Branch main, remote origin cùng URL với đuôi .git. Commit đầu tiên 62a9c5c đã push; lịch sử Git ghi các commit tài liệu tiếp theo và HEAD hiện tại.

Đã rà soát 50 file source/test/fixture/cấu hình/tài liệu. .env.example được làm trống trước commit đầu tiên. Không đưa .env, venv, outputs, submission, dataset có tác giả, ZIP hoặc snapshot trình duyệt lên GitHub. sources/, videos.csv và hai script verify cũ giữ cục bộ ngoài commit.

Xem [kiểm tra bảo mật cuối](HKDN_SECURITY_REVIEW.md): khóa cục bộ khớp credential thật của project hkdn-nv18; chưa có bằng chứng thu hồi. Giữ Private đến khi xử lý khóa cũ. Không phát hiện credential thật hoặc PII tác giả trong lịch sử Git đã quét.

Trước khi tạo mới, workspace không có .git; ba repository tìm dưới C:/Code thuộc project khác. Không xác định được nguyên nhân thiếu metadata và không tuyên bố khôi phục lịch sử cũ. Hai website WordPress đã nộp riêng, ngoài phạm vi.
