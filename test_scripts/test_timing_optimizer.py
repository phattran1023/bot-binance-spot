import os
import sys
import json
import pandas as pd
from datetime import datetime
import traceback

# Thêm thư mục gốc vào path để có thể import các module
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

# Add the parent directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import sau khi đã thêm path
from adaptive.timing_optimizer import TimingOptimizer

class MockBotController:
    def __init__(self, trade_data_file):
        # Load dữ liệu giao dịch từ file
        try:
            with open(trade_data_file, 'r') as f:
                self.trades = json.load(f)
            
            # Khởi tạo TimingOptimizer với controller giả này
            self.timing_optimizer = TimingOptimizer(self)
        except Exception as e:
            print(f"Lỗi khởi tạo: {e}")
            traceback.print_exc()
            raise e
    
    def get_trade_history(self):
        """Trả về lịch sử giao dịch"""
        return self.trades

def ensure_timing_analyzer_exists():
    """Đảm bảo file TradingTimingAnalyzer tồn tại và có thể import được"""
    analysis_dir = os.path.join(current_dir, "analysis")
    os.makedirs(analysis_dir, exist_ok=True)
    
    timing_analyzer_path = os.path.join(analysis_dir, "timing_analyzer.py")
    
    if not os.path.exists(timing_analyzer_path):
        print(f"Tạo file timing_analyzer.py tại {timing_analyzer_path}")
        with open(timing_analyzer_path, 'w') as f:
            f.write("""
import pandas as pd
import numpy as np
from datetime import datetime
import logging

# Tạo logger cơ bản nếu chưa có utils.logger
class SimpleLogger:
    def warning(self, msg):
        print(f"WARNING: {msg}")
    
    def info(self, msg):
        print(f"INFO: {msg}")
    
    def error(self, msg):
        print(f"ERROR: {msg}")

try:
    from utils.logger import logger
except ImportError:
    logger = SimpleLogger()

class TradingTimingAnalyzer:
    \"\"\"Phân tích hiệu suất chiến lược theo thời gian giao dịch\"\"\"
    
    def analyze(self, trades):
        \"\"\"Phân tích thời điểm giao dịch và thời lượng nắm giữ\"\"\"
        try:
            # Kiểm tra dữ liệu
            if not isinstance(trades, pd.DataFrame) or len(trades) < 5:
                logger.warning("Không đủ dữ liệu để phân tích thời gian giao dịch")
                return {
                    'success': False,
                    'message': 'Cần ít nhất 5 giao dịch để phân tích thời gian'
                }
            
            # Chuyển đổi thời gian nếu cần
            if 'entry_date' not in trades.columns:
                logger.warning("Không có dữ liệu entry_date để phân tích thời gian")
                return {
                    'success': False,
                    'message': 'Thiếu dữ liệu thời gian mở lệnh'
                }
                
            if isinstance(trades['entry_date'].iloc[0], str):
                trades['entry_date'] = pd.to_datetime(trades['entry_date'])
            
            if 'exit_date' in trades.columns and isinstance(trades['exit_date'].iloc[0], str):
                trades['exit_date'] = pd.to_datetime(trades['exit_date'])
            
            # Tính thời gian nắm giữ
            if 'exit_date' in trades.columns:
                trades['hold_time'] = (trades['exit_date'] - trades['entry_date']).dt.total_seconds() / 3600  # Giờ
            
            # Thêm thông tin giờ, ngày trong tuần
            trades['hour'] = trades['entry_date'].dt.hour
            trades['day_of_week'] = trades['entry_date'].dt.dayofweek  # 0=Monday, 6=Sunday
            
            # Phân tích hiệu suất theo giờ trong ngày
            hourly_performance = self._analyze_hourly_performance(trades)
            
            # Phân tích hiệu suất theo ngày trong tuần
            daily_performance = self._analyze_daily_performance(trades)
            
            # Phân tích hiệu suất theo thời gian nắm giữ
            hold_time_performance = {}
            if 'hold_time' in trades.columns:
                hold_time_performance = self._analyze_hold_time_performance(trades)

            # Xác định mẫu hình thời gian tối ưu
            optimal_timing = self._identify_optimal_timing(hourly_performance, daily_performance)
            
            return {
                'success': True,
                'hourly_analysis': hourly_performance,
                'daily_analysis': daily_performance,
                'hold_time_analysis': hold_time_performance,
                'optimal_timing': optimal_timing,
                'trade_count': len(trades)
            }

        except Exception as e:
            logger.error(f"Lỗi khi phân tích thời gian giao dịch: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Lỗi phân tích: {str(e)}'
            }
    
    def _analyze_hourly_performance(self, trades):
        \"\"\"Phân tích hiệu suất theo giờ trong ngày\"\"\"
        hourly_stats = trades.groupby('hour')['pnl_percent'].agg(['mean', 'count', lambda x: (x > 0).mean()]).reset_index()
        hourly_stats.columns = ['hour', 'avg_return', 'count', 'win_rate']
        
        best_hours = hourly_stats.sort_values(by='avg_return', ascending=False).head(6)
        best_hours_list = []
        for _, row in best_hours.iterrows():
            if row['count'] >= 3:
                best_hours_list.append({
                    'hour': int(row['hour']),
                    'avg_return': float(row['avg_return']),
                    'win_rate': float(row['win_rate']),
                    'trade_count': int(row['count']),
                    'performance_factor': float(min(2.0, max(1.0, 1 + row['avg_return']/10)))  # Hệ số hiệu suất 
                })
        
        worst_hours = hourly_stats.sort_values(by='avg_return').head(6)
        worst_hours_list = []
        for _, row in worst_hours.iterrows():
            if row['count'] >= 3:
                worst_hours_list.append({
                    'hour': int(row['hour']),
                    'avg_return': float(row['avg_return']),
                    'win_rate': float(row['win_rate']),
                    'trade_count': int(row['count'])
                })

        return {
            'hourly_stats': hourly_stats.to_dict('records'),
            'best_hours': best_hours_list,
            'worst_hours': worst_hours_list
        }
    
    def _analyze_daily_performance(self, trades):
        \"\"\"Phân tích hiệu suất theo ngày trong tuần\"\"\"
        day_mapping = {0: 'Monday', 1: 'Tuesday', 2: 'Wednesday', 3: 'Thursday', 
                       4: 'Friday', 5: 'Saturday', 6: 'Sunday'}
        
        daily_stats = trades.groupby('day_of_week')['pnl_percent'].agg(['mean', 'count', lambda x: (x > 0).mean()]).reset_index()
        daily_stats.columns = ['day_of_week', 'avg_return', 'count', 'win_rate']
        daily_stats['day'] = daily_stats['day_of_week'].apply(lambda x: day_mapping[x])
        
        best_days = daily_stats.sort_values(by='avg_return', ascending=False).head(3)
        best_days_list = []
        for _, row in best_days.iterrows():
            if row['count'] >= 3:
                best_days_list.append({
                    'day': row['day'],
                    'day_num': int(row['day_of_week']),
                    'avg_return': float(row['avg_return']),
                    'win_rate': float(row['win_rate']),
                    'trade_count': int(row['count']),
                    'performance_factor': float(min(1.5, max(1.0, 1 + row['avg_return']/15)))  # Hệ số hiệu suất
                })
        
        worst_days = daily_stats.sort_values(by='avg_return').head(3)
        worst_days_list = []
        for _, row in worst_days.iterrows():
            if row['count'] >= 3:
                worst_days_list.append({
                    'day': row['day'],
                    'day_num': int(row['day_of_week']),
                    'avg_return': float(row['avg_return']),
                    'win_rate': float(row['win_rate']),
                    'trade_count': int(row['count'])
                })
                
        return {
            'daily_stats': daily_stats.to_dict('records'),
            'best_days': best_days_list,
            'worst_days': worst_days_list
        }
    
    def _analyze_hold_time_performance(self, trades):
        \"\"\"Phân tích hiệu suất theo thời gian nắm giữ\"\"\"
        # Phân loại thời gian nắm giữ
        hold_time_bins = [0, 1, 4, 12, 24, 48, float('inf')]
        hold_time_labels = ['<1h', '1-4h', '4-12h', '12-24h', '24-48h', '>48h']
        
        trades['hold_time_category'] = pd.cut(trades['hold_time'], bins=hold_time_bins, labels=hold_time_labels)
        
        # Phân tích theo category
        hold_stats = trades.groupby('hold_time_category')['pnl_percent'].agg(['mean', 'count', lambda x: (x > 0).mean()]).reset_index()
        hold_stats.columns = ['category', 'avg_return', 'count', 'win_rate']
        
        # Tìm thời gian nắm giữ tối ưu
        optimal_hold = None
        best_return = float('-inf')
        
        performance_by_hold = []
        for _, row in hold_stats.iterrows():
            if row['count'] >= 3:
                hold_data = {
                    'category': row['category'],
                    'avg_return': float(row['avg_return']),
                    'win_rate': float(row['win_rate']), 
                    'trade_count': int(row['count'])
                }
                performance_by_hold.append(hold_data)
                
                if row['avg_return'] > best_return:
                    best_return = float(row['avg_return'])
                    optimal_hold = hold_data
                    
        return {
            'performance_by_holdtime': performance_by_hold,
            'optimal_hold_time': optimal_hold
        }
        
    def _identify_optimal_timing(self, hourly_performance, daily_performance):
        \"\"\"Xác định mẫu hình thời gian tối ưu cho giao dịch\"\"\"
        optimal_timing = {
            'best_hours': hourly_performance.get('best_hours', []),
            'worst_hours': hourly_performance.get('worst_hours', []),
            'best_days': daily_performance.get('best_days', []),
            'worst_days': daily_performance.get('worst_days', []),
            'restricted_periods': []
        }
        
        # Xác định các khoảng thời gian nên hạn chế giao dịch
        for hour_data in hourly_performance.get('worst_hours', []):
            if hour_data.get('avg_return', 0) < -0.5 and hour_data.get('win_rate', 0) < 0.4:
                optimal_timing['restricted_periods'].append({
                    'type': 'hour',
                    'value': hour_data['hour'],
                    'avg_return': hour_data['avg_return'],
                    'win_rate': hour_data['win_rate'],
                    'restriction_level': 'high'
                })
                
        for day_data in daily_performance.get('worst_days', []):
            if day_data.get('avg_return', 0) < -0.5 and day_data.get('win_rate', 0) < 0.4:
                optimal_timing['restricted_periods'].append({
                    'type': 'day',
                    'value': day_data['day_num'],
                    'day': day_data['day'],
                    'avg_return': day_data['avg_return'],
                    'win_rate': day_data['win_rate'],
                    'restriction_level': 'high'
                })
                
        return optimal_timing
""")
        print("Đã tạo file timing_analyzer.py")

