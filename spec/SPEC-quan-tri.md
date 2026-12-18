# Quản trị tài khoản nội bộ

`/quan-tri/` dùng giao diện Thời Trang Bespoke. Quản lý xem danh sách tài khoản, tìm theo họ tên hoặc tên đăng nhập, lọc hoạt động và tạo tài khoản nhân viên. Quản lý cập nhật tên hiển thị, cấp vai trò Kinh doanh, Thiết kế hoặc Chế tác, bật/tắt đăng nhập hoặc đặt lại mật khẩu. Khi đổi vai trò, các đơn đang phụ trách phải được chuyển giao trước.

Tài khoản quản lý hiển thị để tra cứu. Giao diện quản trị này chỉ cấp và chỉnh sửa tài khoản nhân viên. Tắt đăng nhập giữ liên kết với đơn hàng và lịch sử. Nhân viên và người chưa đăng nhập không thể truy cập dữ liệu quản trị.

Dùng xác thực hiện hành, biểu mẫu có CSRF, trình băm và kiểm tra mật khẩu sẵn có. Kiểm thử bằng Django với MySQL và kiểm tra màn hình tại đường dẫn hiện hành.
