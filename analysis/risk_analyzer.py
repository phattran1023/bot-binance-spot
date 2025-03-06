import pandas as pd
import numpy as np
from scipy import stats
from utils.logger import logger

class RiskAnalyzer:
    """Phân tích chi tiết về rủi ro và metrics hiệu suất nâng cao"""
    
    def analyze(self, trades, initial_capital=1000):
        """Phân tích rủi ro và metrics hiệu suất"""
        try:
            if not isinstance(trades, pd.DataFrame):
                trades = pd.DataFrame(trades)
                
            if len(trades) < 5:
                return {
                    'error': 'Cần ít nhất 5 giao dịch để phân tích rủi ro'
                }
            
            # Chuyển đổi thời gian nếu cần
            if 'entry_date' in trades.columns and isinstance(trades['entry_date'].iloc[0], str):
                trades['entry_date'] = pd.to_datetime(trades['entry_date'])
            
            # Tạo mảng lợi nhuận/thua lỗ
            returns = trades['pnl_percent'].values / 100  # Chuyển % thành tỷ lệ thập phân
            
            # Tính equity curve
            equity = np.cumprod(1 + returns) * initial_capital
            
            # Tính các chỉ số rủi ro cơ bản
            risk_metrics = {
                'max_drawdown': self.calculate_max_drawdown(equity),
                'avg_drawdown': self.calculate_avg_drawdown(equity),
                'longest_drawdown_duration': self.calculate_longest_drawdown_duration(equity),
                'volatility': np.std(returns) * np.sqrt(252),  # Annualized volatility
                'var_95': self.calculate_var(returns, 0.95),
                'var_99': self.calculate_var(returns, 0.99),
                'expected_shortfall': self.calculate_expected_shortfall(returns, 0.95)
            }
            
            # Tính các chỉ số hiệu suất nâng cao
            performance_metrics = {
                'sharpe_ratio': self.calculate_sharpe_ratio(returns),
                'sortino_ratio': self.calculate_sortino_ratio(returns),
                'calmar_ratio': self.calculate_calmar_ratio(returns, risk_metrics['max_drawdown']),
                'profit_factor': self.calculate_profit_factor(trades),
                'recovery_factor': self.calculate_recovery_factor(trades, risk_metrics['max_drawdown']),
                'ulcer_index': self.calculate_ulcer_index(equity),
                'win_streak': self.calculate_win_streak(trades),
                'loss_streak': self.calculate_loss_streak(trades)
            }
            
            # Phân tích phân phối lợi nhuận
            distribution_metrics = {
                'skewness': stats.skew(returns),
                'kurtosis': stats.kurtosis(returns),
                'normality_test': stats.shapiro(returns)[1],  # p-value of Shapiro-Wilk test
                'return_distribution': self.analyze_return_distribution(returns)
            }
            
            # Phân tích rủi ro theo thời gian
            time_risk = self.analyze_time_based_risk(trades)
            
            # Xếp hạng tổng thể
            overall_rating = self.calculate_overall_rating(performance_metrics, risk_metrics)
            
            return {
                'risk_metrics': risk_metrics,
                'performance_metrics': performance_metrics,
                'distribution_metrics': distribution_metrics,
                'time_risk': time_risk,
                'overall_rating': overall_rating,
                'interpretation': self.interpret_results(risk_metrics, performance_metrics, distribution_metrics)
            }
            
        except Exception as e:
            logger.error(f"Error in risk analysis: {e}")
            return {'error': str(e)}
    
    def calculate_max_drawdown(self, equity):
        """Tính drawdown tối đa"""
        peak = np.maximum.accumulate(equity)
        drawdown = (equity - peak) / peak
        return float(abs(min(drawdown)) * 100)  # Convert to percentage
    
    def calculate_avg_drawdown(self, equity):
        """Tính drawdown trung bình"""
        peak = np.maximum.accumulate(equity)
        drawdown = (equity - peak) / peak
        return float(abs(np.mean(drawdown[drawdown < 0])) * 100)  # Only negative values, in percentage
    
    def calculate_longest_drawdown_duration(self, equity):
        """Tính thời gian drawdown dài nhất (số lượng giao dịch)"""
        peak = np.maximum.accumulate(equity)
        drawdown = equity < peak
        
        # Find streak lengths
        streak_lengths = []
        current_streak = 0
        
        for dd in drawdown:
            if dd:
                current_streak += 1
            elif current_streak > 0:
                streak_lengths.append(current_streak)
                current_streak = 0
                
        if current_streak > 0:
            streak_lengths.append(current_streak)
            
        return max(streak_lengths) if streak_lengths else 0
    
    def calculate_var(self, returns, confidence_level):
        """Tính Value at Risk"""
        return float(abs(np.percentile(returns, 100 * (1 - confidence_level))) * 100)
    
    def calculate_expected_shortfall(self, returns, confidence_level):
        """Tính Expected Shortfall (Conditional VaR)"""
        var = np.percentile(returns, 100 * (1 - confidence_level))
        return float(abs(np.mean(returns[returns <= var])) * 100)
    
    def calculate_sharpe_ratio(self, returns, risk_free_rate=0.0):
        """Tính Sharpe Ratio"""
        excess_returns = returns - risk_free_rate
        if np.std(returns) == 0:
            return 0
        return float((np.mean(excess_returns) / np.std(returns)) * np.sqrt(252))  # Annualized
    
    def calculate_sortino_ratio(self, returns, risk_free_rate=0.0):
        """Tính Sortino Ratio"""
        excess_returns = returns - risk_free_rate
        downside_returns = returns[returns < 0]
        
        if len(downside_returns) == 0 or np.std(downside_returns) == 0:
            return 0 if np.mean(excess_returns) <= 0 else float('inf')
            
        return float((np.mean(excess_returns) / np.std(downside_returns)) * np.sqrt(252))  # Annualized
    
    def calculate_calmar_ratio(self, returns, max_drawdown):
        """Tính Calmar Ratio"""
        if max_drawdown == 0:
            return 0 if np.mean(returns) <= 0 else float('inf')
            
        return float((np.mean(returns) * 252) / (max_drawdown / 100))  # Annualized return divided by max drawdown
    
    def calculate_profit_factor(self, trades):
        """Tính Profit Factor"""
        gross_profit = trades[trades['pnl'] > 0]['pnl'].sum()
        gross_loss = abs(trades[trades['pnl'] < 0]['pnl'].sum())
        
        if gross_loss == 0:
            return float('inf') if gross_profit > 0 else 0
            
        return float(gross_profit / gross_loss)
    
    def calculate_recovery_factor(self, trades, max_drawdown):
        """Tính Recovery Factor"""
        if max_drawdown == 0:
            return 0
            
        net_profit = trades['pnl'].sum()
        return float(net_profit / max_drawdown)
    
    def calculate_ulcer_index(self, equity):
        """Tính Ulcer Index - đo lường sâu và thời gian của drawdowns"""
        peak = np.maximum.accumulate(equity)
        drawdown_pct = (equity - peak) / peak * 100
        squared_dd = np.square(drawdown_pct)
        return float(np.sqrt(np.mean(squared_dd)))
    
    def calculate_win_streak(self, trades):
        """Tính chuỗi thắng dài nhất"""
        if 'pnl' not in trades:
            return 0
            
        wins = trades['pnl'] > 0
        
        # Find streak lengths
        streak_lengths = []
        current_streak = 0
        
        for win in wins:
            if win:
                current_streak += 1
            elif current_streak > 0:
                streak_lengths.append(current_streak)
                current_streak = 0
                
        if current_streak > 0:
            streak_lengths.append(current_streak)
            
        return max(streak_lengths) if streak_lengths else 0
    
    def calculate_loss_streak(self, trades):
        """Tính chuỗi thua dài nhất"""
        if 'pnl' not in trades:
            return 0
            
        losses = trades['pnl'] < 0
        
        # Find streak lengths
        streak_lengths = []
        current_streak = 0
        
        for loss in losses:
            if loss:
                current_streak += 1
            elif current_streak > 0:
                streak_lengths.append(current_streak)
                current_streak = 0
                
        if current_streak > 0:
            streak_lengths.append(current_streak)
            
        return max(streak_lengths) if streak_lengths else 0
    
    def analyze_return_distribution(self, returns):
        """Phân tích phân phối lợi nhuận"""
        return {
            'min': float(min(returns) * 100),
            'max': float(max(returns) * 100),
            'mean': float(np.mean(returns) * 100),
            'median': float(np.median(returns) * 100),
            'std_dev': float(np.std(returns) * 100),
            'percentiles': {
                '5': float(np.percentile(returns, 5) * 100),
                '25': float(np.percentile(returns, 25) * 100),
                '75': float(np.percentile(returns, 75) * 100),
                '95': float(np.percentile(returns, 95) * 100)
            }
        }
    
    def analyze_time_based_risk(self, trades):
        """Phân tích rủi ro theo thời gian"""
        if 'entry_date' not in trades.columns:
            return {}
            
        try:
            # Thêm thông tin thời gian
            trades['month'] = trades['entry_date'].dt.month
            trades['day_of_week'] = trades['entry_date'].dt.dayofweek
            
            # Phân tích theo tháng
            monthly_performance = trades.groupby('month')['pnl_percent'].agg(['mean', 'std', 'count']).reset_index()
            best_month = int(monthly_performance.loc[monthly_performance['mean'].idxmax()]['month'])
            worst_month = int(monthly_performance.loc[monthly_performance['mean'].idxmin()]['month'])
            
            # Phân tích theo ngày trong tuần
            daily_performance = trades.groupby('day_of_week')['pnl_percent'].agg(['mean', 'std', 'count']).reset_index()
            best_day = int(daily_performance.loc[daily_performance['mean'].idxmax()]['day_of_week'])
            worst_day = int(daily_performance.loc[daily_performance['mean'].idxmin()]['day_of_week'])
            
            day_names = {0: 'Thứ Hai', 1: 'Thứ Ba', 2: 'Thứ Tư', 3: 'Thứ Năm', 4: 'Thứ Sáu', 5: 'Thứ Bảy', 6: 'Chủ Nhật'}
            month_names = {1: 'Tháng 1', 2: 'Tháng 2', 3: 'Tháng 3', 4: 'Tháng 4', 5: 'Tháng 5', 6: 'Tháng 6', 
                          7: 'Tháng 7', 8: 'Tháng 8', 9: 'Tháng 9', 10: 'Tháng 10', 11: 'Tháng 11', 12: 'Tháng 12'}
                          
            return {
                'best_month': {
                    'month': month_names[best_month],
                    'return': float(monthly_performance.loc[monthly_performance['month'] == best_month, 'mean'].iloc[0])
                },
                'worst_month': {
                    'month': month_names[worst_month],
                    'return': float(monthly_performance.loc[monthly_performance['month'] == worst_month, 'mean'].iloc[0])
                },
                'best_day': {
                    'day': day_names[best_day],
                    'return': float(daily_performance.loc[daily_performance['day_of_week'] == best_day, 'mean'].iloc[0])
                },
                'worst_day': {
                    'day': day_names[worst_day],
                    'return': float(daily_performance.loc[daily_performance['day_of_week'] == worst_day, 'mean'].iloc[0])
                }
            }
        except Exception as e:
            logger.error(f"Error in time-based risk analysis: {e}")
            return {}
    
    def calculate_overall_rating(self, performance_metrics, risk_metrics):
        """Tính điểm đánh giá tổng thể của chiến lược dựa trên các chỉ số"""
        score = 0
        max_score = 100
        
        # Đánh giá theo Sharpe Ratio
        sharpe = performance_metrics['sharpe_ratio']
        if sharpe >= 2.0:
            score += 25
        elif sharpe >= 1.5:
            score += 20
        elif sharpe >= 1.0:
            score += 15
        elif sharpe >= 0.5:
            score += 10
        elif sharpe >= 0:
            score += 5
        
        # Đánh giá theo Sortino Ratio
        sortino = performance_metrics['sortino_ratio']
        if sortino >= 2.5:
            score += 20
        elif sortino >= 2.0:
            score += 15
        elif sortino >= 1.5:
            score += 10
        elif sortino >= 1.0:
            score += 5
        
        # Đánh giá theo Max Drawdown
        max_dd = risk_metrics['max_drawdown']
        if max_dd < 10:
            score += 20
        elif max_dd < 15:
            score += 15
        elif max_dd < 20:
            score += 10
        elif max_dd < 25:
            score += 5
        
        # Đánh giá theo Profit Factor
        profit_factor = performance_metrics['profit_factor']
        if profit_factor >= 3.0:
            score += 20
        elif profit_factor >= 2.0:
            score += 15
        elif profit_factor >= 1.5:
            score += 10
        elif profit_factor >= 1.2:
            score += 5
        
        # Đánh giá theo Recovery Factor
        recovery = performance_metrics['recovery_factor']
        if recovery >= 10:
            score += 15
        elif recovery >= 5:
            score += 10
        elif recovery >= 3:
            score += 5
        
        # Đánh giá tổng thể
        rating = min(score, max_score)
        
        rating_text = "Xuất sắc"
        if rating < 30:
            rating_text = "Rất kém"
        elif rating < 50:
            rating_text = "Kém"
        elif rating < 65:
            rating_text = "Trung bình"
        elif rating < 75:
            rating_text = "Khá"
        elif rating < 85:
            rating_text = "Tốt"
        elif rating < 95:
            rating_text = "Rất tốt"
        
        return {
            'score': rating,
            'rating_text': rating_text
        }
    
    def interpret_results(self, risk_metrics, performance_metrics, distribution_metrics):
        """Cung cấp diễn giải các chỉ số phân tích"""
        interpretations = []
        
        # Diễn giải Sharpe Ratio
        sharpe = performance_metrics['sharpe_ratio']
        if sharpe >= 2.0:
            interpretations.append("Sharpe Ratio xuất sắc (>2.0), chiến lược có hiệu quả cao khi đã điều chỉnh theo rủi ro.")
        elif sharpe >= 1.0:
            interpretations.append("Sharpe Ratio tốt (1.0-2.0), chiến lược hiệu quả khi xét đến rủi ro.")
        elif sharpe >= 0.5:
            interpretations.append("Sharpe Ratio chấp nhận được (0.5-1.0), nhưng cần cải thiện lợi nhuận hoặc giảm biến động.")
        elif sharpe >= 0:
            interpretations.append("Sharpe Ratio thấp (0-0.5), lợi nhuận không đủ bù đắp rủi ro.")
        else:
            interpretations.append("Sharpe Ratio âm, chiến lược kém hiệu quả hơn so với đầu tư không rủi ro.")
        
        # Diễn giải Max Drawdown
        max_dd = risk_metrics['max_drawdown']
        if max_dd > 30:
            interpretations.append(f"Cảnh báo: Drawdown tối đa rất cao ({max_dd:.1f}%), có thể gây khó khăn về tâm lý khi giao dịch thực.")
        elif max_dd > 20:
            interpretations.append(f"Drawdown tối đa cao ({max_dd:.1f}%), cần cải thiện quản lý rủi ro.")
        else:
            interpretations.append(f"Drawdown tối đa ở mức hợp lý ({max_dd:.1f}%).")
        
        # Diễn giải Profit Factor
        profit_factor = performance_metrics['profit_factor']
        if profit_factor >= 2.0:
            interpretations.append(f"Profit Factor cao ({profit_factor:.2f}), chiến lược có lợi nhuận vượt trội so với thua lỗ.")
        elif profit_factor >= 1.5:
            interpretations.append(f"Profit Factor tốt ({profit_factor:.2f}), lợi nhuận lớn hơn thua lỗ đáng kể.")
        elif profit_factor > 1.0:
            interpretations.append(f"Profit Factor dương ({profit_factor:.2f}), chiến lược có lãi nhưng không nhiều.")
        else:
            interpretations.append(f"Profit Factor dưới 1.0 ({profit_factor:.2f}), chiến lược thua lỗ tổng thể.")
        
        # Diễn giải về phân phối lợi nhuận
        skewness = distribution_metrics['skewness']
        if skewness > 1.0:
            interpretations.append("Phân phối lợi nhuận có độ lệch dương mạnh, có nhiều giao dịch lãi lớn - đặc tính mong muốn.")
        elif skewness > 0:
            interpretations.append("Phân phối lợi nhuận có độ lệch dương nhẹ, điều này tốt cho chiến lược giao dịch.")
        elif skewness < -1.0:
            interpretations.append("Cảnh báo: Phân phối lợi nhuận có độ lệch âm mạnh, có thể có nhiều giao dịch thua lỗ lớn.")
        elif skewness < 0:
            interpretations.append("Phân phối lợi nhuận có độ lệch âm nhẹ, cần thận trọng về các giao dịch thua lỗ lớn.")
        
        return interpretations
