# Tra cứu đơn và duyệt mẫu cho khách hàng

## Cấp quyền theo đơn

Quản lý hoặc Kinh doanh đang phụ trách đơn có thể tạo, thay hoặc thu hồi liên kết khách hàng từ hồ sơ đơn. Một đơn có một liên kết hiệu lực, tối đa 30 ngày. Liên kết có mã ngẫu nhiên 256 bit, mã gốc chỉ hiển thị khi cấp và MySQL chỉ lưu mã băm. Mã được chuyển qua phần fragment của liên kết và gửi bằng POST. Khách xác nhận bằng số điện thoại đã ghi trên đơn. Mã đơn hoặc số điện thoại riêng lẻ không cấp quyền.

Sau xác nhận, phiên trình duyệt chỉ mở đúng đơn được cấp quyền. Thay hoặc thu hồi liên kết, liên kết hết hạn đổi số điện thoại trên đơn và thao tác thoát đều chấm dứt quyền theo tương ứng. Quyền kiểm tra lại ở trang chi tiết, ảnh và phản hồi. Nhân viên không được cấp quyền vào khu vực khách bằng phiên nội bộ.

## Tiến độ và mẫu

Khách thấy tên, mã, chất liệu, ngày hẹn, trạng thái hiện tại, các bước xử lý và tối đa tám cập nhật công đoạn chế tác gần nhất có thời gian ghi nhận. Lịch sử nội bộ, thông tin nhân sự, ghi chú kỹ thuật và thông tin thu tiền thuộc trang nội bộ.

Kinh doanh hoặc Quản lý chọn gửi phiên bản hiện tại trong hồ sơ đơn. Trang khách hiển thị bản gần nhất đã được gửi, với ảnh riêng đã kiểm quyền. Các mẫu nháp chưa gửi không thể mở bằng URL. Khi có bản mới đang chuẩn bị, khách vẫn có thể xem mẫu đã gửi trước và chờ phiên bản mới.

## Duyệt hoặc yêu cầu sửa

Chỉ phiên bản mới nhất, đã gửi, còn chờ phản hồi và đang ở bước Thiết kế mới được duyệt hoặc yêu cầu sửa. Yêu cầu sửa cần lý do. Cả phản hồi nội bộ và phản hồi khách dùng cùng quy tắc chốt phiên bản. Lưu kết quả, thời gian và nguồn Khách hàng để nội bộ xem lại. Duyệt mẫu giữ nguyên điều kiện cần đủ cọc và phân công trước khi chế tác. Phản hồi được khóa theo đơn để tránh ghi trùng hoặc chọn nhầm mẫu khi phiên bản đổi.

## Nghiệm thu

1. MySQL kiểm tra người cấp quyền, số điện thoại, hết hạn, thay/thu hồi, và thử mở đơn khác bằng phiên hợp lệ.
2. MySQL kiểm tra mẫu nháp, ảnh đơn khác, ảnh đã gửi, duyệt, lý do sửa, mẫu cũ và phản hồi lặp.
3. Chrome kiểm tra luồng thực tế của nhân viên và khách với hai phiên riêng. Đối chiếu KH_BM3, KH_BM4, quy tắc bàn giao mẫu trong đồ án.

Đợt này chạy trên Django, MySQL, HTML, CSS và JavaScript. Tài khoản khách nhiều đơn, OTP, thanh toán, bảo hành, xem CAD/3D và thông báo tự động thuộc các đợt mở rộng.
