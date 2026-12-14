# Giai đoạn 3 · Chế tác, quyết toán và bàn giao

- Chuỗi trạng thái đơn gồm Thiết kế, Chế tác, Kiểm tra, Chờ bàn giao và Đã giao. Mỗi bước ghi người thao tác, thời gian và nội dung. Trong chế tác có thể ghi tên công đoạn và ghi chú nhiều lần. Gửi kiểm tra sau khi chế tác xong.
- Kiểm tra cần sửa bắt buộc lý do và trả về chế tác. Kiểm tra đạt chuyển sang chờ bàn giao. Việc đổi mẫu trong khi kiểm tra đi qua luồng thiết kế lại.
- Sau khi kiểm tra đạt, nhập tổng tiền cuối cùng theo VND. Tổng này có thể khác giá dự kiến, phải từ mức đã thu trở lên và khóa sau khoản thu cuối đầu tiên. Số còn lại bằng tổng tiền cuối cùng trừ tổng cọc và các khoản thu còn lại. Khoản thu dương và không vượt số còn lại.
- Chỉ xác nhận bàn giao khi kết quả kiểm tra đạt và đã thu đủ. Ghi người xác nhận, thời gian, phương thức và ghi chú. Hồ sơ đã giao chỉ tra cứu.
- Nghiệm thu một vòng lặp cần sửa, một đơn hoàn thành, báo lỗi khi thiếu tiền, và bảo toàn tổng thu & trạng thái khi thao tác bị từ chối.
