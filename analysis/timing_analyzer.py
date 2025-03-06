import pandas as pd
import numpy as np
from datetime import datetime
from utils.logger import logger

class TradingTimingAnalyzer:
    """Phân tích hiệu suất chiến lược theo thời gian giao dịch"""
    
    def analyze(self, trades):
        """Phân tích thời điểm giao dịch và thời lượng nắm giữ"""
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
                'optimal_timing': optimal_timing
            }

        except Exception as e:
            logger.error(f"Lỗi khi phân tích thời gian giao dịch: {e}")
            return {
                'success': False,
                'message': f'Lỗi phân tích: {str(e)}'
            }
    
    def _analyze_hourly_performance(self, trades):
        """Phân tích hiệu suất theo giờ trong ngày"""
        hourly_stats = trades.groupby('hour').agg({
            'pnl': ['count', 'mean', 'sum'],
            'pnl_percent': ['mean', 'std']
        })
        
        # Tính tỷ lệ thắng theo giờ
        win_rates = trades.groupby('hour')['pnl'].apply(
            lambda x: (x > 0).mean()
        )
        
        # Kết hợp các thống kê
        hourly_stats_dict = {}
        
        for hour in range(24):
            if hour in hourly_stats.index:
                stats = hourly_stats.loc[hour]
                hourly_stats_dict[hour] = {
                    'trade_count': int(stats[('pnl', 'count')]),
                    'avg_return': float(stats[('pnl_percent', 'mean')]),
                    'total_pnl': float(stats[('pnl', 'sum')]),
                    'win_rate': float(win_rates[hour]) if hour in win_rates.index else 0
                }
            else:
                hourly_stats_dict[hour] = {
                    'trade_count': 0,
                    'avg_return': 0,
                    'total_pnl': 0,
                    'win_rate': 0
                }
        
        # Xác định giờ tốt nhất/tệ nhất
        best_hour = None
        worst_hour = None
        best_return = float('-inf')
        worst_return = float('inf')
        
        for hour, stats in hourly_stats_dict.items():
            if stats['trade_count'] >= 3:  # Cần ít nhất 3 giao dịch để đánh giá
                if stats['avg_return'] > best_return:
                    best_return = stats['avg_return']
                    best_hour = hour
                if stats['avg_return'] < worst_return:
                    worst_return = stats['avg_return']
                    worst_hour = hour
        
        # Nhóm các giờ thành các khoảng thời gian
        time_periods = {
            'morning': list(range(6, 12)),
            'afternoon': list(range(12, 18)),
            'evening': list(range(18, 24)),
            'night': list(range(0, 6))
        }
        
        period_stats = {}
        for period_name, hours in time_periods.items():
            period_trades = trades[trades['hour'].isin(hours)]
            if not period_trades.empty:
                period_stats[period_name] = {
                    'trade_count': len(period_trades),
                    'avg_return': float(period_trades['pnl_percent'].mean()),
                    'win_rate': float((period_trades['pnl'] > 0).mean()),
                    'hours': hours
                }
            else:
                period_stats[period_name] = {
                    'trade_count': 0,
                    'avg_return': 0,
                    'win_rate': 0,
                    'hours': hours
                }
        
        return {
            'hourly_stats': hourly_stats_dict,
            'best_hour': {
                'hour': best_hour,
                'avg_return': hourly_stats_dict[best_hour]['avg_return'] if best_hour is not None else 0,
                'win_rate': hourly_stats_dict[best_hour]['win_rate'] if best_hour is not None else 0,
                'trade_count': hourly_stats_dict[best_hour]['trade_count'] if best_hour is not None else 0
            },
            'worst_hour': {
                'hour': worst_hour,
                'avg_return': hourly_stats_dict[worst_hour]['avg_return'] if worst_hour is not None else 0,
                'win_rate': hourly_stats_dict[worst_hour]['win_rate'] if worst_hour is not None else 0,
                'trade_count': hourly_stats_dict[worst_hour]['trade_count'] if worst_hour is not None else 0
            },
            'period_stats': period_stats
        }
    
    def _analyze_daily_performance(self, trades):
        """Phân tích hiệu suất theo ngày trong tuần"""
        day_names = {0: 'Monday', 1: 'Tuesday', 2: 'Wednesday', 3: 'Thursday', 
                    4: 'Friday', 5: 'Saturday', 6: 'Sunday'}
        
        daily_stats = trades.groupby('day_of_week').agg({
            'pnl': ['count', 'mean', 'sum'],
            'pnl_percent': ['mean', 'std']
        })
        
        # Tính tỷ lệ thắng theo ngày
        win_rates = trades.groupby('day_of_week')['pnl'].apply(
            lambda x: (x > 0).mean()
        )
        
        # Kết hợp các thống kê
        daily_stats_dict = {}
        
        for day in range(7):
            if day in daily_stats.index:
                stats = daily_stats.loc[day]
                daily_stats_dict[day_names[day]] = {
                    'day_num': day,
                    'trade_count': int(stats[('pnl', 'count')]),
                    'avg_return': float(stats[('pnl_percent', 'mean')]),
                    'total_pnl': float(stats[('pnl', 'sum')]),
                    'win_rate': float(win_rates[day]) if day in win_rates.index else 0
                }
            else:
                daily_stats_dict[day_names[day]] = {
                    'day_num': day,
                    'trade_count': 0,
                    'avg_return': 0,
                    'total_pnl': 0,
                    'win_rate': 0
                }
        
        # Xác định ngày tốt nhất/tệ nhất
        best_day = None
        worst_day = None
        best_return = float('-inf')
        worst_return = float('inf')
        
        for day_name, stats in daily_stats_dict.items():
            if stats['trade_count'] >= 3:  # Cần ít nhất 3 giao dịch để đánh giá
                if stats['avg_return'] > best_return:
                    best_return = stats['avg_return']
                    best_day = day_name
                if stats['avg_return'] < worst_return:
                    worst_return = stats['avg_return']
                    worst_day = day_name
        
        return {
            'daily_stats': daily_stats_dict,
            'best_day': {
                'day': best_day,
                'avg_return': daily_stats_dict[best_day]['avg_return'] if best_day is not None else 0,
                'win_rate': daily_stats_dict[best_day]['win_rate'] if best_day is not None else 0,
                'trade_count': daily_stats_dict[best_day]['trade_count'] if best_day is not None else 0
            },
            'worst_day': {
                'day': worst_day,
                'avg_return': daily_stats_dict[worst_day]['avg_return'] if worst_day is not None else 0,
                'win_rate': daily_stats_dict[worst_day]['win_rate'] if worst_day is not None else 0,
                'trade_count': daily_stats_dict[worst_day]['trade_count'] if worst_day is not None else 0
            }
        }
    
    def _analyze_hold_time_performance(self, trades):
        """Phân tích hiệu suất theo thời gian nắm giữ"""
        # Phân loại thời gian nắm giữ
        hold_time_bins = [0, 1, 4, 12, 24, 48, float('inf')]
        hold_time_labels = ['<1h', '1-4h', '4-12h', '12-24h', '24-48h', '>48h']
        
        trades['hold_time_category'] = pd.cut(trades['hold_time'], bins=hold_time_bins, labels=hold_time_labels)
        
        # Tính thống kê theo thời gian nắm giữ
        hold_time_stats = trades.groupby('hold_time_category').agg({
            'pnl': ['count', 'mean', 'sum'],
            'pnl_percent': ['mean', 'std']
        })
        
        # Tính tỷ lệ thắng theo thời gian nắm giữ
        win_rates = trades.groupby('hold_time_category')['pnl'].apply(
            lambda x: (x > 0).mean()
        )
        
        # Kết hợp các thống kê
        performance_by_holdtime = []
        
        for category in hold_time_labels:
            if category in hold_time_stats.index:
                stats = hold_time_stats.loc[category]
                performance_by_holdtime.append({
                    'category': category,
                    'trade_count': int(stats[('pnl', 'count')]),
                    'avg_return': float(stats[('pnl_percent', 'mean')]),
                    'win_rate': float(win_rates[category]) if category in win_rates.index else 0,
                    'total_pnl': float(stats[('pnl', 'sum')])
                })
        
        # Xác định thời gian nắm giữ tối ưu
        optimal_hold = None
        best_return = float('-inf')
        
        for perf in performance_by_holdtime:
            if perf['trade_count'] >= 3:  # Cần ít nhất 3 giao dịch để đánh giá
                if perf['avg_return'] > best_return:
                    best_return = perf['avg_return']
                    optimal_hold = perf
        
        return {
            'performance_by_holdtime': performance_by_holdtime,
            'optimal_hold_time': optimal_hold
        }
    
    def _identify_optimal_timing(self, hourly_performance, daily_performance):
        """Xác định mẫu hình thời gian tối ưu cho giao dịch"""
        optimal_timing = {
            'best_hours': [],
            'worst_hours': [],
            'best_days': [],
            'worst_days': [],
            'restricted_periods': []
        }
        
        # Xác định giờ tốt nhất
        hour_threshold = 0  # Ngưỡng lợi nhuận trung bình phần trăm
        for hour, stats in hourly_performance['hourly_stats'].items():
            if stats['trade_count'] >= 3 and stats['avg_return'] > hour_threshold:
                optimal_timing['best_hours'].append({
                    'hour': hour,
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate'],
                    'performance_factor': min(2.0, max(1.0, 1 + stats['avg_return']/10))  # Hệ số hiệu suất
                })
            elif stats['trade_count'] >= 3 and stats['avg_return'] < -hour_threshold:
                optimal_timing['worst_hours'].append({
                    'hour': hour,
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate']
                })
        
        # Sắp xếp theo hiệu suất
        optimal_timing['best_hours'] = sorted(
            optimal_timing['best_hours'], 
            key=lambda x: x['avg_return'], 
            reverse=True
        )
        
        optimal_timing['worst_hours'] = sorted(
            optimal_timing['worst_hours'], 
            key=lambda x: x['avg_return']
        )
        
        # Xác định ngày tốt nhất
        for day_name, stats in daily_performance['daily_stats'].items():
            if stats['trade_count'] >= 3 and stats['avg_return'] > 0:
                optimal_timing['best_days'].append({
                    'day': day_name,
                    'day_num': stats['day_num'],
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate'],
                    'performance_factor': min(1.5, max(1.0, 1 + stats['avg_return']/15))  # Hệ số hiệu suất
                })
            elif stats['trade_count'] >= 3 and stats['avg_return'] < 0:
                optimal_timing['worst_days'].append({
                    'day': day_name,
                    'day_num': stats['day_num'],
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate']
                })
        
        # Sắp xếp theo hiệu suất
        optimal_timing['best_days'] = sorted(
            optimal_timing['best_days'], 
            key=lambda x: x['avg_return'], 
            reverse=True
        )
        
        optimal_timing['worst_days'] = sorted(
            optimal_timing['worst_days'], 
            key=lambda x: x['avg_return']
        )
        
        # Xác định các khoảng thời gian nên hạn chế giao dịch
        # Thời điểm có hiệu suất âm và tỷ lệ thắng thấp
        for hour, stats in hourly_performance['hourly_stats'].items():
            if stats['trade_count'] >= 5 and stats['avg_return'] < -0.5 and stats['win_rate'] < 0.4:
                optimal_timing['restricted_periods'].append({
                    'type': 'hour',
                    'value': hour,
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate'],
                    'restriction_level': 'high'  # Mức độ hạn chế: high=nên tránh, medium=cẩn trọng
                })
            elif stats['trade_count'] >= 3 and stats['avg_return'] < 0 and stats['win_rate'] < 0.5:
                optimal_timing['restricted_periods'].append({
                    'type': 'hour',
                    'value': hour,
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate'],
                    'restriction_level': 'medium'
                })
        
        for day_name, stats in daily_performance['daily_stats'].items():
            if stats['trade_count'] >= 5 and stats['avg_return'] < -0.5 and stats['win_rate'] < 0.4:
                optimal_timing['restricted_periods'].append({
                    'type': 'day',
                    'value': stats['day_num'],
                    'day': day_name,
                    'avg_return': stats['avg_return'],
                    'win_rate': stats['win_rate'],
                    'restriction_level': 'high'
                })
        
        return optimal_timing
