import pandas as pd
import numpy as np
from utils.logger import logger
import joblib
from datetime import datetime, timedelta
from scipy.stats import norm

class PerformancePredictor:
    """Dự đoán hiệu suất tương lai của chiến lược giao dịch"""
    
    def __init__(self):
        self.confidence_threshold = 0.7  # Ngưỡng độ tin cậy tối thiểu
    
    def predict(self, trades, market_analysis=None, risk_analysis=None, symbol=None):
        """
        Dự đoán hiệu suất tương lai của chiến lược
        
        Parameters:
        -----------
        trades : pd.DataFrame
            DataFrame chứa dữ liệu giao dịch lịch sử
        market_analysis : dict, optional
            Kết quả phân tích thị trường 
        risk_analysis : dict, optional
            Kết quả phân tích rủi ro
        symbol : str, optional
            Mã cặp tiền giao dịch
            
        Returns:
        --------
        dict
            Dự đoán hiệu suất tương lai
        """
        try:
            if not isinstance(trades, pd.DataFrame) or len(trades) < 10:
                logger.warning("Không đủ dữ liệu để dự đoán hiệu suất tương lai")
                return {
                    'success': False,
                    'message': 'Cần ít nhất 10 giao dịch để dự đoán hiệu suất tương lai'
                }
            
            # Phân tích hiệu suất gần đây
            recent_performance = self._analyze_recent_performance(trades)
            
            # Dự đoán hiệu suất 30 ngày tới
            next_30_days = self._predict_next_30_days(trades, market_analysis, risk_analysis)
            
            # Phân tích các kịch bản thị trường
            market_scenarios = self._analyze_market_scenarios(trades, symbol)
            
            # Đánh giá rủi ro
            risk_assessment = self._assess_future_risk(trades, risk_analysis)
            
            # Tổng hợp kết quả
            return {
                'success': True,
                'recent_performance': recent_performance,
                'next_30_days': next_30_days,
                'market_scenarios': market_scenarios,
                'risk_assessment': risk_assessment
            }
            
        except Exception as e:
            logger.error(f"Error predicting future performance: {e}")
            return {
                'success': False,
                'message': f'Lỗi khi dự đoán hiệu suất: {str(e)}'
            }
    
    def _analyze_recent_performance(self, trades, days=30):
        """Phân tích hiệu suất gần đây của chiến lược"""
        try:
            # Chuyển đổi thời gian nếu cần
            if isinstance(trades['entry_date'].iloc[0], str):
                trades['entry_date'] = pd.to_datetime(trades['entry_date'])
            
            # Lấy mốc thời gian 30 ngày trước
            if 'entry_date' in trades.columns:
                cutoff_date = max(trades['entry_date']) - timedelta(days=days)
                recent_trades = trades[trades['entry_date'] >= cutoff_date]
            else:
                # Nếu không có cột ngày, lấy n giao dịch gần nhất
                n_recent = max(10, len(trades) // 3)
                recent_trades = trades.iloc[-n_recent:]
                
            if len(recent_trades) < 3:
                return {
                    'win_rate': float(trades['pnl'].gt(0).mean()),
                    'avg_return': float(trades['pnl_percent'].mean()),
                    'trade_count': len(trades),
                    'message': 'Không đủ dữ liệu gần đây, sử dụng toàn bộ lịch sử.'
                }
            
            recent_win_rate = recent_trades['pnl'].gt(0).mean()
            recent_avg_return = recent_trades['pnl_percent'].mean()
            
            return {
                'win_rate': float(recent_win_rate),
                'avg_return': float(recent_avg_return),
                'trade_count': len(recent_trades)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing recent performance: {e}")
            return {}
    
    def _predict_next_30_days(self, trades, market_analysis, risk_analysis):
        """Dự đoán hiệu suất 30 ngày tới dựa trên dữ liệu lịch sử"""
        try:
            # Lấy các thông số hiệu suất hiện tại
            current_win_rate = trades['pnl'].gt(0).mean()
            current_avg_return = trades['pnl_percent'].mean()
            
            # Ước tính tần suất giao dịch
            if 'entry_date' in trades.columns and isinstance(trades['entry_date'].iloc[0], pd.Timestamp):
                date_range = (trades['entry_date'].max() - trades['entry_date'].min()).days
                if date_range > 0:
                    trades_per_day = len(trades) / date_range
                else:
                    trades_per_day = 1  # Default fallback
            else:
                trades_per_day = 0.5  # Default estimate: 1 trade every 2 days
            
            # Ước tính số giao dịch trong 30 ngày tới
            estimated_trades = round(trades_per_day * 30)
            
            # Dự đoán hiệu suất dựa trên hiệu suất lịch sử và điều kiện thị trường
            if market_analysis and 'best_market_condition' in market_analysis:
                # Điều chỉnh dự đoán dựa trên điều kiện thị trường gần đây
                best_condition = market_analysis['best_market_condition']
                worst_condition = market_analysis['worst_market_condition']
                
                # Hiệu suất trung bình giữa các điều kiện
                avg_condition_return = (best_condition.get('avg_return', 0) + worst_condition.get('avg_return', 0)) / 2
                
                # Điều chỉnh
                adjusted_win_rate = current_win_rate * 0.8 + best_condition.get('win_rate', current_win_rate) * 0.2
                adjusted_return = current_avg_return * 0.8 + avg_condition_return * 0.2
            else:
                # Nếu không có thông tin thị trường, chỉ dựa trên lịch sử
                adjusted_win_rate = current_win_rate
                adjusted_return = current_avg_return
            
            # Tính độ tin cậy của dự đoán
            confidence = min(0.95, 0.5 + len(trades) / 200)  # Độ tin cậy tăng theo số giao dịch, tối đa 95%
            
            return {
                'estimated_win_rate': float(adjusted_win_rate),
                'estimated_avg_return_per_trade': float(adjusted_return),
                'estimated_trades': estimated_trades,
                'confidence': float(confidence)
            }
            
        except Exception as e:
            logger.error(f"Error predicting next 30 days: {e}")
            return {}
    
    def _analyze_market_scenarios(self, trades, symbol=None):
        """Phân tích hiệu suất chiến lược trong các kịch bản thị trường khác nhau"""
        try:
            # Định nghĩa các kịch bản thị trường
            scenarios = [
                {
                    'scenario': 'Thị trường tăng mạnh',
                    'description': 'Thị trường trong xu hướng tăng với biến động thấp',
                    'probability': 0.25
                },
                {
                    'scenario': 'Thị trường giảm mạnh',
                    'description': 'Thị trường trong xu hướng giảm với biến động cao',
                    'probability': 0.20
                },
                {
                    'scenario': 'Thị trường đi ngang',
                    'description': 'Thị trường không có xu hướng rõ ràng, biến động thấp',
                    'probability': 0.40
                },
                {
                    'scenario': 'Biến động cao',
                    'description': 'Thị trường có biến động lớn không theo xu hướng rõ ràng',
                    'probability': 0.15
                }
            ]
            
            # Phân tích hiệu suất chiến lược trong từng kịch bản
            # Sử dụng dữ liệu lịch sử để ước tính
            base_win_rate = trades['pnl'].gt(0).mean()
            base_avg_return = trades['pnl_percent'].mean()
            
            # Ước lượng hiệu suất theo từng kịch bản
            for scenario in scenarios:
                if scenario['scenario'] == 'Thị trường tăng mạnh':
                    scenario['win_rate'] = min(0.95, base_win_rate * 1.2)
                    scenario['avg_return'] = base_avg_return * 1.5
                elif scenario['scenario'] == 'Thị trường giảm mạnh':
                    scenario['win_rate'] = max(0.05, base_win_rate * 0.8)
                    scenario['avg_return'] = base_avg_return * 0.5
                elif scenario['scenario'] == 'Thị trường đi ngang':
                    scenario['win_rate'] = base_win_rate * 0.9
                    scenario['avg_return'] = base_avg_return * 0.7
                else:  # Biến động cao
                    scenario['win_rate'] = base_win_rate * 0.85
                    scenario['avg_return'] = base_avg_return * 1.1
            
            return scenarios
            
        except Exception as e:
            logger.error(f"Error analyzing market scenarios: {e}")
            return []
    
    def _assess_future_risk(self, trades, risk_analysis=None):
        """Đánh giá rủi ro của chiến lược trong tương lai"""
        try:
            # Mức độ rủi ro dựa trên đánh giá rủi ro hiện tại và hiệu suất lịch sử
            if risk_analysis and 'overall_rating' in risk_analysis:
                score = risk_analysis['overall_rating'].get('score', 50)
                
                if score >= 75:
                    return "Thấp"
                elif score >= 50:
                    return "Trung bình"
                else:
                    return "Cao"
            
            # Nếu không có risk_analysis, đánh giá từ dữ liệu giao dịch
            win_rate = trades['pnl'].gt(0).mean()
            avg_return = trades['pnl_percent'].mean()
            
            if win_rate > 0.6 and avg_return > 1.0:
                return "Thấp"
            elif win_rate > 0.45 and avg_return > 0:
                return "Trung bình"
            else:
                return "Cao"
                
        except Exception as e:
            logger.error(f"Error assessing future risk: {e}")
            return "Không xác định"
