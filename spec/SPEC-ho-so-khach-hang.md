# Hồ sơ khách hàng nội bộ

## Mục tiêu

Quản trị và Kinh doanh mở mục Khách hàng để tìm theo tên hoặc số điện thoại, xem thông tin liên hệ, các đơn đã đặt, sản phẩm và số lượng trong từng đơn, trạng thái giao hàng và số tiền đã thanh toán.

## Dữ liệu và quyền xem

- Dùng số điện thoại chuẩn hóa để nhóm đơn cũ và mới. Số trong nước, dạng +84 và 0084 tương đương theo quy tắc tra cứu hiện hành. Hồ sơ liên hệ lấy từ đơn được tạo gần nhất trong phạm vi xem. Đơn cũ thiếu số điện thoại hợp lệ có hồ sơ riêng.
- Quản trị xem toàn bộ đơn. Kinh doanh xem hồ sơ, sản phẩm và số tiền thuộc các đơn được giao cho mình. Thiết kế và chế tác, tài khoản khách và người chưa đăng nhập không truy cập được.
- Đã chi bao gồm tiền cọc và các khoản thanh toán đã ghi nhận của đơn chưa bị hủy. Còn phải thu tính phần dương của tổng tiền đã chốt trừ tiền đã nhận. Đơn chưa chốt giá không cộng khoản còn phải thu. Vẫn hiển thị đơn hủy trong lịch sử với trạng thái tương ứng.
- Hồ sơ được tổng hợp từ thông tin lưu trên đơn. Nhân viên cập nhật thông tin trên đơn bằng quyền chỉnh sửa hiện có.

## Giao diện

- Danh sách khách hàng có tìm kiếm, phân trang, đơn gần nhất, số đơn và số tiền đã chi.
- Hồ sơ có thông tin liên hệ, tổng quan chi tiêu và lịch sử sản phẩm theo đơn có phân trang. Mã đơn mở popup chi tiết. Từ thông tin khách hàng trên đơn có thể mở hồ sơ.
- Menu Quản trị theo thứ tự Tổng quan, Đơn hàng, Khách hàng, Sản phẩm, Tra cứu đơn hàng, Quản trị và Nhật ký hoạt động. Menu nhân viên bắt đầu bằng Việc của tôi rồi hiện các mục tương ứng với quyền. Trên mobile thanh menu cuộn ngang.

## Triển khai và nghiệm thu

Django và MySQL tổng hợp dữ liệu đơn và thanh toán. Giao diện dùng template HTML, CSS hiện có và dùng lại popup đơn hàng. Kiểm tra nhóm số điện thoại, tìm theo tên cũ, đơn nhiều sản phẩm, các khoản cọc và thanh toán, đơn hủy, đơn chưa chốt giá, cách ly dữ liệu theo quyền và giao diện desktop/mobile.

```sh
.venv/bin/python manage.py test workshop.tests.test_customer_directory --noinput
.venv/bin/python manage.py test --noinput
```
