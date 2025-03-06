import pandas as pd
from utils.logger import logger

class TradingTimingAnalyzer:
    """Phân tích hiệu suất chiến lược theo thời gian giao dịch"""
    
    def analyze(self, trades):
        """Phân tích thời điểm giao dịch và thời lượng nắm giữ"""
        try:
            # Chuyển đổi thời gian nếu cần
            if isinstance(trades['entry_date'].iloc[0], str):
                trades['entry_date'] = pd.to_datetime(trades['entry_date'])
            
            if isinstance(trades['exit_date'].iloc[0], str):
                trades['exit_date'] = pd.to_datetime(trades['exit_date'])
                
            # Tính thời gian nắm giữ
            trades['hold_time'] = (trades['exit_date'] - trades['entry_date']).dt.total_seconds() / 3600  # Giờ
            
            # Thêm thông tin giờ, ngày trong tuần
            trades['hour'] = trades['entry_date'].dt.hour
            trades['day_of_week'] = trades['entry_date'].dt.dayofweek  # 0=Monday, 6=Sunday
            
            # Phân tích hiệu suất theo giờ trong ngày
            hour_performance = trades.groupby('hour')['pnl_percent'].mean().reset_index()
            best_hour = hour_performance.loc[hour_performance['pnl_percent'].idxmax()]
            worst_hour = hour_performance.loc[hour_performance['pnl_percent'].idxmin()]
            
            # Phân tích hiệu suất theo ngày trong tuần
            day_map = {0: "Thứ Hai", 1: "Thứ Ba", 2: "Thứ Tư", 3: "Thứ Năm", 4: "Thứ Sáu", 5: "Thứ Bảy", 6: "Chủ Nhật"}
            trades['day_name'] = trades['day_of_week'].map(day_map)
            day_performance = trades.groupby('day_name')['pnl_percent'].mean().reset_index()
            
            # Phân tích thời gian nắm giữ và hiệu suất
            # Phân nhóm thời gian nắm giữ
            hold_time_bins = [0, 1, 4, 12, 24, 72, float('inf')]
            hold_time_labels = ['<1h', '1-4h', '4-12h', '12-24h', '1-3d', '>3d']
            trades['hold_time_category'] = pd.cut(trades['hold_time'], bins=hold_time_bins, labels=hold_time_labels)
            
            hold_time_performance = trades.groupby('hold_time_category', observed=False)['pnl_percent'].agg(
                ['mean', 'std', 'count']
            ).reset_index()
            
            best_hold_time = hold_time_performance.loc[hold_time_performance['mean'].idxmax()]
            
            return {
                'hour_performance': hour_performance.to_dict('records'),
                'day_performance': day_performance.to_dict('records'),
                'hold_time_performance': hold_time_performance.to_dict('records'),
                'best_trading_time': {
                    'hour': int(best_hour['hour']),
                    'avg_return': float(best_hour['pnl_percent'])
                },
                'worst_trading_time': {
                    'hour': int(worst_hour['hour']),
                    'avg_return': float(worst_hour['pnl_percent'])
                },
                'optimal_hold_time': {
                    'category': best_hold_time['hold_time_category'],
                    'avg_return': float(best_hold_time['mean']),
                    'trade_count': int(best_hold_time['count'])
                }
            }
        except Exception as e:
            logger.error(f"Error analyzing trading timing: {e}")
            return {
                'error': str(e)
            }
