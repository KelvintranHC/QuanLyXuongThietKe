# Đối chiếu các màn đã quan sát

Kiểm tra giao diện và biểu mẫu trống của hệ thống tham chiếu qua trình duyệt. Chỉ mở trang hoặc mở nhóm điều hướng. Toàn bộ nhập liệu, lưu thử và migration dưới đây thực hiện trên Thời Trang Bespoke cục bộ.

| Màn tham chiếu | Đã đối chiếu ở Thời Trang Bespoke |
| --- | --- |
| Danh sách loại sản phẩm | Tên, trạng thái, thông tin, tìm kiếm, phân trang, thêm và sửa cho Quản lý. |
| Danh sách hình ảnh | Tên sản phẩm, hình, thông tin, loại liên kết, trạng thái, tìm kiếm và xem ảnh. Quản lý thêm hoặc sửa ảnh. |
| Danh sách đơn | Mã, tên khách, điện thoại, ngày nhận, ngày giao, trạng thái, tên sản phẩm, số lượng, chất liệu và màu, hình, ghi chú và khắc tên. Lọc theo loại và trạng thái, tìm theo mã hoặc nội dung, sắp xếp mã và hai ngày. Đơn nhiều sản phẩm có một hàng cho mỗi sản phẩm. |
| Tạo đơn · Tiếp nhận | Cần chú ý, kênh bán, khách, điện thoại, địa chỉ, ngày nhận và hẹn giao. |
| Tạo đơn · Sản phẩm | Tên, loại, số lượng, giá, chất liệu và màu, khắc tên, ảnh tải hoặc chọn từ danh mục, ghi chú và ảnh mô tả. Thêm hoặc bỏ dòng bổ sung trước khi lưu. |
| Tạo đơn · Giao nhận và tiền | Mã vận đơn, tổng giá, khoản đã nhận, phương thức nhận, phương thức dự kiến cho số còn lại. Cọc được ghi vào giao dịch của đơn. |

Tên trường và giao diện dùng bố cục riêng của Thời Trang Bespoke. Địa chỉ là tùy chọn để tiếp nhận đơn nhận tại xưởng. Việc duyệt mẫu, chế tác, quyết toán và bàn giao vẫn ở cấp đơn. Chỉnh lại các dòng bổ sung sau khi lưu thuộc đợt sau.

## Xác minh

- 43 kiểm thử Django đạt trên MySQL. Kiểm tra hệ thống đạt và không còn migration chưa ghi nhận.
- Dữ liệu có trước nâng cấp được chuyển loại và ngày nhận từ thông tin sẵn có. Đơn XN-00010 vẫn đã giao và có số còn phải thu bằng 0.
- Trình duyệt đã tạo đơn XN-00016 cục bộ gồm hai dòng, chọn ảnh từ danh mục, thấy tổng 250.000 ₫ và sau khi ghi nhận chuyển khoản 80.000 ₫ thấy phần còn lại dự kiến 170.000 ₫. Danh sách tìm được đơn bằng tên của dòng thứ hai và lọc theo loại của dòng đó.
