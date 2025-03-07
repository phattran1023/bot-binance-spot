# Cài đặt tối ưu hóa thời điểm trong giao diện

## Tab "Tối ưu hóa thời điểm"

### Các tùy chọn chính

1. **Bật tối ưu hóa thời điểm giao dịch**
   - Khi bật: Hệ thống sẽ áp dụng các quy tắc tối ưu hóa thời điểm
   - Khi tắt: Giao dịch diễn ra bình thường không quan tâm đến thời điểm

2. **Hạn chế giao dịch vào thời điểm kém hiệu quả**
   - Khi bật: Bot sẽ không giao dịch vào thời điểm có hiệu suất kém (giờ/ngày xác định)
   - Khi tắt: Bot vẫn giao dịch ở mọi thời điểm

3. **Điều chỉnh kích thước vị thế theo thời điểm**
   - Khi bật: Kích thước vị thế sẽ tăng/giảm dựa trên hiệu suất lịch sử của thời điểm hiện tại
   - Khi tắt: Kích thước vị thế không thay đổi theo thời điểm

4. **Tăng tối đa / Giảm tối đa**
   - Giới hạn % tăng kích thước vị thế vào thời điểm tốt
   - Giới hạn % giảm kích thước vị thế vào thời điểm xấu

### Biểu đồ phân tích

Sau khi phân tích, ba biểu đồ sẽ hiển thị:

1. **Hiệu suất theo giờ**: Hiển thị lợi nhuận trung bình theo từng giờ trong ngày
2. **Hiệu suất theo ngày**: Hiển thị lợi nhuận trung bình theo từng ngày trong tuần
3. **Thời gian nắm giữ**: Hiển thị hiệu suất theo thời lượng nắm giữ vị thế

### Bảng kết quả

Bảng kết quả hiển thị:
- Các giờ tốt nhất để giao dịch (màu xanh)
- Các giờ kém nhất để giao dịch (màu đỏ)
- Các ngày tốt nhất để giao dịch (màu xanh nhạt)
- Các ngày kém nhất để giao dịch (màu vàng)
