"""Trading Configuration — symbol, quantity, mode, advanced settings"""

from config.base_config import BaseConfig


class TradingConfig(BaseConfig):
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'
    QUANTITY = 100

    # Mode settings
    DEMO_MODE = False

    # Advanced trading settings - Scalping mode
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 5             # Nhiều lệnh cùng lúc hơn (từ 3)
    MIN_TIME_BETWEEN_POSITIONS = 0.5  # Chỉ 30s giữa các lệnh (từ 2 phút)
    MIN_VOLUME_24H = 1000000

    # Volatility settings
    VOLATILITY_TIMEFRAME = 30
    MIN_VOLATILITY = 0.05

    # Trading fees
    TRADING_FEES = {
        'maker': 0.001,
        'taker': 0.001,
        'default': 0.001,
    }
