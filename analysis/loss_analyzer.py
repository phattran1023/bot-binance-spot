import pandas as pd
import numpy as np
from utils.logger import logger

class LossAnalyzer:
    """Phân tích các giao dịch thua lỗ để cải thiện chiến lược"""
    
    def analyze(self, trades):
        """
        Phân tích chi tiết các giao dịch thua lỗ
        
        Parameters:
        -----------
        trades : pd.DataFrame
            DataFrame chứa dữ liệu giao dịch
            
        Returns:
        --------
        dict
            Kết quả phân tích giao dịch thua lỗ
        """
        try:
            if not isinstance(trades, pd.DataFrame) or len(trades) < 5:
                return {
                    'success': False,
                    'message': 'Cần ít nhất 5 giao dịch để phân tích thua lỗ'
                }
            
            # Đảm bảo có cột 'pnl'
            if 'pnl' not in trades.columns:
                return {
                    'success': False,
                    'message': 'Không thể phân tích: Thiếu cột pnl'
                }
                
            # Đảm bảo có cột 'pnl_percent'
            if 'pnl_percent' not in trades.columns:
                # Thử tính toán từ pnl và amount nếu có
                trades = self._ensure_pnl_percent(trades)
                
                # Kiểm tra lại sau khi tính toán
                if 'pnl_percent' not in trades.columns:
                    return {
                        'success': False,
                        'message': 'Không thể phân tích: Thiếu cột pnl_percent và không thể tính toán'
                    }
            
            # Lọc các giao dịch thua lỗ - tạo bản sao để tránh warning
            losing_trades = trades[trades['pnl'] < 0].copy()
            
            if len(losing_trades) == 0:
                return {
                    'success': True,
                    'message': 'Không tìm thấy giao dịch thua lỗ nào.',
                    'stats': {
                        'count': 0,
                        'avg_loss_percent': 0,
                        'max_loss_percent': 0,
                        'consecutive_losses': 0
                    }
                }
            
            # Tính toán các thông số cơ bản
            count = len(losing_trades)
            avg_loss_percent = losing_trades['pnl_percent'].mean()
            max_loss_percent = losing_trades['pnl_percent'].min()
            total_loss = losing_trades['pnl'].sum()
            
            # Tìm chuỗi thua lỗ liên tiếp dài nhất
            consecutive_losses = self._find_consecutive_losses(trades)
            
            # Phân tích thời gian nắm giữ cho giao dịch thua
            hold_time_analysis = self._analyze_hold_time_for_losses(trades, losing_trades)
            
            # Phát hiện các mẫu thua lỗ
            loss_patterns = self._detect_loss_patterns(trades, losing_trades)
            
            # Tạo các khuyến nghị
            recommendations = self._generate_recommendations(
                trades, losing_trades,
                count, 
                avg_loss_percent, 
                max_loss_percent, 
                consecutive_losses,
                hold_time_analysis,
                loss_patterns
            )
            
            return {
                'success': True,
                'stats': {
                    'count': count,
                    'avg_loss_percent': float(avg_loss_percent),
                    'max_loss_percent': float(max_loss_percent),
                    'total_loss': float(total_loss),
                    'consecutive_losses': consecutive_losses,
                    'loss_rate': float(count / len(trades))
                },
                'hold_time_analysis': hold_time_analysis,
                'loss_patterns': loss_patterns,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Error analyzing losing trades: {e}")
            return {
                'success': False,
                'message': f'Lỗi phân tích thua lỗ: {str(e)}'
            }
    
    def _ensure_pnl_percent(self, trades):
        """Đảm bảo DataFrame có cột pnl_percent"""
        try:
            if 'pnl_percent' not in trades.columns:
                # Thử tính toán từ pnl và amount nếu có
                if 'pnl' in trades.columns and 'amount' in trades.columns:
                    trades.loc[:, 'pnl_percent'] = trades['pnl'] / trades['amount'].abs() * 100
                # Nếu không có amount, thử dùng entry_price và quantity
                elif 'pnl' in trades.columns and 'entry_price' in trades.columns and 'quantity' in trades.columns:
                    trades.loc[:, 'pnl_percent'] = trades['pnl'] / (trades['entry_price'] * trades['quantity']) * 100
                # Nếu chỉ có entry_price
                elif 'pnl' in trades.columns and 'entry_price' in trades.columns:
                    trades.loc[:, 'pnl_percent'] = trades['pnl'] / trades['entry_price'] * 100
                # Nếu không thể tính toán, tạo một cột giả
                else:
                    logger.warning("Không thể tính toán pnl_percent, sử dụng giá trị mặc định")
                    trades.loc[:, 'pnl_percent'] = trades['pnl'].apply(lambda x: -1.0 if x < 0 else 1.0)
        except Exception as e:
            logger.error(f"Lỗi khi tạo cột pnl_percent: {e}")
        
        return trades
    
    def _analyze_hold_time_for_losses(self, trades, losing_trades):
        """Phân tích thời gian nắm giữ cho giao dịch thua lỗ"""
        try:
            if 'hold_time' not in trades.columns and 'entry_date' in trades.columns and 'exit_date' in trades.columns:
                # Tính thời gian nắm giữ nếu chưa có
                trades.loc[:, 'hold_time'] = (pd.to_datetime(trades['exit_date']) - pd.to_datetime(trades['entry_date'])).dt.total_seconds() / 3600
                losing_trades.loc[:, 'hold_time'] = (pd.to_datetime(losing_trades['exit_date']) - pd.to_datetime(losing_trades['entry_date'])).dt.total_seconds() / 3600
            
            if 'hold_time' not in trades.columns:
                return {}
            
            # Thống kê thời gian nắm giữ
            losing_hold_mean = losing_trades['hold_time'].mean()
            winning_hold_mean = trades[trades['pnl'] > 0]['hold_time'].mean()
            
            # Phân loại thời gian nắm giữ
            hold_time_bins = [0, 1, 4, 12, 24, 48, float('inf')]
            hold_time_labels = ['<1h', '1-4h', '4-12h', '12-24h', '24-48h', '>48h']
            
            # Sử dụng .loc để tránh warning
            losing_trades.loc[:, 'hold_time_cat'] = pd.cut(
                losing_trades['hold_time'], 
                bins=hold_time_bins, 
                labels=hold_time_labels
            )
            
            # Phân tích tỷ lệ thua theo thời gian nắm giữ - thêm observed=False để tránh warning
            hold_time_loss_rate = losing_trades.groupby('hold_time_cat', observed=False).size() / losing_trades.shape[0]
            
            # Thông số thời gian nắm giữ có tỉ lệ thua cao nhất
            if not hold_time_loss_rate.empty:
                worst_hold_time = hold_time_loss_rate.idxmax()
                worst_hold_time_rate = hold_time_loss_rate.max()
            else:
                worst_hold_time = None
                worst_hold_time_rate = 0
            
            return {
                'losing_hold_mean': float(losing_hold_mean) if not np.isnan(losing_hold_mean) else 0,
                'winning_hold_mean': float(winning_hold_mean) if not np.isnan(winning_hold_mean) else 0,
                'hold_time_difference': float(losing_hold_mean - winning_hold_mean) if not (np.isnan(losing_hold_mean) or np.isnan(winning_hold_mean)) else 0,
                'worst_hold_time': worst_hold_time,
                'worst_hold_time_rate': float(worst_hold_time_rate)
            }
        except Exception as e:
            logger.error(f"Error analyzing hold time: {e}")
            return {}
    
    def _detect_loss_patterns(self, trades, losing_trades):
        """Phát hiện các mẫu trong giao dịch thua lỗ"""
        patterns = []
        
        try:
            # Đảm bảo có cột pnl_percent
            trades = self._ensure_pnl_percent(trades)
            losing_trades = self._ensure_pnl_percent(losing_trades)
            
            # Kiểm tra mẫu 1: Tỷ lệ thua cao sau một chuỗi thắng
            if 'entry_date' in trades.columns:
                # Sắp xếp theo thời gian
                sorted_trades = trades.sort_values('entry_date')
                
                # Tạo mảng kết quả giao dịch (1=thắng, 0=thua)
                results = (sorted_trades['pnl'] > 0).astype(int).values
                
                # Kiểm tra mẫu 1: Thua sau 3 thắng liên tiếp
                pattern1_count = 0
                pattern1_total = 0
                
                for i in range(3, len(results)):
                    if results[i-3:i].sum() == 3:  # 3 thắng liên tiếp
                        pattern1_total += 1
                        if results[i] == 0:  # Giao dịch tiếp theo thua
                            pattern1_count += 1
                            
                if pattern1_total >= 5 and pattern1_count / max(pattern1_total, 1) > 0.6:
                    patterns.append({
                        'pattern': 'Thua sau chuỗi thắng',
                        'description': f'Tỷ lệ thua cao ({pattern1_count}/{pattern1_total}) sau 3 giao dịch thắng liên tiếp.',
                        'suggestion': 'Xem xét giảm kích thước vị thế sau chuỗi thắng để giảm rủi ro tự tin thái quá.'
                    })
            
            # Kiểm tra mẫu 2: Thua lỗ nghiêm trọng ở một thời điểm cụ thể trong ngày
            if 'entry_date' in losing_trades.columns:
                # Sử dụng .loc để tránh warning
                losing_trades.loc[:, 'hour'] = pd.to_datetime(losing_trades['entry_date']).dt.hour
                hour_counts = losing_trades.groupby('hour').size()
                
                if len(hour_counts) > 0:
                    worst_hour = hour_counts.idxmax()
                    worst_hour_count = hour_counts.max()
                    
                    if worst_hour_count >= 5 and worst_hour_count / len(losing_trades) > 0.3:
                        patterns.append({
                            'pattern': 'Thua lỗ theo giờ',
                            'description': f'{worst_hour_count} giao dịch thua ({worst_hour_count/len(losing_trades):.1%}) xảy ra vào giờ {worst_hour}:00.',
                            'suggestion': f'Tránh giao dịch vào giờ {worst_hour}:00 hoặc đặc biệt thận trọng trong thời gian này.'
                        })
            
            # Kiểm tra mẫu 3: Thua lỗ lớn sau giao dịch có lãi lớn
            if len(trades) >= 2 and 'pnl_percent' in trades.columns:
                # Tạo bản sao để tránh warning
                trades_copy = trades.copy()
                
                # Thêm cột để đánh dấu giao dịch lãi lớn
                trades_copy.loc[:, 'big_win'] = (trades_copy['pnl_percent'] > trades_copy['pnl_percent'].quantile(0.8)) & (trades_copy['pnl'] > 0)
                
                # Phát hiện thua lỗ sau lãi lớn
                pattern3_count = 0
                pattern3_total = 0
                
                for i in range(1, len(trades_copy)):
                    if trades_copy.iloc[i-1]['big_win']:
                        pattern3_total += 1
                        if trades_copy.iloc[i]['pnl'] < 0:
                            pattern3_count += 1
                
                if pattern3_total >= 5 and pattern3_count / max(1, pattern3_total) > 0.5:
                    patterns.append({
                        'pattern': 'Thua sau lãi lớn',
                        'description': f'Tỷ lệ thua cao ({pattern3_count}/{pattern3_total}) sau giao dịch có lãi lớn.',
                        'suggestion': 'Thận trọng với tâm lý tự tin thái quá sau một giao dịch lãi lớn. Xem xét giảm kích cỡ vị thế hoặc bỏ qua giao dịch tiếp theo.'
                    })
                    
        except Exception as e:
            logger.error(f"Error detecting loss patterns: {e}")
            
        return patterns
    
    def _find_consecutive_losses(self, trades):
        """Tìm chuỗi thua lỗ liên tiếp dài nhất"""
        if 'pnl' not in trades.columns:
            return 0
            
        # Sắp xếp theo thời gian nếu có
        if 'entry_date' in trades.columns:
            sorted_trades = trades.sort_values('entry_date')
        else:
            sorted_trades = trades
        
        # Tạo chuỗi các kết quả giao dịch (1 = lãi, 0 = thua)
        wins = sorted_trades['pnl'] > 0
        
        # Tìm chuỗi dài nhất của các số 0 liên tiếp
        max_streak = 0
        current_streak = 0
        
        for win in wins:
            if not win:  # Nếu thua
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:  # Nếu thắng
                current_streak = 0
                
        return max_streak
    
    def _generate_recommendations(self, trades, losing_trades, count, avg_loss, max_loss, consecutive_losses, hold_time_analysis, loss_patterns):
        """Tạo các khuyến nghị để giảm thiểu thua lỗ"""
        recommendations = []
        
        try:
            # Đảm bảo có cột pnl_percent
            trades = self._ensure_pnl_percent(trades)
            losing_trades = self._ensure_pnl_percent(losing_trades)
            
            # Thêm các khuyến nghị từ mẫu thua lỗ đã phát hiện
            for pattern in loss_patterns:
                recommendations.append({
                    'issue': pattern['pattern'],
                    'description': pattern['description'],
                    'suggestion': pattern['suggestion']
                })
            
            # Khuyến nghị dựa trên thời gian nắm giữ
            if hold_time_analysis and 'hold_time_difference' in hold_time_analysis:
                hold_diff = hold_time_analysis['hold_time_difference']
                
                if hold_diff > 5:  # Giao dịch thua nắm giữ lâu hơn giao dịch thắng
                    recommendations.append({
                        'issue': 'Thời gian nắm giữ quá lâu cho giao dịch thua',
                        'description': f'Giao dịch thua được nắm giữ trung bình lâu hơn {abs(hold_diff):.1f} giờ so với giao dịch thắng.',
                        'suggestion': 'Cân nhắc sử dụng stop loss chặt chẽ hơn để cắt lỗ sớm khi giao dịch chuyển động ngược lại.'
                    })
                elif hold_diff < -5:  # Giao dịch thua nắm giữ ngắn hơn giao dịch thắng
                    recommendations.append({
                        'issue': 'Thời gian nắm giữ quá ngắn cho giao dịch thắng',
                        'description': f'Giao dịch thắng được nắm giữ trung bình lâu hơn {abs(hold_diff):.1f} giờ so với giao dịch thua.',
                        'suggestion': 'Cân nhắc cho giao dịch nhiều thời gian hơn để phát triển, đừng vội cắt lãi quá sớm.'
                    })
            
            # Khuyến nghị dựa trên chuỗi thua liên tiếp
            if consecutive_losses >= 5:
                recommendations.append({
                    'issue': f'Chuỗi thua liên tiếp dài ({consecutive_losses})',
                    'description': f'Phát hiện chuỗi thua lỗ dài nhất là {consecutive_losses} giao dịch liên tiếp.',
                    'suggestion': 'Xem xét dừng giao dịch sau 3 lần thua liên tiếp và đánh giá lại điều kiện thị trường hoặc tham số chiến lược.'
                })
            
            # Khuyến nghị dựa trên thua lỗ lớn nhất
            if max_loss < -10:  # Thua lỗ hơn 10%
                recommendations.append({
                    'issue': 'Thua lỗ lớn',
                    'description': f'Thua lỗ lớn nhất là {max_loss:.2f}%, vượt ngưỡng -10%.',
                    'suggestion': 'Thiết lập stop loss chặt chẽ hơn (ví dụ: 5-7%) để giới hạn tổn thất cho mỗi giao dịch.'
                })
            
            # Khuyến nghị dựa trên tỷ lệ lỗ trung bình so với lãi trung bình
            winning_trades = trades[trades['pnl'] > 0]
            if len(winning_trades) > 0 and 'pnl_percent' in winning_trades.columns:
                avg_win_percent = winning_trades['pnl_percent'].mean()
                if abs(avg_loss) > avg_win_percent:
                    recommendations.append({
                        'issue': 'Tỷ lệ lỗ trung bình cao hơn lãi trung bình',
                        'description': f'Tỷ lệ lỗ trung bình ({avg_loss:.2f}%) cao hơn tỷ lệ lãi trung bình ({avg_win_percent:.2f}%).',
                        'suggestion': 'Xem xét điều chỉnh chiến lược để tăng tỷ lệ lãi hoặc giảm tỷ lệ lỗ.'
                    })
        
        except Exception as e:
            logger.error(f"Error generating loss recommendations: {e}")
            
        return recommendations
