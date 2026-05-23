import os
import json
import time
from config.settings import Config
from utils.logger import logger
from binance.client import Client

class SettingsController:
    def __init__(self):
        # Đảm bảo thư mục config tồn tại
        os.makedirs('config', exist_ok=True)
        self.config_file = 'config/user_settings.json'
    
    def get_api_config(self):
        """Lấy cấu hình API"""
        return {
            'api_key': Config.API_KEY or '',
            'api_secret': Config.API_SECRET or ''
        }
    
    def save_api_config(self, api_key, api_secret):
        """Lưu cấu hình API"""
        # Cập nhật vào Config
        Config.API_KEY = api_key
        Config.API_SECRET = api_secret
        
        # Lưu vào file
        self._save_config_to_file()
        
        return True
    
    def test_connection(self):
        """Test kết nối tới Binance API (testnet hoac mainnet)"""
        try:
            from binance.client import Client as BinanceClient
            if Config.DEMO_MODE:
                client = BinanceClient(Config.TESTNET_API_KEY, Config.TESTNET_API_SECRET)
                if hasattr(Config, 'TESTNET_FUTURES_URL'):
                    client.FUTURES_URL = Config.TESTNET_FUTURES_URL
            else:
                client = BinanceClient(Config.API_KEY, Config.API_SECRET)
            server_time = client.get_server_time()
            mode = 'TESTNET' if Config.DEMO_MODE else 'LIVE'
            logger.info(f"Ket noi thanh cong voi Binance API ({mode})! Server time: {server_time}")
            return True
        except Exception as e:
            logger.error(f"Loi ket noi toi Binance: {e}")
            return False
    
    def get_trading_params(self):
        """Lấy tham số giao dịch"""
        return {
            'symbol': Config.TRADING_SYMBOL,
            'quantity': Config.QUANTITY
        }
    
    def save_trading_params(self, symbol, quantity):
        """Lưu tham số giao dịch"""
        Config.TRADING_SYMBOL = symbol
        Config.QUANTITY = quantity
        
        # Lưu vào file
        self._save_config_to_file()
        
        return True
    
    def get_strategy_settings(self):
        """Lấy cài đặt chiến lược"""
        return {
            'strategy_name': Config.STRATEGY_NAME,
            'ma_short': Config.ENHANCED_MA_SHORT,
            'ma_long': Config.ENHANCED_MA_LONG,
            'ma_trend': Config.ENHANCED_MA_TREND,
            'rsi_period': Config.ENHANCED_RSI_PERIOD,
            'rsi_overbought': Config.ENHANCED_RSI_OVERBOUGHT,
            'rsi_oversold': Config.ENHANCED_RSI_OVERSOLD,
            'macd_fast': Config.ENHANCED_MACD_FAST,
            'macd_slow': Config.ENHANCED_MACD_SLOW,
            'macd_signal': Config.ENHANCED_MACD_SIGNAL,
            'min_confirmation': Config.ENHANCED_MIN_CONFIRMATION,
            'min_volatility': Config.ENHANCED_MIN_VOLATILITY
        }
    
    def save_strategy_settings(self, params):
        """Lưu cài đặt chiến lược Enhanced"""
        # Cập nhật các giá trị vào Config
        if 'ma_short' in params:
            Config.ENHANCED_MA_SHORT = params['ma_short']
        if 'ma_long' in params:
            Config.ENHANCED_MA_LONG = params['ma_long']
        if 'ma_trend' in params:
            Config.ENHANCED_MA_TREND = params['ma_trend']
        if 'rsi_period' in params:
            Config.ENHANCED_RSI_PERIOD = params['rsi_period']
        if 'rsi_overbought' in params:
            Config.ENHANCED_RSI_OVERBOUGHT = params['rsi_overbought']
        if 'rsi_oversold' in params:
            Config.ENHANCED_RSI_OVERSOLD = params['rsi_oversold']
        if 'macd_fast' in params:
            Config.ENHANCED_MACD_FAST = params['macd_fast']
        if 'macd_slow' in params:
            Config.ENHANCED_MACD_SLOW = params['macd_slow']
        if 'macd_signal' in params:
            Config.ENHANCED_MACD_SIGNAL = params['macd_signal']
        if 'min_confirmation' in params:
            Config.ENHANCED_MIN_CONFIRMATION = params['min_confirmation']
        if 'min_volatility' in params:
            Config.ENHANCED_MIN_VOLATILITY = params['min_volatility']
            
        # Lưu vào file
        self._save_config_to_file()
        
        return True
    
    def get_risk_settings(self):
        """Lấy cài đặt quản lý rủi ro"""
        return {
            'risk_percent': Config.RISK_PERCENT_PER_TRADE,
            'stop_loss_percent': Config.STOP_LOSS_PERCENT,
            'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
            'use_sl_tp': Config.USE_STOP_LOSS and Config.USE_TAKE_PROFIT,
            'trailing_stop': Config.USE_TRAILING_STOP
        }
    
    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop=False):
        """Lưu cài đặt quản lý rủi ro"""
        Config.RISK_PERCENT_PER_TRADE = risk_percent
        Config.STOP_LOSS_PERCENT = stop_loss
        Config.TAKE_PROFIT_PERCENT = take_profit
        Config.USE_STOP_LOSS = use_sl_tp
        Config.USE_TAKE_PROFIT = use_sl_tp
        Config.USE_TRAILING_STOP = trailing_stop
        
        # Lưu vào file
        self._save_config_to_file()
        
        return True
    
    def get_mode(self):
        """Lấy chế độ (TESTNET/LIVE)"""
        return Config.DEMO_MODE

    def set_mode(self, is_demo):
        """Đặt chế độ (TESTNET/LIVE)"""
        Config.DEMO_MODE = is_demo
        self._save_config_to_file()
        return True

    def get_futures_config(self):
        """Lấy cấu hình futures"""
        return {
            'trading_mode': getattr(Config, 'TRADING_MODE', 'spot'),
            'leverage': getattr(Config, 'LEVERAGE', 5),
            'margin_type': getattr(Config, 'MARGIN_TYPE', 'ISOLATED'),
        }

    def save_futures_config(self, trading_mode, leverage, margin_type):
        """Lưu cấu hình futures"""
        Config.TRADING_MODE = trading_mode
        Config.LEVERAGE = int(leverage)
        Config.MARGIN_TYPE = margin_type
        self._save_config_to_file()
        logger.info(f'Futures config saved: mode={trading_mode}, leverage={leverage}x, margin={margin_type}')
        return True
    
    def _save_config_to_file(self):
        """Lưu cấu hình ra file — ghi đè giá trị hiện tại, giữ key cũ."""
        try:
            # Doc file hien tai de giu cac key khong duoc quan ly boi hardcoded list
            try:
                with open(self.config_file, 'r') as f:
                    config_data = json.load(f)
            except Exception:
                config_data = {}

            # Cap nhat cac key duoc quan ly
            config_data.update({
                # API
                'API_KEY': Config.API_KEY,
                'API_SECRET': Config.API_SECRET,
                # Trading
                'TRADING_SYMBOL': Config.TRADING_SYMBOL,
                'QUANTITY': Config.QUANTITY,
                # Strategy
                'STRATEGY_NAME': Config.STRATEGY_NAME,
                'ENHANCED_MA_SHORT': Config.ENHANCED_MA_SHORT,
                'ENHANCED_MA_LONG': Config.ENHANCED_MA_LONG,
                'ENHANCED_MA_TREND': Config.ENHANCED_MA_TREND,
                'ENHANCED_RSI_PERIOD': Config.ENHANCED_RSI_PERIOD,
                'ENHANCED_RSI_OVERBOUGHT': Config.ENHANCED_RSI_OVERBOUGHT,
                'ENHANCED_RSI_OVERSOLD': Config.ENHANCED_RSI_OVERSOLD,
                'ENHANCED_MACD_FAST': Config.ENHANCED_MACD_FAST,
                'ENHANCED_MACD_SLOW': Config.ENHANCED_MACD_SLOW,
                'ENHANCED_MACD_SIGNAL': Config.ENHANCED_MACD_SIGNAL,
                'ENHANCED_BB_PERIOD': Config.ENHANCED_BB_PERIOD,
                'ENHANCED_BB_STD': Config.ENHANCED_BB_STD,
                'ENHANCED_MIN_CONFIRMATION': Config.ENHANCED_MIN_CONFIRMATION,
                'ENHANCED_MIN_VOLATILITY': Config.ENHANCED_MIN_VOLATILITY,
                # Risk
                'RISK_PERCENT_PER_TRADE': Config.RISK_PERCENT_PER_TRADE,
                'STOP_LOSS_PERCENT': Config.STOP_LOSS_PERCENT,
                'TAKE_PROFIT_PERCENT': Config.TAKE_PROFIT_PERCENT,
                'USE_STOP_LOSS': Config.USE_STOP_LOSS,
                'USE_TAKE_PROFIT': Config.USE_TAKE_PROFIT,
                'USE_TRAILING_STOP': Config.USE_TRAILING_STOP,
                'BREAKEVEN_ACTIVATION_PCT': getattr(Config, 'BREAKEVEN_ACTIVATION_PCT', 0.015),
                'PARTIAL_TP_ENABLED': getattr(Config, 'PARTIAL_TP_ENABLED', True),
                'PARTIAL_TP_PERCENT': getattr(Config, 'PARTIAL_TP_PERCENT', 0.025),
                'PARTIAL_TP_RATIO': getattr(Config, 'PARTIAL_TP_RATIO', 0.5),
                'USE_MTF_CONFIRMATION': getattr(Config, 'USE_MTF_CONFIRMATION', True),
                'MTF_TIMEFRAME': getattr(Config, 'MTF_TIMEFRAME', '5m'),
                # Limits
                'MAX_OPEN_TRADES': Config.MAX_OPEN_TRADES,
                'MIN_TIME_BETWEEN_POSITIONS': Config.MIN_TIME_BETWEEN_POSITIONS,
                # Mode
                'DEMO_MODE': Config.DEMO_MODE,
                'TRADING_MODE': getattr(Config, 'TRADING_MODE', 'spot'),
                'LEVERAGE': getattr(Config, 'LEVERAGE', 5),
                'MARGIN_TYPE': getattr(Config, 'MARGIN_TYPE', 'ISOLATED'),
            })

            with open(self.config_file, 'w') as f:
                json.dump(config_data, f, indent=4)
                
            logger.info(f"Đã lưu cấu hình vào {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi lưu cấu hình: {e}")
            return False
