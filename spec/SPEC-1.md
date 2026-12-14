# Giai đoạn 1 · Tài khoản và hồ sơ đơn

- Đăng nhập bằng username và mật khẩu. Trang [Quản trị](SPEC-quan-tri.md) dành cho quản lý để cấp hoặc ngừng tài khoản nhân viên. Quyền xem và thao tác của nhân viên đi theo [vai trò và đơn được phân công](SPEC-phan-quyen.md). Quản lý phân công riêng Kinh doanh, Thiết kế và Chế tác. Kinh doanh tạo đơn và tự nhận làm đầu mối.
- Một đơn có một hoặc nhiều sản phẩm theo [đặc tả tiếp nhận](SPEC-danh-muc-va-tiep-nhan.md). Sản phẩm đầu vẫn là đầu mối của hồ sơ. Hồ sơ gồm tên khách, số điện thoại, tên sản phẩm, loại, chất liệu, thông số, ngày hẹn và ảnh tham khảo của sản phẩm đầu. Tên, điện thoại, sản phẩm, loại, chất liệu và ngày hẹn là bắt buộc. Mã đơn lấy từ khóa chính và hiển thị dạng XN-00001.
- Danh sách đơn có tìm theo mã, tên khách, tên sản phẩm hoặc điện thoại, lọc trạng thái và phân trang. Đơn chưa giao có ngày hẹn trước ngày hiện tại được đánh dấu trễ.
- Ảnh JPEG, PNG hoặc WebP tối đa 5 MB, kiểm tra nội dung ảnh, chỉ phục vụ qua đường dẫn yêu cầu đăng nhập. Trạng thái chỉnh thông tin thuộc quản lý và chỉ áp dụng khi đơn đang ở khâu thiết kế.
- Nghiệm thu quyền truy cập, tạo đơn, thông báo dữ liệu lỗi, tra cứu, phân công, ảnh và truy cập khi chưa đăng nhập.