def ensure_utils_logger_exists():
    """Đảm bảo module logger tồn tại"""
    utils_dir = os.path.join(current_dir, "utils")
    os.makedirs(utils_dir, exist_ok=True)
    
    logger_path = os.path.join(utils_dir, "logger.py")
    
    if not os.path.exists(logger_path):
        print(f"Tạo file logger.py tại {logger_path}")
        with open(logger_path, 'w') as f:
            f.write("""
import logging

# Tạo và cấu hình logger
logger = logging.getLogger('BotTrading')
logger.setLevel(logging.INFO)

# Tạo console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Tạo formatter
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)

# Thêm handler vào logger
logger.addHandler(console_handler)

# Thêm các phương thức tiện ích
def important(msg, *args, **kwargs):
    logger.log(25, msg, *args, **kwargs)  # Mức độ giữa WARNING và INFO

# Thêm mức độ IMPORTANT
logging.addLevelName(25, 'IMPORTANT')
logger.important = important
""")

def test_timing_optimizer():
    # Đường dẫn đến file dữ liệu giao dịch mẫu
    trades_file = os.path.join(current_dir, 'data', 'sample_trades.json')
    
    # Kiểm tra file dữ liệu mẫu có tồn tại không
    if not os.path.exists(trades_file):
        print(f"File dữ liệu giao dịch không tồn tại: {trades_file}")
        print("Vui lòng chạy script create_sample_trades.py trước.")
        return
    
    # Đảm bảo các file và module cần thiết đã tồn tại
    print("Kiểm tra và tạo các file cần thiết...")
    ensure_timing_analyzer_exists()
    ensure_utils_logger_exists()
    
    # Đảm bảo thư mục config tồn tại
    config_dir = os.path.join(current_dir, "config")
    os.makedirs(config_dir, exist_ok=True)
    
    try:
        # Khởi tạo bot controller giả
        print("Khởi tạo bot controller...")
        bot_controller = MockBotController(trades_file)
        
        # Phân tích thời điểm giao dịch
        print("Đang phân tích thời điểm giao dịch...")
        result = bot_controller.timing_optimizer.update_timing_analysis(force=True)
        
        if result:
            print("Phân tích thành công!")
            
            # Lấy kết quả phân tích
            optimal_timing = bot_controller.timing_optimizer.settings.get('optimal_timing')
            
            # Hiển thị các giờ tốt nhất
            print("\n=== Giờ tốt nhất để giao dịch ===")
            best_hours = optimal_timing.get('best_hours', [])
            for hour in best_hours:
                print(f"Giờ {hour['hour']}: Lợi nhuận TB {hour['avg_return']:.2f}%, Tỷ lệ thắng {hour['win_rate']*100:.1f}%")
            
            # Hiển thị các ngày tốt nhất
            print("\n=== Ngày tốt nhất để giao dịch ===")
            best_days = optimal_timing.get('best_days', [])
            for day in best_days:
                print(f"{day['day']}: Lợi nhuận TB {day['avg_return']:.2f}%, Tỷ lệ thắng {day['win_rate']*100:.1f}%")
                
            # Hiển thị thời gian nắm giữ tối ưu
            print("\n=== Thời gian nắm giữ tối ưu ===")
            optimal_hold = optimal_timing.get('optimal_hold_time', {})
            if optimal_hold:
                print(f"Thời gian nắm giữ tối ưu: {optimal_hold.get('category')}")
                print(f"Lợi nhuận TB: {optimal_hold.get('avg_return', 0):.2f}%")
                print(f"Tỷ lệ thắng: {optimal_hold.get('win_rate', 0)*100:.1f}%")
                
            # Test chức năng điều chỉnh kích thước vị thế
            print("\n=== Test điều chỉnh kích thước vị thế ===")
            # Kiểm tra tại các thời điểm khác nhau
            test_times = [
                datetime(2023, 6, 1, 10, 0),  # 10:00 (giờ tốt)
                datetime(2023, 6, 1, 2, 0),   # 2:00 (giờ xấu)
                datetime(2023, 6, 5, 15, 0),  # 15:00 Thứ 2 (ngày tốt)
                datetime(2023, 6, 10, 15, 0), # 15:00 Thứ 7 (ngày xấu)
            ]
            
            # Lưu thời gian hiện tại để khôi phục sau khi test
            original_datetime = datetime
            
            try:
                # Monkey patch datetime.now để test các thời điểm khác nhau
                class MockDateTime(datetime):
                    @classmethod
                    def now(cls):
                        return test_time
                        
                for test_time in test_times:
                    import datetime as dt
                    dt.datetime = MockDateTime
                    
                    factor = bot_controller.timing_optimizer.get_position_size_factor()
                    should_trade, reason = bot_controller.timing_optimizer.should_trade_now()
                    
                    print(f"Thời điểm: {test_time.strftime('%Y-%m-%d %H:%M')} ({test_time.strftime('%A')})")
                    print(f"  - Hệ số điều chỉnh vị thế: {factor:.2f}x")
                    print(f"  - Nên giao dịch: {'Có' if should_trade else 'Không'}")
                    print(f"  - Lý do: {reason}")
                    
            finally:
                # Khôi phục datetime.now
                import datetime as dt
                dt.datetime = original_datetime
        else:
            print("Phân tích không thành công.")
            print(f"Lỗi: {bot_controller.timing_optimizer.last_error}")
            print(f"Chi tiết lỗi: {bot_controller.timing_optimizer.settings.get('last_error', 'Không rõ lỗi')}")
    except Exception as e:
        print(f"Lỗi khi chạy test: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    test_timing_optimizer()
