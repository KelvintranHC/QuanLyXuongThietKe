# Phân quyền và việc được giao

## Mục tiêu

Một đơn đi qua ba nhóm nội bộ độc lập. Quản lý có toàn quyền xưởng. Kinh doanh tiếp nhận và theo dõi khách, Thiết kế quản lý các phiên bản mẫu, Chế tác nhận mẫu chính thức và sản xuất. Hệ thống dùng Django, MySQL và giao diện HTML, CSS, JavaScript hiện hành.

| Vai trò | Đơn nhìn thấy | Thao tác |
| --- | --- | --- |
| Quản lý | Toàn bộ đơn | Cấp vai trò, phân công, sửa hồ sơ theo quy tắc hiện hành, xử lý tất cả bước thay nhân viên |
| Kinh doanh | Đơn mình phụ trách | Tạo đơn tự phân công, báo giá, nhận cọc, ghi phản hồi duyệt mẫu, chốt tổng tiền, thu và bàn giao |
| Thiết kế | Đơn được giao thiết kế | Xem thông số, ảnh tham khảo, phản hồi và các phiên bản mẫu. Tải phiên bản mới trong bước thiết kế |
| Chế tác | Đơn được giao chế tác | Bắt đầu khi đủ cọc và có mẫu hợp lệ, ghi công đoạn, chuyển kiểm tra, ghi kết quả kiểm tra hoặc yêu cầu thiết kế lại. Chỉ mở được phiên bản chính thức của lượt chế tác hiện hành |

Hai nhóm kỹ thuật không xem số điện thoại và chi tiết tiền. Quyền được kiểm tra ở danh sách, chi tiết, ảnh và từng thao tác GET/POST. Đơn ngoài phạm vi trả 404, thao tác sai vai trò trả 403. Các điều kiện nghiệp vụ về cọc, mẫu đã duyệt, kiểm tra và thanh toán vẫn bắt buộc khi quản lý làm thay.

## Các phần triển khai

1. **Tài khoản và dữ liệu cũ.** Dùng nhóm Django cho ba vai trò, mỗi nhân viên có một vai trò. Quản lý chọn vai trò khi tạo/sửa. Việc đổi vai trò yêu cầu chuyển giao các đơn đang phụ trách. Tài khoản nhân viên cũ chuyển sang Kinh doanh. Người phụ trách cũ được giữ làm đầu mối Kinh doanh. Hoạt động, thanh toán, mẫu và trạng thái lịch sử được giữ.
2. **Phân công và quyền.** Thêm hai người độc lập cho thiết kế và chế tác. Quản lý phân công hoặc đổi người ở đơn chưa giao. Chỉ người đúng vai trò và đang hoạt động mới được chọn. Cho phép xử lý chỉ định còn trống ở đơn cũ. Khi bắt đầu một lượt chế tác mới, phải có người chế tác hoạt động. Mẫu chỉ hiện cho thợ khi đã chuyển xưởng. Thay mẫu quay về thiết kế trước khi mở lượt chế tác tiếp.
3. **Việc của tôi.** Mỗi nhân viên có hàng đợi tại `/viec-cua-toi/`, lọc trạng thái, tìm theo thông tin phù hợp vai trò, phân trang và sắp theo hạn. Mặc định ưu tiên đơn đang xử lý. Trang hồ sơ có nút theo đúng vai trò và trạng thái. Quản lý tiếp tục xem toàn bộ đơn.

## Nghiệm thu

Kiểm thử từng phần trên MySQL và chạy toàn bộ bộ test. Chạy lại luồng bốn tài khoản trên Chrome, gồm nhân viên truy cập trực tiếp đơn hoặc ảnh của người khác, không xem tiền, đổi người khi đang xử lý, phân công sai vai trò và bàn giao chỉ sau khi thu đủ. Đối chiếu từng hàng trong ma trận, danh sách việc và yêu cầu chức năng trong đồ án. Ghi riêng hạng mục chưa thuộc lần triển khai này để lập kế hoạch sau.

Chạy kiểm tra bằng `python manage.py check`, `python manage.py makemigrations --check --dry-run` và `python manage.py test --noinput`. Mã quyền đặt trong `workshop/access.py`, thao tác nghiệp vụ trong `workshop/workflow.py`, giao diện trong `templates/workshop/`.
