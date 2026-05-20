import pandas as pd
import time
import threading
from datetime import datetime, timedelta
from utils.logger import logger
from adaptive.strategy_manager import AdaptiveStrategyManager
from config.settings import Config

class AdaptiveIntegration:
    """
    Tích hợp chức năng thích ứng vào bot trading
    """
    
    def __init__(self, bot_controller):
        """
        Khởi tạo tích hợp thích ứng
        
        Parameters:
        -----------
        bot_controller : BotController
            Trình điều khiển bot
        """
        self.bot_controller = bot_controller
        self.market_data = bot_controller.market_controller.market_data_obj
        self.trade_executor = bot_controller.trade_controller.trade_executor
        self.adaptive_manager = AdaptiveStrategyManager(self.market_data, self.trade_executor)
        self.last_update_time = datetime.now()
        self.update_interval = timedelta(minutes=Config.ADAPTIVE_UPDATE_INTERVAL if hasattr(Config, 'ADAPTIVE_UPDATE_INTERVAL') else 30)
        # Sử dụng cài đặt từ Config thay vì mặc định là True
        self.enabled = Config.ADAPTIVE_PARAMETERS_ENABLED if hasattr(Config, 'ADAPTIVE_PARAMETERS_ENABLED') else False
        self.initialized = False
        self.training_in_progress = False
        self.market_conditions = []  # Lưu trữ điều kiện thị trường gần đây
        
    def initialize(self):
        """Khởi tạo quản lý chiến lược thích ứng"""
        if self.initialized:
            return True
            
        try:
            # Khởi tạo chiến lược mặc định
            if not self.adaptive_manager.initialize('enhanced'):
                logger.error("Không thể khởi tạo chiến lược mặc định")
                return False
                
            self.initialized = True
            logger.info(f"Đã khởi tạo tích hợp thích ứng (Chế độ: {'BẬT' if self.enabled else 'TẮT'})")
            
            # Chỉ huấn luyện và phát hiện nếu tính năng được bật
            if self.enabled:
                # Tự động huấn luyện bộ phát hiện giai đoạn thị trường nếu có đủ dữ liệu
                self._train_regime_detector_async()
                
                # Phát hiện giai đoạn thị trường hiện tại ngay khi khởi tạo
                try:
                    symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
                    recent_data = self._get_historical_data(symbol, days=30)
                    
                    if recent_data is not None and len(recent_data) >= 30:
                        self.adaptive_manager.update(recent_data)
                        logger.info("Đã phát hiện giai đoạn thị trường ban đầu")
                except Exception as e:
                    logger.error(f"Lỗi khi phát hiện giai đoạn thị trường ban đầu: {e}")
                    
            return True
        except Exception as e:
            logger.error(f"Lỗi khi khởi tạo tích hợp thích ứng: {e}")
            return False
        
    def _train_regime_detector_async(self):
        """Huấn luyện bộ phát hiện giai đoạn thị trường trong luồng riêng"""
        if self.training_in_progress:
            logger.warning("Đang có quá trình huấn luyện khác đang chạy")
            return False
            
        try:
            # Lấy dữ liệu lịch sử
            symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            historical_data = self._get_historical_data(symbol)
            
            if historical_data is None or len(historical_data) < 100:
                logger.warning("Không đủ dữ liệu để huấn luyện bộ phát hiện giai đoạn thị trường")
                return False
                
            # Đánh dấu đang huấn luyện
            self.training_in_progress = True
            
            # Tạo luồng mới để huấn luyện
            training_thread = threading.Thread(
                target=self._do_training,
                args=(historical_data,)
            )
            training_thread.daemon = True
            training_thread.start()
            
            logger.info("Đã bắt đầu huấn luyện bộ phát hiện giai đoạn thị trường trong nền")
            return True
            
        except Exception as e:
            logger.error(f"Lỗi khi bắt đầu huấn luyện: {e}")
            self.training_in_progress = False
            return False
    
    def _do_training(self, historical_data):
        """Thực hiện huấn luyện trong một luồng riêng"""
        try:
            logger.info("Bắt đầu huấn luyện bộ phát hiện giai đoạn thị trường")
            success = self.adaptive_manager.train_regime_detector(historical_data)
            
            if success:
                logger.info("Huấn luyện bộ phát hiện giai đoạn thị trường thành công")
            else:
                logger.warning("Huấn luyện bộ phát hiện giai đoạn thị trường thất bại")
                
        except Exception as e:
            logger.error(f"Lỗi trong quá trình huấn luyện: {e}")
            
        finally:
            self.training_in_progress = False
    
    def _get_historical_data(self, symbol, days=120, interval='1d'):
        """Lấy dữ liệu lịch sử cho huấn luyện"""
        try:
            # Lấy dữ liệu từ Binance
            client = self.bot_controller.client
            
            if not client:
                logger.error("Client Binance không khả dụng")
                return None
                
            end_time = int(time.time() * 1000)  # Thời gian hiện tại (ms)
            start_time = end_time - (days * 24 * 60 * 60 * 1000)  # Thời gian cách đây days ngày
            
            try:
                klines = client.get_historical_klines(
                    symbol, interval, start_time, end_time
                )
            except Exception as e:
                # Xử lý lỗi API cụ thể
                logger.error(f"Lỗi khi lấy dữ liệu từ Binance API: {e}")
                # Thử lại với timeframe nhỏ hơn nếu là vấn đề về giới hạn
                if "timeout" in str(e).lower() or "limit" in str(e).lower():
                    logger.info(f"Thử lại với khoảng thời gian ngắn hơn (30 ngày)")
                    new_start_time = end_time - (30 * 24 * 60 * 60 * 1000)
                    try:
                        klines = client.get_historical_klines(
                            symbol, interval, new_start_time, end_time
                        )
                    except:
                        logger.error("Không thể lấy dữ liệu ngay cả với khoảng thời gian ngắn hơn")
                        return None
                else:
                    return None
            
            if not klines or len(klines) < 30:
                logger.warning(f"Không đủ dữ liệu lịch sử cho {symbol}. Cần ít nhất 30 mẫu, nhận được {len(klines) if klines else 0}.")
                
                # Thử với interval nhỏ hơn nếu không có đủ dữ liệu
                if interval == '1d':
                    logger.info("Thử lấy dữ liệu với interval nhỏ hơn (4h)")
                    return self._get_historical_data(symbol, days*2, '4h')
                elif interval == '4h':
                    logger.info("Thử lấy dữ liệu với interval nhỏ hơn (1h)")
                    return self._get_historical_data(symbol, days*6, '1h')
                elif interval == '1h':
                    logger.info("Thử lấy dữ liệu với interval nhỏ hơn (15m)")
                    return self._get_historical_data(symbol, days*4, '15m')
                
                return None
                
            # Chuyển đổi dữ liệu sang DataFrame
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume', 
                'close_time', 'quote_volume', 'trades', 'taker_buy_base', 
                'taker_buy_quote', 'ignored'
            ])
            
            # Đổi kiểu dữ liệu
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
                
            # Chuyển đổi timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            logger.info(f"Đã lấy {len(df)} mẫu dữ liệu lịch sử cho {symbol} (interval: {interval})")
            
            return df
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy dữ liệu lịch sử: {e}")
            return None
        
    def update_check(self):
        """Kiểm tra và cập nhật chiến lược định kỳ"""
        if not self.enabled or not self.initialized:
            return False
            
        current_time = datetime.now()
        
        # Chỉ cập nhật sau khoảng thời gian xác định
        if current_time - self.last_update_time < self.update_interval:
            return False
            
        # Lấy dữ liệu thị trường gần đây
        symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
        recent_data = self._get_historical_data(symbol, days=10)
        
        if recent_data is None or len(recent_data) < 30:
            logger.warning("Không đủ dữ liệu gần đây để cập nhật chiến lược")
            return False
            
        # Cập nhật chiến lược
        update_result = self.adaptive_manager.update(recent_data)
        
        # Cập nhật thời gian cập nhật gần nhất
        self.last_update_time = current_time
        
        # Nếu chiến lược được cập nhật, áp dụng vào bot
        if update_result.get('updated', False):
            self._apply_strategy_update(update_result)
            logger.important(f"Đã cập nhật chiến lược thích ứng cho giai đoạn thị trường: {update_result.get('regime_name', 'Unknown')}")
            return True
        else:
            logger.info(f"Không cập nhật chiến lược: {update_result.get('message', 'Không có thay đổi')}")
            return False
    
    def _apply_strategy_update(self, update_result):
        """Áp dụng cập nhật chiến lược vào bot trading"""
        try:
            # Lấy chiến lược hiện tại từ AdaptiveManager
            strategy = self.adaptive_manager.get_current_strategy()
            
            # Cập nhật chiến lược trong bot controller
            self.bot_controller.strategy = strategy
            
            # Thêm thông tin thị trường vào market conditions
            market_condition = {
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'regime_name': update_result.get('regime_name', 'Unknown'),
                'regime_id': update_result.get('regime_id'),
                'confidence': update_result.get('confidence', 0)
            }
            
            self.market_conditions.append(market_condition)
            
            # Giới hạn số lượng điều kiện thị trường lưu trữ
            if len(self.market_conditions) > 20:
                self.market_conditions.pop(0)
                
            # Ghi log
            params_info = ""
            if 'parameters' in update_result:
                params = update_result['parameters']
                params_info = f" | {self._format_params(params)}"
                
            logger.important(f"Cập nhật chiến lược: {update_result.get('regime_name')}{params_info}")
            
        except Exception as e:
            logger.error(f"Lỗi khi áp dụng cập nhật chiến lược: {e}")
    
    def _format_params(self, params):
        """Format các tham số chiến lược thành chuỗi ngắn gọn"""
        # Chọn một số tham số quan trọng để hiển thị
        important_params = []
        
        if 'ma_short' in params:
            important_params.append(f"MA ngắn: {params['ma_short']}")
            
        if 'ma_long' in params:
            important_params.append(f"MA dài: {params['ma_long']}")
            
        if 'rsi_period' in params:
            important_params.append(f"RSI: {params['rsi_period']}")
            
        if 'min_confirmation' in params:
            important_params.append(f"Xác nhận: {params['min_confirmation']}")
            
        # Giới hạn số lượng tham số hiển thị
        if len(important_params) > 3:
            important_params = important_params[:3]
            
        return ", ".join(important_params)
        
    def get_market_conditions(self):
        """Lấy lịch sử điều kiện thị trường gần đây"""
        return self.market_conditions
        
    def set_enabled(self, enabled=True):
        """Bật/tắt chức năng thích ứng"""
        prev_state = self.enabled
        self.enabled = enabled
        
        # Chỉ cập nhật trạng thái adaptive manager nếu đã khởi tạo
        if self.initialized:
            self.adaptive_manager.set_adaptive_mode(enabled)
            
        if enabled != prev_state:
            if enabled:
                interval_minutes = self.update_interval.total_seconds() / 60
                logger.info(f"Đã bật chức năng thích ứng (cập nhật mỗi {interval_minutes:.0f} phút)")
            else:
                logger.info("Đã tắt chức năng thích ứng")
                
        return self.enabled
        
    def get_current_regime(self):
        """Lấy thông tin giai đoạn thị trường hiện tại"""
        if not self.initialized:
            return {
                'regime_id': None,
                'regime_name': 'Chưa khởi tạo',
                'parameters': {}
            }
            
        return self.adaptive_manager.get_current_regime() or {
            'regime_id': None,
            'regime_name': 'Chưa xác định',
            'parameters': {}
        }
        
    def get_regime_change_history(self):
        """Lấy lịch sử thay đổi giai đoạn thị trường"""
        if not self.initialized:
            return []
            
        return self.adaptive_manager.get_history()
        
    def manual_detect_regime(self, force_update=False):
        """Phát hiện giai đoạn thị trường thủ công và cập nhật chiến lược nếu cần"""
        try:
            # Nếu chưa khởi tạo, thử khởi tạo trước
            if not self.initialized:
                success = self.initialize()
                if not success:
                    logger.error("Không thể khởi tạo chức năng tham số động")
                    return {
                        'success': False,
                        'message': 'Không thể khởi tạo chức năng thích ứng. Vui lòng khởi động bot trước.'
                    }
            
            # Lấy dữ liệu thị trường gần đây
            symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            logger.info(f"Đang lấy dữ liệu lịch sử cho {symbol} để phát hiện giai đoạn thị trường...")
            
            # Thay đổi chiến lược lấy dữ liệu - thử với timeframe nhỏ hơn trước
            recent_data = self._get_historical_data(symbol, days=10, interval='1h')
            
            if recent_data is None or len(recent_data) < 30:
                # Nếu lấy dữ liệu 1h không thành công, thử với 4h và 1d
                recent_data = self._get_historical_data(symbol, days=15, interval='4h')
                if recent_data is None or len(recent_data) < 30:
                    recent_data = self._get_historical_data(symbol, days=30, interval='1d')
            
            if recent_data is None:
                logger.error(f"Không thể lấy dữ liệu lịch sử cho {symbol}")
                return {
                    'success': False,
                    'message': 'Không thể lấy dữ liệu lịch sử. Vui lòng kiểm tra kết nối API.'
                }
            
            if len(recent_data) < 30:
                logger.error(f"Không đủ dữ liệu lịch sử cho {symbol}: chỉ có {len(recent_data)} mẫu, cần ít nhất 30")
                return {
                    'success': False,
                    'message': f'Không đủ dữ liệu gần đây để phát hiện giai đoạn thị trường (có {len(recent_data)}/30 mẫu)'
                }
                    
            logger.info(f"Đã lấy được {len(recent_data)} mẫu dữ liệu cho {symbol}")
            
            # Debug: Kiểm tra xem detector đã được huấn luyện chưa
            if not hasattr(self.adaptive_manager, 'regime_detector') or self.adaptive_manager.regime_detector is None:
                logger.error("Bộ phát hiện giai đoạn thị trường chưa được khởi tạo")
                # Khởi tạo detector với ít giai đoạn hơn để phù hợp với dữ liệu ít
                self.adaptive_manager.init_regime_detector(n_regimes=3)
                
            if not self.adaptive_manager.regime_detector.trained:
                logger.error("Bộ phát hiện giai đoạn thị trường chưa được huấn luyện")
                
                # Huấn luyện trực tiếp
                logger.info("Đang thử huấn luyện bộ phát hiện giai đoạn thị trường...")
                
                # Lấy dữ liệu timeframe nhỏ để có nhiều mẫu hơn
                train_data = self._get_historical_data(symbol, days=15, interval='1h')
                
                if train_data is None or len(train_data) < 60:
                    # Thử timeframe lớn hơn nếu không đủ dữ liệu
                    train_data = self._get_historical_data(symbol, days=30, interval='4h')
                    
                    if train_data is None or len(train_data) < 60:
                        train_data = recent_data  # Sử dụng dữ liệu hiện có nếu không có lựa chọn nào khác
                
                # Giảm yêu cầu số lượng mẫu từ 100 xuống 60
                if train_data is not None and len(train_data) >= 60:
                    logger.info(f"Đã lấy được {len(train_data)} mẫu dữ liệu để huấn luyện")
                    
                    # Cấu hình để detector chấp nhận ít dữ liệu hơn
                    if hasattr(self.adaptive_manager.regime_detector, 'window_size'):
                        # Giảm window_size nếu có ít dữ liệu
                        original_window_size = self.adaptive_manager.regime_detector.window_size
                        if len(train_data) < 100:
                            self.adaptive_manager.regime_detector.window_size = min(15, original_window_size)
                            logger.info(f"Điều chỉnh window_size từ {original_window_size} xuống {self.adaptive_manager.regime_detector.window_size}")
                    
                    # Huấn luyện detector
                    success = self.adaptive_manager.train_regime_detector(train_data)
                    
                    # Khôi phục window_size nếu đã thay đổi
                    if hasattr(self.adaptive_manager.regime_detector, 'window_size') and 'original_window_size' in locals():
                        self.adaptive_manager.regime_detector.window_size = original_window_size
                    
                    if success:
                        logger.info("Đã huấn luyện xong bộ phát hiện giai đoạn thị trường")
                    else:
                        logger.error("Huấn luyện bộ phát hiện giai đoạn thị trường thất bại")
                        # Khởi tạo chiến lược mặc định nếu không thể huấn luyện
                        return {
                            'success': False,
                            'message': 'Không thể huấn luyện bộ phát hiện giai đoạn thị trường. Đang sử dụng chiến lược mặc định.'
                        }
                else:
                    logger.error(f"Không đủ dữ liệu để huấn luyện: chỉ có {len(train_data) if train_data is not None else 0} mẫu, cần ít nhất 60")
                    # Khởi tạo chiến lược mặc định nếu không có đủ dữ liệu
                    return {
                        'success': False,
                        'message': 'Không đủ dữ liệu lịch sử để huấn luyện bộ phát hiện giai đoạn thị trường. Đang sử dụng chiến lược mặc định.'
                    }
            
            # Cập nhật chiến lược
            logger.info("Đang phát hiện giai đoạn thị trường...")
            update_result = self.adaptive_manager.update(recent_data)
            
            # Debug: In kết quả ra log
            logger.info(f"Kết quả phát hiện: {update_result}")
            
            # Cập nhật thời gian cập nhật gần nhất
            self.last_update_time = datetime.now()
            
            # Kiểm tra kết quả
            if update_result.get('regime_name') == 'Unknown' or update_result.get('confidence', 0) == 0:
                logger.warning(f"Không thể xác định giai đoạn thị trường với độ tin cậy cao: {update_result}")
                
                # Sử dụng giai đoạn mặc định nếu không thể xác định
                default_regime = self._create_default_regime()
                
                # Áp dụng giai đoạn mặc định nếu buộc cập nhật
                if force_update:
                    self._apply_strategy_update(default_regime)
                    return {
                        'success': True,
                        'regime_name': default_regime.get('regime_name', 'Mặc định'),
                        'regime_id': default_regime.get('regime_id', 0),
                        'confidence': 0.5,  # Độ tin cậy trung bình cho giai đoạn mặc định
                        'message': 'Đã áp dụng cài đặt mặc định do không thể xác định giai đoạn thị trường.'
                    }
                else:
                    return {
                        'success': True,
                        'regime_name': 'Không thể xác định',
                        'regime_id': None,
                        'confidence': 0,
                        'message': 'Không thể xác định giai đoạn thị trường với độ tin cậy. Sử dụng cài đặt hiện tại.'
                    }
            
            # Nếu chiến lược được cập nhật hoặc buộc cập nhật
            if update_result.get('updated', False) or force_update:
                self._apply_strategy_update(update_result)
                logger.info(f"Đã cập nhật chiến lược thành công với giai đoạn {update_result.get('regime_name', 'Unknown')}")
                
                return {
                    'success': True,
                    'regime_name': update_result.get('regime_name', 'Unknown'),
                    'regime_id': update_result.get('regime_id'),
                    'confidence': update_result.get('confidence', 0),
                    'message': 'Đã cập nhật chiến lược thành công'
                }
            else:
                return {
                    'success': True,
                    'regime_name': update_result.get('regime_name', 'Unknown'),
                    'regime_id': update_result.get('regime_id'),
                    'confidence': update_result.get('confidence', 0),
                    'message': update_result.get('message', 'Không có thay đổi đáng kể')
                }
        except Exception as e:
            import traceback
            logger.error(f"Lỗi khi phát hiện giai đoạn thị trường thủ công: {e}")
            logger.error(traceback.format_exc())
            return {
                'success': False,
                'message': f'Lỗi: {str(e)}'
            }

    def _create_default_regime(self):
        """Tạo một giai đoạn thị trường mặc định khi không thể phát hiện"""
        # Tham số cân bằng, phù hợp với nhiều điều kiện thị trường
        default_params = {
            'moving_average': {'short_window': 9, 'long_window': 21},
            'rsi': {'period': 14, 'overbought': 70, 'oversold': 30},
            'risk': {'stop_loss_percent': 0.02, 'take_profit_percent': 0.04},
            'enhanced': {
                'ma_short': 9,
                'ma_long': 21,
                'ma_trend': 50,
                'rsi_period': 14,
                'rsi_overbought': 70,
                'rsi_oversold': 30,
                'macd_fast': 12,
                'macd_slow': 26,
                'macd_signal': 9,
                'bb_period': 20,
                'bb_std': 2.0,
                'min_confirmation': 3,
                'min_volatility': 0.5
            }
        }
        
        return {
            'regime_id': 0,
            'regime_name': 'Cân bằng (Mặc định)',
            'parameters': default_params.get('enhanced', {}),
            'confidence': 0.5,
            'updated': True
        }

    def set_update_interval(self, minutes):
        """Thiết lập khoảng thời gian cập nhật giai đoạn thị trường
        
        Parameters:
        -----------
        minutes : int
            Thời gian cập nhật tính bằng phút
        """
        self.update_interval = timedelta(minutes=minutes)
        logger.info(f"Đã thiết lập khoảng thời gian cập nhật thành {minutes} phút")
        return True

    def check_for_regime_update(self):
        """Kiểm tra và cập nhật giai đoạn thị trường nếu cần"""
        if not self.initialized or not self.enabled:
            return False
            
        current_time = datetime.now()
        
        # Kiểm tra xem đã đến thời điểm cập nhật chưa
        if self.last_update_time:
            # Sửa: Chuyển đổi thành delta time để so sánh
            time_since_last_update = current_time - self.last_update_time
            # Thay vì so sánh với số nguyên, so sánh với timedelta
            if time_since_last_update < self.update_interval:
                return False
        
        # Thực hiện phát hiện và cập nhật giai đoạn thị trường
        self.detect_and_update_regime()
        self.last_update_time = current_time
        return True

    def get_all_regimes(self):
        """Lấy thông tin về tất cả các giai đoạn thị trường"""
        if not self.initialized or not hasattr(self, 'adaptive_manager'):
            return []
            
        try:
            # Lấy thông tin từ market_regime_detector nếu có
            if hasattr(self.adaptive_manager, 'market_regime_detector') and self.adaptive_manager.market_regime_detector:
                detector = self.adaptive_manager.market_regime_detector
                regime_params = detector.regime_params
                regime_names = detector.regime_names
                
                regimes = []
                
                # Tạo danh sách thông tin về mỗi giai đoạn
                for regime_id, params in regime_params.items():
                    regime_name = regime_names.get(regime_id, f"Giai đoạn {regime_id}")
                    
                    # Lấy mô tả giai đoạn
                    description = ""
                    if hasattr(detector, '_get_regime_description'):
                        description = detector._get_regime_description(regime_id)
                    
                    # Thêm vào danh sách
                    regimes.append({
                        'regime_id': regime_id,
                        'regime_name': regime_name,
                        'description': description,
                        'parameters': params
                    })
                    
                return regimes
                
            # Nếu không có market_regime_detector, trả về danh sách trống
            return []
                
        except Exception as e:
            logger.error(f"Lỗi khi lấy thông tin về các giai đoạn thị trường: {e}")
            return []