# Danh bạ Linh mục – TGP Sài Gòn v1.6

Ứng dụng cá nhân, không phải ứng dụng chính thức của Tổng Giáo phận. Bản tĩnh PWA; không cần máy chủ riêng, không dùng AI API. Phiên bản đầu được kiểm kê 17/12/2026.

## Dữ liệu
- ID và tên giữ nguyên từ danh bạ chính thức.
- Hồ sơ chi tiết: năm/ngày sinh, năm/ngày thụ phong, nhiệm sở, lịch sử mục vụ, ngày qua đời chỉ khi nguồn công bố rõ ràng.
- Giáo hạt và cơ sở mục vụ: danh sách tổng hợp và danh sách chi tiết có thể khác nhau; không sửa số liệu nguồn.
- Văn thư bổ nhiệm 2024–2026: chỉ nối tự động khi tên chuẩn hóa khớp duy nhất. Tên trùng/gần giống không tự gộp. Nhiệm sở mới trong văn thư không ghi đè nguồn danh bạ; khác biệt được cảnh báo.
- Ảnh có nguồn được lưu độc lập trong kho ảnh riêng của ứng dụng; không thay thế ảnh thiếu bằng ảnh suy đoán.
- Không thu thập số điện thoại riêng, email riêng hoặc thông tin sức khỏe.

## Sử dụng
Mở Site riêng tư, tra cứu, lưu hồ sơ và bổ sung thông tin riêng. Dữ liệu cá nhân lưu trên trình duyệt thiết bị; xuất bản sao lưu JSON để chuyển thiết bị. CSV xuất bản dữ liệu đã kiểm kê. Sau lần mở có mạng và Service Worker cache thành công, dữ liệu văn bản có thể dùng offline.
Trên Chrome Android, chọn menu > Thêm vào màn hình chính/Cài đặt ứng dụng nếu được hỗ trợ.

## SMART SYNC
Các công cụ Python là nguồn dữ liệu, không chạy trong trình duyệt:
- collect.py: phân trang, đọc chi tiết, cache, giới hạn tần suất; dừng khi nguồn từ chối.
- collect_parish.py: đọc bảng chi tiết từng giáo hạt.
- extra_fetch.sh: lấy văn thư chính thức đã xác định.
- finalize.py: chuẩn hóa UTF-8, tách sự kiện, đối chiếu, xuất SQLite/JSON.
- smart_sync.py: chạy trong thư mục staging riêng, so sánh với snapshot hiện tại, xuất danh sách thay đổi; không tự xóa hồ sơ hoặc tự phát hành.

Cần Python 3 và lxml, curl. Không chạy đồng bộ nếu website không cho phép truy cập tự động. Bản di chuyển chưa có lịch chạy nền mới. Giữ Site đang hoạt động cho đến khi máy chủ mới có lưu trữ bền vững và được kiểm thử. Không đưa ảnh hoặc dữ liệu riêng tư lên kho công khai.

## Cấu trúc
`dist/` chứa PWA. `directory.sqlite` chứa cơ sở dữ liệu quan hệ gốc; dữ liệu phát hành nằm ở `public/data.json` và `public/extra.json`.

## SMART SYNC 1.0
Worker + R2 lưu bản dữ liệu và nhật ký nguyên tử. Nguồn chính thức được kiểm tra từng kỳ: thông báo, 4 trang danh bạ, 12 hồ sơ chi tiết. Trường còn trống đã xác minh và ảnh mới theo đúng ID/tên có thể bổ sung tự động. Không xóa hồ sơ, không tự kết luận tử vong hoặc thay đổi bổ nhiệm. Chuyển thay đổi mâu thuẫn vào hàng chờ, giữ nguồn để đối chiếu. Dữ liệu cá nhân trên trình duyệt không bị ghi đè. Build: python build-worker.py (public/ là dữ liệu tĩnh gốc).

Xem MIGRATION.md để biết hướng dẫn di chuyển, kiểm thử và phạm vi sao lưu.
