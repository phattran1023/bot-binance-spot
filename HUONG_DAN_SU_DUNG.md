# HƯỚNG DẪN SỬ DỤNG BOT TRADING

## Mục lục
- [Giới thiệu](#giới-thiệu)
- [Cài đặt và Cấu hình](#cài-đặt-và-cấu-hình)
- [Giao diện chính](#giao-diện-chính)
- [Các tab chức năng](#các-tab-chức-năng)
- [Cấu hình chiến lược giao dịch](#cấu-hình-chiến-lược-giao-dịch)
- [Quản lý rủi ro](#quản-lý-rủi-ro)
- [Tính năng nâng cao](#tính-năng-nâng-cao)
- [Xử lý sự cố](#xử-lý-sự-cố)

## Giới thiệu

Bot Trading là phần mềm giao dịch tự động tiền điện tử trên sàn Binance, hỗ trợ nhiều chiến lược giao dịch và tính năng thông minh như phân tích thị trường, tối ưu hóa thời điểm giao dịch, phân tích tâm lý thị trường và tự động điều chỉnh tham số dựa trên giai đoạn thị trường.

### Tính năng chính:
- Giao dịch tự động hoặc bán tự động
- Phân tích kỹ thuật với nhiều chỉ báo
- Phân tích tâm lý thị trường từ mạng xã hội và tin tức
- Thích ứng thông minh với các giai đoạn thị trường khác nhau
- Tối ưu hóa thời điểm giao dịch
- Quản lý vị thế và rủi ro
- Chế độ DEMO và LIVE
- Công cụ backtest và phân tích hiệu suất

## Cài đặt và Cấu hình

### Cài đặt phần mềm:
1. Cài đặt Python 3.8 trở lên
2. Cài đặt các thư viện cần thiết: `pip install -r requirements.txt`
3. Khởi động ứng dụng bằng lệnh: `python main.py`

### Cấu hình API Binance:
1. Đăng nhập vào tài khoản Binance của bạn
2. Vào phần **API Management** và tạo API key mới
3. Đảm bảo bật quyền **Enable Reading** và **Enable Spot & Margin Trading**
4. Lưu API Key và Secret Key
5. Trong Bot Trading, vào tab **Cài đặt** > **API** và nhập API Key và Secret Key
6. Nhấn **Lưu** và **Kiểm tra kết nối** để xác minh

## Giao diện chính

Giao diện chính của Bot Trading gồm các phần sau:

### Thanh tiêu đề và menu:
- **Tệp**: Truy cập cài đặt và thoát ứng dụng
- **Công cụ**: Chức năng backtest và chẩn đoán hệ thống
- **Trợ giúp**: Hướng dẫn sử dụng và thông tin về phần mềm

### Thanh điều khiển:
- **Bắt đầu**: Khởi động bot
- **Dừng**: Dừng hoạt động của bot
- **Chuyển chế độ**: Chuyển đổi giữa chế độ DEMO và LIVE

### Thanh trạng thái:
- **Trạng thái kết nối**: Hiển thị trạng thái kết nối đến Binance API
- **Chế độ**: DEMO hoặc LIVE
- **Thời gian**: Thời gian hệ thống hiện tại

## Các tab chức năng

### 1. Thông tin thị trường
Hiển thị thông tin thị trường của cặp tiền đang giao dịch:
- Giá hiện tại, giá cao nhất, giá thấp nhất trong 24h
- Khối lượng giao dịch
- Biến động giá
- Chỉ số RSI, MA và các chỉ báo khác

### 2. Biểu đồ
Hiển thị biểu đồ giá theo thời gian với các tùy chọn:
- Khung thời gian: 1 phút, 5 phút, 15 phút, 1 giờ, 4 giờ, 1 ngày
- Số lượng nến hiển thị: 50, 100, 200, 500
- Kiểu biểu đồ: Đường, Nến, Cả hai
- Các tín hiệu giao dịch sẽ được đánh dấu trên biểu đồ

### 3. Tín hiệu & Giao dịch
Hiển thị lịch sử các tín hiệu giao dịch và giao dịch đã thực hiện:
- Bảng tín hiệu: thời gian, loại tín hiệu, giá, chỉ báo
- Bảng giao dịch: thời gian, loại giao dịch, khối lượng, giá, trạng thái
- Nút giao dịch thủ công: Mua và Bán

### 4. Vị thế
Quản lý các vị thế đang mở và lịch sử vị thế:
- Vị thế đang mở: Symbol, giá vào, khối lượng, giá trị, lãi/lỗ hiện tại
- Lịch sử vị thế: các vị thế đã đóng và kết quả
- Tóm tắt vị thế: số lượng vị thế mở, tổng giá trị, tổng lãi/lỗ
- Các nút: Đóng vị thế đã chọn, Điều chỉnh SL/TP

### 5. Tham số động
Quản lý việc tự động điều chỉnh tham số dựa trên giai đoạn thị trường:
- **Tổng quan**: Hiển thị giai đoạn thị trường hiện tại và độ tin cậy
- **Lịch sử**: Lịch sử thay đổi tham số
- **Giai đoạn thị trường**: Chi tiết về các giai đoạn khác nhau và tham số tối ưu
- **Cài đặt**: Bật/tắt tính năng thích ứng và cấu hình
- **Tối ưu hóa thời điểm**: Tối ưu hóa thời điểm giao dịch dựa trên phân tích lịch sử

### 6. Sentiment
Phân tích tâm lý thị trường từ mạng xã hội và tin tức:
- **Tổng quan**: Chỉ báo sentiment, điểm sentiment và phân loại
- **Nguồn dữ liệu**: Chi tiết từng nguồn (Twitter, Reddit, Tin tức)
- **Lịch sử**: Lịch sử phân tích sentiment
- Điều chỉnh Symbol và khung thời gian phân tích

### 7. Cài đặt
Cấu hình bot và chiến lược giao dịch:
- **API**: Cài đặt API key và secret
- **Giao dịch**: Chọn cặp tiền và khối lượng giao dịch
- **Chiến lược**: Cấu hình các tham số chiến lược giao dịch
- **Quản lý rủi ro**: Cài đặt Stop Loss, Take Profit và các thông số rủi ro
- **Demo/Live**: Chuyển đổi giữa chế độ DEMO và LIVE

## Cấu hình chiến lược giao dịch

Bot Trading hỗ trợ nhiều chiến lược giao dịch khác nhau:

### 1. Chiến lược Moving Average (MA)
- **Short MA Period**: Chu kỳ MA ngắn (mặc định: 9)
- **Long MA Period**: Chu kỳ MA dài (mặc định: 21)
- Tín hiệu BUY: MA ngắn cắt lên trên MA dài
- Tín hiệu SELL: MA ngắn cắt xuống dưới MA dài

### 2. Chiến lược RSI
- **RSI Period**: Chu kỳ tính RSI (mặc định: 14)
- **RSI Overbought**: Ngưỡng quá mua (mặc định: 70)
- **RSI Oversold**: Ngưỡng quá bán (mặc định: 30)
- Tín hiệu BUY: RSI dưới ngưỡng quá bán và bắt đầu tăng
- Tín hiệu SELL: RSI trên ngưỡng quá mua và bắt đầu giảm

### 3. Chiến lược Enhanced
Kết hợp nhiều chỉ báo (MA, RSI, MACD, Bollinger Bands) với các tham số:
- **MA Short**, **MA Long**, **MA Trend**: Các chu kỳ MA
- **RSI Period**, **RSI Overbought**, **RSI Oversold**: Tham số RSI
- **MACD Fast**, **MACD Slow**, **MACD Signal**: Tham số MACD
- **BB Period**, **BB STD**: Tham số Bollinger Bands
- **Min Confirmation**: Số chỉ báo tối thiểu cần xác nhận tín hiệu
- **Min Volatility**: Mức biến động tối thiểu để giao dịch

### Chọn cặp giao dịch từ số dư Binance

Bot Trading cung cấp tính năng chọn cặp giao dịch dựa trên số dư thực tế trong tài khoản Binance của bạn:

1. Vào tab **Cài đặt** > **Giao dịch**
2. Nhấp vào nút **Chọn từ số dư spot**
3. Đợi trong khi bot lấy dữ liệu từ Binance
4. Từ danh sách hiển thị, chọn một cặp giao dịch:
   - Danh sách chỉ hiển thị các cặp mà bạn có số dư
   - Dữ liệu bao gồm thông tin số dư, giá trị USD, khối lượng giao dịch 24h
5. Nhấp **Chọn cặp giao dịch** và xác nhận
6. Sau khi chọn, nhấn **Lưu** để lưu cài đặt

Bot sẽ tự động tính toán số lượng giao dịch tối ưu dựa trên cài đặt quản lý rủi ro của bạn.

## Quản lý rủi ro

### Cài đặt rủi ro:
- **Risk Percent Per Trade**: Phần trăm tài sản rủi ro trên mỗi giao dịch (%)
- **Stop Loss Percent**: Mức dừng lỗ (%)
- **Take Profit Percent**: Mức chốt lời (%)
- **Use Trailing Stop**: Sử dụng trailing stop (tự động điều chỉnh mức dừng lỗ khi giá di chuyển có lợi)
- **Trailing Stop Offset**: Khoảng cách giữa giá hiện tại và trailing stop (%)

### Điều chỉnh vị thế:
- Mở tab **Vị thế** và chọn vị thế cần điều chỉnh
- Nhấn **Điều chỉnh SL/TP** để thay đổi mức Stop Loss và Take Profit
- Bật/tắt **Trailing Stop** để sử dụng trailing stop động

## Tính năng nâng cao

### 1. Tối ưu hóa thời điểm giao dịch
Phân tích hiệu suất lịch sử để xác định thời điểm tốt nhất cho giao dịch:
- Vào tab **Tham số động** > **Tối ưu hóa thời điểm**
- Nhấn **Phân tích dữ liệu giao dịch** để tạo phân tích mới
- Xem các giờ và ngày có hiệu suất tốt/kém nhất
- Bot sẽ tự động điều chỉnh kích thước vị thế và tần suất giao dịch theo thời điểm

### 2. Phân tích tâm lý thị trường (Sentiment)
Sử dụng dữ liệu từ mạng xã hội và tin tức để đánh giá tâm lý thị trường:
- Vào tab **Sentiment**
- Chọn Symbol cần phân tích và khung thời gian
- Kết quả phân tích sẽ được hiển thị với điểm sentiment và phân loại (tích cực/trung lập/tiêu cực)
- Bot sẽ điều chỉnh độ tin cậy của tín hiệu giao dịch dựa trên kết quả phân tích

### 3. Thích ứng theo giai đoạn thị trường
Phát hiện giai đoạn thị trường và điều chỉnh tham số phù hợp:
- Vào tab **Tham số động** > **Tổng quan** để xem giai đoạn hiện tại
- Bot tự động phát hiện các giai đoạn như "Tăng giá ổn định", "Giảm giá biến động cao", "Sideway"
- Các tham số chiến lược sẽ được điều chỉnh phù hợp với từng giai đoạn

### 4. Backtest
Kiểm tra hiệu suất chiến lược trên dữ liệu lịch sử:
- Vào **Công cụ** > **Backtest**
- Chọn chiến lược, symbol, khung thời gian và thời gian backtest
- Nhập các tham số cần kiểm tra
- Nhận kết quả phân tích hiệu suất và các chỉ số quan trọng
- Tối ưu hóa tham số dựa trên kết quả backtest

### 5. Chẩn đoán hệ thống
Kiểm tra sức khỏe và hiệu suất của bot:
- Vào **Công cụ** > **Chẩn đoán hệ thống**
- Xem kết quả kiểm tra kết nối, websocket, dữ liệu thị trường và các thành phần khác
- Xác định và khắc phục các vấn đề nếu có

## Xử lý sự cố

### API Key không hợp lệ
- Kiểm tra API Key và Secret Key đã nhập đúng chưa
- Đảm bảo API Key có các quyền cần thiết
- Kiểm tra IP restriction trên Binance

### Không nhận dữ liệu thị trường
- Kiểm tra kết nối internet
- Đảm bảo API key hợp lệ và có quyền đọc dữ liệu
- Khởi động lại bot

### Lỗi khi thực hiện giao dịch
- Kiểm tra số dư tài khoản
- Đảm bảo API key có quyền giao dịch
- Kiểm tra lại các quy tắc giao dịch của sàn (khối lượng tối thiểu, số lẻ thập phân)

### Bot không tạo tín hiệu giao dịch
- Kiểm tra cài đặt chiến lược
- Đảm bảo biến động thị trường đủ lớn
- Kiểm tra các giới hạn tối ưu hóa thời gian có đang hạn chế giao dịch không

### Bot gặp lỗi và dừng hoạt động
- Kiểm tra logs để xác định nguyên nhân
- Khởi động lại bot
- Nếu lỗi vẫn tiếp tục, chạy chẩn đoán hệ thống

## Lưu ý quan trọng

- Luôn bắt đầu với chế độ DEMO để kiểm tra chiến lược trước khi chuyển sang LIVE
- Đừng đặt quá nhiều vốn vào một giao dịch, quản lý rủi ro hợp lý
- Hiệu chỉnh các tham số Stop Loss và Take Profit phù hợp với cặp tiền bạn giao dịch
- Sử dụng backtest thường xuyên để đánh giá hiệu suất của chiến lược
- Phân tích sentiment chỉ nên được sử dụng như một yếu tố bổ sung, không phải yếu tố quyết định duy nhất
- Kết quả trong quá khứ không đảm bảo cho kết quả trong tương lai
