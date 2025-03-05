import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'
    QUANTITY = 1000  # DOGE
    
    # Strategy Parameters
    STRATEGY_NAME = "moving_average"  # 'moving_average' hoặc 'rsi'
    SHORT_MA_PERIOD = 9
    LONG_MA_PERIOD = 20
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30
    
    # Risk Management
    RISK_PERCENT_PER_TRADE = 1.0  # Risk 1% of account per trade
    STOP_LOSS_PERCENT = 0.02  # 2% stop loss
    TAKE_PROFIT_PERCENT = 0.04  # 4% take profit
    USE_TRAILING_STOP = True  # Sử dụng trailing stop
    TRAILING_STOP_OFFSET = 0.02  # Khoảng cách trailing stop (2%)
    
    # Mode settings
    DEMO_MODE = True  # Set to False for real trading
    
    # Advanced trading settings
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 3  # Maximum number of open trades at once
    MIN_VOLUME_24H = 1000000  # Minimum 24h volume in USD to trade a pair
