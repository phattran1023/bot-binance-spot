import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # API Configuration
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')
    
    # Trading Parameters
    TRADING_SYMBOL = 'BTCUSDT'
    QUANTITY = 0.001  # Default BTC quantity
    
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
    ENHANCED_MIN_CONFIRMATION = 3
    ENHANCED_MIN_VOLATILITY = 0.5
    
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
    ADAPTIVE_PARAMETERS_ENABLED = True
    ADAPTIVE_UPDATE_INTERVAL = 30  # minutes
    ADAPTIVE_CONFIDENCE_THRESHOLD = 0.6  # 0-1
    ADAPTIVE_REGIMES_COUNT = 3  # Number of market regimes to detect
