# HƯỚNG DẪN SỬ DỤNG BOT TRADING

## Mục lục

- [Giới thiệu](#giới-thiệu)
- [Cài đặt và Cấu hình](#cài-đặt-và-cấu-hình)
- [Giao diện chính](#giao-diện-chính)
- [Các tab chức năng](#các-tab-chức-năng)
  - [1. Thông tin thị trường](#1-thông-tin-thị-trường)
  - [2. Biểu đồ](#2-biểu-đồ)
  - [3. Tín hiệu & Giao dịch](#3-tín-hiệu--giao-dịch)
  - [4. Vị thế](#4-vị-thế)
  - [5. Tham số động](#5-tham-số-động)
  - [6. Sentiment](#6-sentiment)
  - [7. Cài đặt](#7-cài-đặt)
- [Cấu hình chiến lược giao dịch](#cấu-hình-chiến-lược-giao-dịch)
- [Quản lý rủi ro](#quản-lý-rủi-ro)
- [Tính năng nâng cao](#tính-năng-nâng-cao)
- [Xử lý sự cố](#xử-lý-sự-cố)
- [Lưu ý quan trọng](#lưu-ý-quan-trọng)

## Giới thiệu

Bot Trading là phần mềm giao dịch tự động tiền điện tử trên sàn Binance, hỗ trợ nhiều chiến lược giao dịch và tính năng thông minh như phân tích thị trường, tối ưu hóa thời điểm giao dịch, phân tích tâm lý thị trường và tự động điều chỉnh tham số dựa trên giai đoạn thị trường.

### Tính năng chính

- Giao dịch tự động hoặc bán tự động
- Phân tích kỹ thuật với nhiều chỉ báo
- Phân tích tâm lý thị trường từ mạng xã hội và tin tức
- Thích ứng thông minh với các giai đoạn thị trường khác nhau
- Tối ưu hóa thời điểm giao dịch
- Quản lý vị thế và rủi ro
- Chế độ DEMO và LIVE
- Công cụ backtest và phân tích hiệu suất
- Lưu và phân tích lịch sử tín hiệu

## Cài đặt và Cấu hình

### Cài đặt phần mềm

1. Cài đặt Python 3.8 trở lên
2. Cài đặt các thư viện cần thiết: `pip install -r requirements.txt`
3. Khởi động ứng dụng bằng lệnh: `python main.py`

### Cấu hình API Binance

1. Đăng nhập vào tài khoản Binance của bạn
2. Vào phần **API Management** và tạo API key mới
3. Đảm bảo bật quyền **Enable Reading** và **Enable Spot & Margin Trading**
4. Lưu API Key và Secret Key
5. Trong Bot Trading, vào tab **Cài đặt** > **API** và nhập API Key và Secret Key
6. Nhấn **Lưu** và **Kiểm tra kết nối** để xác minh

## Giao diện chính

Giao diện chính của Bot Trading gồm các phần sau:

### Thanh tiêu đề và menu

- **Tệp**: Truy cập cài đặt và thoát ứng dụng
- **Công cụ**: Chức năng backtest và chẩn đoán hệ thống
- **Trợ giúp**: Hướng dẫn sử dụng và thông tin về phần mềm

### Thanh điều khiển

- **Bắt đầu**: Khởi động bot
- **Dừng**: Dừng hoạt động của bot
- **Chuyển chế độ**: Chuyển đổi giữa chế độ DEMO và LIVE

### Thanh trạng thái

- **Trạng thái kết nối**: Hiển thị trạng thái kết nối đến Binance API
- **Chế độ**: DEMO hoặc LIVE
- **Thời gian**: Thời gian hệ thống hiện tại

## Các tab chức năng

### 1. Thông tin thị trường

Hiển thị thông tin thị trường của cặp tiền đang giao dịch:

- **Thông tin thị trường**: Hiển thị Symbol, giá hiện tại, % thay đổi, giá cao nhất và thấp nhất trong 24h, khối lượng giao dịch.
- **Phân tích**: Hiển thị các chỉ báo MA ngắn, MA dài, RSI và tín hiệu hiện tại. Nút "Làm mới phân tích" cho phép tính toán lại các chỉ báo dựa trên dữ liệu mới nhất.
- **Lịch sử tín hiệu**: Hiển thị các tín hiệu giao dịch gần đây, bao gồm thời gian, loại tín hiệu, giá và các chỉ báo.
- **Lãi/lỗ**: Hiển thị tổng giá trị mua, bán và lãi/lỗ hiện tại.
- **Lưu và phân tích dữ liệu**: Phần này cho phép:
  - **Xuất tín hiệu (JSON)**: Lưu lịch sử tín hiệu vào tệp JSON để phân tích sau.
  - **Phân tích tín hiệu**: Phân tích dữ liệu từ tệp JSON đã lưu, tạo báo cáo và biểu đồ.
  - **Xóa lịch sử tín hiệu**: Xóa tất cả lịch sử tín hiệu hiện tại.

### 2. Biểu đồ

Hiển thị biểu đồ giá theo thời gian với các tùy chọn:

- **Khung thời gian**: 1 phút, 5 phút, 15 phút, 1 giờ, 4 giờ, 1 ngày. Chọn khung thời gian để hiển thị dữ liệu phù hợp với chiến lược giao dịch của bạn.
- **Số lượng nến hiển thị**: 50, 100, 200, 500. Điều chỉnh để xem nhiều hoặc ít dữ liệu lịch sử hơn.
- **Kiểu biểu đồ**:
  - **Đường**: Hiển thị biểu đồ đường đơn giản cho giá và các đường MA
  - **Nến**: Hiển thị biểu đồ nến truyền thống
  - **Cả hai**: Kết hợp cả biểu đồ nến và đường MA
- **Biểu đồ chính**: Hiển thị giá và các đường MA theo kiểu đã chọn
- **Biểu đồ tín hiệu**: Hiển thị các tín hiệu mua/bán dưới biểu đồ chính, giúp dễ dàng xác định thời điểm bot đã đưa ra tín hiệu

### 3. Tín hiệu & Giao dịch

Hiển thị lịch sử các tín hiệu giao dịch và giao dịch đã thực hiện:

- **Lịch sử tín hiệu**: Hiển thị thời gian, loại tín hiệu (BUY/SELL/HOLD), giá, và các chỉ báo liên quan khi tín hiệu được tạo.
- **Giao dịch thủ công**: Cho phép đặt lệnh mua/bán thủ công với các tùy chọn:
  - Hiển thị giá hiện tại và chế độ giao dịch (DEMO/LIVE)
  - Nhập số lượng muốn giao dịch
  - Nút MUA/BÁN để thực hiện giao dịch thủ công
- **Nút chức năng**:
  - **Xuất tín hiệu (JSON)**: Lưu lịch sử tín hiệu vào tệp JSON để phân tích sau.
  - **Phân tích tín hiệu**: Mở công cụ phân tích dữ liệu tín hiệu đã lưu.
  - **Xóa tín hiệu**: Xóa toàn bộ lịch sử tín hiệu hiện tại.

### 4. Vị thế

Quản lý các vị thế đang mở và lịch sử vị thế:

- **Tóm tắt vị thế**: Hiển thị số lượng vị thế đang mở, tổng giá trị, và tổng lãi/lỗ hiện tại.
- **Vị thế đang mở**: Bảng hiển thị các vị thế đang mở với thông tin:
  - ID vị thế, Symbol, giá vào, số lượng, giá trị, lãi/lỗ hiện tại, trạng thái
  - Nút **Đóng vị thế đã chọn**: Đóng vị thế hiện đang chọn trong bảng
  - Nút **Điều chỉnh SL/TP**: Mở hộp thoại điều chỉnh Stop Loss và Take Profit cho vị thế đã chọn
- **Lịch sử vị thế**: Hiển thị các vị thế đã đóng với thông tin:
  - ID, Symbol, giá vào, giá ra, số lượng, thời gian vào, thời gian ra, lãi/lỗ

### 5. Tham số động

Quản lý việc tự động điều chỉnh tham số dựa trên giai đoạn thị trường:

#### 5.1. Tổng quan

- **Thông tin chung**: Hiển thị trạng thái bật/tắt, giai đoạn thị trường hiện tại và độ tin cậy.
- **Điều kiện thị trường gần đây**: Hiển thị lịch sử các giai đoạn thị trường đã phát hiện, thời gian và độ tin cậy.
- **Tham số chiến lược hiện tại**: Hiển thị các tham số được áp dụng cho chiến lược hiện tại, như MA ngắn, MA dài, RSI, vv.

#### 5.2. Lịch sử

- **Bảng lịch sử**: Hiển thị lịch sử thay đổi tham số theo thời gian, giai đoạn thị trường, chiến lược, và độ tin cậy.
- **Nút làm mới dữ liệu**: Cập nhật dữ liệu mới nhất từ hệ thống.

#### 5.3. Giai đoạn thị trường

- **Chọn giai đoạn**: Cho phép chọn một giai đoạn thị trường cụ thể để xem thông tin chi tiết.
- **Thông tin giai đoạn**: Hiển thị mô tả chi tiết về giai đoạn thị trường đã chọn.
- **Tham số tối ưu**: Hiển thị các tham số được tối ưu hóa cho giai đoạn đã chọn, bao gồm:
  - Tham số Moving Average (MA ngắn, MA dài)
  - Tham số RSI (chu kỳ, ngưỡng quá mua, ngưỡng quá bán)
  - Tham số quản lý rủi ro (Stop Loss, Take Profit)

#### 5.4. Cài đặt

- **Bật/tắt chức năng**: Cho phép bật hoặc tắt chức năng tham số động.
- **Cài đặt phát hiện giai đoạn**:
  - Ngưỡng độ tin cậy: Chọn mức độ tin cậy yêu cầu (Thấp, Trung bình, Cao, Rất cao)
  - Thời gian cập nhật: Chọn tần suất cập nhật phát hiện giai đoạn thị trường
- **Nút hành động**:
  - **Huấn luyện lại**: Huấn luyện lại bộ phát hiện giai đoạn thị trường với dữ liệu mới nhất
  - **Đặt lại về mặc định**: Đặt lại tất cả tham số về giá trị mặc định

#### 5.5. Tối ưu hóa thời điểm

- **Trạng thái hiện tại**: Hiển thị thông tin về thời điểm hiện tại, hệ số điều chỉnh vị thế, và trạng thái giao dịch.
- **Tối ưu hóa thời điểm giao dịch**: Các tùy chọn để bật/tắt tối ưu hóa và cấu hình:
  - Bật tối ưu hóa thời điểm giao dịch
  - Hạn chế giao dịch vào thời điểm kém hiệu quả
  - Điều chỉnh kích thước vị thế theo thời điểm
  - Tăng tối đa/Giảm tối đa: Cấu hình tỷ lệ điều chỉnh kích thước vị thế
- **Nút phân tích**:
  - **Phân tích dữ liệu giao dịch**: Phân tích hiệu suất giao dịch theo thời gian
  - **Xóa phân tích**: Xóa dữ liệu phân tích đã lưu
- **Kết quả phân tích**:
  - Biểu đồ hiệu suất theo giờ trong ngày
  - Bảng hiển thị thời điểm tốt nhất/kém nhất để giao dịch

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

### Cài đặt rủi ro

- **Risk Percent Per Trade**: Phần trăm tài sản rủi ro trên mỗi giao dịch (%)
- **Stop Loss Percent**: Mức dừng lỗ (%)
- **Take Profit Percent**: Mức chốt lời (%)
- **Use Trailing Stop**: Sử dụng trailing stop (tự động điều chỉnh mức dừng lỗ khi giá di chuyển có lợi)
- **Trailing Stop Offset**: Khoảng cách giữa giá hiện tại và trailing stop (%)

### Điều chỉnh vị thế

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
