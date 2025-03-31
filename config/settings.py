import os
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'
    QUANTITY = 100
    
    # Strategy Parameters
    STRATEGY_NAME = 'enhanced'  # Changed from 'moving_average' to 'enhanced'
    
    # Moving Average Parameters
    SHORT_MA_PERIOD = 9
    LONG_MA_PERIOD = 21
    
    # RSI Parameters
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
    DEMO_MODE = True
    
    # Advanced trading settings
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 3
    MIN_VOLUME_24H = 1000000  # Minimum 24h volume in USD to trade a pair

    # Adaptive Parameters
    ADAPTIVE_PARAMETERS_ENABLED = False
    ADAPTIVE_UPDATE_INTERVAL = 30  # minutes
    ADAPTIVE_CONFIDENCE_THRESHOLD = 0.6  # 0-1
    ADAPTIVE_REGIMES_COUNT = 3  # Number of market regimes to detect
    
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

    @classmethod
    def load_config(cls):
        """Tải cài đặt từ file cấu hình nếu tồn tại"""
        try:
            # Tìm kiếm file cấu hình
            config_file = 'config_backup.json'
            if os.path.exists(config_file):
                with open(config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Cập nhật các cài đặt từ file
                for key, value in config_data.items():
                    if hasattr(cls, key):
                        setattr(cls, key, value)
                        print(f"Cập nhật cài đặt: {key} = {value}")
                
                # Ghi log rõ ràng hơn về chiến lược đã tải
                if 'STRATEGY_NAME' in config_data:
                    print(f"Đã tải chiến lược: {config_data['STRATEGY_NAME']}")
                    if config_data['STRATEGY_NAME'] == 'moving_average':
                        print(f"  MA ngắn: {config_data.get('SHORT_MA_PERIOD', cls.SHORT_MA_PERIOD)}")
                        print(f"  MA dài: {config_data.get('LONG_MA_PERIOD', cls.LONG_MA_PERIOD)}")
                    elif config_data['STRATEGY_NAME'] == 'rsi':
                        print(f"  RSI chu kỳ: {config_data.get('RSI_PERIOD', cls.RSI_PERIOD)}")
                        print(f"  RSI quá mua: {config_data.get('RSI_OVERBOUGHT', cls.RSI_OVERBOUGHT)}")
                        print(f"  RSI quá bán: {config_data.get('RSI_OVERSOLD', cls.RSI_OVERSOLD)}")
                
                print(f"Đã tải cấu hình từ {config_file}")
                return True
        except Exception as e:
            print(f"Lỗi khi tải cấu hình: {e}")
        return False

Config.load_config()
