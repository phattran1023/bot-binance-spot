import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from utils.logger import logger

class PerformancePredictor:
    """Dự đoán hiệu suất tương lai của chiến lược dựa trên dữ liệu quá khứ"""
    
    def predict_future_performance(self, trades, params):
        """Dự đoán hiệu suất trong tương lai với bộ tham số đã cho"""
        try:
            # Phân tích chiều hướng thị trường hiện tại
            # Dự đoán hiệu suất trong các điều kiện thị trường khác nhau
            
            # Phân tích giao dịch gần đây nhất để ước tính xu hướng hiện tại
            if len(trades) < 3:
                return self._get_default_prediction()
                
            # Sắp xếp giao dịch theo thời gian
            trades_sorted = trades.sort_values('exit_date')
            
            # Lấy các giao dịch gần nhất
            recent_trades = trades_sorted.tail(min(10, len(trades)))
            recent_win_rate = (recent_trades['pnl'] > 0).mean()
            recent_avg_pnl = recent_trades['pnl'].mean()
            
            # Xác định xu hướng gần đây bằng cách so sánh nửa đầu và nửa sau
            half_point = len(recent_trades) // 2
            first_half = recent_trades.iloc[:half_point]
            second_half = recent_trades.iloc[half_point:]
            
            first_half_pnl = first_half['pnl'].mean() if not first_half.empty else 0
            second_half_pnl = second_half['pnl'].mean() if not second_half.empty else 0
            
            # Xu hướng hiệu suất (tăng/giảm)
            performance_trend = 'improving' if second_half_pnl > first_half_pnl else 'declining'
            
            # Ước tính hiệu suất trong tương lai
            future_estimate = self._estimate_future_performance(
                recent_win_rate, recent_avg_pnl, len(trades), performance_trend, params
            )
            
            return future_estimate
            
        except Exception as e:
            logger.error(f"Error predicting future performance: {e}")
            return self._get_default_prediction()
    
    def _estimate_future_performance(self, recent_win_rate, recent_avg_pnl, trade_count, trend, params):
        """Ước tính hiệu suất trong tương lai dựa trên dữ liệu gần đây"""
        # Điều chỉnh dự đoán dựa trên xu hướng
        trend_factor = 1.1 if trend == 'improving' else 0.9
        
        # Số giao dịch dự kiến trong 30 ngày tới
        avg_trades_per_30d = trade_count / max(30, (trade_count / 5))  # Giả định trung bình 1 giao dịch mỗi 5 ngày
        estimated_trades = max(3, int(avg_trades_per_30d * trend_factor))
        
        # Win rate và lợi nhuận trung bình dự kiến
        estimated_win_rate = min(0.85, max(0.4, recent_win_rate * trend_factor))  # Giới hạn hợp lý
        estimated_avg_return = recent_avg_pnl * trend_factor
        
        # Điều chỉnh thêm dựa vào tham số
        param_adjustment = self._calculate_parameter_effect(params)
        
        # Tính toán dự báo
        return {
            'next_30_days': {
                'estimated_win_rate': float(estimated_win_rate * param_adjustment['win_rate_factor']),
                'estimated_avg_return_per_trade': float(estimated_avg_return * param_adjustment['pnl_factor']),
                'estimated_trades': int(estimated_trades),
                'confidence': 0.7 * param_adjustment['confidence_factor']  # Độ tin cậy tối đa 70%
            },
            'market_scenarios': [
                {
                    'scenario': 'Thị trường đi ngang',
                    'win_rate': float(estimated_win_rate * 0.9 * param_adjustment['sideways_factor']),
                    'avg_return': float(estimated_avg_return * 0.8 * param_adjustment['sideways_factor']),
                    'probability': 0.5
                },
                {
                    'scenario': 'Thị trường xu hướng mạnh',
                    'win_rate': float(min(0.9, estimated_win_rate * 1.2 * param_adjustment['trend_factor'])),
                    'avg_return': float(estimated_avg_return * 1.3 * param_adjustment['trend_factor']),
                    'probability': 0.3
                },
                {
                    'scenario': 'Thị trường biến động cao',
                    'win_rate': float(max(0.3, estimated_win_rate * 0.7 * param_adjustment['volatility_factor'])),
                    'avg_return': float(estimated_avg_return * 0.5 * param_adjustment['volatility_factor']),
                    'probability': 0.2
                }
            ],
            'predicted_monthly_return': float(estimated_trades * estimated_avg_return),
            'risk_assessment': self._assess_risk(estimated_win_rate, estimated_avg_return, params)
        }
    
    def _get_default_prediction(self):
        """Trả về dự đoán mặc định khi không có đủ dữ liệu"""
        return {
            'next_30_days': {
                'estimated_win_rate': 0.5,
                'estimated_avg_return_per_trade': 1.0,
                'estimated_trades': 5,
                'confidence': 0.3  # Độ tin cậy thấp do không có dữ liệu
            },
            'market_scenarios': [
                {
                    'scenario': 'Thị trường đi ngang',
                    'win_rate': 0.5,
                    'avg_return': 0.8,
                    'probability': 0.5
                },
                {
                    'scenario': 'Thị trường xu hướng mạnh',
                    'win_rate': 0.6,
                    'avg_return': 1.3,
                    'probability': 0.3
                },
                {
                    'scenario': 'Thị trường biến động cao',
                    'win_rate': 0.4,
                    'avg_return': 0.5,
                    'probability': 0.2
                }
            ],
            'predicted_monthly_return': 5.0,
            'risk_assessment': 'Trung bình'
        }
    
    def _calculate_parameter_effect(self, params):
        """Tính toán ảnh hưởng của tham số đến hiệu suất dự đoán"""
        # Đánh giá tham số và ảnh hưởng đến hiệu suất
        adjustment = {
            'win_rate_factor': 1.0,
            'pnl_factor': 1.0,
            'confidence_factor': 1.0,
            'trend_factor': 1.0,
            'sideways_factor': 1.0,
            'volatility_factor': 1.0
        }
        
        # Điều chỉnh dựa trên loại tham số
        if 'short_window' in params and 'long_window' in params:
            # Moving Average params
            short_window = params['short_window']
            long_window = params['long_window']
            
            # Điều chỉnh tham số dựa trên best practices phổ biến
            # MA ngắn tốt nhất thường từ 7-10, MA dài tốt nhất từ 20-25
            # Khoảng cách lý tưởng thường từ 12-18
            distance = long_window - short_window
            
            # Điều chỉnh hệ số dựa trên tham số
            if 7 <= short_window <= 10:
                adjustment['win_rate_factor'] *= 1.05
            
            if 20 <= long_window <= 25:
                adjustment['confidence_factor'] *= 1.05
            
            if 12 <= distance <= 18:
                adjustment['trend_factor'] *= 1.1
            elif distance > 25:
                adjustment['sideways_factor'] *= 0.9
                
            # Điều chỉnh cho biến động
            if short_window < 5:
                adjustment['volatility_factor'] *= 0.9
            
        elif 'period' in params and 'overbought' in params and 'oversold' in params:
            # RSI params
            period = params['period']
            overbought = params['overbought']
            oversold = params['oversold']
            
            # Chu kỳ RSI lý tưởng thường từ 10-15
            if 10 <= period <= 15:
                adjustment['win_rate_factor'] *= 1.05
                
            # Ngưỡng quá mua/bán phù hợp
            ob_os_range = overbought - oversold
            if 35 <= ob_os_range <= 45:
                adjustment['confidence_factor'] *= 1.05
                
            # Ngưỡng quá mua cao và quá bán thấp tốt cho thị trường có xu hướng
            if overbought >= 75 and oversold <= 25:
                adjustment['trend_factor'] *= 1.1
            
            # Ngưỡng ở giữa tốt hơn cho thị trường đi ngang
            if 65 <= overbought <= 70 and 30 <= oversold <= 35:
                adjustment['sideways_factor'] *= 1.1
                
            # RSI ngắn phản ứng tốt hơn với biến động
            if period <= 10:
                adjustment['volatility_factor'] *= 1.1
        
        return adjustment
    
    def _assess_risk(self, win_rate, avg_return, params):
        """Đánh giá rủi ro dựa trên tham số và chiến lược"""
        # Tính toán điểm rủi ro dựa trên win rate và return
        risk_score = 0
        
        # Win rate thấp -> rủi ro cao
        if win_rate < 0.4: 
            risk_score += 30
        elif win_rate < 0.5:
            risk_score += 20
        elif win_rate < 0.6:
            risk_score += 10
        
        # Điểm dựa trên lợi nhuận trung bình
        # Lợi nhuận trung bình cao thường kèm theo rủi ro cao
        if avg_return > 5:
            risk_score += 20
        elif avg_return > 3:
            risk_score += 10
        
        # Điều chỉnh dựa trên loại tham số
        if 'short_window' in params and 'long_window' in params:
            # MA ngắn nhạy cảm hơn -> rủi ro cao hơn
            if params['short_window'] < 5:
                risk_score += 10
            
            # Khoảng cách lớn -> ít giao dịch hơn -> rủi ro thấp hơn
            distance = params['long_window'] - params['short_window']
            if distance > 20:
                risk_score -= 10
                
        elif 'period' in params:
            # RSI ngắn -> nhiều tín hiệu hơn -> rủi ro cao hơn
            if params['period'] < 10:
                risk_score += 10
            
            # Khoảng cách nhỏ giữa overbought và oversold -> nhiều giao dịch -> rủi ro cao
            if 'overbought' in params and 'oversold' in params:
                range_diff = params['overbought'] - params['oversold']
                if range_diff < 30:
                    risk_score += 15
        
        # Đánh giá mức rủi ro
        if risk_score < 20:
            return "Thấp"
        elif risk_score < 40:
            return "Trung bình"
        else:
            return "Cao"
