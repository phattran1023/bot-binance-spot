import pandas as pd
import numpy as np
from utils.logger import logger

class OptimizationRecommender:
    """Phân tích kết quả backtest và đề xuất tối ưu hóa tham số"""
    
    def __init__(self):
        pass
    
    def analyze_backtest_results(self, results, strategy_name, current_params):
        """Phân tích kết quả backtest và đưa ra đề xuất"""
        try:
            # Kiểm tra xem có đủ dữ liệu để phân tích không
            if not results or not results.get('trades') or len(results.get('trades', [])) < 5:
                return {
                    'success': False,
                    'message': 'Không đủ giao dịch để phân tích và đưa ra đề xuất.',
                    'score': 0
                }
            
            # Phân tích dựa trên chiến lược
            if strategy_name == 'moving_average':
                return self._analyze_ma_strategy(results, current_params)
            elif strategy_name == 'rsi':
                return self._analyze_rsi_strategy(results, current_params)
            else:
                return {
                    'success': False,
                    'message': f'Không hỗ trợ phân tích chiến lược {strategy_name}',
                    'score': 0
                }
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích kết quả backtest: {e}")
            return {
                'success': False,
                'message': f'Lỗi phân tích: {str(e)}',
                'score': 0
            }
    
    def _analyze_ma_strategy(self, results, current_params):
        """Phân tích chiến lược Moving Average"""
        try:
            metrics = results.get('metrics', {})
            trades = results.get('trades', [])
            
            # Tính điểm hiệu suất
            score = self._calculate_strategy_score(metrics)
            
            # Phân tích độ phù hợp của các tham số hiện tại
            short_window = current_params.get('short_window', 9)
            long_window = current_params.get('long_window', 20)
            window_distance = long_window - short_window
            
            recommendations = []
            message = "Chiến lược Moving Average đã được phân tích."
            
            # Đánh giá tham số và đưa ra đề xuất
            if score < 50:
                message = "Hiệu suất chiến lược Moving Average không tốt, cần điều chỉnh tham số."
                
                # Đề xuất dựa trên khoảng cách giữa MA ngắn và dài
                if window_distance < 10:
                    recommendations.append({
                        'param': 'window_distance',
                        'current': window_distance,
                        'suggestion': '15-20',
                        'description': 'Khoảng cách giữa MA ngắn và dài quá nhỏ, điều này dễ tạo tín hiệu giả.'
                    })
                elif window_distance > 25:
                    recommendations.append({
                        'param': 'window_distance',
                        'current': window_distance,
                        'suggestion': '15-18',
                        'description': 'Khoảng cách giữa MA ngắn và dài quá lớn, điều này làm chậm phản ứng của chiến lược.'
                    })
                    
                # Đề xuất về MA ngắn
                if short_window < 5:
                    recommendations.append({
                        'param': 'short_window',
                        'current': short_window,
                        'suggestion': '8-9',
                        'description': 'MA ngắn quá nhỏ khiến chiến lược nhạy cảm với nhiễu thị trường.'
                    })
                elif short_window > 12:
                    recommendations.append({
                        'param': 'short_window',
                        'current': short_window,
                        'suggestion': '8-9',
                        'description': 'MA ngắn quá lớn làm giảm khả năng phản ứng với xu hướng.'
                    })
                
                # Đề xuất kết hợp cho cả short và long MA
                if metrics.get('win_rate', 0) < 0.45 or metrics.get('profit_factor', 1) < 1.2:
                    recommendations.append({
                        'param': 'combined',
                        'current': f'short={short_window}, long={long_window}',
                        'suggestion': f'short=8, long=21',
                        'description': 'Tham số MA tối ưu phổ biến cho nhiều cặp tiền là MA(8,21)'
                    })
            elif score >= 50 and score < 70:
                message = "Hiệu suất chiến lược Moving Average tương đối ổn, có thể cải thiện."
                
                # Đề xuất tinh chỉnh nhỏ
                if window_distance < 12 or window_distance > 20:
                    recommendations.append({
                        'param': 'window_distance',
                        'current': window_distance,
                        'suggestion': '15',
                        'description': 'Khoảng cách MA lý tưởng thường trong khoảng 13-18.'
                    })
            else:
                message = "Hiệu suất chiến lược Moving Average tốt, không cần điều chỉnh lớn."
                
                if metrics.get('max_drawdown', 0) > 15:
                    recommendations.append({
                        'param': 'long_window',
                        'current': long_window,
                        'suggestion': str(long_window + 2),
                        'description': 'Tăng nhẹ MA dài để giảm số lượng tín hiệu và giảm drawdown.'
                    })
            
            return {
                'success': True,
                'message': message,
                'score': score,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Lỗi phân tích MA: {e}")
            return {
                'success': False,
                'message': f'Lỗi phân tích MA: {str(e)}',
                'score': 0
            }
    
    def _analyze_rsi_strategy(self, results, current_params):
        """Phân tích chiến lược RSI"""
        try:
            metrics = results.get('metrics', {})
            trades = results.get('trades', [])
            
            # Tính điểm hiệu suất
            score = self._calculate_strategy_score(metrics)
            
            # Phân tích độ phù hợp của các tham số hiện tại
            period = current_params.get('period', 14)
            overbought = current_params.get('overbought', 70)
            oversold = current_params.get('oversold', 30)
            threshold_range = overbought - oversold
            
            recommendations = []
            message = "Chiến lược RSI đã được phân tích."
            
            # Đánh giá tham số và đưa ra đề xuất
            if score < 50:
                message = "Hiệu suất chiến lược RSI không tốt, cần điều chỉnh tham số."
                
                # Đề xuất về chu kỳ RSI
                if period < 8:
                    recommendations.append({
                        'param': 'period',
                        'current': period,
                        'suggestion': '14',
                        'description': 'Chu kỳ RSI quá ngắn dễ tạo tín hiệu giả trong thị trường đi ngang.'
                    })
                elif period > 20:
                    recommendations.append({
                        'param': 'period',
                        'current': period,
                        'suggestion': '14',
                        'description': 'Chu kỳ RSI quá dài làm trễ tín hiệu trong thị trường xu hướng mạnh.'
                    })
                
                # Đề xuất về ngưỡng
                if threshold_range < 30:
                    recommendations.append({
                        'param': 'thresholds',
                        'current': f'overbought={overbought}, oversold={oversold}',
                        'suggestion': f'overbought=70, oversold=30',
                        'description': 'Khoảng cách giữa ngưỡng quá nhỏ tạo quá nhiều tín hiệu, dẫn đến nhiều giao dịch thua lỗ.'
                    })
                elif threshold_range > 50:
                    recommendations.append({
                        'param': 'thresholds',
                        'current': f'overbought={overbought}, oversold={oversold}',
                        'suggestion': f'overbought=70, oversold=30',
                        'description': 'Khoảng cách giữa ngưỡng quá lớn khiến bỏ lỡ nhiều cơ hội giao dịch.'
                    })
                
                # Đề xuất kết hợp
                if metrics.get('win_rate', 0) < 0.45:
                    recommendations.append({
                        'param': 'combined',
                        'current': f'period={period}, overbought={overbought}, oversold={oversold}',
                        'suggestion': f'period=14, overbought=70, oversold=30',
                        'description': 'Tham số chuẩn của RSI(14,70,30) thường hoạt động tốt cho nhiều cặp tiền.'
                    })
            elif score >= 50 and score < 70:
                message = "Hiệu suất chiến lược RSI tương đối ổn, có thể cải thiện."
                
                # Đề xuất tinh chỉnh nhỏ
                if overbought < 65:
                    recommendations.append({
                        'param': 'overbought',
                        'current': overbought,
                        'suggestion': '70',
                        'description': 'Tăng ngưỡng quá mua để giảm số lượng tín hiệu bán giả.'
                    })
                if oversold > 35:
                    recommendations.append({
                        'param': 'oversold',
                        'current': oversold,
                        'suggestion': '30',
                        'description': 'Giảm ngưỡng quá bán để giảm số lượng tín hiệu mua giả.'
                    })
            else:
                message = "Hiệu suất chiến lược RSI tốt, không cần điều chỉnh lớn."
                
                if metrics.get('max_drawdown', 0) > 15:
                    # Nếu hiệu suất tốt nhưng drawdown vẫn cao
                    recommendations.append({
                        'param': 'thresholds',
                        'current': f'overbought={overbought}, oversold={oversold}',
                        'suggestion': f'overbought={overbought + 5}, oversold={oversold - 5}',
                        'description': 'Tăng khoảng cách giữa ngưỡng để giảm số lượng giao dịch, giúp giảm drawdown.'
                    })
            
            return {
                'success': True,
                'message': message,
                'score': score,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Lỗi phân tích RSI: {e}")
            return {
                'success': False,
                'message': f'Lỗi phân tích RSI: {str(e)}',
                'score': 0
            }
    
    def _calculate_strategy_score(self, metrics):
        """Tính điểm hiệu suất của chiến lược"""
        try:
            # Điểm tối đa: 100
            score = 0
            
            # Điểm từ tỷ lệ thắng (tối đa 30 điểm)
            win_rate = metrics.get('win_rate', 0)
            if win_rate >= 0.65:
                score += 30
            elif win_rate >= 0.55:
                score += 25
            elif win_rate >= 0.5:
                score += 20
            elif win_rate >= 0.45:
                score += 15
            elif win_rate >= 0.4:
                score += 10
            else:
                score += 5
            
            # Điểm từ profit factor (tối đa 30 điểm)
            profit_factor = metrics.get('profit_factor', 0)
            if profit_factor >= 2.0:
                score += 30
            elif profit_factor >= 1.7:
                score += 25
            elif profit_factor >= 1.5:
                score += 20
            elif profit_factor >= 1.3:
                score += 15
            elif profit_factor >= 1.0:
                score += 10
            else:
                score += 0
            
            # Điểm từ drawdown tối đa (tối đa 20 điểm)
            max_drawdown = metrics.get('max_drawdown', 100)
            if max_drawdown <= 5:
                score += 20
            elif max_drawdown <= 10:
                score += 15
            elif max_drawdown <= 15:
                score += 10
            elif max_drawdown <= 20:
                score += 5
            else:
                score += 0
            
            # Điểm từ số lượng giao dịch (tối đa 10 điểm)
            # Quá ít hoặc quá nhiều giao dịch đều không lý tưởng
            total_trades = metrics.get('total_trades', 0)
            if 20 <= total_trades <= 100:
                score += 10
            elif 10 <= total_trades < 20 or 100 < total_trades <= 200:
                score += 8
            elif 5 <= total_trades < 10 or 200 < total_trades <= 500:
                score += 5
            else:
                score += 2
            
            # Điểm từ tổng lãi/lỗ (tối đa 10 điểm)
            total_pnl = metrics.get('total_pnl', 0)
            if total_pnl > 0:
                # Điểm thưởng thêm cho lợi nhuận dương
                score += min(10, int(total_pnl / 10))
            
            return min(100, score)  # Giới hạn tối đa 100 điểm
            
        except Exception as e:
            logger.error(f"Lỗi tính điểm chiến lược: {e}")
            return 0
