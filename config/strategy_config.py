"""Strategy Configuration — Enhanced Strategy parameters"""

from config.base_config import BaseConfig


class StrategyConfig(BaseConfig):
    # Strategy selection
    STRATEGY_NAME = 'enhanced'

    # Moving Average Parameters
    SHORT_MA_PERIOD = 9
    LONG_MA_PERIOD = 21

    # RSI Parameters
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30

    # Enhanced Strategy Parameters
    # Scalping-optimized: phản ứng nhanh, giao dịch nhiều, lợi nhuận nhỏ
    ENHANCED_MA_SHORT = 5       # MA ngắn nhanh hơn (từ 9)
    ENHANCED_MA_LONG = 13      # MA dài gần hơn để có nhiều giao cắt (từ 21)
    ENHANCED_MA_TREND = 50
    ENHANCED_RSI_PERIOD = 14
    ENHANCED_RSI_OVERBOUGHT = 65  # Nhạy hơn với bán (từ 70)
    ENHANCED_RSI_OVERSOLD = 35    # Nhạy hơn với mua (từ 30)
    ENHANCED_MACD_FAST = 12
    ENHANCED_MACD_SLOW = 26
    ENHANCED_MACD_SIGNAL = 9
    ENHANCED_BB_PERIOD = 20
    ENHANCED_BB_STD = 2.0
    ENHANCED_MIN_CONFIRMATION = 1  # Chỉ cần 1 lần confirm đã vào lệnh (từ 2)
    ENHANCED_MIN_VOLATILITY = 0.01

    # Multi-Timeframe Confirmation
    USE_MTF_CONFIRMATION = True
    MTF_TIMEFRAME = '5m'  # Khung lon hon de xac nhan trend
