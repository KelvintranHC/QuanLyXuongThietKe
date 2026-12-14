# Đặc tả kỹ thuật và nghiệm thu

- Python 3.12, Django 5.2, MySQL 8.4/InnoDB bằng mysqlclient. Django Templates, CSS và JavaScript. Giao diện nội bộ trên màn hình máy tính và điện thoại.
- Cấu trúc gồm cấu hình trong config, nghiệp vụ/tests/migrations trong workshop, mẫu HTML trong templates, tài nguyên trong static. Tên nghiệp vụ và mã nguồn dùng tên rõ nghĩa; giao diện và tài liệu dùng tiếng Việt.
- Django Forms xác thực dữ liệu. Các thao tác thay đổi dùng POST có CSRF, kiểm tra quyền ở máy chủ và khóa hàng của đơn trong giao dịch trước khi ghi nhận dữ liệu liên quan. Mật khẩu dùng Django Auth. Khóa bí mật và kết nối MySQL đọc từ môi trường. Tiền lưu số nguyên đồng.
- Trang danh sách ưu tiên tìm kiếm, trạng thái, người phụ trách và hạn giao. Trang hồ sơ ưu tiên thao tác theo bước, ảnh mẫu hiện hành, dư nợ và lịch sử; trạng thái rỗng và lỗi có lý do rõ.
- Chạy kiểm tra sau mỗi phần bằng python manage.py check, python manage.py makemigrations --check --dry-run và python manage.py test --noinput. Nghiệm thu trình duyệt với hai kích thước màn hình và dữ liệu demo. Khởi chạy bằng python manage.py runserver 127.0.0.1:8000.
- Môi trường demo cơ sở dữ liệu riêng và dữ liệu hư cấu. Cấu hình, dữ liệu chạy cục bộ và ảnh do người dùng tải thuộc môi trường chạy. Trình quản trị chỉ dùng cho tài khoản nội bộ.
