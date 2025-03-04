import json
import os
from config.settings import Config
from utils.logger import logger
from binance.client import Client

class SettingsController:
    def __init__(self):
        pass
    
    def get_api_config(self):
        """Lấy cấu hình API"""
        return {
            'api_key': Config.API_KEY,
            'api_secret': Config.API_SECRET
        }
    
    def save_api_config(self, api_key, api_secret):
        """Lưu cấu hình API"""
        try:
            # Kiểm tra API key trước khi lưu
            test_client = Client(api_key, api_secret)
            test_client.get_account()
            
            # Nếu không có lỗi, cập nhật file .env
            with open('.env', 'w') as f:
                f.write(f"BINANCE_API_KEY={api_key}\n")
                f.write(f"BINANCE_API_SECRET={api_secret}\n")
            
            # Cập nhật cấu hình
            Config.API_KEY = api_key
            Config.API_SECRET = api_secret
            
            return True
        except Exception as e:
            logger.error(f"Error saving API config: {e}")
            return False
    
    def get_trading_params(self):
        """Lấy tham số giao dịch"""
        return {
            'symbol': Config.TRADING_SYMBOL,
            'quantity': Config.QUANTITY
        }
    
    def save_trading_params(self, symbol, quantity):
        """Lưu tham số giao dịch"""
        try:
            Config.TRADING_SYMBOL = symbol
            Config.QUANTITY = quantity
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving trading params: {e}")
            return False
    
    def get_strategy_settings(self):
        """Lấy cài đặt chiến lược"""
        return {
            'short_ma_period': Config.SHORT_MA_PERIOD,
            'long_ma_period': Config.LONG_MA_PERIOD,
            'rsi_period': Config.RSI_PERIOD
        }
    
    def save_strategy_settings(self, short_ma, long_ma, rsi_period):
        """Lưu cài đặt chiến lược"""
        try:
            Config.SHORT_MA_PERIOD = short_ma
            Config.LONG_MA_PERIOD = long_ma
            Config.RSI_PERIOD = rsi_period
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving strategy settings: {e}")
            return False
    
    def get_risk_settings(self):
        """Lấy cài đặt quản lý rủi ro"""
        return {
            'risk_percent': Config.RISK_PERCENT_PER_TRADE,
            'stop_loss_percent': Config.STOP_LOSS_PERCENT,
            'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
            'use_sl_tp': Config.USE_STOP_LOSS and Config.USE_TAKE_PROFIT,
            'use_trailing_stop': Config.USE_TRAILING_STOP
        }
    
    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp, use_trailing_stop):
        """Lưu cài đặt quản lý rủi ro"""
        try:
            Config.RISK_PERCENT_PER_TRADE = risk_percent
            Config.STOP_LOSS_PERCENT = stop_loss
            Config.TAKE_PROFIT_PERCENT = take_profit
            Config.USE_STOP_LOSS = use_sl_tp
            Config.USE_TAKE_PROFIT = use_sl_tp
            Config.USE_TRAILING_STOP = use_trailing_stop
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving risk settings: {e}")
            return False
    
    def get_mode(self):
        """Lấy chế độ bot (DEMO/LIVE)"""
        return Config.DEMO_MODE
    
    def set_mode(self, is_demo):
        """Đặt chế độ bot (DEMO/LIVE)"""
        Config.DEMO_MODE = is_demo
        logger.info(f"Đã chuyển sang chế độ {'DEMO' if is_demo else 'LIVE'}")
        return True
    
    def _save_config_to_file(self):
        """Lưu cấu hình vào file"""
        try:
            config_data = {
                'TRADING_SYMBOL': Config.TRADING_SYMBOL,
                'QUANTITY': Config.QUANTITY,
                'SHORT_MA_PERIOD': Config.SHORT_MA_PERIOD,
                'LONG_MA_PERIOD': Config.LONG_MA_PERIOD,
                'RSI_PERIOD': Config.RSI_PERIOD,
                'RISK_PERCENT_PER_TRADE': Config.RISK_PERCENT_PER_TRADE,
                'STOP_LOSS_PERCENT': Config.STOP_LOSS_PERCENT,
                'TAKE_PROFIT_PERCENT': Config.TAKE_PROFIT_PERCENT,
                'USE_STOP_LOSS': Config.USE_STOP_LOSS,
                'USE_TAKE_PROFIT': Config.USE_TAKE_PROFIT,
                'USE_TRAILING_STOP': Config.USE_TRAILING_STOP,
                'DEMO_MODE': Config.DEMO_MODE
            }
            
            with open('config_backup.json', 'w') as f:
                json.dump(config_data, f, indent=4)
                
            return True
        except Exception as e:
            logger.error(f"Error saving config to file: {e}")
            return False
