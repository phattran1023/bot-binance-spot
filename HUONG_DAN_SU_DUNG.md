# HƯỚNG DẪN SỬ DỤNG BOT TRADING

## 1. Giới thiệu

Bot Trading là ứng dụng tự động phân tích thị trường và thực hiện giao dịch tiền điện tử thông qua Binance API. Bot được thiết kế để hoạt động tự động và hỗ trợ cả giao diện dòng lệnh (CLI) và giao diện đồ họa (GUI).

### 1.1. Chức năng chính

- Theo dõi thị trường tiền điện tử theo thời gian thực qua Binance API
- Phân tích dữ liệu sử dụng các chiến lược kỹ thuật
- Đưa ra tín hiệu giao dịch (mua/bán) dựa trên phân tích
- Thực hiện giao dịch tự động hoặc cần xác nhận
- Quản lý rủi ro với stop loss và take profit
- Theo dõi và phân tích hiệu suất giao dịch

### 1.2. Cách thức hoạt động

Bot vận hành theo các bước sau:

1. Kết nối với Binance qua API
2. Theo dõi biến động giá theo thời gian thực qua websocket
3. Phân tích dữ liệu thị trường theo chiến lược đã cấu hình
4. Đưa ra tín hiệu giao dịch dựa trên kết quả phân tích
5. Thực hiện giao dịch tự động nếu đang ở chế độ LIVE
6. Ghi lại các giao dịch và tính toán hiệu suất 

## 2. Cài đặt và Thiết lập

### 2.1. Yêu cầu hệ thống

- Python 3.8 hoặc cao hơn
- Kết nối internet ổn định
- Tài khoản Binance (nếu giao dịch thực)

### 2.2. Cài đặt

1. Clone hoặc tải repository về máy
2. Cài đặt môi trường ảo:

   ```
   python -m venv venv
   ```

3. Kích hoạt môi trường ảo:
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`
4. Cài đặt các thư viện cần thiết:

   ```
   pip install -r requirements.txt
   ```

### 2.3. Cấu hình API Binance

1. Tạo API key từ tài khoản Binance của bạn
2. Sửa file `.env` và điền thông tin API:

   ```
   BINANCE_API_KEY=your_api_key_here
   BINANCE_API_SECRET=your_api_secret_here
   ```

3. Đảm bảo API key có quyền đọc và quyền giao dịch (nếu bạn muốn giao dịch thật)

## 3. Sử dụng Bot

Bot có thể được sử dụng qua hai cách: giao diện dòng lệnh (CLI) hoặc giao diện đồ họa (GUI).

### 3.1. Giao diện dòng lệnh (CLI)

Để chạy bot với giao diện dòng lệnh:

```
python main.py
```

#### Các phím tắt trong CLI

- **D** - Chuyển đổi giữa chế độ DEMO và LIVE
- **P** - Tạm dừng/tiếp tục cập nhật màn hình
- **S** - Xem lịch sử tín hiệu giao dịch
- **I** - Hiển thị thông tin chi tiết về bot
- **H** - Hiển thị trợ giúp
- **Q** - Thoát bot
- **Ctrl+C** - Dừng bot

#### Thông tin hiển thị

- Giá hiện tại và thông số thị trường 24h
- Các chỉ báo kỹ thuật (MA ngắn, MA dài)
- Tín hiệu gần đây
- Hiệu suất giao dịch (lãi/lỗ)

### 3.2. Giao diện đồ họa (GUI)

Để chạy bot với giao diện đồ họa:

```
python gui_app.py
```

#### Các tab trong GUI

1. **Thông tin thị trường**: Hiển thị giá, chỉ báo và hiệu suất
2. **Biểu đồ**: Biểu đồ giá và chỉ báo kỹ thuật
3. **Tín hiệu & Giao dịch**: Lịch sử tín hiệu và giao dịch thủ công
4. **Cài đặt**: Cấu hình API, chiến lược, tham số giao dịch và quản lý rủi ro

#### Chức năng chính trong GUI

- Bắt đầu/Dừng bot
- Chuyển đổi chế độ DEMO/LIVE
- Thực hiện giao dịch thủ công
- Cài đặt và tùy chỉnh chiến lược
- Theo dõi lệnh đang mở và lịch sử giao dịch

## 4. Cấu hình và Tùy chỉnh

### 4.1. Cấu hình chung

Các cài đặt chính của bot nằm trong file `config/settings.py`:

```python
class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'  # Cặp tiền giao dịch
    QUANTITY = 0.001             # Số lượng mặc định
    
    # Strategy Parameters
    SHORT_MA_PERIOD = 9          # Chu kỳ MA ngắn
    LONG_MA_PERIOD = 20          # Chu kỳ MA dài
    RSI_PERIOD = 14              # Chu kỳ RSI
    
    # Risk Management
    RISK_PERCENT_PER_TRADE = 1.0  # Rủi ro 1% tài khoản/giao dịch
    STOP_LOSS_PERCENT = 0.02      # Stop loss 2%
    TAKE_PROFIT_PERCENT = 0.04    # Take profit 4%
    
    # Mode settings
    DEMO_MODE = True  # True = Giả lập, False = Giao dịch thật
