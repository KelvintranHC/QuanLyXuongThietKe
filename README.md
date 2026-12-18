# Thời Trang Bespoke

Ứng dụng nội bộ theo dõi đơn trang sức theo yêu cầu, từ hồ sơ khách và báo giá đến duyệt mẫu, chế tác, kiểm tra, quyết toán và bàn giao.

## Chạy trên máy đã chuẩn bị môi trường

Mở Terminal tại thư mục dự án và chạy:

```bash
./scripts/chay-demo.sh
```

Mở [http://127.0.0.1:8000](http://127.0.0.1:8000). Dừng máy chủ web bằng Ctrl+C trong Terminal. Script tự kiểm tra và khởi động MySQL riêng của dự án khi cần.

| Quyền | Tên đăng nhập | Mật khẩu demo |
| --- | --- | --- |
| Quản lý | `quanly-demo` | `Net-demo-2026!` |
| Kinh doanh | `nhanvien-demo` | `Net-demo-2026!` |
| Thiết kế và chế tác | `chetac-demo` | `Net-demo-2026!` |

Tài khoản và dữ liệu trên chỉ dùng cho bản demo cục bộ. Trang [Quản trị](http://127.0.0.1:8000/quan-tri/) cho phép quản lý cấp vai trò, sửa, khóa và đặt lại mật khẩu cho tài khoản nhân viên. Mỗi nhân viên xem [Việc của tôi](http://127.0.0.1:8000/viec-cua-toi/) sau khi đăng nhập. Lệnh nạp dữ liệu mẫu có thể chạy nhiều lần. Lệnh bỏ qua các hồ sơ mẫu đã tồn tại.

## Nhật ký hoạt động

Quản trị mở **Nhật ký hoạt động** ở menu để xem đăng nhập, đăng xuất, xuất hóa đơn PDF và các thay đổi từ ứng dụng. Có thể tìm theo tên đăng nhập hoặc mã đơn, lọc theo thao tác và khoảng ngày, rồi mở chi tiết để đối chiếu giá trị trước và sau. Nhật ký bắt đầu ghi từ lúc triển khai tính năng.

## Tổng quan của chủ xưởng

Đăng nhập với vai trò Quản lý, chọn [Tổng quan](http://127.0.0.1:8000/tong-quan/) để xem đơn theo trạng thái, đơn trễ hẹn, tiền thực nhận và công nợ. Chọn một trạng thái, **Xem tất cả** ở khối trễ hẹn hoặc **Xem các đơn** ở khối còn phải thu để đối chiếu từng đơn. Công nợ được tính từ tổng tiền cuối đã chốt. Xem [đặc tả tổng quan](spec/SPEC-tong-quan.md).

## Danh mục và tạo đơn

Mở **Quản lý loại sản phẩm** để xem [loại sản phẩm](http://127.0.0.1:8000/danh-muc/loai/) và [thư viện hình](http://127.0.0.1:8000/danh-muc/hinh/). Quản lý cấp hoặc ngừng dùng mục danh mục. Kinh doanh có thể chọn hình có sẵn hoặc tải ảnh của khách khi lập đơn.

Trang [Tạo đơn](http://127.0.0.1:8000/don-hang/tao/) chia thông tin tiếp nhận, sản phẩm, giao nhận và thanh toán. Bấm **Thêm sản phẩm** nếu khách đặt nhiều món. Khi đủ đơn giá, hệ thống tính tổng giá. Nếu đã nhận cọc, nhập số tiền và hình thức thu để lưu giao dịch ngay khi tạo đơn. Danh sách đơn lọc theo loại và trạng thái, có thể tìm riêng theo mã hoặc sắp theo ngày nhận và ngày giao.

## Tra cứu và duyệt mẫu cho khách

Khách có thể mở [trang tra cứu đơn hàng](http://127.0.0.1:8000/tra-cuu/) và nhập mã đơn cùng số điện thoại đặt hàng để xem trạng thái, sản phẩm và ngày hẹn giao. Quản lý hoặc Kinh doanh phụ trách lấy đường dẫn trong mục **Liên kết tra cứu** của hồ sơ đơn.

1. Dùng tài khoản Quản lý hoặc Kinh doanh được giao để mở hồ sơ đơn. Chọn **Liên kết tra cứu**, **Tạo liên kết** và sao chép để gửi riêng.
2. Nhân viên Thiết kế tải ảnh phiên bản mới nhất. Quản lý hoặc Kinh doanh chọn **Gửi mẫu cho khách** để ảnh xuất hiện trên trang tra cứu.
3. Mở liên kết trong cửa sổ ẩn danh và nhập số điện thoại đã ghi trên đơn. Khách xem được tiến độ, phiên bản đã gửi, chọn **Duyệt mẫu** hoặc ghi lý do và chọn **Yêu cầu sửa**.
4. Phản hồi xuất hiện trong hồ sơ nội bộ. **Cấp liên kết mới** và **Thu hồi liên kết** vô hiệu quyền truy cập từ liên kết trước. Liên kết hết hạn sau 30 ngày.

Ở bản chạy cục bộ, kiểm tra bằng cùng máy đang mở URL 127.0.0.1. Xem [đặc tả tra cứu](spec/SPEC-khach-hang.md).

## Kịch bản trình bày

1. Đăng nhập **Quản lý**, tạo đơn và chọn Kinh doanh cùng một người phụ trách thiết kế và chế tác. Tiền cọc là tùy chọn.
2. Người phụ trách mở **Việc của tôi**, chọn **Nhận đơn**. Có thể tải ảnh mẫu và ghi tiến độ khi cần.
3. Sau khi hoàn thành, người phụ trách chọn **Đã làm xong** để chuyển đơn sang **Chờ giao hàng**.
4. Sau khi giao cho khách, **Kinh doanh** phụ trách hoặc **Quản lý** chọn **Xác nhận đã giao**. Có thể ghi nhận thanh toán riêng sau khi giao.
5. Để sửa nhầm, **Quản lý** mở đơn và chọn **Cập nhật trạng thái**. Hệ thống lưu lịch sử thay đổi.

Xem [đặc tả quy trình bốn trạng thái](spec/SPEC-quy-trinh-bon-trang-thai.md).

## Cài trên máy khác

Cần Python 3.12, MySQL Community Server 8.4, công cụ build Python và thư viện client MySQL. Trên macOS với Homebrew có thể dùng `brew install pkg-config mysql-client` và đặt `PKG_CONFIG_PATH="$(brew --prefix mysql-client)/lib/pkgconfig"` trước khi cài trình kết nối. Khởi động MySQL trước khi chạy Django.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Trong MySQL, dùng tài khoản quản trị để tạo cơ sở dữ liệu và người dùng riêng. Thay mật khẩu ví dụ bằng mật khẩu của bạn:

```sql
CREATE DATABASE xuong_net CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'xuong_net'@'127.0.0.1' IDENTIFIED BY '<mật-khẩu-riêng>';
GRANT ALL ON xuong_net.* TO 'xuong_net'@'127.0.0.1';
GRANT ALL ON test_xuong_net.* TO 'xuong_net'@'127.0.0.1';
```

Điền `XUONG_SECRET_KEY`, `XUONG_DB_PASSWORD` và thông số kết nối vào `.env`. Có thể tạo khóa riêng bằng `.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))'`. Chạy `./scripts/chay-demo.sh`.

Môi trường đã chuẩn bị trên máy hiện tại dùng MySQL tại `127.0.0.1:33317` và cấu hình trong `.local/runtime.env`. Bản cài MySQL riêng, dữ liệu, thông số kết nối và ảnh tải lên nằm trong các thư mục chạy cục bộ được bỏ qua khi quản lý mã nguồn.

## Kiểm thử

Trên máy hiện tại, nạp cấu hình bằng `source .local/runtime.env` trong khi bật `set -a`, rồi tắt bằng `set +a`. Với máy mới, dùng `.env` tương tự.

```bash
set -a
source .local/runtime.env
set +a
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test --noinput
```

Django tạo cơ sở dữ liệu kiểm thử `test_xuong_net` riêng. Xem [đặc tả](spec/capability-map.md) và [thứ tự triển khai](tasks/plan.md).

## Chạy qua Cloudflare Tunnel

Dùng một máy chạy Django và MySQL liên tục. Chuẩn bị MySQL của môi trường triển khai, thư mục `media/` lưu lâu dài và khóa `XUONG_SECRET_KEY` riêng. Không nạp tài khoản demo với môi trường truy cập qua Internet. Nếu chuyển dữ liệu hiện có, sao lưu MySQL và `media/` trước khi chuyển.

1. Cài `requirements-deploy.txt` vào môi trường Python của dự án. Nạp các biến MySQL và khóa Django theo phần cấu hình ở trên.
2. Đặt `XUONG_PUBLIC_HOST` bằng tên miền dành cho ứng dụng, chẳng hạn `xuongnet.example.com`. Dùng `DJANGO_SETTINGS_MODULE=config.tunnel_settings`.
3. Chạy kiểm tra, migration và thu thập tệp tĩnh.

   ```bash
   .venv/bin/python manage.py check --deploy --fail-level ERROR
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py collectstatic --noinput
   ```

   Cấu hình HSTS áp dụng cho hostname của ứng dụng trong một giờ. Django có thể báo W005 và W021 vì cấu hình này không áp dụng HSTS cho các subdomain con hay đăng ký preload.

4. Chạy Gunicorn và `cloudflared` dưới trình quản lý dịch vụ của máy chủ. Dùng địa chỉ loopback để origin chỉ nhận kết nối từ cùng máy.

   ```bash
   .venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8010
   ```

5. Trong Cloudflare Tunnel, đặt hostname khớp với `XUONG_PUBLIC_HOST` và route dịch vụ về `http://127.0.0.1:8010`. Giữ MySQL trong mạng riêng. Kiểm tra HTTPS, đăng nhập, tệp tĩnh và các đường dẫn đơn/PDF theo phân quyền.

Tài liệu [Cloudflare Tunnel](https://developers.cloudflare.com/tunnel/get-started/) và [Django deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).

Trên máy Linux có Docker, có thể dựng image bằng `docker build -t xuong-net .`. Khi chạy, dùng `--network host` để Gunicorn lắng nghe trên loopback của VPS và kết nối tới MySQL cùng máy. Truyền môi trường bằng tệp ngoài repo qua `--env-file`, gắn thư mục ảnh vào `/app/media` với quyền ghi cho UID 10001 và chạy migration bằng một container riêng trước khi khởi động dịch vụ.

Trên VPS của Thời Trang Bespoke, `xuong-net-release.timer` kiểm tra nhánh `main` của GitHub mỗi hai phút bằng khóa chỉ đọc. Mỗi bản mới phải vượt qua bộ kiểm thử trên cơ sở dữ liệu MySQL riêng trước khi thay container đang chạy. Script sao lưu cơ sở dữ liệu trước khi chạy migration và khởi động lại container trước đó nếu kiểm tra khởi động thất bại. Xem nhật ký bằng `journalctl -u xuong-net-release.service`.

Có thể dùng URL `workers.dev` mà không gắn tên miền riêng. Triển khai Worker trong `deploy/cloudflare` với `XUONG_VPC_SERVICE_ID` của HTTP VPC Service trỏ qua Tunnel đến `localhost:8010`. Đặt cùng `XUONG_PUBLIC_HOST` ở Worker và Django theo URL được cấp, bật `XUONG_WORKER_ORIGIN=1` cho Django. Chỉ kết nối origin từ Tunnel trên loopback; Worker thiết lập lại các header giao thức và hostname trước khi chuyển tiếp.
