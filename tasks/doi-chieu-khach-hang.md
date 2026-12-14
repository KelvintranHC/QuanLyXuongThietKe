# Đối chiếu cổng tra cứu với đồ án

| Yêu cầu đồ án | Thực hiện trong đợt này |
| --- | --- |
| UC01 · Khách theo dõi đơn đã đặt | Dùng liên kết riêng theo đơn kèm xác nhận số điện thoại. Kiểm tra quyền ở trang đơn, ảnh và biểu mẫu phản hồi. Quản lý hoặc Kinh doanh phụ trách có thể thay hoặc thu hồi liên kết. |
| KH_BM4 · Mã đơn, công đoạn, tiến độ và thời điểm | Hiển thị trạng thái hiện hành, ngày hẹn và cập nhật công đoạn gần nhất có thời gian. Ẩn ghi chú kỹ thuật, nhân sự và lịch sử thanh toán. |
| KH_BM3 · Xem mẫu và duyệt hoặc yêu cầu sửa | Hiển thị ảnh của mẫu được xưởng gửi. Khách duyệt hoặc yêu cầu sửa có lý do đối với phiên bản hiện hành. Lưu thời điểm và nguồn phản hồi trong trang nội bộ. |
| TK_BM3 và QĐ_01 · Chuyển mẫu chính thức sang chế tác | Phản hồi đi qua quy trình duyệt mẫu hiện hành. Vẫn cần phiên bản được duyệt, đủ cọc và có người chế tác trước khi mở sản xuất. |
| Hạng mục mở rộng | Đăng ký, OTP, lịch sử nhiều đơn theo tài khoản, tệp CAD/3D, chính sách số lượt chỉnh sửa miễn phí, thông báo tự động, thanh toán và bảo hành. |

## Kiểm thử

Chạy quyền truy cập và vòng đời liên kết trước. Chạy riêng ảnh và phản hồi, sau đó đối chiếu hồi quy với nghiệp vụ thiết kế và chế tác. Nghiệm thu trên Chrome dùng phiên nội bộ và khách tách biệt.

- MySQL 8.4.11 đạt 37 kiểm thử. Django check đạt và không còn thay đổi schema chưa ghi nhận.
- Chrome trên đơn XN-00015 xác nhận nhập số sai bị từ chối, mở đơn khác bị chặn, khách yêu cầu sửa mẫu V1 rồi duyệt V2, theo dõi công đoạn Đính đá và bị ngắt quyền khi thu hồi liên kết. Hồ sơ nội bộ giữ phản hồi của khách và ghi chú chế tác.
- Ảnh nháp, SĐT và ghi chú nội bộ không hiển thị trong phiên khách. Kiểm tra bố cục ở 390 px và 1440 px.
