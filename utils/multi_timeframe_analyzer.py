import pandas as pd
import numpy as np
from utils.logger import logger
from utils.technical_indicators import TechnicalIndicators as ti

class MultiTimeframeAnalyzer:
    """
    Phân tích thị trường trên nhiều khung thời gian (1h, 4h, 1d)
    để xác định xu hướng và tín hiệu giao dịch chính xác hơn.
    
    Nguyên tắc:
    - Khung thời gian lớn hơn xác định xu hướng
    - Khung thời gian nhỏ hơn xác định điểm vào/ra
    - Tín hiệu được xác nhận khi có sự đồng thuận giữa các khung thời gian
    """
    
    def __init__(self, market_data, timeframes=None, weights=None):
        """
        Khởi tạo MultiTimeframeAnalyzer
        
        Args:
            market_data: Đối tượng MarketData để lấy dữ liệu thị trường
            timeframes: Danh sách các khung thời gian cần phân tích
            weights: Trọng số của từng khung thời gian (lớn hơn = quan trọng hơn)
        """
        self.market_data = market_data
        
        # Mặc định các khung thời gian nếu không được chỉ định
        self.timeframes = timeframes or ["15m", "1h", "4h", "1d"]
        
        # Trọng số cho mỗi khung thời gian (mặc định là lớn hơn = quan trọng hơn)
        # Ví dụ: 1d có trọng số 3 là quan trọng gấp 3 lần so với 15m có trọng số 1
        self.weights = weights or {
            "15m": 1,
            "1h": 1.5,
            "4h": 2,
            "1d": 3
        }
        
        # Đảm bảo weights có đầy đủ các timeframes
        for tf in self.timeframes:
            if tf not in self.weights:
                self.weights[tf] = 1.0
                
        logger.info(f"Khởi tạo MultiTimeframeAnalyzer với các khung thời gian: {self.timeframes}")
    
    def analyze_all_timeframes(self, symbol, strategy, indicators=None, limit=100):
        """
        Phân tích một cặp tiền trên tất cả các khung thời gian
        
        Args:
            symbol (str): Cặp tiền cần phân tích (ví dụ: BTCUSDT)
            strategy: Chiến lược để phân tích dữ liệu
            indicators (list): Danh sách các chỉ báo cần tính toán
            limit (int): Số lượng nến tối đa cần lấy
            
        Returns:
            dict: Kết quả phân tích cho từng khung thời gian và tổng hợp
        """
        results = {}
        all_signals = []
        
        # Phân tích từng khung thời gian
        for timeframe in self.timeframes:
            # Gọi hàm analyze của strategy nhưng sử dụng flag để không thực hiện giao dịch
            result = strategy.analyze(symbol, timeframe)
            if result:
                # Lưu kết quả phân tích theo timeframe
                results[timeframe] = result
                
                # Lưu tín hiệu và trọng số
                signal_weight = self.weights.get(timeframe, 1.0)
                all_signals.append({
                    'timeframe': timeframe,
                    'signal': result['signal'],
                    'weight': signal_weight,
                    'details': result
                })
        
        # Tính toán tín hiệu tổng hợp từ tất cả các khung thời gian
        aggregated_result = self._aggregate_signals(all_signals)
        results['aggregated'] = aggregated_result
        
        return results
    
    def _aggregate_signals(self, signals):
        """
        Tổng hợp các tín hiệu từ nhiều khung thời gian để ra quyết định cuối cùng
        
        Args:
            signals (list): Danh sách các tín hiệu từ các khung thời gian khác nhau
            
        Returns:
            dict: Kết quả tổng hợp với tín hiệu cuối cùng
        """
        if not signals:
            return {'signal': 'HOLD', 'consensus': 0, 'reason': 'Không có dữ liệu'}
        
        # Tính điểm cho mỗi loại tín hiệu
        buy_score = 0
        sell_score = 0
        hold_score = 0
        total_weight = 0
        
        # Lưu chi tiết đóng góp của mỗi timeframe
        contributions = []
        
        for signal_data in signals:
            timeframe = signal_data['timeframe']
            signal = signal_data['signal']
            weight = signal_data['weight']
            
            total_weight += weight
            
            if signal == 'BUY':
                buy_score += weight
            elif signal == 'SELL':
                sell_score += weight
            else:  # HOLD
                hold_score += weight
                
            contributions.append({
                'timeframe': timeframe,
                'signal': signal,
                'weight': weight
            })
        
        # Xác định tín hiệu cuối cùng dựa trên điểm số
        final_signal = 'HOLD'
        consensus = 0
        reason = ''
        
        # Tính toán độ đồng thuận (consensus)
        if buy_score > sell_score and buy_score > hold_score:
            final_signal = 'BUY'
            consensus = buy_score / total_weight
            reason = f"Đồng thuận MUA với mức {consensus:.2%}"
        elif sell_score > buy_score and sell_score > hold_score:
            final_signal = 'SELL'
            consensus = sell_score / total_weight
            reason = f"Đồng thuận BÁN với mức {consensus:.2%}"
        else:
            consensus = hold_score / total_weight
            reason = f"Đồng thuận HOLD với mức {consensus:.2%}"
        
        # Xác định mức độ xung đột giữa các tín hiệu
        conflict_level = 1 - max(buy_score, sell_score, hold_score) / total_weight
        
        # Log chi tiết về sự đồng thuận giữa các timeframe
        detail_msg = " | ".join([f"{c['timeframe']}: {c['signal']}" for c in contributions])
        logger.info(f"Phân tích đa khung thời gian: {detail_msg}")
        logger.info(f"Kết quả tổng hợp: {final_signal} (Đồng thuận: {consensus:.2%}, Xung đột: {conflict_level:.2%})")
        
        return {
            'signal': final_signal,
            'consensus': consensus,
            'conflict_level': conflict_level,
            'reason': reason,
            'buy_score': buy_score / total_weight,
            'sell_score': sell_score / total_weight,
            'hold_score': hold_score / total_weight,
            'contributions': contributions,
            'timestamp': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def analyze_trend_strength(self, symbol, timeframes=None):
        """
        Phân tích sức mạnh xu hướng dựa trên nhiều khung thời gian
        
        Args:
            symbol (str): Cặp tiền cần phân tích (ví dụ: BTCUSDT)
            timeframes (list): Các khung thời gian cần phân tích, nếu None sẽ dùng mặc định
            
        Returns:
            dict: Thông tin về sức mạnh xu hướng
        """
        if not timeframes:
            timeframes = self.timeframes
            
        trend_data = {}
        
        # Tính toán sức mạnh xu hướng cho mỗi khung thời gian
        for timeframe in timeframes:
            try:
                # Lấy dữ liệu
                klines = self.market_data.get_historical_klines(symbol, timeframe, "50 candles")
                if not klines or len(klines) < 20:
                    continue
                
                # Tạo DataFrame
                df = pd.DataFrame(klines, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume', 
                    'close_time', 'quote_volume', 'trades', 'taker_buy_base', 
                    'taker_buy_quote', 'ignored'
                ])
                
                # Chuyển đổi kiểu dữ liệu
                for col in ['open', 'high', 'low', 'close', 'volume']:
                    df[col] = df[col].astype(float)
                
                # Tính các chỉ báo xu hướng
                df['sma50'] = ti.SMA(df['close'].values, 50)
                df['sma20'] = ti.SMA(df['close'].values, 20)
                df['sma10'] = ti.SMA(df['close'].values, 10)
                
                adx, plus_di, minus_di = ti.ADX(df['high'].values, df['low'].values, df['close'].values, 14)
                df['adx'] = adx
                df['plus_di'] = plus_di
                df['minus_di'] = minus_di
                
                # Lấy dữ liệu gần nhất
                latest = df.iloc[-1]
                
                # Xác định xu hướng
                trend_direction = 0  # 0 = sideways, 1 = uptrend, -1 = downtrend
                
                # Dựa vào SMA
                if latest['sma10'] > latest['sma20'] > latest['sma50']:
                    trend_direction = 1
                elif latest['sma10'] < latest['sma20'] < latest['sma50']:
                    trend_direction = -1
                
                # Dựa vào ADX và DI
                trend_strength = latest['adx']  # ADX > 25 is strong trend
                
                # Tính điểm xu hướng
                if trend_direction == 1:
                    if latest['plus_di'] > latest['minus_di']:
                        trend_score = trend_strength / 100
                    else:
                        trend_score = 0.3 * (trend_strength / 100)  # Mâu thuẫn giữa SMA và DI
                elif trend_direction == -1:
                    if latest['plus_di'] < latest['minus_di']:
                        trend_score = -trend_strength / 100
                    else:
                        trend_score = -0.3 * (trend_strength / 100)  # Mâu thuẫn
                else:
                    trend_score = 0
                
                # Lưu kết quả
                trend_data[timeframe] = {
                    'direction': trend_direction,
                    'strength': trend_strength,
                    'score': trend_score,
                    'adx': latest['adx'],
                    'plus_di': latest['plus_di'],
                    'minus_di': latest['minus_di']
                }
                
            except Exception as e:
                logger.error(f"Lỗi khi phân tích xu hướng cho {symbol} trên {timeframe}: {e}")
        
        # Tổng hợp xu hướng từ tất cả các khung thời gian
        if not trend_data:
            return {'trend_direction': 0, 'trend_strength': 0, 'trend_score': 0}
        
        # Tính toán trọng số cho mỗi khung thời gian
        total_score = 0
        total_weight = 0
        
        for tf, data in trend_data.items():
            weight = self.weights.get(tf, 1.0)
            total_score += data['score'] * weight
            total_weight += weight
        
        # Tính điểm xu hướng cuối cùng
        if total_weight > 0:
            final_trend_score = total_score / total_weight
        else:
            final_trend_score = 0
        
        # Xác định hướng và sức mạnh xu hướng cuối cùng
        if final_trend_score > 0.3:
            trend_direction = 1  # Uptrend
            trend_strength = final_trend_score * 100
        elif final_trend_score < -0.3:
            trend_direction = -1  # Downtrend
            trend_strength = abs(final_trend_score) * 100
        else:
            trend_direction = 0  # Sideways
            trend_strength = abs(final_trend_score) * 100
        
        return {
            'trend_direction': trend_direction,
            'trend_strength': trend_strength,
            'trend_score': final_trend_score,
            'detailed_trends': trend_data
        }
    
    def get_market_context(self, symbol):
        """
        Lấy bối cảnh thị trường tổng thể bằng cách phân tích xu hướng trên nhiều khung thời gian
        
        Args:
            symbol (str): Cặp tiền cần phân tích
            
        Returns:
            dict: Thông tin về bối cảnh thị trường
        """
        # Phân tích xu hướng
        trend_analysis = self.analyze_trend_strength(symbol)
        
        # Xác định trạng thái thị trường dựa trên xu hướng và sức mạnh
        market_state = "sideways"  # Mặc định là đi ngang
        
        if trend_analysis['trend_direction'] == 1:
            if trend_analysis['trend_strength'] > 50:
                market_state = "strong_uptrend"
            else:
                market_state = "weak_uptrend"
        elif trend_analysis['trend_direction'] == -1:
            if trend_analysis['trend_strength'] > 50:
                market_state = "strong_downtrend"
            else:
                market_state = "weak_downtrend"
        
        # Log thông tin về bối cảnh thị trường
        logger.info(f"Bối cảnh thị trường {symbol}: {market_state} (Điểm xu hướng: {trend_analysis['trend_score']:.2f}, Sức mạnh: {trend_analysis['trend_strength']:.2f}%)")
        
        # Tạo thông tin chi tiết về từng khung thời gian
        timeframe_status = {}
        for tf, data in trend_analysis.get('detailed_trends', {}).items():
            direction_text = "đi ngang"
            if data['direction'] == 1:
                direction_text = "tăng"
            elif data['direction'] == -1:
                direction_text = "giảm"
                
            timeframe_status[tf] = {
                'direction': data['direction'],
                'direction_text': direction_text,
                'strength': data['strength'],
                'adx': data['adx']
            }
            
        return {
            'market_state': market_state,
            'trend_score': trend_analysis['trend_score'],
            'trend_strength': trend_analysis['trend_strength'],
            'trend_direction': trend_analysis['trend_direction'],
            'timeframe_status': timeframe_status,
            'timestamp': pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')
        }