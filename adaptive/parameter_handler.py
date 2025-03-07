import json
import os
from datetime import datetime
from utils.logger import logger
from config.settings import Config

class ParameterHandler:
    """
    Xử lý và quản lý tham số động cho các chiến lược giao dịch
    dựa trên giai đoạn thị trường đã phát hiện
    """
    
    def __init__(self, config_dir="config"):
        """
        Khởi tạo handler tham số
        
        Parameters:
        -----------
        config_dir : str, default="config"
            Thư mục chứa các file cấu hình
        """
        self.config_dir = config_dir
        self.regime_params = {}
        self.default_params = {}
        self.current_regime = None
        self.current_params = {}
        self.enable_adaptive = True
        self.param_history = []
        self.load_default_parameters()
    
    def load_default_parameters(self):
        """Tải tham số mặc định từ Config"""
        try:
            # Tham số Moving Average
            self.default_params['moving_average'] = {
                'short_window': Config.SHORT_MA_PERIOD,
                'long_window': Config.LONG_MA_PERIOD
            }
            
            # Tham số RSI
            self.default_params['rsi'] = {
                'period': Config.RSI_PERIOD,
                'overbought': Config.RSI_OVERBOUGHT,
                'oversold': Config.RSI_OVERSOLD
            }
            
            # Tham số Enhanced Strategy
            self.default_params['enhanced'] = {
                'ma_short': Config.ENHANCED_MA_SHORT,
                'ma_long': Config.ENHANCED_MA_LONG,
                'ma_trend': Config.ENHANCED_MA_TREND,
                'rsi_period': Config.ENHANCED_RSI_PERIOD,
                'rsi_overbought': Config.ENHANCED_RSI_OVERBOUGHT,
                'rsi_oversold': Config.ENHANCED_RSI_OVERSOLD,
                'macd_fast': Config.ENHANCED_MACD_FAST,
                'macd_slow': Config.ENHANCED_MACD_SLOW,
                'macd_signal': Config.ENHANCED_MACD_SIGNAL,
                'bb_period': Config.ENHANCED_BB_PERIOD,
                'bb_std': Config.ENHANCED_BB_STD,
                'min_confirmation': Config.ENHANCED_MIN_CONFIRMATION,
                'min_volatility': Config.ENHANCED_MIN_VOLATILITY
            }
            
            # Tham số Risk Management
            self.default_params['risk'] = {
                'stop_loss_percent': Config.STOP_LOSS_PERCENT,
                'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
                'trailing_stop': Config.USE_TRAILING_STOP,
                'trailing_stop_offset': Config.TRAILING_STOP_OFFSET if hasattr(Config, 'TRAILING_STOP_OFFSET') else 0.01
            }
            
            # Thiết lập tham số hiện tại là tham số mặc định
            self.current_params = self.default_params.copy()
            
            logger.info("Đã tải tham số mặc định từ cấu hình")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi tải tham số mặc định: {e}")
            return False
    
    def save_regime_parameters(self, regime_params):
        """
        Lưu tham số cho các giai đoạn thị trường khác nhau
        
        Parameters:
        -----------
        regime_params : dict
            Dictionary chứa tham số cho mỗi giai đoạn thị trường
            
        Returns:
        --------
        bool
            True nếu lưu thành công, ngược lại False
        """
        try:
            self.regime_params = regime_params
            
            # Lưu vào file
            os.makedirs(self.config_dir, exist_ok=True)
            file_path = os.path.join(self.config_dir, 'regime_params.json')
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(regime_params, f, indent=4, ensure_ascii=False)
                
            logger.info(f"Đã lưu tham số giai đoạn thị trường vào {file_path}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi lưu tham số giai đoạn thị trường: {e}")
            return False
    
    def load_regime_parameters(self):
        """
        Tải tham số cho các giai đoạn thị trường từ file
        
        Returns:
        --------
        bool
            True nếu tải thành công, ngược lại False
        """
        try:
            file_path = os.path.join(self.config_dir, 'regime_params.json')
            
            if not os.path.exists(file_path):
                logger.warning(f"File tham số giai đoạn thị trường không tồn tại: {file_path}")
                return False
                
            with open(file_path, 'r', encoding='utf-8') as f:
                self.regime_params = json.load(f)
                
            logger.info(f"Đã tải tham số giai đoạn thị trường từ {file_path}")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi tải tham số giai đoạn thị trường: {e}")
            return False
    
    def update_current_parameters(self, regime_id, strategy_type, confidence=0.0):
        """
        Cập nhật tham số hiện tại dựa trên giai đoạn thị trường
        
        Parameters:
        -----------
        regime_id : int
            ID của giai đoạn thị trường hiện tại
        strategy_type : str
            Loại chiến lược ('moving_average', 'rsi', 'enhanced')
        confidence : float, optional
            Độ tin cậy của việc phát hiện giai đoạn thị trường (0-1)
            
        Returns:
        --------
        dict
            Tham số sau khi cập nhật
        """
        try:
            # Nếu không bật chế độ tham số động hoặc không có tham số cho giai đoạn này
            if not self.enable_adaptive:
                logger.info("Chế độ thích ứng bị tắt. Sử dụng tham số mặc định.")
                return self.default_params.get(strategy_type, {})
                
            # Chuyển đổi regime_id thành string để sử dụng làm key
            regime_key = str(regime_id) if isinstance(regime_id, int) else regime_id
            
            # Kiểm tra xem regime_id có tồn tại trong regime_params không
            if regime_key not in self.regime_params:
                logger.warning(f"Không tìm thấy tham số cho giai đoạn {regime_id}. Sử dụng tham số mặc định.")
                return self.default_params.get(strategy_type, {})
            
            # Lấy tham số cho giai đoạn hiện tại và loại chiến lược
            regime_params = self.regime_params[regime_key]
            strategy_params = regime_params.get(strategy_type, {})
            
            if not strategy_params:
                logger.warning(f"Không tìm thấy tham số cho chiến lược {strategy_type} trong giai đoạn {regime_id}")
                return self.default_params.get(strategy_type, {})
            
            # Lấy tham số mặc định cho loại chiến lược
            default_params = self.default_params.get(strategy_type, {})
            
            # Trộn tham số mặc định và tham số giai đoạn dựa trên độ tin cậy
            updated_params = {}
            
            for key in default_params:
                if key in strategy_params:
                    # Trộn tham số với tỷ lệ dựa trên độ tin cậy
                    if isinstance(default_params[key], (int, float)):
                        updated_params[key] = default_params[key] * (1 - confidence) + strategy_params[key] * confidence
                        # Làm tròn nếu là số nguyên
                        if isinstance(default_params[key], int):
                            updated_params[key] = round(updated_params[key])
                    else:
                        # Nếu không phải số, sử dụng tham số giai đoạn nếu confidence > 0.5, ngược lại sử dụng mặc định
                        updated_params[key] = strategy_params[key] if confidence > 0.5 else default_params[key]
                else:
                    # Nếu không có trong tham số giai đoạn, sử dụng tham số mặc định
                    updated_params[key] = default_params[key]
            
            # Lưu lịch sử tham số
            self.param_history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'regime_id': regime_id,
                'strategy_type': strategy_type, 
                'confidence': confidence,
                'params': updated_params.copy()
            })
            
            # Giới hạn lịch sử
            if len(self.param_history) > 100:
                self.param_history.pop(0)
            
            # Cập nhật tham số hiện tại
            self.current_params[strategy_type] = updated_params
            self.current_regime = regime_id
            
            logger.info(f"Đã cập nhật tham số cho chiến lược {strategy_type} trong giai đoạn {regime_id} (tin cậy: {confidence:.2f})")
            return updated_params
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tham số hiện tại: {e}")
            return self.default_params.get(strategy_type, {})
    
    def get_current_parameters(self, strategy_type):
        """
        Lấy tham số hiện tại cho loại chiến lược
        
        Parameters:
        -----------
        strategy_type : str
            Loại chiến lược ('moving_average', 'rsi', 'enhanced')
            
        Returns:
        --------
        dict
            Tham số hiện tại
        """
        if strategy_type not in self.current_params:
            return self.default_params.get(strategy_type, {})
            
        return self.current_params[strategy_type]
        
    def get_parameter_history(self):
        """
        Lấy lịch sử thay đổi tham số
        
        Returns:
        --------
        list
            Lịch sử thay đổi tham số
        """
        return self.param_history
        
    def set_adaptive_mode(self, enable=True):
        """
        Bật/tắt chế độ tham số động
        
        Parameters:
        -----------
        enable : bool, default=True
            True để bật, False để tắt
            
        Returns:
        --------
        bool
            Trạng thái mới của chế độ tham số động
        """
        self.enable_adaptive = enable
        
        if enable:
            logger.info("Đã bật chế độ tham số động")
        else:
            logger.info("Đã tắt chế độ tham số động")
            # Đặt lại tham số về mặc định
            self.current_params = self.default_params.copy()
            
        return self.enable_adaptive
        
    def reset_parameters(self):
        """Đặt lại tham số về mặc định"""
        self.current_params = self.default_params.copy()
        logger.info("Đã đặt lại tham số về mặc định")
        return True