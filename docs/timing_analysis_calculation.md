# Chi tiết về phương pháp phân tích thời điểm

## Phân tích theo giờ

1. Nhóm các giao dịch theo giờ trong ngày (0-23)
2. Tính toán cho mỗi giờ:
   - Lợi nhuận trung bình (%)
   - Tỷ lệ thắng (%)
   - Số lượng giao dịch

3. Tìm giờ có hiệu suất tốt nhất dựa trên lợi nhuận trung bình
4. Tính "performance_factor" (hệ số hiệu suất):
   ```python
   performance_factor = min(2.0, max(1.0, 1 + avg_return/10))
   ```
   Hệ số này giới hạn trong khoảng 1.0 đến 2.0

## Phân tích theo ngày trong tuần

1. Nhóm các giao dịch theo ngày trong tuần (Thứ 2 - Chủ nhật)
2. Tính toán cho mỗi ngày:
   - Lợi nhuận trung bình (%)
   - Tỷ lệ thắng (%)
   - Số lượng giao dịch

3. Tìm ngày có hiệu suất tốt nhất dựa trên lợi nhuận trung bình
4. Tính "performance_factor" cho ngày:
   ```python
   performance_factor = min(1.5, max(1.0, 1 + avg_return/15))
   ```
   Hệ số này giới hạn trong khoảng 1.0 đến 1.5

## Xác định thời điểm hạn chế

Thời điểm được đánh dấu hạn chế giao dịch khi:
- Lợi nhuận trung bình < -0.5%
- Tỷ lệ thắng < 40%
- Có ít nhất 3 giao dịch trong thời điểm đó

## Điều chỉnh kích thước vị thế

Khi tính toán kích thước vị thế tại thời điểm hiện tại:

1. Bắt đầu với hệ số = 1.0
2. Nếu hiện tại là giờ tốt, áp dụng performance_factor của giờ đó
3. Nếu hiện tại là ngày tốt, nhân thêm với performance_factor của ngày đó
4. Nếu hiện tại là giờ xấu hoặc ngày xấu, giảm kích thước vị thế dựa trên mức độ hiệu suất kém
5. Hệ số cuối cùng được giới hạn bởi cấu hình tăng/giảm tối đa
