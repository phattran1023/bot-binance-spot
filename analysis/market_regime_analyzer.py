import pandas as pd
import numpy as np
from utils.logger import logger
from scipy.stats import norm
from sklearn.cluster import KMeans

class MarketRegimeAnalyzer:
    """Phân tích hiệu suất chiến lược trong các giai đoạn thị trường khác nhau"""
    
    def analyze(self, trades, price_data=None):
        """
        Phân tích hiệu suất theo giai đoạn thị trường
        
        Parameters:
        -----------
        trades : pd.DataFrame
            DataFrame chứa dữ liệu giao dịch
        price_data : pd.DataFrame, optional
            DataFrame chứa dữ liệu giá (open, high, low, close) theo thời gian
            
        Returns:
        --------
        dict
            Kết quả phân tích theo giai đoạn thị trường
        """
        try:
            if not isinstance(trades, pd.DataFrame):
                trades = pd.DataFrame(trades)
                
            if len(trades) < 10:
                return {
                    'error': 'Cần ít nhất 10 giao dịch để phân tích giai đoạn thị trường'
                }
                
            # Phân tích giai đoạn thị trường nếu có dữ liệu giá
            if price_data is not None and isinstance(price_data, pd.DataFrame):
                market_regimes = self._identify_market_regimes(price_data)
                
                # Gán regime cho mỗi giao dịch
                trades = self._assign_regimes_to_trades(trades, market_regimes)
                
                # Phân tích hiệu suất theo regime
                regime_performance = self._analyze_performance_by_regime(trades)
                
                return {
                    'market_regimes': market_regimes,
                    'regime_performance': regime_performance,
                    'recommendations': self._generate_regime_recommendations(regime_performance)
                }
            
            # Nếu không có dữ liệu giá, phân tích giai đoạn thị trường dựa trên xu hướng giao dịch
            trend_regimes = self._identify_trend_from_trades(trades)
            trend_performance = self._analyze_trend_performance(trades, trend_regimes)
            
            return {
                'trend_regimes': trend_regimes,
                'trend_performance': trend_performance,
                'recommendations': self._generate_trend_recommendations(trend_performance)
            }
        
        except Exception as e:
            logger.error(f"Error in market regime analysis: {e}")
            return {'error': str(e)}
    
    def _identify_market_regimes(self, price_data, window=20):
        """Xác định các giai đoạn thị trường dựa trên dữ liệu giá"""
        # Tính toán các chỉ báo
        price_data = price_data.copy()
        
        # Tính returns
        price_data['returns'] = price_data['close'].pct_change()
        
        # Tính volatility (độ biến động)
        price_data['volatility'] = price_data['returns'].rolling(window).std() * np.sqrt(252)  # Annualized
        
        # Tính momentum
        price_data['momentum'] = price_data['close'].pct_change(window)
        
        # Tính trend
        price_data['sma_short'] = price_data['close'].rolling(window).mean()
        price_data['sma_long'] = price_data['close'].rolling(window*2).mean()
        price_data['trend'] = price_data['sma_short'] - price_data['sma_long']
        
        # Loại bỏ các giá trị NaN
        price_data.dropna(inplace=True)
        
        if len(price_data) < 30:
            return {
                'error': 'Không đủ dữ liệu giá để phân tích giai đoạn thị trường'
            }
        
        # Sử dụng phân cụm K-means để xác định các giai đoạn thị trường
        features = price_data[['volatility', 'momentum', 'trend']].values
        
        # Chuẩn hóa dữ liệu
        features_normalized = (features - np.mean(features, axis=0)) / np.std(features, axis=0)
        
        # Áp dụng KMeans
        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        price_data['regime'] = kmeans.fit_predict(features_normalized)
        
        # Đặt tên cho các giai đoạn
        regime_centers = kmeans.cluster_centers_
        
        # Xác định giai đoạn dựa trên đặc điểm của tâm cụm
        regime_names = {}
        
        for i in range(3):
            center = regime_centers[i]
            volatility = center[0]  # Normalized volatility
            momentum = center[1]    # Normalized momentum
            trend = center[2]       # Normalized trend
            
            # Phân loại regime theo đặc điểm
            if trend > 0.2:
                if volatility < 0:
                    regime_names[i] = "Tăng giá ổn định"
                else:
                    regime_names[i] = "Tăng giá biến động"
            elif trend < -0.2:
                if volatility < 0:
                    regime_names[i] = "Giảm giá ổn định"
                else:
                    regime_names[i] = "Giảm giá biến động"
            else:
                if momentum > 0:
                    regime_names[i] = "Sideway xu hướng tăng"
                else:
                    regime_names[i] = "Sideway xu hướng giảm"
        
        # Áp dụng tên giai đoạn vào dữ liệu
        price_data['regime_name'] = price_data['regime'].map(regime_names)
        
        regime_summary = price_data.groupby('regime_name').agg({
            'volatility': 'mean',
            'momentum': 'mean',
            'trend': 'mean',
            'regime': 'count'
        }).rename(columns={'regime': 'days'})
        
        # Tính tỷ lệ ngày trong mỗi giai đoạn
        total_days = len(price_data)
        regime_summary['days_percent'] = regime_summary['days'] / total_days * 100
        
        return {
            'regime_data': price_data[['regime', 'regime_name']].copy(),
            'regime_summary': regime_summary.to_dict('index'),
            'regime_names': regime_names
        }
    
    def _assign_regimes_to_trades(self, trades, market_regimes):
        """Gán giai đoạn thị trường cho từng giao dịch"""
        if 'error' in market_regimes or 'regime_data' not in market_regimes:
            return trades
            
        regime_data = market_regimes['regime_data']
        
        # Chuyển đổi thời gian nếu chưa được chuyển đổi
        if isinstance(trades['entry_date'].iloc[0], str):
            trades['entry_date'] = pd.to_datetime(trades['entry_date'])
        
        # Gán regime cho mỗi giao dịch dựa trên ngày giao dịch
        # (Giả định: regime_data có index là ngày giao dịch)
        trades['market_regime'] = None
        trades['regime_name'] = None
        
        for i, trade in trades.iterrows():
            entry_date = trade['entry_date'].date()
            
            # Tìm regime tương ứng với ngày giao dịch
            matching_regime = regime_data.loc[regime_data.index.date == entry_date]
            
            if not matching_regime.empty:
                trades.at[i, 'market_regime'] = matching_regime['regime'].iloc[0]
                trades.at[i, 'regime_name'] = matching_regime['regime_name'].iloc[0]
        
        return trades
    
    def _analyze_performance_by_regime(self, trades):
        """Phân tích hiệu suất theo giai đoạn thị trường"""
        if 'market_regime' not in trades.columns or trades['market_regime'].isnull().all():
            return {}
            
        # Phân tích hiệu suất theo từng regime
        regime_performance = trades.groupby('regime_name').agg({
            'pnl_percent': ['mean', 'std', 'count'],
            'pnl': ['sum', 'mean']
        })
        
        # Tính tỷ lệ thắng theo từng regime
        win_rates = trades.groupby('regime_name')['pnl'].apply(
            lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
        )
        
        # Lấy tên regime tốt nhất và tệ nhất
        best_regime = regime_performance[('pnl_percent', 'mean')].idxmax()
        worst_regime = regime_performance[('pnl_percent', 'mean')].idxmin()
        
        # Tổng hợp kết quả
        result = {
            'regime_performance': regime_performance.to_dict(),
            'win_rates': win_rates.to_dict(),
            'best_regime': {
                'name': best_regime,
                'avg_return': float(regime_performance.loc[best_regime, ('pnl_percent', 'mean')]),
                'win_rate': float(win_rates.loc[best_regime]),
                'trade_count': int(regime_performance.loc[best_regime, ('pnl_percent', 'count')])
            },
            'worst_regime': {
                'name': worst_regime,
                'avg_return': float(regime_performance.loc[worst_regime, ('pnl_percent', 'mean')]),
                'win_rate': float(win_rates.loc[worst_regime]),
                'trade_count': int(regime_performance.loc[worst_regime, ('pnl_percent', 'count')])
            }
        }
        
        return result
    
    def _identify_trend_from_trades(self, trades):
        """Xác định xu hướng thị trường từ dữ liệu giao dịch nếu không có dữ liệu giá"""
        if len(trades) < 10:
            return {}
            
        # Sắp xếp giao dịch theo thời gian
        if isinstance(trades['entry_date'].iloc[0], str):
            trades['entry_date'] = pd.to_datetime(trades['entry_date'])
            
        trades_sorted = trades.sort_values('entry_date')
        
        # Tính moving average của lợi nhuận
        window = min(10, len(trades) // 3)
        if window < 3:
            window = 3
            
        trades_sorted['rolling_pnl'] = trades_sorted['pnl_percent'].rolling(window=window).mean()
        trades_sorted['rolling_std'] = trades_sorted['pnl_percent'].rolling(window=window).std()
        
        # Xác định xu hướng dựa trên rolling PnL
        trend_threshold = 0.5  # Ngưỡng để xác định xu hướng
        
        trades_sorted['trend'] = 'Sideway'
        trades_sorted.loc[trades_sorted['rolling_pnl'] > trend_threshold, 'trend'] = 'Uptrend'
        trades_sorted.loc[trades_sorted['rolling_pnl'] < -trend_threshold, 'trend'] = 'Downtrend'
        
        # Xác định volatility dựa trên rolling std
        volatility_threshold = trades_sorted['rolling_std'].median()
        trades_sorted['volatility'] = 'Trung bình'
        trades_sorted.loc[trades_sorted['rolling_std'] > volatility_threshold * 1.5, 'volatility'] = 'Cao'
        trades_sorted.loc[trades_sorted['rolling_std'] < volatility_threshold * 0.5, 'volatility'] = 'Thấp'
        
        # Kết hợp trend và volatility
        trades_sorted['market_condition'] = trades_sorted['trend'] + ' - Biến động ' + trades_sorted['volatility']
        
        # Tóm tắt các điều kiện thị trường
        trend_summary = trades_sorted.groupby('market_condition').size().to_dict()
        
        return {
            'trades_with_trend': trades_sorted,
            'trend_summary': trend_summary
        }
    
    def _analyze_trend_performance(self, trades, trend_regimes):
        """Phân tích hiệu suất theo xu hướng thị trường"""
        if not trend_regimes or 'trades_with_trend' not in trend_regimes:
            return {}
            
        trades_with_trend = trend_regimes['trades_with_trend']
        
        # Phân tích hiệu suất theo từng điều kiện thị trường
        trend_performance = trades_with_trend.groupby('market_condition').agg({
            'pnl_percent': ['mean', 'std', 'count'],
            'pnl': ['sum', 'mean']
        })
        
        # Tính tỷ lệ thắng theo từng điều kiện
        win_rates = trades_with_trend.groupby('market_condition')['pnl'].apply(
            lambda x: (x > 0).sum() / len(x) if len(x) > 0 else 0
        )
        
        # Xác định điều kiện tốt nhất và tệ nhất
        if not trend_performance.empty:
            best_condition = trend_performance[('pnl_percent', 'mean')].idxmax()
            worst_condition = trend_performance[('pnl_percent', 'mean')].idxmin()
            
            result = {
                'trend_performance': trend_performance.to_dict(),
                'win_rates': win_rates.to_dict(),
                'best_condition': {
                    'name': best_condition,
                    'avg_return': float(trend_performance.loc[best_condition, ('pnl_percent', 'mean')]),
                    'win_rate': float(win_rates.loc[best_condition]),
                    'trade_count': int(trend_performance.loc[best_condition, ('pnl_percent', 'count')])
                },
                'worst_condition': {
                    'name': worst_condition,
                    'avg_return': float(trend_performance.loc[worst_condition, ('pnl_percent', 'mean')]),
                    'win_rate': float(win_rates.loc[worst_condition]),
                    'trade_count': int(trend_performance.loc[worst_condition, ('pnl_percent', 'count')])
                }
            }
            
            return result
        
        return {}
    
    def _generate_regime_recommendations(self, regime_performance):
        """Tạo khuyến nghị dựa trên hiệu suất theo giai đoạn thị trường"""
        if not regime_performance or 'best_regime' not in regime_performance:
            return []
            
        recommendations = []
        
        # Xác định khuyến nghị dựa trên hiệu suất giai đoạn tốt nhất và tệ nhất
        best_regime = regime_performance['best_regime']
        worst_regime = regime_performance['worst_regime']
        
        # Khuyến nghị tập trung giao dịch trong giai đoạn hiệu suất cao
        recommendations.append({
            'category': 'Giai đoạn thị trường',
            'description': f"Chiến lược hiệu quả nhất trong giai đoạn {best_regime['name']} với lợi nhuận trung bình {best_regime['avg_return']:.2f}% và tỷ lệ thắng {best_regime['win_rate']:.1%}.",
            'recommendation': f"Tăng vị thế trong giai đoạn {best_regime['name']} để tối đa hóa lợi nhuận."
        })
        
        # Khuyến nghị giảm hoặc tránh giao dịch trong giai đoạn hiệu suất thấp
        if worst_regime['avg_return'] < 0:
            recommendations.append({
                'category': 'Cảnh báo giai đoạn',
                'description': f"Chiến lược kém hiệu quả trong giai đoạn {worst_regime['name']} với lợi nhuận trung bình {worst_regime['avg_return']:.2f}% và tỷ lệ thắng thấp {worst_regime['win_rate']:.1%}.",
                'recommendation': f"Giảm vị thế hoặc tránh giao dịch trong giai đoạn {worst_regime['name']}."
            })
        
        return recommendations
    
    def _generate_trend_recommendations(self, trend_performance):
        """Tạo khuyến nghị dựa trên hiệu suất theo xu hướng thị trường"""
        if not trend_performance or 'best_condition' not in trend_performance:
            return []
            
        recommendations = []
        
        # Xác định khuyến nghị dựa trên hiệu suất điều kiện tốt nhất và tệ nhất
        best_condition = trend_performance['best_condition']
        worst_condition = trend_performance['worst_condition']
        
        # Khuyến nghị tập trung giao dịch trong điều kiện hiệu suất cao
        recommendations.append({
            'category': 'Điều kiện thị trường',
            'description': f"Chiến lược hiệu quả nhất trong điều kiện {best_condition['name']} với lợi nhuận trung bình {best_condition['avg_return']:.2f}% và tỷ lệ thắng {best_condition['win_rate']:.1%}.",
            'recommendation': f"Tăng vị thế trong điều kiện {best_condition['name']} để tối đa hóa lợi nhuận."
        })
        
        # Khuyến nghị giảm hoặc tránh giao dịch trong điều kiện hiệu suất thấp
        if worst_condition['avg_return'] < 0:
            recommendations.append({
                'category': 'Cảnh báo điều kiện',
                'description': f"Chiến lược kém hiệu quả trong điều kiện {worst_condition['name']} với lợi nhuận trung bình {worst_condition['avg_return']:.2f}% và tỷ lệ thắng thấp {worst_condition['win_rate']:.1%}.",
                'recommendation': f"Giảm vị thế hoặc tránh giao dịch trong điều kiện {worst_condition['name']}."
            })
        
        return recommendations