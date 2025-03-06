# HƯỚNG DẪN SỬ DỤNG BOT TRADING

## 1. Giới thiệu

Bot Trading là ứng dụng tự động phân tích thị trường và thực hiện giao dịch tiền điện tử thông qua Binance API. Bot được thiết kế với cấu trúc mô-đun và linh hoạt, hỗ trợ cả giao diện dòng lệnh (CLI) và giao diện đồ họa (GUI).

### 1.1. Chức năng chính

- Theo dõi thị trường tiền điện tử theo thời gian thực qua Binance API và WebSocket
- Phân tích dữ liệu sử dụng các chiến lược kỹ thuật với các chỉ báo MA và RSI
- Đưa ra tín hiệu giao dịch (mua/bán) dựa trên phân tích
- Thực hiện giao dịch tự động hoặc cần xác nhận
- Quản lý vị thế với stop loss, take profit và trailing stop
- Hiển thị biểu đồ dạng đường và dạng nến Nhật
- Theo dõi và phân tích hiệu suất giao dịch

### 1.2. Cấu trúc mô-đun

Bot được xây dựng theo mô hình Model-View-Controller (MVC) với các thành phần sau:

- **Market Controller**: Xử lý dữ liệu thị trường, biểu đồ, và phân tích kỹ thuật
- **Trade Controller**: Quản lý giao dịch mua/bán và theo dõi hiệu suất
- **Position Controller**: Quản lý vị thế, stop-loss, take-profit và trailing stop
- **Settings Controller**: Xử lý cấu hình và cài đặt của bot

## 2. Cài đặt và Thiết lập

### 2.1. Yêu cầu hệ thống

- Python 3.8 hoặc cao hơn
- Kết nối internet ổn định
- Tài khoản Binance (nếu giao dịch thực)

### 2.2. Cài đặt

1. Clone hoặc tải repository về máy
2. Cài đặt môi trường ảo:

   ```python
   python -m venv venv
   ```

3. Kích hoạt môi trường ảo:
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`
4. Cài đặt các thư viện cần thiết:

   ```python
   pip install -r requirements.txt
   ```

### 2.3. Cấu hình API Binance

1. Tạo API key từ tài khoản Binance của bạn
2. Sửa file `.env` và điền thông tin API:

   ```keyvalue
   BINANCE_API_KEY=your_api_key_here
   BINANCE_API_SECRET=your_api_secret_here
   ```

3. Đảm bảo API key có quyền đọc và quyền giao dịch (nếu bạn muốn giao dịch thật)

## 3. Sử dụng Bot

Bot có thể được sử dụng theo hai cách: giao diện dòng lệnh (CLI) hoặc giao diện đồ họa (GUI).

### 3.1. Giao diện dòng lệnh (CLI)

Để chạy bot với giao diện dòng lệnh:

```python
python main.py
```

#### Các phím tắt trong CLI

- **D** - Chuyển đổi giữa chế độ DEMO và LIVE
- **R** - Reset dữ liệu giao dịch
- **H** - Hiển thị trợ giúp
- **Q** - Thoát bot
- **Ctrl+C** - Dừng bot

### 3.2. Giao diện đồ họa (GUI)

Để chạy bot với giao diện đồ họa:

python
python gui_app.py
```

#### Các tab trong GUI

1. **Thông tin thị trường**: Hiển thị giá, chỉ báo và hiệu suất
2. **Biểu đồ**: Biểu đồ giá và chỉ báo kỹ thuật (hỗ trợ dạng đường và nến)
3. **Vị thế**: Quản lý vị thế mở, cài đặt stop-loss và take-profit
4. **Tín hiệu & Giao dịch**: Lịch sử tín hiệu và giao dịch thủ công
5. **Cài đặt**: Cấu hình API, chiến lược, tham số giao dịch và quản lý rủi ro

## 4. Quản lý Vị thế và Giao dịch

### 4.1. Mở vị thế

Vị thế mới được mở khi:

- Bot phát hiện tín hiệu BUY và đang chạy ở chế độ tự động
- Người dùng thực hiện giao dịch mua thủ công từ giao diện

Mỗi vị thế sẽ bao gồm:

- Entry price (giá vào lệnh)
- Số lượng
- Stop loss
- Take profit
- Trailing stop (nếu được kích hoạt)

### 4.2. Đóng vị thế

Vị thế có thể được đóng bởi:

- Kích hoạt stop loss
- Đạt mức take profit
- Kích hoạt trailing stop
- Tín hiệu SELL từ bot
- Đóng thủ công bởi người dùng

### 4.3. Trailing Stop

Trailing stop là tính năng tự động điều chỉnh điểm stop loss theo giá thị trường khi giá di chuyển có lợi cho vị thế. Khi kích hoạt:

- Điểm dừng lỗ sẽ tự động tăng khi giá tăng (đối với vị thế mua)
- Nếu giá giảm xuống điểm dừng lỗ mới, vị thế sẽ được đóng
- Giúp bảo vệ lợi nhuận đã đạt được trong khi vẫn cho phép vị thế tiếp tục tăng

## 5. Cấu hình và Tùy chỉnh

### 5.1. Cấu hình chung

Các cài đặt chính của bot nằm trong file `config/settings.py`:

