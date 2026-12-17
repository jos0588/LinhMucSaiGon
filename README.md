# LINH MỤC ĐOÀN v1.7
Danh bạ tham khảo cá nhân từ nguồn chính thức Tổng Giáo phận Sài Gòn, không phải ứng dụng chính thức. SMART PAGES 1.0 / MANUAL SYNC 1.0.

- Public GitHub Pages; ảnh chân dung nguồn được lưu độc lập với website TGP.
- Dữ liệu hiện hành: public/data.json, public/extra.json. Snapshot gốc v1.6 và SQLite được giữ để đối chiếu.
- Tìm kiếm, ngày kỷ niệm, tưởng nhớ, yêu thích, ghi chú và sao lưu cá nhân. Yêu thích/ghi chú chỉ lưu cục bộ, không gửi GitHub.
- Mỗi lần cần cập nhật, vào Dữ liệu & Cài đặt > SYNC > Run workflow (nhánh main, chọn sync). Workflow kiểm tra danh bạ toàn bộ, thông báo, 12 hồ sơ chi tiết luân phiên và ảnh mới/thay đổi. Trường mâu thuẫn cần kiểm chứng; không tự xóa hồ sơ. Nguồn lỗi thì không phát hành dữ liệu mới. Không có lịch đồng bộ định kỳ.
- Thay đổi giao diện qua main tự phát hành. Không Render, không token trình duyệt.
- npm test: kiểm thử hồi quy bản gốc; npm run build: tạo _site và kiểm tra ảnh.
- Website cũ để nguyên; chuyển yêu thích/ghi chú từ bản cũ bằng Sao lưu cá nhân và Nhập bản sao lưu.
