# Hướng dẫn sử dụng tính năng Tham Số Động

## Giới thiệu

Tính năng **Tham Số Động** là một hệ thống thông minh giúp bot tự động điều chỉnh các tham số chiến lược dựa trên phân tích giai đoạn thị trường hiện tại. Thay vì sử dụng một bộ tham số cố định cho mọi điều kiện thị trường, bot sẽ phân tích và nhận dạng các "giai đoạn thị trường" khác nhau, sau đó áp dụng tham số tối ưu cho từng giai đoạn.

## Các giai đoạn thị trường

Hệ thống phân loại thị trường thành các giai đoạn như:

- **Tăng giá ổn định**: Thị trường tăng giá với biến động thấp
- **Tăng giá biến động cao**: Thị trường tăng giá nhưng có biến động lớn
- **Giảm giá ổn định**: Thị trường giảm giá với biến động thấp
- **Giảm giá biến động cao**: Thị trường giảm giá với biến động lớn
- **Sideway biến động thấp**: Thị trường đi ngang với biến động thấp
- **Sideway biến động cao**: Thị trường đi ngang nhưng có biến động lớn

## Cách sử dụng

### 1. Bật tính năng

- Truy cập tab "Tham Số Động"
- Chuyển đến tab "Cài đặt"
- Đánh dấu vào ô "Bật chức năng tham số động"

### 2. Phát hiện giai đoạn thị trường

- Nhấn nút "Phát hiện giai đoạn" để xác định giai đoạn thị trường hiện tại
- Hệ thống sẽ phân tích dữ liệu lịch sử và hiển thị kết quả với độ tin cậy

### 3. Theo dõi kết quả

- Tab "Tổng quan" hiển thị giai đoạn thị trường hiện tại và tham số đang được áp dụng
- Tab "Lịch sử" hiển thị lịch sử các lần chuyển đổi giữa các giai đoạn thị trường
- Tab "Giai đoạn thị trường" cung cấp thông tin chi tiết về các giai đoạn khác nhau

### 4. Tùy chỉnh cài đặt

- **Ngưỡng độ tin cậy**: Xác định mức độ tin cậy tối thiểu để áp dụng thay đổi tham số
- **Thời gian cập nhật**: Tần suất kiểm tra và cập nhật giai đoạn thị trường
- **Huấn luyện lại**: Huấn luyện lại bộ phát hiện giai đoạn thị trường với dữ liệu mới

## Xử lý lỗi thường gặp

### "Không đủ dữ liệu lịch sử cho <symbol>"

**Nguyên nhân**:

- Bot chưa có đủ dữ liệu lịch sử để phân tích giai đoạn thị trường
- Sản phẩm giao dịch được chọn không có nhiều dữ liệu lịch sử

**Giải pháp**:

1. Đảm bảo bot đã chạy đủ lâu để thu thập dữ liệu (ít nhất 30 phút)
2. Kiểm tra kết nối API và quyền truy cập dữ liệu lịch sử
3. Thử chọn một cặp giao dịch có thanh khoản cao và dữ liệu lịch sử phong phú (như BTC/USDT)
4. Khởi động lại bot để làm mới kết nối API

### "Chức năng thích ứng chưa được khởi tạo"

**Nguyên nhân**:

- Tính năng chưa được khởi tạo đúng cách
- Có lỗi khi kết nối với module thích ứng

**Giải pháp**:

1. Khi thấy thông báo lỗi, chọn "Có" để khởi tạo thủ công
2. Nếu không thành công, khởi động lại bot và thử lại
3. Kiểm tra log hệ thống để biết thêm chi tiết về lỗi

## Lưu ý quan trọng

- Tính năng này hoạt động tốt nhất khi có đủ dữ liệu lịch sử (ít nhất 30-90 ngày)
- Độ tin cậy của việc phát hiện giai đoạn thị trường tăng dần theo thời gian khi bot thu thập thêm dữ liệu
- Luôn theo dõi hiệu suất sau khi bật tính năng để đảm bảo chiến lược thích ứng hoạt động tốt
- Khi thị trường có thay đổi lớn về cấu trúc, có thể cần huấn luyện lại bộ phát hiện giai đoạn

## Lợi ích

- **Thích ứng theo thị trường**: Tự động điều chỉnh thông số phù hợp với điều kiện thị trường hiện tại
- **Tối ưu hóa hiệu suất**: Tham số tối ưu cho từng giai đoạn giúp cải thiện hiệu suất giao dịch
- **Giảm công quản lý**: Giảm thời gian điều chỉnh tham số thủ công khi thị trường thay đổi
- **Giảm thiểu rủi ro**: Chiến lược thích ứng tốt hơn với các biến động bất ngờ của thị trường
