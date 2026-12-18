# Danh mục sản phẩm và tiếp nhận đơn

Đối chiếu qua các trang hiển thị của demo: danh sách đơn, biểu mẫu tạo đơn trống, danh sách loại và danh sách hình. Dùng cấu trúc thông tin tương ứng trong giao diện Thời Trang Bespoke. Dữ liệu mẫu lấy từ bộ demo cục bộ.

## Danh mục

- Nhóm menu Quản lý loại sản phẩm có hai màn. Loại sản phẩm có tên, trạng thái sử dụng và mô tả. Hình ảnh có tên, ảnh xem trước, loại liên kết nếu có, mô tả và trạng thái sử dụng. Cả hai có tìm kiếm và phân trang.
- Quản lý thêm và sửa loại, lưu trữ mục không dùng bằng trạng thái ngừng sử dụng. Kinh doanh có thể tra cứu hình và chọn ảnh còn hoạt động khi tạo đơn. Các ảnh do xưởng tải lên chỉ phục vụ qua đường dẫn yêu cầu quyền.
- Khởi tạo các loại trang sức sẵn có từ dữ liệu Thời Trang Bespoke. Trạng thái ngừng sử dụng loại hoặc ảnh vẫn giữ liên kết đọc ở đơn cũ.

## Tạo đơn và danh sách

| Nhóm | Trường trên Thời Trang Bespoke |
| --- | --- |
| Tiếp nhận | Cần chú ý, bán tại cửa hàng/online, tên khách, số điện thoại, địa chỉ, ngày nhận và ngày hẹn giao |
| Sản phẩm | Tên, loại, số lượng, đơn giá, chất liệu, màu sắc, khắc tên, ảnh tải lên hoặc ảnh có sẵn, chú thích và ảnh mô tả riêng |
| Giao nhận và thu tiền | Mã vận đơn, tổng giá sản phẩm, tiền đã nhận, hình thức thu tiền, hình thức dự kiến cho khoản còn lại |
| Danh sách | Mã đơn, tên khách, số điện thoại, ngày nhận/giao, trạng thái, tên sản phẩm, số lượng, chất liệu/màu, ảnh, ghi chú và khắc tên. Lọc theo loại/trạng thái, tìm theo mã, sắp xếp mã và ngày |

Một đơn có một hoặc nhiều sản phẩm. Sản phẩm đầu là đầu mối tương thích với luồng duyệt mẫu hiện tại. Các sản phẩm sau thuộc cùng đơn và dùng chung luồng chế tác hiện có. Đơn cũ vẫn đọc được theo dữ liệu sẵn có. Ngày nhận mặc định hôm nay cho đơn mới, số lượng mặc định một. Địa chỉ, màu, ảnh, khắc tên và ghi chú chỉ cần khi nghiệp vụ yêu cầu.

Giá đơn từ biểu mẫu bằng tổng số lượng nhân đơn giá từng sản phẩm nếu đã nhập đủ giá. Tiền nhận lúc tạo phải có đủ giá và phương thức, không vượt tổng, ghi vào giao dịch cọc hiện có. Khi chưa nhập đủ giá, Kinh doanh dùng bước báo giá hiện hành. Dữ liệu giá trong đơn đã báo giá không sửa trực tiếp ở biểu mẫu hồ sơ. Chỉ Quản lý hủy được đơn đang thiết kế và chưa thu tiền. Đơn hủy giữ hồ sơ, ra khỏi hàng chờ và danh sách trễ.

## Kiểm thử

1. Danh mục trên MySQL, phân quyền, ảnh hợp lệ và dữ liệu danh mục cũ.
2. Tạo nhiều sản phẩm, tổng tiền, tiền cọc, bộ lọc, sắp xếp, truy cập ảnh và hủy đơn chưa thu.
3. Đối chiếu từng trường đã quan sát và kiểm tra lại các tính năng hiện có trên MySQL.

## Bố cục danh sách đơn hàng

- Mỗi đơn chiếm một dòng trên máy tính và một thẻ trên màn hình hẹp. Gộp số điện thoại vào khách hàng và ngày nhận vào mục lịch giao. Mỗi đơn hiển thị sản phẩm đầu tiên và số sản phẩm bổ sung.
- Mục mở rộng của từng đơn giữ danh sách sản phẩm, hình ảnh, số lượng, chất liệu, màu, ghi chú và khắc tên. Đơn trễ hẹn và đơn cần chú ý có nhãn riêng. Cột còn phải thu chỉ hiện khi lọc công nợ.
- Khu tìm kiếm, lọc, sắp xếp và phân trang giữ dữ liệu đang chọn. Kiểm tra mở chi tiết, lọc theo loại, trạng thái và kỳ tiếp nhận ở PC và mobile.

## Bố cục chi tiết đơn

- Đầu trang cho biết mã, tên, trạng thái, ngày nhận và hạn giao. Nhãn trễ hẹn và cần chú ý nổi bật. Tiến trình và thao tác theo giai đoạn nằm ngay bên dưới.
- Mọi sản phẩm của đơn hiển thị cùng cấu trúc, có số lượng, chất liệu, yêu cầu và ảnh theo quyền hiện tại. Hồ sơ khách, thanh toán, phân công, phiên bản thiết kế và lịch sử có khu riêng.
- Trên máy tính, cột trái hiển thị liên tục sản phẩm, thiết kế, thanh toán, khách hàng và phân công; cột phải dành cho lịch sử. Trên màn hình hẹp, lịch sử nằm bên dưới nội dung chính. Quyền xem và thao tác theo vai trò áp dụng cho từng mục.

## Sản phẩm và hóa đơn PDF

- Mọi dòng sản phẩm hiển thị trực tiếp tên, loại, số lượng, chất liệu, màu, nội dung khắc, yêu cầu và ảnh hiện có. Đơn giá, thành tiền dòng và nút PDF chỉ hiện cho người có quyền kinh doanh của đơn.
- PDF mở trực tiếp để xem, lưu hoặc in. Một PDF chứa mọi sản phẩm trong đơn, khách hàng, lịch nhận/giao, đơn giá nếu đã nhập, báo giá hoặc tổng đã chốt, tiền đã nhận và số còn lại khi có căn cứ. Đây là phiếu nội bộ. PDF dùng phạm vi quyền của hồ sơ đơn.
