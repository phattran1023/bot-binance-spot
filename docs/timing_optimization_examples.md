# Ví dụ về tối ưu hóa thời điểm

## Ví dụ 1: Phát hiện giờ tốt nhất

Sau khi phân tích, hệ thống phát hiện:
- Giờ 9:00, 19:00, và 21:00 có hiệu suất tốt nhất
- Giờ 0:00, 1:00, và 2:00 có hiệu suất kém nhất

Bot sẽ:
- Tăng kích thước vị thế khi giao dịch vào lúc 9:00, 19:00, và 21:00
- Giảm hoặc ngừng giao dịch vào lúc 0:00, 1:00, và 2:00

## Ví dụ 2: Điều chỉnh kích thước vị thế

Giả sử:
- Giờ 10:00 có lợi nhuận TB 2.5% → performance_factor = 1.25
- Thứ 5 có lợi nhuận TB 2.0% → performance_factor = 1.13

Nếu giao dịch vào 10:00 sáng thứ 5:
- Hệ số ban đầu: 1.0
- Áp dụng hệ số giờ: 1.0 × 1.25 = 1.25
- Áp dụng hệ số ngày: 1.25 × 1.13 = 1.41

Với tăng tối đa 50%, hệ số cuối cùng = min(1.41, 1.5) = 1.41
→ Kích thước vị thế sẽ tăng 41% so với bình thường

## Ví dụ 3: Hạn chế giao dịch

Giả sử:
- Giờ 2:00 có lợi nhuận TB -1.2%, tỷ lệ thắng 30%
- Chủ nhật có lợi nhuận TB -0.8%, tỷ lệ thắng 35%

Nếu "Hạn chế giao dịch vào thời điểm kém hiệu quả" được bật:
- Bot sẽ từ chối giao dịch vào lúc 2:00 sáng
- Bot sẽ từ chối giao dịch vào Chủ nhật
