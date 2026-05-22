import json

from config.base_config import BaseConfig
from config.api_config import ApiConfig
from config.trading_config import TradingConfig
from config.strategy_config import StrategyConfig
from config.risk_config import RiskConfig
from config.adaptive_config import AdaptiveConfig
from config.sentiment_config import SentimentConfig
from config.network_config import NetworkConfig


class Config:
    """Config tổng hợp — kế thừa tất cả thuộc tính từ sub-configs.
    Duy trì backward compatibility voi Config cu (config.settings).
    """

    # Gom tat ca thuoc tinh tu cac sub-configs
    API_KEY = ApiConfig.API_KEY
    API_SECRET = ApiConfig.API_SECRET
    API_MAX_RETRIES = ApiConfig.API_MAX_RETRIES
    API_BASE_DELAY = ApiConfig.API_BASE_DELAY
    API_MAX_DELAY = ApiConfig.API_MAX_DELAY

    TRADING_SYMBOL = TradingConfig.TRADING_SYMBOL
    QUANTITY = TradingConfig.QUANTITY
    DEMO_MODE = TradingConfig.DEMO_MODE
    USE_STOP_LOSS = TradingConfig.USE_STOP_LOSS
    USE_TAKE_PROFIT = TradingConfig.USE_TAKE_PROFIT
    MAX_OPEN_TRADES = TradingConfig.MAX_OPEN_TRADES
    MIN_TIME_BETWEEN_POSITIONS = TradingConfig.MIN_TIME_BETWEEN_POSITIONS
    MIN_VOLUME_24H = TradingConfig.MIN_VOLUME_24H
    VOLATILITY_TIMEFRAME = TradingConfig.VOLATILITY_TIMEFRAME
    MIN_VOLATILITY = TradingConfig.MIN_VOLATILITY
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

    RISK_PERCENT_PER_TRADE = RiskConfig.RISK_PERCENT_PER_TRADE
    STOP_LOSS_PERCENT = RiskConfig.STOP_LOSS_PERCENT
    TAKE_PROFIT_PERCENT = RiskConfig.TAKE_PROFIT_PERCENT
    USE_TRAILING_STOP = RiskConfig.USE_TRAILING_STOP
    TRAILING_STOP_OFFSET = RiskConfig.TRAILING_STOP_OFFSET
    MAX_ACCOUNT_DRAWDOWN = RiskConfig.MAX_ACCOUNT_DRAWDOWN
    ENABLE_DRAWDOWN_PROTECTION = RiskConfig.ENABLE_DRAWDOWN_PROTECTION
    DRAWDOWN_CALCULATION_DAYS = RiskConfig.DRAWDOWN_CALCULATION_DAYS
    DRAWDOWN_RESET_ON_DEPOSIT = RiskConfig.DRAWDOWN_RESET_ON_DEPOSIT
    MIN_LIQUIDITY_SCORE = RiskConfig.MIN_LIQUIDITY_SCORE
    CHECK_LIQUIDITY = RiskConfig.CHECK_LIQUIDITY
    LIQUIDITY_CHECK_INTERVAL = RiskConfig.LIQUIDITY_CHECK_INTERVAL

    ADAPTIVE_PARAMETERS_ENABLED = AdaptiveConfig.ADAPTIVE_PARAMETERS_ENABLED
    ADAPTIVE_UPDATE_INTERVAL = AdaptiveConfig.ADAPTIVE_UPDATE_INTERVAL
    ADAPTIVE_CONFIDENCE_THRESHOLD = AdaptiveConfig.ADAPTIVE_CONFIDENCE_THRESHOLD
    ADAPTIVE_REGIMES_COUNT = AdaptiveConfig.ADAPTIVE_REGIMES_COUNT
    MULTI_TIMEFRAME_ENABLED = AdaptiveConfig.MULTI_TIMEFRAME_ENABLED
    MULTI_TIMEFRAME_FRAMES = AdaptiveConfig.MULTI_TIMEFRAME_FRAMES
    MULTI_TIMEFRAME_WEIGHTS = AdaptiveConfig.MULTI_TIMEFRAME_WEIGHTS
    MULTI_TIMEFRAME_CONSENSUS_THRESHOLD = AdaptiveConfig.MULTI_TIMEFRAME_CONSENSUS_THRESHOLD
    MULTI_TIMEFRAME_CONFLICT_TOLERANCE = AdaptiveConfig.MULTI_TIMEFRAME_CONFLICT_TOLERANCE

    NEWS_API_KEY = SentimentConfig.NEWS_API_KEY
    TWITTER_API_KEY = SentimentConfig.TWITTER_API_KEY
    TWITTER_API_SECRET = SentimentConfig.TWITTER_API_SECRET
    TWITTER_ACCESS_TOKEN = SentimentConfig.TWITTER_ACCESS_TOKEN
    TWITTER_ACCESS_SECRET = SentimentConfig.TWITTER_ACCESS_SECRET
    REDDIT_CLIENT_ID = SentimentConfig.REDDIT_CLIENT_ID
    REDDIT_CLIENT_SECRET = SentimentConfig.REDDIT_CLIENT_SECRET
    REDDIT_USER_AGENT = SentimentConfig.REDDIT_USER_AGENT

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
