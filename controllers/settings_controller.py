import json
import os
import time  # Thêm import time nếu chưa có
from config.settings import Config
from utils.logger import logger
from binance.client import Client

class SettingsController:
    def __init__(self, bot_controller=None):
        self.bot_controller = bot_controller
        # Đảm bảo rằng cấu hình được tải khi khởi tạo
        Config.load_config()
    
    def get_api_config(self):
        """Lấy cấu hình API"""
        return {
            'api_key': Config.API_KEY,
            'api_secret': Config.API_SECRET
        }
    
    # Cập nhật phương thức save_api_config để sử dụng mã hóa
    def save_api_config(self, api_key, api_secret):
        """Lưu cấu hình API"""
        try:
            # Kiểm tra API key trước khi lưu
            from binance.client import Client
            test_client = Client(api_key, api_secret)
            
            # Đồng bộ thời gian với Binance
            server_time = test_client.get_server_time()
            test_client.timestamp_offset = server_time['serverTime'] - int(time.time() * 1000)
            
            # Kiểm tra kết nối
            test_client.get_account()
            
            # Nếu không có lỗi, cập nhật file .env - Sử dụng mã hóa
            try:
                from utils.crypto_utils import CryptoUtils
                encryption_key = os.getenv('ENCRYPTION_KEY')
                
                if not encryption_key:
                    # Tạo key mã hóa mới nếu chưa có
                    encryption_key = CryptoUtils.generate_key().decode()
                    with open('.env', 'a') as f:
                        f.write(f"\nENCRYPTION_KEY={encryption_key}\n")
                    os.environ['ENCRYPTION_KEY'] = encryption_key
                
                # Mã hóa API key và secret
                encrypted_api_key = CryptoUtils.encrypt_data(api_key, encryption_key)
                encrypted_api_secret = CryptoUtils.encrypt_data(api_secret, encryption_key)
                
                # Lưu vào file cấu hình
                with open('config.json', 'w') as f:
                    json.dump({
                        'api_key_encrypted': encrypted_api_key,
                        'api_secret_encrypted': encrypted_api_secret
                    }, f, indent=4)
                    
            except ImportError:
                # Nếu không có module mã hóa, lưu theo cách cũ
                with open('.env', 'w') as f:
                    f.write(f"BINANCE_API_KEY={api_key}\n")
                    f.write(f"BINANCE_API_SECRET={api_secret}\n")
            
            # Cập nhật cấu hình
            Config.API_KEY = api_key
            Config.API_SECRET = api_secret
            
            logger.important("Đã cập nhật và lưu thông tin API key mới")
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
            # Chắc chắn rằng quantity không phải là None
            if quantity is None:
                quantity = 0.001  # Giá trị mặc định an toàn
                logger.debug("Đặt quantity mặc định = 0.001 thay vì None")
                
            # Cập nhật cấu hình
            Config.TRADING_SYMBOL = symbol
            Config.QUANTITY = quantity
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            logger.info(f"Đã lưu tham số giao dịch: Symbol={symbol}, Quantity={quantity}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi lưu tham số giao dịch: {e}")
            return False
    
    def update_trading_params(self, params):
        """Cập nhật tham số giao dịch"""
        try:
            if 'symbol' in params:
                Config.TRADING_SYMBOL = params['symbol']
            if 'quantity' in params:
                Config.QUANTITY = params['quantity']
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error updating trading params: {e}")
            return False

    def get_strategy_settings(self):
        """Lấy cài đặt chiến lược"""
        return {
            'strategy_name': Config.STRATEGY_NAME,
            'short_ma_period': Config.SHORT_MA_PERIOD,
            'long_ma_period': Config.LONG_MA_PERIOD,
            'rsi_period': Config.RSI_PERIOD
        }
    
    def save_strategy_settings(self, strategy_settings):
        """Lưu cài đặt chiến lược"""
        try:
            # Cập nhật cài đặt trong Config
            from config.settings import Config
            
            # Enhanced Strategy
            if 'ma_short' in strategy_settings:
                Config.ENHANCED_MA_SHORT = strategy_settings['ma_short']
            if 'ma_long' in strategy_settings:
                Config.ENHANCED_MA_LONG = strategy_settings['ma_long']
            if 'ma_trend' in strategy_settings:
                Config.ENHANCED_MA_TREND = strategy_settings['ma_trend']
            if 'rsi_period' in strategy_settings:
                Config.ENHANCED_RSI_PERIOD = strategy_settings['rsi_period']
            if 'rsi_overbought' in strategy_settings:
                Config.ENHANCED_RSI_OVERBOUGHT = strategy_settings['rsi_overbought']
            if 'rsi_oversold' in strategy_settings:
                Config.ENHANCED_RSI_OVERSOLD = strategy_settings['rsi_oversold']
            if 'macd_fast' in strategy_settings:
                Config.ENHANCED_MACD_FAST = strategy_settings['macd_fast']
            if 'macd_slow' in strategy_settings:
                Config.ENHANCED_MACD_SLOW = strategy_settings['macd_slow']
            if 'macd_signal' in strategy_settings:
                Config.ENHANCED_MACD_SIGNAL = strategy_settings['macd_signal']
            if 'min_confirmation' in strategy_settings:
                Config.ENHANCED_MIN_CONFIRMATION = strategy_settings['min_confirmation']
            if 'min_volatility' in strategy_settings:
                Config.ENHANCED_MIN_VOLATILITY = strategy_settings['min_volatility']
            
            # Lưu thay đổi vào file
            self._save_config_to_file()
            
            # Tạo một sự kiện hoặc thông báo để chiến lược hiện tại cập nhật tham số
            if self.bot_controller and hasattr(self.bot_controller, 'reinitialize_strategy'):
                self.bot_controller.reinitialize_strategy()
            
            logger.info(f"Đã lưu cài đặt chiến lược: {strategy_settings}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi lưu cài đặt chiến lược: {e}")
            return False

    def _convert_strategy_name(self, ui_strategy_name):
        """Convert UI strategy name to internal name used by the system"""
        # Luôn trả về "enhanced" bất kể đầu vào là gì
        return "enhanced"

    def get_risk_settings(self):
        """Lấy cài đặt quản lý rủi ro"""
        return {
            'risk_percent': Config.RISK_PERCENT_PER_TRADE,
            'stop_loss_percent': Config.STOP_LOSS_PERCENT,
            'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
            'use_sl_tp': Config.USE_STOP_LOSS and Config.USE_TAKE_PROFIT,
            'use_trailing_stop': Config.USE_TRAILING_STOP
        }
    
    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop=False):
        """Lưu cài đặt quản lý rủi ro"""
        try:
            logger.debug(f"Saving risk settings: risk={risk_percent}, sl={stop_loss}, tp={take_profit}, use_sl_tp={use_sl_tp}, trailing={trailing_stop}")
            
            Config.RISK_PERCENT_PER_TRADE = float(risk_percent)
            Config.STOP_LOSS_PERCENT = float(stop_loss)
            Config.TAKE_PROFIT_PERCENT = float(take_profit)
            Config.USE_STOP_LOSS = bool(use_sl_tp)
            Config.USE_TAKE_PROFIT = bool(use_sl_tp)
            Config.USE_TRAILING_STOP = bool(trailing_stop)
            
            # Lưu vào file cấu hình
            result = self._save_config_to_file()
            
            if result:
                logger.info("Risk settings saved successfully")
            else:
                logger.error("Failed to save risk settings to file")
                
            return result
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
    
    def _save_config_to_file(self, config_data=None):
        """Lưu cấu hình vào file"""
        try:
            if config_data is None:
                # Tạo config_data từ các thuộc tính có sẵn trong Config
                config_data = {}
                attributes_to_save = [
                    'TRADING_SYMBOL', 'QUANTITY', 'SHORT_MA_PERIOD', 'LONG_MA_PERIOD',
                    'RSI_PERIOD', 'RSI_OVERBOUGHT', 'RSI_OVERSOLD', 'RISK_PERCENT_PER_TRADE',
                    'STOP_LOSS_PERCENT', 'TAKE_PROFIT_PERCENT', 'USE_STOP_LOSS',
                    'USE_TAKE_PROFIT', 'USE_TRAILING_STOP', 'DEMO_MODE'
                    # Bỏ 'STRATEGY_NAME' khỏi danh sách này
                ]
                
                for attr in attributes_to_save:
                    if hasattr(Config, attr):
                        config_data[attr] = getattr(Config, attr)
                    else:
                        logger.debug(f"Thuộc tính '{attr}' không tồn tại trong Config")
            
            # Luôn đặt chiến lược thành Enhanced
            config_data['STRATEGY_NAME'] = 'enhanced'
            
            logger.debug(f"Writing risk settings to file: {config_data.get('RISK_PERCENT_PER_TRADE', 'N/A')}, "
                       f"{config_data.get('STOP_LOSS_PERCENT', 'N/A')}, {config_data.get('TAKE_PROFIT_PERCENT', 'N/A')}, "
                       f"{config_data.get('USE_STOP_LOSS', 'N/A')}, {config_data.get('USE_TRAILING_STOP', 'N/A')}")
            
            with open('config_backup.json', 'w') as f:
                json.dump(config_data, f, indent=4)
            
            logger.info("Đã lưu cấu hình vào file config_backup.json")
            return True
        except Exception as e:
            logger.error(f"Error saving config to file: {e}")
            return False

    def test_connection(self):
        """Kiểm tra kết nối tới Binance API"""
        try:
            # Tạo một client tạm thời để kiểm tra API key
            from binance.client import Client
            
            # Tạo client với tùy chọn timestamp_offset để đồng bộ thời gian
            test_client = Client(Config.API_KEY, Config.API_SECRET)
            
            # Đồng bộ thời gian với Binance trước
            server_time = test_client.get_server_time()
            test_client.timestamp_offset = server_time['serverTime'] - int(time.time() * 1000)
            
            # Thử lấy thông tin tài khoản để kiểm tra kết nối
            test_client.get_account()
            logger.info("Kết nối API thành công")
            return True
        except Exception as e:
            logger.error(f"Lỗi kết nối API: {e}")
            return False
