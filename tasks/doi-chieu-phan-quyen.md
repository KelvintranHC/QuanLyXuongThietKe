# Đối chiếu phạm vi phân quyền và kế hoạch nối tiếp

Đợt này đối chiếu mục vai trò UC01–UC05 và các nhóm chức năng KH, KD, TK, TC, AD trong đồ án với đặc tả phân quyền và mã chạy thực tế. Mục tiêu nghiệm thu là phân công và bàn giao một đơn giữa các nhóm nội bộ.

## Rà soát từng nhóm của đợt này

| Nhóm | Phạm vi đã triển khai | Bằng chứng kiểm thử |
| --- | --- | --- |
| Quản lý | Tạo và sửa vai trò nhân viên. Phân công Kinh doanh, Thiết kế, Chế tác độc lập. Đổi người phụ trách ở đơn chưa giao, gồm cả đơn đang chế tác. | `test_roles`, `test_assignment`, `test_management` |
| Kinh doanh | Tạo đơn, tiếp nhận, báo giá, nhận cọc, ghi nhận duyệt mẫu, quyết toán, thu tiền và bàn giao. | `test_orders`, `test_design`, `test_production` |
| Thiết kế | Việc được giao, thông số, ảnh tham khảo, phiên bản mẫu và phản hồi. Tải phiên bản mới trong bước Thiết kế. | `test_assignment`, `test_production` |
| Chế tác | Việc được giao, mẫu đã bàn giao, công đoạn, kiểm tra chất lượng và yêu cầu thiết kế lại. | `test_assignment`, `test_production` |
| Việc của tôi | Ba nhóm nhận danh sách riêng, tìm kiếm, lọc, phân trang, ưu tiên đơn đang xử lý theo hạn. Có thể xem lại đơn đã giao. | `test_my_work` |
| Giới hạn phía máy chủ | Kiểm quyền với GET và POST, truy cập ảnh và đơn theo phân công. Nhóm kỹ thuật không thấy liên hệ và số tiền. Chế tác không mở được ảnh mẫu chưa bàn giao hoặc ảnh của lượt đã bị trả về thiết kế. | `test_assignment`, `test_my_work` |
| Dữ liệu cũ | Nhóm Kinh doanh là mặc định cho tài khoản nhân viên cũ. Giữ đầu mối cũ, trạng thái, khoản thu và lịch sử. Hai vị trí kỹ thuật để trống trên đơn cũ cho tới khi quản lý phân công. | Migration 0004–0006 và đối chiếu dữ liệu MySQL hiện hữu |

## Hạng mục cho đợt tiếp theo

| Ưu tiên | Hạng mục trong đồ án | Hướng triển khai |
| --- | --- | --- |
| 1 | Chủ xưởng cần tổng quan tiến độ và doanh thu | [Đã có tổng quan tiến độ, tiền thực nhận và công nợ](../spec/SPEC-tong-quan.md). Báo cáo doanh thu kế toán theo kỳ triển khai riêng. |
| 2 | Khách hàng là một nhóm riêng | [Đã có tra cứu theo đơn được cấp quyền, xem tiến độ và phản hồi mẫu](../spec/SPEC-khach-hang.md). Tài khoản và lịch sử nhiều đơn thuộc phần mở rộng. |
| 3 | Kinh doanh cần chứng từ và ngoại lệ | Chi tiết báo giá theo vật liệu/đá/công, xuất PDF. Xác định trước quy trình hủy đơn, sửa bút toán và hoàn cọc. |
| 4 | Thiết kế và Chế tác cần CAD và kho | Tệp CAD và quyền tải bản kỹ thuật, định mức, yêu cầu xuất kho, đối soát hao hụt và thu hồi. |
| 5 | Tích hợp và vận hành | Thông báo, thanh toán trực tuyến, hóa đơn điện tử, bảo hành, sao lưu và báo cáo nâng cao. |

## Kết quả nghiệm thu

- 24 kiểm thử Django đạt trên MySQL, gồm quyền từng thao tác, truy cập ảnh, phân công lại, tài khoản, duyệt mẫu, công đoạn, chất lượng, tiền và bàn giao.
- Đơn cũ XN-00010 vẫn ở trạng thái Đã giao và còn phải thu 0 ₫ sau khi cập nhật dữ liệu.
- Luồng Chrome qua bốn tài khoản hoàn tất ở đơn XN-00014 với số còn phải thu 0 ₫. Kiểm tra màn Việc của tôi ở chiều rộng 390 px, quyền mở ảnh trước và sau chuyển mẫu, quyền báo giá và bộ lọc đơn đã giao.
- Kiểm tra Django đạt và không còn thay đổi schema chưa ghi nhận.
