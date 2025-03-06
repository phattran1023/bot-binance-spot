import pandas as pd
from utils.logger import logger

class MarketConditionAnalyzer:
    """Phân tích hiệu suất chiến lược trong các điều kiện thị trường khác nhau"""
    
    def __init__(self):
        # Các thuộc tính thị trường được phân tích
        self.market_conditions = [
            'volatility', 'trend_strength', 'market_volume', 
            'rsi_level', 'ma_distance', 'price_pattern'
        ]
    
    def analyze(self, trades):
        """Phân tích hiệu suất chiến lược trong các điều kiện thị trường khác nhau"""
        try:
            # Xác định biến động của thị trường trong các giao dịch
            # (Giả định: chênh lệch giữa giá cao nhất và thấp nhất trong giao dịch)
            if 'high_price' in trades.columns and 'low_price' in trades.columns:
                trades['volatility'] = (trades['high_price'] - trades['low_price']) / trades['entry_price'] * 100
            else:
                # Ước lượng biến động nếu không có thông tin high/low
                trades['volatility'] = abs(trades['pnl_percent']) * 2
                
            # Phân loại biến động
            volatility_bins = [0, 0.5, 1, 2, 5, float('inf')]
            volatility_labels = ['Rất thấp', 'Thấp', 'Trung bình', 'Cao', 'Rất cao']
            trades['volatility_category'] = pd.cut(
                trades['volatility'], 
                bins=volatility_bins, 
                labels=volatility_labels
            )
            
            # Phân tích hiệu suất theo biến động
            volatility_performance = trades.groupby('volatility_category', observed=False)['pnl_percent'].agg(
                ['mean', 'std', 'count']
            ).reset_index()
            
            # Tính tỷ lệ thắng theo biến động
            winning_by_volatility = trades.groupby('volatility_category', observed=False)['pnl'].apply(
                lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
            ).reset_index()
            winning_by_volatility.columns = ['volatility_category', 'win_rate']
            
            # Kết hợp phân tích biến động
            volatility_analysis = pd.merge(volatility_performance, winning_by_volatility, on='volatility_category')
            
            # Tìm điều kiện thị trường tốt nhất và tệ nhất
            best_condition = volatility_analysis.loc[volatility_analysis['mean'].idxmax()]
            worst_condition = volatility_analysis.loc[volatility_analysis['mean'].idxmin()]
            
            return {
                'volatility_analysis': volatility_analysis.to_dict('records'),
                'best_market_condition': {
                    'condition': best_condition['volatility_category'],
                    'avg_return': float(best_condition['mean']),
                    'win_rate': float(best_condition['win_rate']),
                    'trade_count': int(best_condition['count'])
                },
                'worst_market_condition': {
                    'condition': worst_condition['volatility_category'],
                    'avg_return': float(worst_condition['mean']),
                    'win_rate': float(worst_condition['win_rate']),
                    'trade_count': int(worst_condition['count'])
                }
            }
        except Exception as e:
            logger.error(f"Error analyzing market conditions: {e}")
            return {}
