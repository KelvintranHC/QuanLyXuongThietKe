# Đối chiếu tổng quan với đồ án

| Mục trong đồ án | Kết quả đợt này |
| --- | --- |
| UC05 · Chủ xưởng theo dõi tiến độ và thống kê đơn hàng | Tổng số theo các trạng thái, liên kết lọc từng trạng thái và danh sách đơn quá hạn xếp theo ngày hẹn. |
| QĐ_TT_04 · Công nợ bằng tổng giá trị chốt trừ khoản thu hợp lệ | Tính số dư của từng đơn đã chốt tổng tiền, chỉ cộng số dương. Danh sách lọc hiển thị số dư của từng đơn để đối chiếu. |
| QĐ_TT_15 · Phân biệt thực thu và phải thu | Tiền đã thu cộng các bản ghi thanh toán một lần, gồm tiền cọc và tiền thu sau cọc. Chỉ số công nợ dùng tổng tiền cuối, không dùng giá trị báo giá. |
| AD_BM4 và AD_MX1 · Báo cáo doanh thu, tồn kho và hao hụt theo kỳ | Đợt này bàn giao tổng quan lũy kế tiền thực thu và công nợ. Bộ lọc kỳ, doanh thu kế toán, kho, hao hụt và xuất Excel/PDF thuộc báo cáo mở rộng. |

## Nghiệm thu

- 29 kiểm thử Django đạt trên MySQL Community Server 8.4.11. Django check đạt và không phát sinh migration.
- Đối chiếu độc lập dữ liệu demo bằng cách cộng các giao dịch và số dư từng đơn trên MySQL. Trang tổng quan khớp với 14 đơn, 1 đơn trễ, 33.500.000 ₫ đã thu và 4.125.000 ₫ còn phải thu tại thời điểm kiểm tra.
- Chrome xác nhận hiển thị trên máy tính và điện thoại, mở được danh sách theo trạng thái, đơn trễ và đơn còn phải thu. Tài khoản nhân viên bị chặn khi mở URL tổng quan trực tiếp.
