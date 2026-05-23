import json

from config.base_config import BaseConfig
from config.api_config import ApiConfig
from config.trading_config import TradingConfig
from config.strategy_config import StrategyConfig
from config.risk_config import RiskConfig
from config.network_config import NetworkConfig


class Config:
    """Config tổng hợp — kế thừa tất cả thuộc tính từ sub-configs.
    Duy trì backward compatibility voi Config cu (config.settings).
    """

    # Gom tat ca thuoc tinh tu cac sub-configs
    API_KEY = ApiConfig.API_KEY
    API_SECRET = ApiConfig.API_SECRET
    TESTNET_API_KEY = ApiConfig.TESTNET_API_KEY
    TESTNET_API_SECRET = ApiConfig.TESTNET_API_SECRET
    TESTNET_FUTURES_URL = ApiConfig.TESTNET_FUTURES_URL
    TESTNET_WS_FUTURES_URL = ApiConfig.TESTNET_WS_FUTURES_URL
    FUTURES_PRIVATE_WS_BASE = ApiConfig.FUTURES_PRIVATE_WS_BASE
    LISTENKEY_KEEPALIVE_MINUTES = ApiConfig.LISTENKEY_KEEPALIVE_MINUTES
    POSITION_MODE = ApiConfig.POSITION_MODE
    API_MAX_RETRIES = ApiConfig.API_MAX_RETRIES
    API_BASE_DELAY = ApiConfig.API_BASE_DELAY
    API_MAX_DELAY = ApiConfig.API_MAX_DELAY

    TRADING_SYMBOL = TradingConfig.TRADING_SYMBOL
    QUANTITY = TradingConfig.QUANTITY
    DEMO_MODE = TradingConfig.DEMO_MODE
    TRADING_MODE = TradingConfig.TRADING_MODE
    LEVERAGE = TradingConfig.LEVERAGE
    MARGIN_TYPE = TradingConfig.MARGIN_TYPE
    USE_STOP_LOSS = TradingConfig.USE_STOP_LOSS
    USE_TAKE_PROFIT = TradingConfig.USE_TAKE_PROFIT
    MAX_OPEN_TRADES = TradingConfig.MAX_OPEN_TRADES
    MIN_TIME_BETWEEN_POSITIONS = TradingConfig.MIN_TIME_BETWEEN_POSITIONS
    MIN_VOLUME_24H = TradingConfig.MIN_VOLUME_24H
    VOLATILITY_TIMEFRAME = TradingConfig.VOLATILITY_TIMEFRAME
    MIN_VOLATILITY = TradingConfig.MIN_VOLATILITY
    SCALPING_SYMBOLS = TradingConfig.SCALPING_SYMBOLS
    USE_LIMIT_ORDERS = TradingConfig.USE_LIMIT_ORDERS
    LIMIT_ORDER_TIMEOUT_SECONDS = TradingConfig.LIMIT_ORDER_TIMEOUT_SECONDS
    TRADING_FEES = TradingConfig.TRADING_FEES

    STRATEGY_NAME = StrategyConfig.STRATEGY_NAME
    SHORT_MA_PERIOD = StrategyConfig.SHORT_MA_PERIOD
    LONG_MA_PERIOD = StrategyConfig.LONG_MA_PERIOD
    RSI_PERIOD = StrategyConfig.RSI_PERIOD
    RSI_OVERBOUGHT = StrategyConfig.RSI_OVERBOUGHT
    RSI_OVERSOLD = StrategyConfig.RSI_OVERSOLD
    ENHANCED_MA_SHORT = StrategyConfig.ENHANCED_MA_SHORT
    ENHANCED_MA_LONG = StrategyConfig.ENHANCED_MA_LONG
    ENHANCED_MA_TREND = StrategyConfig.ENHANCED_MA_TREND
    ENHANCED_RSI_PERIOD = StrategyConfig.ENHANCED_RSI_PERIOD
    ENHANCED_RSI_OVERBOUGHT = StrategyConfig.ENHANCED_RSI_OVERBOUGHT
    ENHANCED_RSI_OVERSOLD = StrategyConfig.ENHANCED_RSI_OVERSOLD
    ENHANCED_MACD_FAST = StrategyConfig.ENHANCED_MACD_FAST
    ENHANCED_MACD_SLOW = StrategyConfig.ENHANCED_MACD_SLOW
    ENHANCED_MACD_SIGNAL = StrategyConfig.ENHANCED_MACD_SIGNAL
    ENHANCED_BB_PERIOD = StrategyConfig.ENHANCED_BB_PERIOD
    ENHANCED_BB_STD = StrategyConfig.ENHANCED_BB_STD
    ENHANCED_MIN_CONFIRMATION = StrategyConfig.ENHANCED_MIN_CONFIRMATION
    ENHANCED_MIN_VOLATILITY = StrategyConfig.ENHANCED_MIN_VOLATILITY
    USE_MTF_CONFIRMATION = StrategyConfig.USE_MTF_CONFIRMATION
    MTF_TIMEFRAME = StrategyConfig.MTF_TIMEFRAME

    RISK_PERCENT_PER_TRADE = RiskConfig.RISK_PERCENT_PER_TRADE
    STOP_LOSS_PERCENT = RiskConfig.STOP_LOSS_PERCENT
    TAKE_PROFIT_PERCENT = RiskConfig.TAKE_PROFIT_PERCENT
    USE_TRAILING_STOP = RiskConfig.USE_TRAILING_STOP
    TRAILING_STOP_OFFSET = RiskConfig.TRAILING_STOP_OFFSET
    BREAKEVEN_ACTIVATION_PCT = RiskConfig.BREAKEVEN_ACTIVATION_PCT
    BREAKEVEN_OFFSET_PCT = RiskConfig.BREAKEVEN_OFFSET_PCT
    PARTIAL_TP_ENABLED = RiskConfig.PARTIAL_TP_ENABLED
    PARTIAL_TP_PERCENT = RiskConfig.PARTIAL_TP_PERCENT
    PARTIAL_TP_RATIO = RiskConfig.PARTIAL_TP_RATIO
    MAX_ACCOUNT_DRAWDOWN = RiskConfig.MAX_ACCOUNT_DRAWDOWN
    ENABLE_DRAWDOWN_PROTECTION = RiskConfig.ENABLE_DRAWDOWN_PROTECTION
    DRAWDOWN_CALCULATION_DAYS = RiskConfig.DRAWDOWN_CALCULATION_DAYS
    DRAWDOWN_RESET_ON_DEPOSIT = RiskConfig.DRAWDOWN_RESET_ON_DEPOSIT
    MIN_LIQUIDITY_SCORE = RiskConfig.MIN_LIQUIDITY_SCORE
    CHECK_LIQUIDITY = RiskConfig.CHECK_LIQUIDITY
    LIQUIDITY_CHECK_INTERVAL = RiskConfig.LIQUIDITY_CHECK_INTERVAL
    MAX_DAILY_LOSS_PERCENT = RiskConfig.MAX_DAILY_LOSS_PERCENT
    MAX_CONSECUTIVE_LOSSES = RiskConfig.MAX_CONSECUTIVE_LOSSES
    PAUSE_AFTER_MAX_LOSS_MINUTES = RiskConfig.PAUSE_AFTER_MAX_LOSS_MINUTES

    @classmethod
    def load_config(cls):
        """Tai cai dat tu file cau hinh neu ton tai"""
        try:
            config_file = 'config/user_settings.json'
            config_data = BaseConfig.load_all()

            if config_data:
                for key, value in config_data.items():
                    if hasattr(cls, key):
                        setattr(cls, key, value)

                print(f'Da tai cau hinh tu {config_file}')
                return True
            else:
                print('Khong tim thay file cau hinh, su dung cai dat mac dinh')
                return False
        except Exception as e:
            print(f'Loi khi tai cau hinh: {e}')
        return False

    @classmethod
    def update_config(cls, key, value):
        """Cap nhat gia tri cau hinh va luu vao file json"""
        setattr(cls, key, value)

        config_data = {}
        try:
            with open('config/user_settings.json', 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            pass

        config_data[key] = value

        with open('config/user_settings.json', 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4)
