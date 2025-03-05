# Trading Bot

Bot giao dịch tiền điện tử với cấu trúc mô-đun hóa và khả năng tùy chỉnh.

## Cấu trúc thư mục

```
/d:/BotTrading/
├── config/               # Cấu hình hệ thống
├── controllers/          # Các controller phân tách theo chức năng
│   ├── market_controller.py
│   ├── position_controller.py
│   ├── settings_controller.py
│   └── trade_controller.py
├── data/                 # Dữ liệu và bộ nhớ cục bộ
├── gui/                  # Giao diện đồ họa
│   ├── dialogs/          # Các hộp thoại
│   └── ...               # Các tab và UI elements
├── logs/                 # Bản ghi hoạt động
├── resources/            # Tài nguyên UI (ảnh, icon...)
├── risk/                 # Quản lý rủi ro
├── strategies/           # Các chiến lược giao dịch
├── trading/              # Module xử lý giao dịch
└── utils/                # Công cụ hỗ trợ
```

## Kiến trúc MVC

Bot được thiết kế theo mô hình MVC:

- **Model**: Các module trong thư mục `data`, `trading`, và `strategies`
- **View**: Các module trong thư mục `gui`
- **Controller**: Module `bot_controller.py` và các controller trong thư mục `controllers/`

## Các controller chuyên biệt

- **MarketController**: Xử lý dữ liệu thị trường, biểu đồ, và phân tích
- **TradeController**: Quản lý giao dịch mua/bán và theo dõi hiệu suất
- **PositionController**: Quản lý vị thế, stop-loss, và take-profit
- **SettingsController**: Xử lý cấu hình và cài đặt của bot

## Cách sử dụng

### Chế độ dòng lệnh (CLI)

```
python main.py
```

### Chế độ giao diện đồ họa (GUI)

```
python gui_app.py
```
