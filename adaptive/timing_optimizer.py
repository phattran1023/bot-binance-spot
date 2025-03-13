from utils.logger import logger
import pandas as pd
from datetime import datetime, timedelta
import numpy as np
import os
import json

class TimingOptimizer:
    """Tối ưu hóa thời điểm giao dịch dựa trên phân tích hiệu suất lịch sử"""
    
    def __init__(self, bot_controller=None):
        self.bot_controller = bot_controller
        self.timing_analysis = None
        self.last_analysis_time = None
        self.analysis_refresh_interval = 24 * 3600  # 24 giờ (tính bằng giây)
        self.settings_file = 'timing_optimization.json'
        self.settings = self._load_settings()
        self.has_sufficient_data = False  # Thêm flag để kiểm tra đủ dữ liệu
    
    def _load_settings(self):
        """Tải cài đặt tối ưu hóa thời gian"""
        default_settings = {
            'enabled': True,
            'restrict_bad_periods': True,
            'adjust_position_size': True,
            'max_position_increase': 50,  # Tăng tối đa 50% kích thước vị thế
            'min_position_decrease': 50,  # Giảm tối đa 50% kích thước vị thế
            'last_analysis': None,
            'optimal_timing': None
        }
        
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    saved_settings = json.load(f)
                    # Cập nhật default_settings với saved_settings
                    default_settings.update(saved_settings)
        except Exception as e:
            logger.error(f"Lỗi khi tải cài đặt tối ưu hóa thời gian: {e}")
        
        return default_settings

    def _save_settings(self):
        """Lưu cài đặt tối ưu hóa thời gian"""
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            logger.error(f"Lỗi khi lưu cài đặt tối ưu hóa thời gian: {e}")
    
    def update_settings(self, new_settings):
        """Cập nhật cài đặt tối ưu hóa thời gian"""
        self.settings.update(new_settings)
        self._save_settings()
        return True
    
    def get_settings(self):
        """Lấy cài đặt tối ưu hóa thời gian"""
        return self.settings.copy()
    
    def should_update_analysis(self):
        """Kiểm tra xem có nên cập nhật phân tích không"""
        if not self.last_analysis_time:
            return True
        
        time_since_last = (datetime.now() - self.last_analysis_time).total_seconds()
        return time_since_last > self.analysis_refresh_interval
    
    def update_timing_analysis(self, force=False):
        """Cập nhật phân tích thời gian dựa trên dữ liệu giao dịch gần đây"""
        if not self.settings['enabled']:
            return False
        
        if not force and not self.should_update_analysis():
            return False
            
        try:
            # Lấy lịch sử giao dịch từ bot_controller
            if not self.bot_controller:
                logger.warning("Không có bot_controller để lấy dữ liệu giao dịch")
                self.has_sufficient_data = False
                return False
                
            trade_history = self.bot_controller.get_trade_history()
            
            # Chuyển đổi sang DataFrame nếu cần
            if not isinstance(trade_history, pd.DataFrame):
                if not trade_history:
                    logger.warning("Không có dữ liệu giao dịch thực tế để phân tích")
                    self.has_sufficient_data = False
                    return False
                    
                trade_history = pd.DataFrame(trade_history)
            
            # Kiểm tra số lượng giao dịch
            if len(trade_history) < 20:
                logger.warning(f"Chỉ có {len(trade_history)} giao dịch, cần ít nhất 20 giao dịch thực tế để phân tích hiệu quả")
                self.has_sufficient_data = False
                return False
            
            # Phân tích thời gian
            from analysis.timing_analyzer import TradingTimingAnalyzer
            analyzer = TradingTimingAnalyzer()
            analysis_result = analyzer.analyze(trade_history)
            
            if not analysis_result.get('success', False):
                logger.warning(f"Phân tích thời gian không thành công: {analysis_result.get('message', '')}")
                self.has_sufficient_data = False
                return False
            
            # Lưu kết quả phân tích
            self.timing_analysis = analysis_result
            self.last_analysis_time = datetime.now()
            
            # Cập nhật settings
            self.settings['last_analysis'] = self.last_analysis_time.strftime('%Y-%m-%d %H:%M:%S')
            self.settings['optimal_timing'] = analysis_result.get('optimal_timing', {})
            self._save_settings()
            
            # Đánh dấu đã có đủ dữ liệu
            self.has_sufficient_data = True
            
            logger.info("Đã cập nhật phân tích tối ưu hóa thời gian từ dữ liệu giao dịch thực")
            return True
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật phân tích thời gian: {e}")
            self.has_sufficient_data = False
            return False
    
    def should_trade_now(self):
        """Kiểm tra xem có nên giao dịch vào thời điểm hiện tại không"""
        # Nếu chưa đủ dữ liệu thực tế, luôn cho phép giao dịch
        if not self.has_sufficient_data:
            return True, "Chưa có đủ dữ liệu giao dịch thực tế để tối ưu hóa thời điểm"
            
        if not self.settings['enabled'] or not self.settings['restrict_bad_periods']:
            # Không có hạn chế nếu tính năng bị tắt
            return True, "Không có hạn chế thời gian"
        
        optimal_timing = self.settings.get('optimal_timing')
        if not optimal_timing:
            # Không có dữ liệu phân tích, cho phép giao dịch
            return True, "Chưa có phân tích thời gian"
        
        # Lấy thời gian hiện tại
        now = datetime.now()
        current_hour = now.hour
        current_day_of_week = now.weekday()  # 0=Monday, 6=Sunday
        
        # Kiểm tra các thời điểm bị hạn chế
        restricted_periods = optimal_timing.get('restricted_periods', [])
        for period in restricted_periods:
            if period['type'] == 'hour' and period['value'] == current_hour:
                if period['restriction_level'] == 'high':
                    return False, f"Giờ {current_hour} có hiệu suất kém: {period['avg_return']:.2f}%, tỷ lệ thắng: {period['win_rate']:.2f}"
                
                # Medium restriction - cảnh báo nhưng vẫn cho phép giao dịch
                logger.warning(f"Thời điểm hiện tại (giờ {current_hour}) có hiệu suất thấp: {period['avg_return']:.2f}%, tỷ lệ thắng: {period['win_rate']:.2f}")
            
            if period['type'] == 'day' and period['value'] == current_day_of_week:
                if period['restriction_level'] == 'high':
                    return False, f"Ngày {period.get('day', current_day_of_week)} có hiệu suất kém: {period['avg_return']:.2f}%, tỷ lệ thắng: {period['win_rate']:.2f}"
                
                # Medium restriction - cảnh báo nhưng vẫn cho phép giao dịch
                logger.warning(f"Thời điểm hiện tại (ngày {period.get('day', current_day_of_week)}) có hiệu suất thấp: {period['avg_return']:.2f}%, tỷ lệ thắng: {period['win_rate']:.2f}")
        
        # Nếu không bị hạn chế bởi thời điểm xấu, cho phép giao dịch
        return True, "Có thể giao dịch vào thời điểm hiện tại"
    
    def get_position_size_factor(self):
        """Tính toán hệ số điều chỉnh kích thước vị thế dựa trên thời điểm hiện tại"""
        # Nếu chưa đủ dữ liệu thực tế, không điều chỉnh kích thước vị thế
        if not self.has_sufficient_data:
            return 1.0
            
        if not self.settings['enabled'] or not self.settings['adjust_position_size']:
            # Không điều chỉnh nếu tính năng bị tắt
            return 1.0
        
        optimal_timing = self.settings.get('optimal_timing')
        if not optimal_timing:
            # Không có dữ liệu phân tích, giữ nguyên kích thước vị thế
            return 1.0
        
        # Lấy thời gian hiện tại
        now = datetime.now()
        current_hour = now.hour
        current_day_of_week = now.weekday()
        
        factor = 1.0  # Hệ số mặc định
        
        # Tăng kích thước nếu đang trong giờ hiệu suất cao
        for hour_info in optimal_timing.get('best_hours', []):
            if hour_info['hour'] == current_hour:
                performance_factor = hour_info.get('performance_factor', 1.0)
                max_increase = 1 + (self.settings['max_position_increase'] / 100)
                factor = min(max_increase, performance_factor)
                logger.info(f"Tăng kích thước vị thế lên {factor:.2f}x do đang trong giờ hiệu suất cao")
                break
        
        # Tăng thêm nếu đang trong ngày hiệu suất cao
        for day_info in optimal_timing.get('best_days', []):
            if day_info['day_num'] == current_day_of_week:
                day_factor = day_info.get('performance_factor', 1.0)
                # Kết hợp hệ số giờ và ngày, nhưng không vượt quá giới hạn
                factor = min(factor * day_factor, 1 + (self.settings['max_position_increase'] / 100))
                logger.info(f"Điều chỉnh kích thước vị thế lên {factor:.2f}x do đang trong ngày hiệu suất cao")
                break
        
        # Giảm kích thước nếu đang trong giờ hiệu suất thấp
        for hour_info in optimal_timing.get('worst_hours', []):
            if hour_info['hour'] == current_hour:
                # Giảm tỷ lệ với mức độ hiệu suất kém
                reduction = min(0.5, abs(hour_info['avg_return']) / 10)
                min_factor = 1 - (self.settings['min_position_decrease'] / 100)
                factor = max(min_factor, factor * (1 - reduction))
                logger.info(f"Giảm kích thước vị thế xuống {factor:.2f}x do đang trong giờ hiệu suất thấp")
                break
        
        # Giảm thêm nếu đang trong ngày hiệu suất thấp
        for day_info in optimal_timing.get('worst_days', []):
            if day_info['day_num'] == current_day_of_week:
                # Giảm tỷ lệ với mức độ hiệu suất kém
                reduction = min(0.5, abs(day_info['avg_return']) / 10)
                min_factor = 1 - (self.settings['min_position_decrease'] / 100)
                factor = max(min_factor, factor * (1 - reduction))
                logger.info(f"Giảm kích thước vị thế xuống {factor:.2f}x do đang trong ngày hiệu suất thấp")
                break
        
        return factor
