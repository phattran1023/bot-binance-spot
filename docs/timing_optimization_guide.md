# Hướng dẫn tối ưu hóa thời điểm giao dịch

## Nguyên lý hoạt động

Tính năng tối ưu hóa thời điểm giao dịch phân tích dữ liệu lịch sử để:

1. **Phát hiện mẫu hình theo thời gian**: Xác định giờ trong ngày, ngày trong tuần nào cho kết quả giao dịch tốt nhất
2. **Điều chỉnh kích thước vị thế**: Tăng/giảm kích thước giao dịch dựa trên hiệu suất lịch sử
3. **Hạn chế giao dịch**: Ngăn chặn giao dịch vào thời điểm có hiệu suất kém

## Các phân tích chính

- **Phân tích theo giờ**: Tính hiệu suất trung bình và tỷ lệ thắng cho mỗi giờ trong ngày (0-23)
- **Phân tích theo ngày**: Tính hiệu suất trung bình và tỷ lệ thắng cho mỗi ngày trong tuần
- **Phân tích thời gian nắm giữ**: Xác định khoảng thời gian nắm giữ tối ưu (1h, 4h, 12h, v.v.)

## Cách sử dụng chức năng

1. Đảm bảo có ít nhất 20 giao dịch lịch sử
2. Nhấn nút "Phân tích dữ liệu giao dịch"
3. Xem kết quả phân tích trong biểu đồ và bảng
4. Điều chỉnh các tùy chọn:
   - Bật/tắt tối ưu hóa thời điểm
   - Hạn chế giao dịch vào thời điểm kém hiệu quả
   - Điều chỉnh kích thước vị thế theo thời điểm
   - Thiết lập mức tăng/giảm tối đa

## Các tham số điều chỉnh

- **Tăng tối đa**: % tăng kích thước vị thế vào thời điểm hiệu quả
- **Giảm tối đa**: % giảm kích thước vị thế vào thời điểm kém hiệu quả
