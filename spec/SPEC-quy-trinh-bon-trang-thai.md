# Quy trình đơn hàng bốn trạng thái

| Trạng thái | Thao tác | Quyền |
| --- | --- | --- |
| Đang chờ | Tạo đơn | Kinh doanh, Quản trị |
| Đã nhận đơn | Nhận đơn | Người được phân công thiết kế và chế tác |
| Chờ giao hàng | Xác nhận đã làm xong | Người được phân công thiết kế và chế tác |
| Đã giao | Xác nhận đã giao | Kinh doanh phụ trách, Quản trị |

- Quản trị có thể chuyển thẳng hoặc lùi giữa bốn trạng thái. Hệ thống ghi lịch sử và cập nhật ngày giao khi chuyển vào hoặc ra khỏi trạng thái Đã giao. Các đơn đã hủy vẫn được lưu để tra cứu.
- Một người phụ trách thiết kế và chế tác. Người đó có thể xem tài liệu sản phẩm, tải mẫu và ghi công đoạn trong phạm vi đơn được giao. Tiền cọc, duyệt mẫu và quyết toán được ghi nhận độc lập với trạng thái.
- Tiền cọc tùy chọn. Khi có số tiền thu lúc tạo đơn, hệ thống ghi giao dịch cùng đơn, kể cả khi chưa có đủ đơn giá. Khi đã có tổng giá, số thu được kiểm tra theo tổng đó.
- Dữ liệu cũ chuyển Thiết kế thành Đang chờ, Chế tác và Kiểm tra thành Đã nhận đơn, Chờ bàn giao thành Chờ giao hàng. Ưu tiên người chế tác còn hoạt động khi đơn có hai người, rồi dùng người thiết kế còn hoạt động. Phân công thiết kế cũ và lịch sử được giữ để đối chiếu.
- Mỗi trạng thái có nhãn và màu dùng chung giữa danh sách, hồ sơ và trang tra cứu. Kiểm thử toàn bộ luồng, kiểm tra quyền và đối chiếu chuyển đổi dữ liệu trên MySQL.
