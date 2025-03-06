import pandas as pd
from utils.logger import logger

class LossAnalyzer:
    """Phân tích các giao dịch thua lỗ để phát hiện nguyên nhân và mẫu hình"""
    
    def analyze(self, trades):
        """Phân tích giao dịch thua lỗ để xác định mẫu hình"""
        try:
            # Lọc các giao dịch lỗ
            losing_trades = trades[trades['pnl'] < 0].copy()
            
            if len(losing_trades) == 0:
                return {
                    'message': 'Không có giao dịch thua lỗ để phân tích',
                    'recommendations': []
                }
                
            # Tính tỷ lệ lỗ trung bình
            avg_loss = losing_trades['pnl_percent'].mean()
            
            # Tính toán thống kê mô tả cho các giao dịch lỗ
            loss_stats = {
                'count': len(losing_trades),
                'avg_loss_percent': float(avg_loss),
                'max_loss_percent': float(losing_trades['pnl_percent'].min()),
                'consecutive_losses': 0
            }
            
            # Phân tích chuỗi thua lỗ liên tiếp
            if len(trades) > 0:
                trades_sorted = trades.sort_values('entry_date')
                is_win = (trades_sorted['pnl'] > 0).astype(int)
                
                # Nhóm theo các streak
                win_groups = (is_win.diff() != 0).cumsum()
                grouped = pd.DataFrame({'win': is_win, 'group': win_groups})
                streaks = grouped.groupby(['group', 'win']).size().reset_index(name='streak_length')
                losing_streaks = streaks[streaks['win'] == 0]
                
                if len(losing_streaks) > 0:
                    loss_stats['consecutive_losses'] = int(losing_streaks['streak_length'].max())
            
            # Xác định các mẫu hình thị trường thường dẫn đến thua lỗ
            recommendations = []
            
            # Khuyến nghị dựa trên biến động
            if 'volatility_category' in losing_trades.columns:
                volatility_counts = losing_trades['volatility_category'].value_counts(normalize=True)
                high_volatility_losses = volatility_counts.get('Cao', 0) + volatility_counts.get('Rất cao', 0)
                
                if high_volatility_losses > 0.5:  # Nếu hơn 50% lỗ là do biến động cao
                    recommendations.append({
                        'issue': 'Biến động cao',
                        'description': 'Chiến lược thường thua lỗ trong điều kiện biến động cao',
                        'suggestion': 'Tăng ngưỡng/độ nhạy stop loss hoặc bổ sung bộ lọc biến động trước khi giao dịch'
                    })
            
            # Thêm các khuyến nghị dựa trên hình mẫu thời gian
            if 'hour' in losing_trades.columns:
                hour_loss_rate = losing_trades.groupby('hour').size() / trades.groupby('hour').size()
                worst_hours = hour_loss_rate[hour_loss_rate > 0.7]  # Giờ có tỷ lệ thua trên 70%
                
                if len(worst_hours) > 0:
                    bad_hours = ", ".join([str(h) for h in worst_hours.index])
                    recommendations.append({
                        'issue': 'Thời gian giao dịch không tốt',
                        'description': f'Tỷ lệ thua cao trong các giờ: {bad_hours}',
                        'suggestion': 'Tránh giao dịch trong những khung giờ này hoặc điều chỉnh tham số cho phù hợp'
                    })
            
            return {
                'stats': loss_stats,
                'recommendations': recommendations
            }
        except Exception as e:
            logger.error(f"Error analyzing losing trades: {e}")
            return {
                'stats': {},
                'recommendations': []
            }
