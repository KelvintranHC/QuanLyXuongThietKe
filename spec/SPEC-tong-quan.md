# Tổng quan chủ xưởng

## Phạm vi

Trang `/tong-quan/` dành cho Quản lý, với mục **Tổng quan** trên thanh điều hướng. Đọc dữ liệu hiện tại của một xưởng bằng Django và MySQL. Dùng lại các trạng thái và giao dịch đang có.

| Chỉ số | Cách tính | Xem chi tiết |
| --- | --- | --- |
| Đơn theo trạng thái | Đếm theo các trạng thái của đơn, gồm trạng thái Đã hủy. Luôn hiện cả trạng thái có số lượng 0. | Chọn trạng thái để mở danh sách tương ứng |
| Đơn trễ hẹn | Ngày hẹn nhỏ hơn ngày hiện tại theo giờ Việt Nam và đơn đang mở. Đơn hẹn hôm nay vẫn trong hạn. | Hiện tối đa năm đơn trễ lâu nhất với mã, tên, trạng thái, ngày hẹn và số ngày trễ. Có liên kết xem tất cả |
| Tiền đã thu | Tổng các khoản Payment đã ghi nhận, gồm cọc và khoản thu còn lại, tính cả đơn chưa chốt tổng tiền cuối. Mỗi khoản được cộng một lần. | Hiển thị tổng cùng phần cọc và phần thanh toán còn lại |
| Còn phải thu | Với mỗi đơn đã chốt tổng tiền cuối, lấy số tiền chốt trừ tổng đã thu của đơn. Cộng phần dương, không bù dư giữa các đơn. Báo giá và số cọc dự kiến không đưa vào công nợ đã chốt. | Mở bộ lọc các đơn còn phải thu và thấy số dư của từng đơn |

Mặc định Tổng quan hiển thị số liệu lũy kế. Chỉ số đã thu biểu thị tiền thực nhận. Ghi nhận doanh thu kế toán, kho, hao hụt và xuất báo cáo là các mục riêng trong đồ án.

## Trình tự và nghiệm thu

1. Chặn truy cập ngoài nhóm Quản lý, thống kê đủ trạng thái và đơn trễ, kiểm thử mốc hôm nay, đơn đã giao, dữ liệu rỗng và liên kết lọc.
2. Tổng hợp tiền và kiểm thử với cọc, nhiều giao dịch, đơn chưa chốt, đã thu hết, đơn chưa thu và dữ liệu số dư âm. Đối chiếu giữa tổng và danh sách lọc.
3. Kiểm thử hồi quy trên MySQL, mở trình duyệt ở máy tính và điện thoại, đối chiếu QĐ_TT_04, QĐ_TT_15, UC05 và phần báo cáo của đồ án.

## Bố cục tổng quan

- Thanh đầu trang hiển thị ngày báo cáo và tác vụ xem hoặc tạo đơn. Số liệu tài chính và số đơn được trình bày theo nhóm, dùng cùng công thức và quyền truy cập hiện tại.
- Biểu đồ trạng thái hiển thị số lượng, có liên kết đến danh sách đã lọc. Danh sách trễ hẹn ưu tiên hạn cũ nhất, có trạng thái và số ngày trễ.
- Màn hình hẹp xếp các nhóm theo chiều dọc và đưa đơn trễ hẹn lên trước biểu đồ. Menu Sản Phẩm dùng biểu tượng nét đồng nhất với các mục điều hướng.

## Bộ lọc thời gian

- Các lựa chọn gồm Tất cả, Hôm nay, Tuần này (thứ Hai đến Chủ nhật), Tháng này và Khoảng ngày. Cả hai đầu mốc đều được tính theo giờ Việt Nam. Khoảng tùy chọn yêu cầu đủ hai ngày hợp lệ, từ ngày không được sau đến ngày. Nếu sai, hiển thị lỗi tại bộ lọc.
- Tổng đơn, biểu đồ, đơn trễ và công nợ xét các đơn có ngày tiếp nhận trong kỳ. Đơn trễ vẫn tính theo ngày hẹn so với hôm nay. Công nợ là số dư hiện tại của những đơn này, còn trạng thái là trạng thái hiện tại.
- Tiền đã thu xét thời điểm ghi từng giao dịch. Khoản thu trong kỳ của đơn nhận trước kỳ vẫn được tính. Nhãn trên trang phân biệt ngày giao dịch với ngày tiếp nhận.
- Liên kết tới danh sách đơn giữ khoảng ngày đang xem. Bộ lọc dùng GET để có thể tải lại hay chia sẻ URL, xếp gọn trên khung 320 px.

## Tiền đã thu theo ngày

- Tổng hợp theo ngày ghi nhận giao dịch theo giờ Việt Nam, gồm cọc và các khoản thu sau cọc. Bộ lọc thời gian áp dụng như thẻ Tiền đã thu và tổng các cột phải bằng số trên thẻ.
- Với kỳ đến 31 ngày, giữ đủ các ngày trong kỳ, kể cả ngày không thu. Với Tất cả hoặc kỳ dài hơn, hiển thị các ngày có giao dịch và ghi chú cách hiển thị. Kỳ không có giao dịch hiện thông báo riêng.
- Biểu đồ cột có vùng cuộn riêng nếu nhiều ngày. Bảng chi tiết mở khi cần và hiển thị số tiền chính xác bằng đồng, dùng được bằng cảm ứng và bàn phím. Kiểm tra tại 320 px và trên MySQL.
