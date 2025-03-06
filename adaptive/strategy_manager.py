import pandas as pd
import numpy as np
from datetime import datetime
from utils.logger import logger
from adaptive.market_regime_detector import MarketRegimeDetector
from adaptive.parameter_handler import ParameterHandler
from strategies.strategy_factory import StrategyFactory

class AdaptiveStrategyManager:
    """
    Quản lý việc điều chỉnh tham số và chiến lược theo giai đoạn thị trường
    """
    
    def __init__(self, market_data, trade_executor):
        """
        Khởi tạo quản lý chiến lược thích ứng
        
        Parameters:
        -----------
        market_data : MarketData
            Đối tượng quản lý dữ liệu thị trường
        trade_executor : TradeExecutor
            Đối tượng thực thi lệnh giao dịch
        """
        self.market_data = market_data
        self.trade_executor = trade_executor
        self.regime_detector = MarketRegimeDetector(n_regimes=3, window_size=30)
        self.parameter_handler = ParameterHandler()
        self.current_strategy = None
        self.current_regime = None
        self.current_regime_name = None
        self.current_params = {}
        self.adaptive_enabled = True
        self.confidence_threshold = 0.6  # Ngưỡng tin cậy tối thiểu để thay đổi tham số
        self.history = []
        
        # Tải tham số cho các giai đoạn thị trường nếu có
        self.parameter_handler.load_regime_parameters()
        
    def initialize(self, default_strategy='enhanced'):
        """Khởi tạo chiến lược mặc định"""
        try:
            default_params = self.parameter_handler.get_current_parameters(default_strategy)
            self.current_strategy = StrategyFactory.create_strategy(
                default_strategy,
                self.market_data,
                self.trade_executor,
                **default_params
            )
            self.current_params = default_params
            logger.info(f"Đã khởi tạo chiến lược {default_strategy} với tham số mặc định")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi khởi tạo chiến lược: {e}")
            return False
    
    def init_regime_detector(self, n_regimes=3, window_size=30):
        """
        Khởi tạo bộ phát hiện giai đoạn thị trường
        
        Parameters:
        -----------
        n_regimes : int
            Số lượng giai đoạn thị trường cần phân loại
        window_size : int
            Kích thước cửa sổ dùng để tính toán các chỉ báo
            
        Returns:
        --------
        bool
            True nếu khởi tạo thành công
        """
        try:
            from adaptive.market_regime_detector import MarketRegimeDetector
            
            # Giảm window_size nếu ít dữ liệu
            self.regime_detector = MarketRegimeDetector(n_regimes=n_regimes, window_size=window_size)
            
            logger.info(f"Đã khởi tạo bộ phát hiện giai đoạn thị trường với {n_regimes} giai đoạn")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi khởi tạo bộ phát hiện giai đoạn thị trường: {e}")
            return False
    
    def train_regime_detector(self, historical_data):
        """
        Huấn luyện bộ phát hiện giai đoạn thị trường
        
        Parameters:
        -----------
        historical_data : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV lịch sử
            
        Returns:
        --------
        bool
            True nếu huấn luyện thành công, ngược lại False
        """
        try:
            if self.regime_detector.fit(historical_data):
                # Sau khi huấn luyện, lưu các tham số cho mỗi giai đoạn
                self.parameter_handler.save_regime_parameters(self.regime_detector.regime_params)
                logger.info("Đã huấn luyện bộ phát hiện giai đoạn thị trường và lưu tham số")
                return True
            return False
        except Exception as e:
            logger.error(f"Lỗi khi huấn luyện bộ phát hiện giai đoạn thị trường: {e}")
            return False
    
    def update(self, recent_data):
        """
        Cập nhật chiến lược dựa trên dữ liệu thị trường gần đây
        
        Parameters:
        -----------
        recent_data : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV gần đây
            
        Returns:
        --------
        dict
            Thông tin cập nhật
        """
        try:
            if not self.adaptive_enabled:
                return {
                    'updated': False,
                    'message': 'Chế độ tham số động đang tắt'
                }
            
            # Kiểm tra xem bộ phát hiện giai đoạn đã được huấn luyện chưa
            if not self.regime_detector.trained:
                return {
                    'updated': False,
                    'message': 'Bộ phát hiện giai đoạn chưa được huấn luyện'
                }
            
            # Dự đoán giai đoạn thị trường hiện tại
            regime_info = self.regime_detector.predict(recent_data)
            
            regime_id = regime_info.get('regime')
            regime_name = regime_info.get('regime_name')
            confidence = regime_info.get('confidence', 0)
            
            # Kiểm tra xem có thay đổi giai đoạn không
            regime_changed = (self.current_regime != regime_id)
            
            # Chỉ cập nhật nếu độ tin cậy đủ cao hoặc giai đoạn thay đổi
            should_update = (confidence >= self.confidence_threshold) or (regime_changed and confidence >= 0.4)
            
            if not should_update:
                return {
                    'updated': False,
                    'message': f'Độ tin cậy ({confidence:.2f}) chưa đủ để cập nhật'
                }
            
            # Lấy tên chiến lược hiện tại
            current_strategy_type = type(self.current_strategy).__name__.lower()
            if 'moving' in current_strategy_type:
                strategy_type = 'moving_average'
            elif 'rsi' in current_strategy_type:
                strategy_type = 'rsi'
            elif 'enhanced' in current_strategy_type:
                strategy_type = 'enhanced'
            else:
                strategy_type = 'enhanced'  # Mặc định
            
            # Cập nhật tham số dựa trên giai đoạn thị trường mới
            new_params = self.parameter_handler.update_current_parameters(
                regime_id, strategy_type, confidence
            )
            
            # Chỉ tạo chiến lược mới nếu tham số thay đổi đáng kể
            if self._params_changed_significantly(new_params, self.current_params):
                # Tạo chiến lược mới với tham số mới
                new_strategy = StrategyFactory.create_strategy(
                    strategy_type,
                    self.market_data,
                    self.trade_executor,
                    **new_params
                )
                
                # Lưu trạng thái trước khi thay đổi
                old_strategy_name = type(self.current_strategy).__name__
                old_params = self.current_params.copy()
                
                # Cập nhật chiến lược và tham số hiện tại
                self.current_strategy = new_strategy
                self.current_params = new_params
                self.current_regime = regime_id
                self.current_regime_name = regime_name
                
                # Ghi lại lịch sử thay đổi
                self.history.append({
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'old_strategy': old_strategy_name,
                    'new_strategy': type(new_strategy).__name__,
                    'old_params': old_params,
                    'new_params': new_params,
                    'regime_id': regime_id,
                    'regime_name': regime_name,
                    'confidence': confidence
                })
                
                # Giới hạn kích thước lịch sử
                if len(self.history) > 100:
                    self.history.pop(0)
                
                logger.important(f"Đã thay đổi tham số chiến lược cho giai đoạn {regime_name} (ID={regime_id}, độ tin cậy={confidence:.2f})")
                
                return {
                    'updated': True,
                    'regime_id': regime_id,
                    'regime_name': regime_name,
                    'strategy_type': strategy_type,
                    'parameters': new_params,
                    'confidence': confidence
                }
            else:
                # Không thay đổi chiến lược nhưng vẫn cập nhật trạng thái
                self.current_regime = regime_id
                self.current_regime_name = regime_name
                
                return {
                    'updated': False,
                    'regime_id': regime_id,
                    'regime_name': regime_name,
                    'message': 'Tham số không thay đổi đáng kể'
                }
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật chiến lược: {e}")
            return {
                'updated': False,
                'message': f'Lỗi: {str(e)}'
            }
    
    def _params_changed_significantly(self, new_params, old_params):
        """
        Kiểm tra xem tham số mới có thay đổi đáng kể so với tham số cũ không
        
        Parameters:
        -----------
        new_params : dict
            Tham số mới
        old_params : dict
            Tham số cũ
            
        Returns:
        --------
        bool
            True nếu tham số thay đổi đáng kể, ngược lại False
        """
        # Nếu không có tham số cũ, coi như thay đổi đáng kể
        if not old_params:
            return True
            
        # Kiểm tra từng tham số
        change_threshold = 0.1  # Ngưỡng thay đổi 10%
        significant_changes = 0
        
        for key in new_params:
            if key not in old_params:
                significant_changes += 1
                continue
                
            if isinstance(new_params[key], (int, float)) and isinstance(old_params[key], (int, float)):
                # Tính phần trăm thay đổi
                if old_params[key] == 0:
                    if new_params[key] != 0:
                        significant_changes += 1
                else:
                    change = abs(new_params[key] - old_params[key]) / abs(old_params[key])
                    if change > change_threshold:
                        significant_changes += 1
            elif new_params[key] != old_params[key]:
                significant_changes += 1
                
        # Nếu có từ 2 tham số thay đổi đáng kể trở lên, coi là đáng kể
        return significant_changes >= 2
    
    def get_current_strategy(self):
        """Lấy chiến lược hiện tại"""
        return self.current_strategy
        
    def get_current_regime(self):
        """Lấy thông tin giai đoạn thị trường hiện tại"""
        return {
            'regime_id': self.current_regime,
            'regime_name': self.current_regime_name,
            'parameters': self.current_params
        }
        
    def get_history(self):
        """Lấy lịch sử thay đổi chiến lược"""
        return self.history
        
    def set_adaptive_mode(self, enable=True):
        """Bật/tắt chế độ tham số động"""
        self.adaptive_enabled = enable
        self.parameter_handler.set_adaptive_mode(enable)
        
        if enable:
            logger.info("Đã bật chế độ chiến lược thích ứng")
        else:
            logger.info("Đã tắt chế độ chiến lược thích ứng")
            
        return self.adaptive_enabled
        
    def reset(self, strategy_type='enhanced'):
        """Đặt lại về chiến lược mặc định"""
        try:
            self.parameter_handler.reset_parameters()
            default_params = self.parameter_handler.get_current_parameters(strategy_type)
            
            # Tạo chiến lược mới với tham số mặc định
            self.current_strategy = StrategyFactory.create_strategy(
                strategy_type,
                self.market_data,
                self.trade_executor,
                **default_params
            )
            
            self.current_params = default_params
            self.current_regime = None
            self.current_regime_name = None
            
            logger.info(f"Đã đặt lại chiến lược về {strategy_type} với tham số mặc định")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi đặt lại chiến lược: {e}")
            return False
