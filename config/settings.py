import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Telegram Bot Configuration
    TELEGRAM_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    TELEGRAM_CHAT_IDS = []
    TELEGRAM_ENABLED = True  # Enable Telegram notifications by default
    
    # Trading Configuration
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'
    QUANTITY = 100
    
    # Strategy Parameters
    STRATEGY_NAME = 'enhanced'  # Chỉ sử dụng Enhanced Strategy
    
    # Moving Average Parameters (giữ lại để tránh lỗi)
    SHORT_MA_PERIOD = 9
    LONG_MA_PERIOD = 21
    
    # RSI Parameters (giữ lại để tránh lỗi)
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70 
    RSI_OVERSOLD = 30
    
    # Enhanced Strategy Parameters
    ENHANCED_MA_SHORT = 9
    ENHANCED_MA_LONG = 21
    ENHANCED_MA_TREND = 50
    ENHANCED_RSI_PERIOD = 14
    ENHANCED_RSI_OVERBOUGHT = 70
    ENHANCED_RSI_OVERSOLD = 30
    ENHANCED_MACD_FAST = 12
    ENHANCED_MACD_SLOW = 26
    ENHANCED_MACD_SIGNAL = 9
    ENHANCED_BB_PERIOD = 20
    ENHANCED_BB_STD = 2.0
    ENHANCED_MIN_CONFIRMATION = 2  # Minimum confirmation candles for entry
    ENHANCED_MIN_VOLATILITY = 0.05  # Reduced from 0.15% to 0.05% to match current market volatility
    
    # Volatility calculation timeframe (số nến để tính biến động - dựa trên timeframe phút)
    VOLATILITY_TIMEFRAME = 30  # Reduced from 60 minutes to 30 minutes for quicker response
    
    # Risk Management
    RISK_PERCENT_PER_TRADE = 1.0
    STOP_LOSS_PERCENT = 0.02
    TAKE_PROFIT_PERCENT = 0.04
    USE_TRAILING_STOP = True
    TRAILING_STOP_OFFSET = 0.01  # 1%
    
    # Mode settings
    DEMO_MODE = False
    
    # Advanced trading settings
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 3  # Giới hạn số vị thế mở cho mỗi cặp
    MIN_TIME_BETWEEN_POSITIONS = 2  # Phút - khoảng thời gian tối thiểu giữa các vị thế
    MIN_VOLUME_24H = 1000000  # Minimum 24h volume in USD to trade a pair

    # Adaptive Parameters
    ADAPTIVE_PARAMETERS_ENABLED = False
    ADAPTIVE_UPDATE_INTERVAL = 30  # phút
    ADAPTIVE_CONFIDENCE_THRESHOLD = 0.6  # 0-1
    ADAPTIVE_REGIMES_COUNT = 3  # Số lượng chế độ thị trường để phát hiện
    
    NEWS_API_KEY=os.getenv('NEWS_API_KEY')

    # API keys cho phân tích sentiment
    TWITTER_API_KEY = os.getenv('TWITTER_API_KEY')
    TWITTER_API_SECRET = os.getenv('TWITTER_API_SECRET')
    TWITTER_ACCESS_TOKEN = os.getenv('TWITTER_ACCESS_TOKEN')
    TWITTER_ACCESS_SECRET = os.getenv('TWITTER_ACCESS_SECRET')

    REDDIT_CLIENT_ID = os.getenv('REDDIT_CLIENT_ID')
    REDDIT_CLIENT_SECRET = os.getenv('REDDIT_CLIENT_SECRET')
    REDDIT_USER_AGENT = os.getenv('REDDIT_USER_AGENT', 'bottrading-sentiment:v1.0')

    # Cấu hình phí giao dịch
    TRADING_FEES = {
        'maker': 0.001,  # 0.1% phí maker
        'taker': 0.001,  # 0.1% phí taker
        'default': 0.001  # Phí mặc định nếu không xác định được loại giao dịch
    }

    # Liquidity settings
    MIN_LIQUIDITY_SCORE = 40  # Điểm thanh khoản tối thiểu (0-100) để cho phép giao dịch
    CHECK_LIQUIDITY = True  # Bật/tắt kiểm tra thanh khoản trước khi giao dịch
    LIQUIDITY_CHECK_INTERVAL = 2  # Số giờ giữa các lần kiểm tra thanh khoản

    # Bảo vệ tài khoản tổng thể
    MAX_ACCOUNT_DRAWDOWN = 10.0  # Dừng giao dịch khi tài khoản giảm 10%
    ENABLE_DRAWDOWN_PROTECTION = True  # Bật/tắt tính năng bảo vệ drawdown
    DRAWDOWN_CALCULATION_DAYS = 30  # Số ngày để tính drawdown (so với giá trị cao nhất trong khoảng thời gian này)
    DRAWDOWN_RESET_ON_DEPOSIT = True  # Reset tính toán drawdown khi có tiền gửi vào tài khoản
    
    # Cài đặt thử lại API
    API_MAX_RETRIES = 3  # Số lần thử lại tối đa
    API_BASE_DELAY = 1.0  # Thời gian delay cơ bản (giây)
    API_MAX_DELAY = 15.0  # Thời gian delay tối đa (giây)

    # Cấu hình đa khung thời gian
    MULTI_TIMEFRAME_ENABLED = True  # Bật/tắt tính năng phân tích đa khung thời gian
    MULTI_TIMEFRAME_FRAMES = ["15m", "1h", "4h", "1d"]  # Các khung thời gian được sử dụng
    MULTI_TIMEFRAME_WEIGHTS = {
        "15m": 1,      # Trọng số cho khung thời gian 15 phút
        "1h": 1.5,     # Trọng số cho khung thời gian 1 giờ
        "4h": 2,       # Trọng số cho khung thời gian 4 giờ
        "1d": 3        # Trọng số cho khung thời gian 1 ngày
    }
    MULTI_TIMEFRAME_CONSENSUS_THRESHOLD = 0.65  # Ngưỡng đồng thuận để chấp nhận tín hiệu (65%)
    MULTI_TIMEFRAME_CONFLICT_TOLERANCE = 0.30  # Mức độ xung đột tối đa cho phép (30%)

    @classmethod
    def load_config(cls):
        """Tải cài đặt từ file cấu hình nếu tồn tại"""
        try:
            config_file = 'config/user_settings.json'
            
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Cập nhật các cài đặt từ file
                for key, value in config_data.items():
                    if hasattr(cls, key):
                        if key == 'STRATEGY_NAME':
                            continue
                        setattr(cls, key, value)
                
                # Thêm cài đặt thanh khoản vào config data nếu tồn tại trong file
                for key in ['MIN_LIQUIDITY_SCORE', 'CHECK_LIQUIDITY', 'LIQUIDITY_CHECK_INTERVAL']:
                    if key in config_data:
                        setattr(cls, key, config_data[key])
                
                # Thêm cài đặt mới vào config data nếu tồn tại trong file
                new_settings = [
                    'MAX_ACCOUNT_DRAWDOWN', 'ENABLE_DRAWDOWN_PROTECTION', 
                    'DRAWDOWN_CALCULATION_DAYS', 'DRAWDOWN_RESET_ON_DEPOSIT',
                    'API_MAX_RETRIES', 'API_BASE_DELAY', 'API_MAX_DELAY'
                ]
                
                for key in new_settings:
                    if key in config_data:
                        setattr(cls, key, config_data[key])
                
                # Luôn đảm bảo STRATEGY_NAME là "enhanced"
                cls.STRATEGY_NAME = 'enhanced'
                
                print(f"Đã tải cấu hình từ {config_file}")
                return True
            else:
                print("Không tìm thấy file cấu hình, sử dụng cài đặt mặc định")
                return False
                
        except Exception as e:
            print(f"Lỗi khi tải cấu hình: {e}")
        return False

    @classmethod
    def update_config(cls, key, value):
        """Cập nhật giá trị cấu hình và lưu vào file json"""
        setattr(cls, key, value)
        
        # Lưu vào file cấu hình
        config_data = {}
        try:
            with open('config/user_settings.json', 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            pass
            
        config_data[key] = value
        
        with open('config/user_settings.json', 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4)

# Tải cấu hình khi import module
Config.load_config()