```python
class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'  # Cặp tiền giao dịch
    QUANTITY = 1000              # Số lượng mặc định (DOGE)
    
    # Strategy Parameters
    SHORT_MA_PERIOD = 9          # Chu kỳ MA ngắn
    LONG_MA_PERIOD = 20          # Chu kỳ MA dài
    RSI_PERIOD = 14              # Chu kỳ RSI
    
    # Risk Management
    RISK_PERCENT_PER_TRADE = 1.0  # Rủi ro 1% tài khoản/giao dịch
    STOP_LOSS_PERCENT = 0.02      # Stop loss 2%
    TAKE_PROFIT_PERCENT = 0.04    # Take profit 4%
    USE_TRAILING_STOP = True      # Sử dụng trailing stop
    
    # Mode settings
    DEMO_MODE = True  # True = Giả lập, False = Giao dịch thật
    
    # Advanced trading settings
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 3  # Số lượng vị thế mở tối đa cùng một lúc
```

### 5.2. Chiến lược giao dịch

Bot hiện hỗ trợ các chiến lược sau:

#### Moving Average Crossover

- **Tín hiệu BUY**: Khi MA ngắn cắt lên trên MA dài
- **Tín hiệu SELL**: Khi MA ngắn cắt xuống dưới MA dài
- **Tham số**:
  - SHORT_MA_PERIOD: Chu kỳ đường MA ngắn
  - LONG_MA_PERIOD: Chu kỳ đường MA dài

#### RSI (Relative Strength Index)

- **Tín hiệu BUY**: Khi RSI vượt lên từ vùng quá bán
- **Tín hiệu SELL**: Khi RSI giảm từ vùng quá mua
- **Tham số**:
  - RSI_PERIOD: Chu kỳ tính RSI
  - RSI_OVERSOLD: Ngưỡng quá bán (thường là 30)
  - RSI_OVERBOUGHT: Ngưỡng quá mua (thường là 70)

## 6. Quản lý Rủi ro

Bot có các cơ chế quản lý rủi ro sau:

### 6.1. Kích thước vị thế dựa trên rủi ro

Bot tính toán kích thước vị thế dựa trên phần trăm rủi ro của tài khoản:

```
Kích thước vị thế = (Số dư tài khoản × Phần trăm rủi ro) ÷ Giá hiện tại
```

### 6.2. Stop Loss

Khi mở vị thế mới, bot tự động đặt stop loss ở mức giá thấp hơn giá vào lệnh một tỷ lệ phần trăm nhất định (mặc định là 2%).

### 6.3. Take Profit

Bot cũng tự động đặt take profit ở mức giá cao hơn giá vào lệnh một tỷ lệ phần trăm nhất định (mặc định là 4%).

### 6.4. Trailing Stop

Khi kích hoạt trailing stop, stop loss sẽ tự động điều chỉnh theo giá thị trường để bảo vệ lợi nhuận đã đạt được.

## 7. Chế độ Demo vs. Live

### 7.1. Chế độ Demo

- Không thực hiện giao dịch thật trên Binance
- Ghi lại các tín hiệu và giao dịch giả lập
- Tính toán lãi/lỗ dựa trên giao dịch giả lập
- An toàn để thử nghiệm chiến lược

### 7.2. Chế độ Live

- Thực hiện giao dịch thật trên Binance
- Cần API key có quyền giao dịch
- Có thể mất tiền thật nếu chiến lược không hiệu quả
- Nên bắt đầu với số tiền nhỏ khi mới sử dụng

## 8. Biểu đồ và Phân tích

### 8.1. Biểu đồ đường

- Hiển thị đơn giản về biến động giá
- Hiển thị MA ngắn và MA dài

### 8.2. Biểu đồ nến Nhật

- Hiển thị thông tin OHLC (Open-High-Low-Close)
- Giúp nhận diện các mô hình nến phổ biến

### 8.3. Tín hiệu trên biểu đồ

- Hiển thị các điểm BUY và SELL từ chiến lược
- Hiển thị các mức stop loss và take profit của vị thế đang mở

## 9. Lưu ý quan trọng

1. **Không bao giờ đầu tư số tiền bạn không thể mất**: Giao dịch tiền điện tử luôn có rủi ro
2. **Kiểm tra kỹ chiến lược trong chế độ Demo**: Chạy demo ít nhất vài tuần trước khi giao dịch thật
3. **Sử dụng API key an toàn**:
   - Chỉ cấp quyền cần thiết cho API key
   - Không chia sẻ API key với người khác
   - Đặt địa chỉ IP whitelist nếu có thể
4. **Theo dõi bot thường xuyên**: Đặc biệt khi mới bắt đầu chạy live
5. **Reset dữ liệu**: Sử dụng tính năng reset dữ liệu khi bạn muốn bắt đầu lại từ đầu

## 10. Khắc phục sự cố

### 10.1. Lỗi kết nối API

- Kiểm tra API key và secret
- Đảm bảo kết nối internet ổn định
- Kiểm tra IP có bị chặn không

### 10.2. Lỗi không thực hiện giao dịch

- Kiểm tra API key có quyền giao dịch không
- Kiểm tra số dư có đủ không
- Kiểm tra kích thước giao dịch có phù hợp không (quá nhỏ hoặc quá lớn)

### 10.3. Lỗi phân tích dữ liệu

- Đảm bảo có đủ dữ liệu lịch sử cho các chỉ báo
- Kiểm tra logs để xem thông báo lỗi cụ thể
