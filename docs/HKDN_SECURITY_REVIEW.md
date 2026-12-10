# Kiểm tra bảo mật cuối — NV18

Ngày kiểm tra: 10/12/2026 (Asia/Saigon).
Repository: https://github.com/TranMinhNhut-UTH/HKDN-NV18-YouTube-Comment-Collector

## Phạm vi và kết quả

Đã fetch remote và tags: chỉ có branch main, không có tag hoặc pull ref. Đã quét 2 commit trước báo cáo, 53 blob lịch sử, 50 file tracked và source cục bộ trong collector/tests/tools/sources. Không gọi YouTube API, không thu thập dữ liệu và không sửa chức năng.

Đã dò Google API key, GitHub token, OAuth secret, AWS access key, Slack token, JWT, private key, bearer token, URL chứa credential, email, literal tác giả/kênh và permalink/ID comment. Không phát hiện credential thật hoặc nhận dạng tác giả bình luận trong các blob Git. Bốn phát hiện ban đầu là khuôn URL f-string trong api.py, URL dùng ID x/video abcdefghijk trong hai test và SAMPLE author trong fixture tự tạo.

.env không tracked và được gitignore. .env.example chỉ chứa YOUTUBE_API_KEY= trống từ commit đầu tiên. Không có outputs/, submission/, .venv/ hoặc .env trong lịch sử đã kiểm tra. Dữ liệu thật có tác giả giữ cục bộ; schema xử lý author/ID/URL trong source không phải dữ liệu tác giả thật.

## Xác minh khóa

Định dạng AIza không tự chứng minh khóa thật. Đã mở Google Cloud Console đúng project **hkdn-nv18** (HKDN-NV18), thấy khóa **HKDN-NV18-YouTube-Collector**, tạo **11/10/2026**, giới hạn **YouTube Data API v3**. SHA-256 của khóa trên Console khớp hoàn toàn với khóa trong .env cục bộ. Không ghi giá trị khóa vào báo cáo/Git, không gọi API để thử hiệu lực. Đã xác minh khóa cục bộ là credential thật do Cloud quản lý, chưa kết luận còn hoạt động.

Giá trị cũ trong .env.example đã được thay trước git init; không còn bản cũ trong lịch sử để đối chiếu độc lập. Chưa đủ căn cứ kết luận giá trị cũ chỉ là mẫu, cũng chưa chứng minh chắc chắn nó trùng khóa cục bộ. Với khả năng lộ trước đây, nên xử lý khóa liên quan như có nguy cơ lộ. Chưa có bằng chứng đã thu hồi hoặc xoay khóa; repository giữ PRIVATE. Không tự xóa/thu hồi khóa hoặc chạm project khác.

## Người dùng xử lý đúng khóa

1. Mở https://console.cloud.google.com/apis/credentials?project=hkdn-nv18 và kiểm tra ID project hkdn-nv18 trước thao tác.
2. Chọn API key HKDN-NV18-YouTube-Collector, đối chiếu ngày tạo 11/10/2026 và giới hạn YouTube Data API v3. Nếu cần, so sánh giá trị với .env ngay trên máy; không gửi/chụp/commit khóa.
3. Nếu còn cần chạy live, tạo khóa thay thế trong đúng project, giới hạn API, cập nhật .env cục bộ rồi thu hồi khóa cũ đã đối chiếu. Nếu không cần live, có thể thu hồi khóa cũ sau khi xác nhận không có ứng dụng khác dùng chung. Không xóa khóa project khác hoặc chỉ dựa vào tên gần giống. Không cần chạy thu thập dữ liệu cho bước này.
4. Xác nhận khóa cũ đã thu hồi hoặc cung cấp căn cứ giá trị cũ là mẫu. Không gửi khóa mới. Sau xác nhận mới tiếp tục chuyển Public theo quyền đã cấp.

## Điều kiện xuất bản

Git hiện không phát hiện bí mật, nhưng vấn đề khóa cũ chưa giải quyết. Chưa chuyển Public, chưa thể xác minh truy cập công khai ẩn danh. Đã xác minh nhãn Private và README render đúng tiêu đề trên trang GitHub đăng nhập. Quét mẫu và rà soát thủ công không bảo đảm tuyệt đối mọi loại bí mật/PII; kết luận chỉ áp dụng file/ref quan sát được. Snapshot trình duyệt .playwright-mcp/ được ignore, không xuất bản.

## Cập nhật cuối theo quyền chuyển Public của người dùng

Trạng thái mới nhất: **PUBLIC**, thay thế yêu cầu giữ Private trong các phần đánh giá trước ở trên. Người dùng cho phép công khai khi khóa chưa từng nằm trong GitHub, không bắt buộc thu hồi ngay nếu khóa chỉ ở cục bộ.

Đã fetch và kiểm kê toàn bộ ref remote: HEAD và main, không có tag/pull ref. Đã quét lại 4 commit, 59 blob, 4 commit object, 12 tree object (75 object tổng cộng), bao gồm mọi object cục bộ và 51 file tracked. Đối chiếu chính xác giá trị khóa hiện có trong .env không có kết quả trong bất kỳ object/file tracked nào. Không phát hiện mẫu credential thật hoặc ID tác giả thật khác. .env chưa có trong bất kỳ commit nào; .env.example trống từ commit đầu tiên; không có dữ liệu outputs/submission/venv/snapshot trong lịch sử.

Repository này được tạo mới và mọi thao tác commit/push đã được quan sát; không có thao tác rewrite lịch sử. Với lịch sử hiện có và chuỗi tạo/push đã quan sát, không có bằng chứng khóa đã được đưa lên GitHub. Giá trị cũ của .env.example không được lưu riêng nên không thể so sánh độc lập với .env; tuy nhiên bộ quét không thấy bất kỳ chuỗi dạng Google API key nào trong toàn bộ Git object.

Đã chuyển repository Public theo điều kiện người dùng vừa cấp. Không thu hồi/xóa hoặc thay đổi khóa cục bộ, không sửa chức năng. Khóa thật vẫn cần được bảo vệ cục bộ; không coi việc làm Public là xác nhận khóa đã bị thu hồi. Các kết luận điều kiện Private trước đây là lịch sử kiểm tra trước khi người dùng điều chỉnh quyền.
