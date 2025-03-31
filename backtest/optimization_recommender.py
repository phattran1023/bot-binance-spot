import pandas as pd
import numpy as np
from utils.logger import logger

class OptimizationRecommender:
    """Phân tích kết quả backtest và đề xuất tối ưu hóa tham số"""
    
    def __init__(self):
        pass
    
    def analyze_backtest_results(self, results, strategy_name=None, current_params=None):
        """Phân tích kết quả backtest và đưa ra đề xuất"""
        try:
            # Set default values if not provided
            if strategy_name is None:
                strategy_name = 'enhanced'  # Always use Enhanced strategy
                
            if current_params is None:
                # Default parameters for Enhanced strategy
                current_params = {
                    'ma_short': 9,
                    'ma_long': 21,
                    'ma_trend': 50, 
                    'rsi_period': 14,
                    'rsi_overbought': 70,
                    'rsi_oversold': 30,
                    'macd_fast': 12,
                    'macd_slow': 26,
                    'macd_signal': 9,
                    'min_confirmation': 2,
                    'min_volatility': 0.05
                }
            
            # Kiểm tra xem có đủ dữ liệu để phân tích không
            if not results or not results.get('trades') or len(results.get('trades', [])) < 5:
                return {
                    'success': False,
                    'message': 'Không đủ giao dịch để phân tích và đưa ra đề xuất.',
                    'score': 0
                }
            
            # Phân tích dựa trên chiến lược (luôn coi là Enhanced)
            metrics = results.get('metrics', {})
            trades = results.get('trades', [])
            
            # Tính điểm hiệu suất
            score = self._calculate_strategy_score(metrics)
            
            # Phân tích và đưa ra đề xuất cho Enhanced Strategy
            recommendations = []
            message = "Chiến lược Enhanced đã được phân tích."
            
            # Kiểm tra hiệu suất và đưa ra đề xuất
            if score < 50:
                message = "Hiệu suất chiến lược không tốt, cần điều chỉnh tham số."
                
                # Kiểm tra win rate
                win_rate = metrics.get('win_rate', 0)
                if win_rate < 0.45:
                    recommendations.append({
                        'param': 'min_confirmation',
                        'current': current_params.get('min_confirmation', 2),
                        'suggestion': '3',
                        'description': 'Tăng số lượng xác nhận tối thiểu để giảm số lượng tín hiệu giả.'
                    })
                
                # Kiểm tra profit factor
                profit_factor = metrics.get('profit_factor', 0)
                if profit_factor < 1.2:
                    recommendations.append({
                        'param': 'min_volatility',
                        'current': current_params.get('min_volatility', 0.05),
                        'suggestion': '0.1',
                        'description': 'Tăng ngưỡng biến động tối thiểu để giao dịch chỉ khi thị trường đủ biến động.'
                    })
                
                # Kiểm tra drawdown
                max_drawdown = metrics.get('max_drawdown', 0)
                if max_drawdown > 15:
                    recommendations.append({
                        'param': 'ma_trend',
                        'current': current_params.get('ma_trend', 50),
                        'suggestion': '100',
                        'description': 'Tăng MA xu hướng để lọc tín hiệu tốt hơn trong thị trường biến động mạnh.'
                    })
            
            elif score >= 50 and score < 75:
                message = "Hiệu suất chiến lược khá tốt, có thể tinh chỉnh thêm."
                
                # Tinh chỉnh nhẹ cho hiệu suất tốt hơn
                max_drawdown = metrics.get('max_drawdown', 0)
                if max_drawdown > 10:
                    recommendations.append({
                        'param': 'min_confirmation',
                        'current': current_params.get('min_confirmation', 2),
                        'suggestion': str(current_params.get('min_confirmation', 2) + 1),
                        'description': 'Tăng nhẹ số lượng xác nhận để giảm drawdown.'
                    })
            
            else:
                message = "Hiệu suất chiến lược rất tốt! Không cần điều chỉnh lớn."
                
                # Gợi ý tinh chỉnh nhỏ nếu cần
                total_trades = metrics.get('total_trades', 0)
                if total_trades < 10:
                    recommendations.append({
                        'param': 'min_volatility',
                        'current': current_params.get('min_volatility', 0.05),
                        'suggestion': str(max(0.01, current_params.get('min_volatility', 0.05) - 0.02)),
                        'description': 'Giảm nhẹ ngưỡng biến động để tăng số lượng giao dịch.'
                    })
            
            return {
                'success': True,
                'message': message,
                'score': score,
                'recommendations': recommendations
            }
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích kết quả backtest: {e}")
            import traceback
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Lỗi phân tích: {str(e)}',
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
    
    def recommend_parameters(self, strategy_name, current_params, backtest_results):
        """
        Đề xuất các tham số tối ưu dựa trên kết quả backtest
        
        Parameters:
        -----------
        strategy_name : str
            Tên chiến lược - sẽ luôn coi là Enhanced
        current_params : dict
            Tham số hiện tại
        backtest_results : dict
            Kết quả backtest
            
        Returns:
        --------
        dict
            Tham số đề xuất và dự đoán cải thiện
        """
        try:
            # Luôn sử dụng Enhanced, bỏ qua strategy_name đầu vào
            logger.info("Đề xuất tham số tối ưu cho Enhanced Strategy")
            
            # ... rest of the method focusing on Enhanced Strategy parameters ...
        except Exception as e:
            logger.error(f"Lỗi khi đề xuất tham số: {e}")
            return {
                'success': False,
                'message': f'Lỗi đề xuất tham số: {str(e)}'
            }
