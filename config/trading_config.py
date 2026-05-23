"""Trading Configuration — symbol, quantity, mode, advanced settings"""

from config.base_config import BaseConfig


class TradingConfig(BaseConfig):
    # Trading Parameters
    TRADING_SYMBOL = 'DOGEUSDT'
    SCALPING_SYMBOLS = ['DOGEUSDT', '1000PEPEUSDT', 'FLOKIUSDT']  # Gia thap, volume cao
    QUANTITY = 100

    # Mode settings
    DEMO_MODE = False
    TRADING_MODE = 'spot'  # 'spot' hoac 'futures'
    LEVERAGE = 5           # 1-125, chi ap dung cho futures
    MARGIN_TYPE = 'ISOLATED'  # 'ISOLATED' hoac 'CROSSED'

    # Advanced trading settings - Scalping mode
    USE_STOP_LOSS = True
    USE_TAKE_PROFIT = True
    MAX_OPEN_TRADES = 5             # Nhieu lenh cung luc
    MIN_TIME_BETWEEN_POSITIONS = 0.5  # 30s giua cac lenh
    MIN_VOLUME_24H = 1000000

    # Smart Order Execution
    USE_LIMIT_ORDERS = True
    LIMIT_ORDER_TIMEOUT_SECONDS = 3

    # Volatility settings
    VOLATILITY_TIMEFRAME = 30
    MIN_VOLATILITY = 0.05

    # Trading fees
    TRADING_FEES = {
        'maker': 0.001,
        'taker': 0.001,
        'default': 0.001,
    }