```

### 4.2. Chiến lược giao dịch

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

### 4.3. Quản lý rủi ro

Bot có các cơ chế quản lý rủi ro sau:

1. **Kích thước vị thế dựa trên rủi ro**: Tính toán số lượng dựa trên tỷ lệ phần trăm rủi ro của tài khoản
2. **Stop Loss**: Tự động đặt lệnh dừng lỗ khi mở vị thế
3. **Take Profit**: Tự động đặt lệnh chốt lời khi mở vị thế
4. **Giới hạn giao dịch**: Hạn chế số lượng giao dịch mở cùng lúc

## 5. Chế độ Demo vs. Live

### 5.1. Chế độ Demo

- Không thực hiện giao dịch thật
- Ghi lại các tín hiệu và giao dịch giả lập
- Tính toán lãi/lỗ dựa trên giao dịch giả lập
- An toàn để thử nghiệm chiến lược

### 5.2. Chế độ Live

- Thực hiện giao dịch thật trên Binance
- Cần API key có quyền giao dịch
- Có thể mất tiền thật nếu chiến lược không hiệu quả
- Nên bắt đầu với số tiền nhỏ khi mới sử dụng

## 6. Lưu ý quan trọng

1. **Không bao giờ đầu tư số tiền bạn không thể mất**: Giao dịch tiền điện tử luôn có rủi ro
2. **Kiểm tra kỹ chiến lược trong chế độ Demo**: Chạy demo ít nhất vài ngày trước khi giao dịch thật
3. **Sử dụng API key an toàn**:
   - Chỉ cấp quyền cần thiết cho API key
   - Không chia sẻ API key với người khác
   - Đặt địa chỉ IP whitelist nếu có thể
4. **Theo dõi bot thường xuyên**: Đặc biệt khi mới bắt đầu chạy live
5. **Cập nhật bot**: Thị trường thay đổi, đảm bảo bot luôn được cập nhật

## 7. Khắc phục sự cố

### 7.1. Lỗi kết nối API

- Kiểm tra API key và secret
- Đảm bảo kết nối internet ổn định
- Kiểm tra IP có bị chặn không

### 7.2. Lỗi không thực hiện giao dịch

- Kiểm tra API key có quyền giao dịch không
- Kiểm tra số dư có đủ không
- Kiểm tra kích thước giao dịch có phù hợp không (quá nhỏ hoặc quá lớn)

### 7.3. Lỗi phân tích dữ liệu

- Đảm bảo có đủ dữ liệu lịch sử cho các chỉ báo
- Kiểm tra logs để xem thông báo lỗi cụ thể

## 8. Liên hệ & Hỗ trợ

Nếu bạn cần hỗ trợ hoặc có câu hỏi:

- Tạo issue trên repository GitHub
- Liên hệ qua email: <your_email@example.com>
