# Tra cứu bằng mã đơn và số điện thoại

- Khách mở `/tra-cuu/`, nhập mã đơn và số điện thoại đã dùng khi đặt. Hệ thống kiểm tra cặp thông tin và giới hạn lượt thử. Mã có thể nhập dưới dạng `XN-00018` hoặc `18`.
- Kết quả chỉ hiển thị đơn đã xác thực trong phiên hiện tại, gồm mã đơn, trạng thái, tiến độ bốn bước, tên và số lượng sản phẩm, ngày tiếp nhận, ngày hẹn và ngày giao nếu có. Thông tin thanh toán, thông tin liên hệ, tệp thiết kế và ghi chú nội bộ không có trên trang kết quả.
- Phiên tra cứu kết thúc sau 15 phút, khi khách chọn Đơn khác hoặc khi số điện thoại của đơn thay đổi. Nhập sai hiện cùng một thông báo cho mọi cặp thông tin không khớp.
- Quản lý và Kinh doanh được giao đơn lấy đường dẫn chung và mã đơn trong màn Liên kết tra cứu. Liên kết riêng để chia sẻ mẫu và lấy phản hồi tiếp tục áp dụng quyền của luồng hiện có.
- Nhân viên lấy đường dẫn chung từ mục **Tra cứu đơn hàng** trên menu nội bộ. PDF của từng đơn có đường dẫn bấm được, mã đơn và hướng dẫn dùng số điện thoại đặt hàng. Đường dẫn lấy theo địa chỉ đang phục vụ ứng dụng.
