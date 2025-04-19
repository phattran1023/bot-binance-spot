from strategies.base_strategy import BaseStrategy
import pandas as pd
import numpy as np
# Thay thế import talib bằng technical_indicators
from utils.technical_indicators import TechnicalIndicators as ti
from utils.logger import logger
from datetime import datetime
from config.settings import Config

class EnhancedStrategy(BaseStrategy):
    """
    Chiến lược nâng cao kết hợp nhiều chỉ báo kỹ thuật
    - Moving Average (MA) - Xác định xu hướng
    - Relative Strength Index (RSI) - Xác định vùng quá mua/quá bán
    - MACD - Xác định động lượng và xu hướng
    - Bollinger Bands - Xác định biến động và kênh giá
    - Volume - Xác nhận sức mạnh của chuyển động giá
    """
    
    def __init__(self, market_data, trade_executor, **kwargs):
        # Khởi tạo các thuộc tính trước khi gọi super().__init__
        self.signal = "HOLD"
        self.previous_signals = []
        self.confirmation_count = 0
        self.last_analysis = None
        
        # Thêm biến theo dõi tín hiệu chi tiết từ lần phân tích trước
        self.last_buy_signals = []
        self.last_sell_signals = []
        self.last_signal_type = "HOLD"  # BUY, SELL hoặc HOLD
        
        # Gọi phương thức của lớp cha
        super().__init__(market_data, trade_executor)
        
        self.name = "Enhanced Strategy"
        # Lưu trữ các tham số tùy chọn
        self.params = kwargs
        
        # Khởi tạo tham số
        self._init_params()
        
    def _init_params(self):
        """Khởi tạo tham số từ Config hoặc từ tham số được truyền vào"""
        from config.settings import Config
        
        # MA parameters - ưu tiên tham số truyền vào
        self.ma_short = self.params.get('ma_short', Config.ENHANCED_MA_SHORT)
        self.ma_long = self.params.get('ma_long', Config.ENHANCED_MA_LONG)
        self.ma_trend = self.params.get('ma_trend', Config.ENHANCED_MA_TREND)
        
        # RSI parameters
        self.rsi_period = self.params.get('rsi_period', Config.ENHANCED_RSI_PERIOD)
        self.rsi_overbought = self.params.get('rsi_overbought', Config.ENHANCED_RSI_OVERBOUGHT)
        self.rsi_oversold = self.params.get('rsi_oversold', Config.ENHANCED_RSI_OVERSOLD)
        
        # MACD parameters
        self.macd_fast = self.params.get('macd_fast', Config.ENHANCED_MACD_FAST)
        self.macd_slow = self.params.get('macd_slow', Config.ENHANCED_MACD_SLOW)
        self.macd_signal = self.params.get('macd_signal', Config.ENHANCED_MACD_SIGNAL)
        
        # Bollinger Bands parameters
        self.bb_period = self.params.get('bb_period', Config.ENHANCED_BB_PERIOD)
        self.bb_std = self.params.get('bb_std', Config.ENHANCED_BB_STD)
        
        # Confirmation
        self.min_confirmation = self.params.get('min_confirmation', Config.ENHANCED_MIN_CONFIRMATION)
        
        # Volatility
        self.min_volatility = self.params.get('min_volatility', Config.ENHANCED_MIN_VOLATILITY)
        self.volatility_timeframe = self.params.get('volatility_timeframe', Config.VOLATILITY_TIMEFRAME)
        
        # Xác định xem đây có phải là backtest hay không
        self.real_time_mode = self.params.get('real_time_mode', True)
        
        # Log tham số
        logger.info(f"Khởi tạo Enhanced Strategy với tham số: MA({self.ma_short}/{self.ma_long}/{self.ma_trend}), " +
                   f"RSI({self.rsi_period}/{self.rsi_overbought}/{self.rsi_oversold}), " +
                   f"MACD({self.macd_fast}/{self.macd_slow}/{self.macd_signal}), " +
                   f"BB({self.bb_period}/{self.bb_std}), " +
                   f"Xác nhận: {self.min_confirmation}, Biến động: {self.min_volatility}%")
    
    def on_params_updated(self):
        """Được gọi khi tham số được cập nhật"""
        self._init_params()
        logger.important("Đã cập nhật tham số chiến lược Enhanced")
    
    def calculate_volatility(self, df, timeframe=None):
        """Tính toán biến động của thị trường
        
        Args:
            df: DataFrame chứa dữ liệu giá
            timeframe: Số nến để tính biến động, mặc định lấy từ cấu hình
            
        Returns:
            float: Biến động tính theo phần trăm
        """
        if timeframe is None:
            timeframe = self.volatility_timeframe
            
        # Đảm bảo timeframe hợp lệ
        timeframe = max(2, min(timeframe, len(df)))
        
        # Lấy dữ liệu trong khung thời gian
        recent_data = df[-timeframe:]
        
        # Tính biến động dựa trên phần trăm thay đổi giữa giá cao nhất và thấp nhất
        highest_price = recent_data['high'].max()
        lowest_price = recent_data['low'].min()
        current_price = recent_data['close'].iloc[-1]
        
        volatility = ((highest_price - lowest_price) / current_price) * 100.0
        return volatility
    
    def analyze(self, symbol, timeframe, sentiment_data=None):
        """
        Phân tích dữ liệu thị trường và trả về tín hiệu giao dịch
        
        Parameters:
        -----------
        symbol : str
            Symbol cặp tiền cần phân tích
        timeframe : str
            Khung thời gian phân tích
        sentiment_data : dict, optional
            Dữ liệu phân tích sentiment từ bên ngoài
            
        Returns:
        --------
        dict or None
            Kết quả phân tích với tín hiệu (SELL/BUY/HOLD) và các thông tin khác,
            hoặc None nếu không đủ dữ liệu
        """
        try:
            # Lấy dữ liệu lịch sử
            klines = self.market_data.get_historical_klines(
                symbol, timeframe, f"{self.ma_trend + 100} candles"  # Tăng lên 100 nến để có đủ dữ liệu tính S/R
            )
            
            if not klines:
                logger.error("Failed to get klines data")
                return False
                
            # Xử lý dữ liệu
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume', 
                'close_time', 'quote_volume', 'trades', 'taker_buy_base', 
                'taker_buy_quote', 'ignored'
            ])
            
            # Chuyển đổi kiểu dữ liệu
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
                
            # 1. Tính toán các đường Moving Average - sử dụng TechnicalIndicators thay vì talib
            df['ma_short'] = ti.SMA(df['close'].values, self.ma_short)
            df['ma_long'] = ti.SMA(df['close'].values, self.ma_long)
            df['ma_trend'] = ti.SMA(df['close'].values, self.ma_trend)
            
            # 2. Tính RSI
            df['rsi'] = ti.RSI(df['close'].values, self.rsi_period)
            
            # 3. Tính MACD
            macd, signal, hist = ti.MACD(
                df['close'].values, 
                fast_period=self.macd_fast, 
                slow_period=self.macd_slow, 
                signal_period=self.macd_signal
            )
            df['macd'] = macd
            df['macd_signal'] = signal
            df['macd_hist'] = hist
            
            # 4. Tính Bollinger Bands
            upper, middle, lower = ti.BBANDS(
                df['close'].values,
                period=self.bb_period,
                std_dev=self.bb_std
            )
            df['bb_upper'] = upper
            df['bb_middle'] = middle
            df['bb_lower'] = lower
            
            # 5. Tính biến động
            df['volatility'] = (df['high'] - df['low']) / df['close'] * 100
            
            # 6. Xác định các mẫu nến Nhật
            self._add_candlestick_patterns(df)
            
            # 7. Xác định Volume Trend
            df['volume_sma'] = ti.SMA(df['volume'].values, 10)
            # Tránh chia cho 0
            df['volume_sma'] = np.where(df['volume_sma'] == 0, 0.001, df['volume_sma'])
            df['volume_trend'] = df['volume'] / df['volume_sma']
            
            # 8.Xác định vùng hỗ trợ/kháng cự
            support_levels, resistance_levels = ti.find_support_resistance(
                df['close'].values, window=15, price_threshold=0.01, touch_count=2
            )
            
            # Lưu các vùng để dùng trong quá trình kiểm tra tín hiệu
            self.support_levels = support_levels
            self.resistance_levels = resistance_levels
            
            # Lấy dữ liệu hiện tại (dòng cuối cùng)
            current = df.iloc[-1].copy()  # Thêm .copy() để tránh SettingWithCopyWarning
            previous = df.iloc[-2]
            
            # Tính biến động thị trường dựa trên khung thời gian được cấu hình
            volatility = self.calculate_volatility(df, self.volatility_timeframe)
            
            # Kiểm tra biến động đã được tính ở trên
            if volatility < self.min_volatility:
                logger.info(f"Biến động thị trường quá thấp: {volatility:.2f}% < {self.min_volatility:.2f}%, giữ tín hiệu HOLD")
                return {
                    'signal': 'HOLD',
                    'reason': f"Biến động thấp ({volatility:.2f}%)",
                    'price': current['close'],
                    'short_ma': current['ma_short'],
                    'long_ma': current['ma_long'],
                    'rsi': current['rsi'],
                    'volatility': volatility,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'buy_signals': 0,
                    'sell_signals': 0
                }
            
            # 9. Kiểm tra xem giá hiện tại có gần mức hỗ trợ/kháng cự nào không
            near_support, nearest_support, support_distance = ti.is_near_level(current['close'], support_levels, 0.01)
            near_resistance, nearest_resistance, resistance_distance = ti.is_near_level(current['close'], resistance_levels, 0.01)
            
            if near_support:
                logger.info(f"Giá hiện tại ({current['close']}) gần vùng hỗ trợ {nearest_support:.6f} (khoảng cách: {support_distance:.2%})")
            
            if near_resistance:
                logger.info(f"Giá hiện tại ({current['close']}) gần vùng kháng cự {nearest_resistance:.6f} (khoảng cách: {resistance_distance:.2%})")
            
            # Phân tích tín hiệu
            buy_signals = self._check_buy_signals(df, current, previous)
            sell_signals = self._check_sell_signals(df, current, previous)
            
            # Kiểm tra xem đang trong chế độ backtest hay không
            is_backtest = not hasattr(self, 'real_time_mode') or not self.real_time_mode
            
            # Chỉ log chi tiết nếu không phải trong backtest
            if not is_backtest:
                signal_details = []
                
                # 1. Thêm chi tiết MA
                if current['ma_short'] > current['ma_long']:
                    signal_details.append(f"MA: MUA (short_ma {current['ma_short']:.6f} > long_ma {current['ma_long']:.6f})")
                elif current['ma_short'] < current['ma_long']:
                    signal_details.append(f"MA: BÁN (short_ma {current['ma_short']:.6f} < long_ma {current['ma_long']:.6f})")
                else:
                    signal_details.append(f"MA: HOLD (short_ma = long_ma: {current['ma_short']:.6f})")
                
                # 2. Thêm chi tiết RSI
                if current['rsi'] < self.rsi_oversold:
                    signal_details.append(f"RSI: MUA (RSI {current['rsi']:.2f} < {self.rsi_oversold}, quá bán)")
                elif current['rsi'] > self.rsi_overbought:
                    signal_details.append(f"RSI: BÁN (RSI {current['rsi']:.2f} > {self.rsi_overbought}, quá mua)")
                else:
                    signal_details.append(f"RSI: HOLD (RSI {current['rsi']:.2f} trong vùng trung tính)")
                
                # 3. Thêm chi tiết MACD
                if current['macd'] > current['macd_signal']:
                    signal_details.append(f"MACD: MUA (MACD {current['macd']:.6f} > Signal {current['macd_signal']:.6f})")
                elif current['macd'] < current['macd_signal']:
                    signal_details.append(f"MACD: BÁN (MACD {current['macd']:.6f} < Signal {current['macd_signal']:.6f})")
                else:
                    signal_details.append(f"MACD: HOLD (MACD = Signal: {current['macd']:.6f})")
                
                # 4. Thêm chi tiết Bollinger Bands
                if current['close'] < current['bb_lower']:
                    signal_details.append(f"BB: MUA (Giá {current['close']:.6f} < BB dưới {current['bb_lower']:.6f})")
                elif current['close'] > current['bb_upper']:
                    signal_details.append(f"BB: BÁN (Giá {current['close']:.6f} > BB trên {current['bb_upper']:.6f})")
                else:
                    signal_details.append(f"BB: HOLD (Giá nằm trong dải Bollinger)")
                
                # 5. Thêm thông tin biến động
                volatility_status = f"Biến động: {volatility:.4f}% {'OK' if volatility >= self.min_volatility else 'THẤP'} (yêu cầu > {self.min_volatility:.4f}%)"
                signal_details.append(volatility_status)
                
                # 6. Thêm thông tin xu hướng dài hạn
                if current['close'] > current['ma_trend']:
                    signal_details.append(f"Xu hướng dài hạn: TĂNG (Giá > MA{self.ma_trend})")
                else:
                    signal_details.append(f"Xu hướng dài hạn: GIẢM (Giá < MA{self.ma_trend})")
                
                # 7. THÊM MỚI: Thêm thông tin hỗ trợ/kháng cự
                sr_info = f"Hỗ trợ/Kháng cự: {len(support_levels)} vùng hỗ trợ, {len(resistance_levels)} vùng kháng cự"
                if near_support:
                    sr_info += f", gần hỗ trợ {nearest_support:.6f}"
                if near_resistance:
                    sr_info += f", gần kháng cự {nearest_resistance:.6f}"
                signal_details.append(sr_info)
                
                # Log thông tin chi tiết với định dạng đẹp hơn
                logger.info(f"Chi tiết tín hiệu:\n    - " + "\n    - ".join(signal_details))
            
            # Cập nhật biến volatility vào current (đã là bản sao)
            current['volatility'] = volatility  
            
            # Thêm thông tin S/R vào current để sử dụng trong _make_trading_decision
            current['near_support'] = near_support
            current['nearest_support'] = nearest_support if near_support else None
            current['support_distance'] = support_distance if near_support else float('inf')
            current['near_resistance'] = near_resistance
            current['nearest_resistance'] = nearest_resistance if near_resistance else None
            current['resistance_distance'] = resistance_distance if near_resistance else float('inf')
            
            # Quyết định tín hiệu dựa trên số lượng tín hiệu mua/bán và điều kiện xác nhận
            self._make_trading_decision(buy_signals, sell_signals, df, current)
            
            # Tạo kết quả phân tích
            analysis_result = {
                'signal': self.signal,
                'short_ma': current['ma_short'],
                'long_ma': current['ma_long'],
                'rsi': current['rsi'],
                'macd': current['macd'],
                'macd_signal': current['macd_signal'],
                'volatility': current['volatility'],
                'buy_signals': len(buy_signals),
                'sell_signals': len(sell_signals),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'last_price': current['close'],
                'confirmation_count': self.confirmation_count,
                # THÊM MỚI: Thông tin hỗ trợ/kháng cự
                'support_levels': len(support_levels),
                'resistance_levels': len(resistance_levels),
                'near_support': near_support,
                'near_resistance': near_resistance
            }
            
            # Tích hợp dữ liệu sentiment nếu có
            confidence_multiplier = 1.0
            if sentiment_data and 'score' in sentiment_data:
                sentiment_score = sentiment_data.get('score', 0)
                sentiment_magnitude = sentiment_data.get('magnitude', 0)
                
                # Điều chỉnh độ tin cậy dựa trên dữ liệu sentiment
                if abs(sentiment_score) > 0.2 and sentiment_magnitude > 0.5:
                    if (self.signal == 'BUY' and sentiment_score > 0) or (self.signal == 'SELL' and sentiment_score < 0):
                        # Sentiment khớp với tín hiệu kỹ thuật -> tăng độ tin cậy
                        confidence_multiplier = 1.2
                    elif (self.signal == 'BUY' and sentiment_score < 0) or (self.signal == 'SELL' and sentiment_score > 0):
                        # Sentiment ngược với tín hiệu kỹ thuật -> giảm độ tin cậy
                        confidence_multiplier = 0.8
            
            # Áp dụng điều chỉnh độ tin cậy
            analysis_result['confidence'] = min(1.0, analysis_result.get('confidence', 1.0) * confidence_multiplier)
            
            # Lưu kết quả phân tích
            self.last_analysis = analysis_result
            
            # Thêm thông tin debug
            if self.signal != "HOLD":
                logger.info(f"EnhancedStrategy signal: {self.signal} | Confirmations: {self.confirmation_count}/{self.min_confirmation}")
                logger.info(f"Buy signals: {len(buy_signals)}, Sell signals: {len(sell_signals)}")
                if len(buy_signals) > 0:
                    logger.info(f"Buy signal details: {', '.join(buy_signals)}")
                if len(sell_signals) > 0:
                    logger.info(f"Sell signal details: {', '.join(sell_signals)}")
                
            return analysis_result
                
        except Exception as e:
            logger.error(f"Error in EnhancedStrategy.analyze: {e}")
            return False
    
    def _check_buy_signals(self, df, current, previous):
        """Kiểm tra các tín hiệu mua"""
        buy_signals = []
        
        # 1. Tín hiệu MA: MA ngắn cắt lên trên MA dài
        if previous['ma_short'] <= previous['ma_long'] and current['ma_short'] > current['ma_long']:
            buy_signals.append("MA Crossover")
        
        # 2. Tín hiệu RSI: Từ vùng quá bán đi lên
        if previous['rsi'] < self.rsi_oversold and current['rsi'] >= self.rsi_oversold:
            buy_signals.append("RSI Oversold")
        
        # 3. Tín hiệu MACD: MACD cắt lên Signal
        if previous['macd'] <= previous['macd_signal'] and current['macd'] > current['macd_signal']:
            buy_signals.append("MACD Crossover")
        
        # 4. Tín hiệu Bollinger Bands: Giá đi lên từ Band dưới
        if previous['close'] <= previous['bb_lower'] and current['close'] > current['bb_lower']:
            buy_signals.append("BB Lower Bounce")
            
        # 5. Tín hiệu Volume: Volume tăng
        if current['volume_trend'] > 1.5:  # Volume cao hơn 50% so với trung bình
            buy_signals.append("Volume Spike")
            
        # 6. Xác nhận xu hướng: Giá trên MA dài hạn
        if current['close'] > current['ma_trend']:
            buy_signals.append("Above Trend MA")
            
        # 7. Tín hiệu mẫu nến
        if current['bullish_engulfing'] == 1:
            buy_signals.append("Bullish Engulfing")
            
        if current['hammer'] == 1:
            buy_signals.append("Hammer")
        
        return buy_signals
        
    def _check_sell_signals(self, df, current, previous):
        """Kiểm tra các tín hiệu bán"""
        sell_signals = []
        
        # 1. Tín hiệu MA: MA ngắn cắt xuống dưới MA dài
        if previous['ma_short'] >= previous['ma_long'] and current['ma_short'] < current['ma_long']:
            sell_signals.append("MA Crossover")
        
        # 2. Tín hiệu RSI: Từ vùng quá mua đi xuống
        if previous['rsi'] > self.rsi_overbought and current['rsi'] <= self.rsi_overbought:
            sell_signals.append("RSI Overbought")
        
        # 3. Tín hiệu MACD: MACD cắt xuống dưới Signal
        if previous['macd'] >= previous['macd_signal'] and current['macd'] < current['macd_signal']:
            sell_signals.append("MACD Crossover")
        
        # 4. Tín hiệu Bollinger Bands: Giá đi xuống từ Band trên
        if previous['close'] >= previous['bb_upper'] and current['close'] < current['bb_upper']:
            sell_signals.append("BB Upper Rejection")
            
        # 5. Tín hiệu Volume: Volume tăng
        if current['volume_trend'] > 1.5:  # Volume cao hơn 50% so với trung bình
            sell_signals.append("Volume Spike")
            
        # 6. Xác nhận xu hướng: Giá dưới MA dài hạn
        if current['close'] < current['ma_trend']:
            sell_signals.append("Below Trend MA")
            
        # 7. Tín hiệu mẫu nến
        if current['bearish_engulfing'] == 1:
            sell_signals.append("Bearish Engulfing") 
            
        if current['shooting_star'] == 1:
            sell_signals.append("Shooting Star")
        
        return sell_signals
        
    def _make_trading_decision(self, buy_signals, sell_signals, df, current):
        """Quyết định tín hiệu giao dịch dựa trên các tín hiệu và điều kiện xác nhận"""
        # Lưu tín hiệu trước đó
        previous_signal = self.signal
        
        # Kiểm tra tín hiệu giả trước khi phân tích chi tiết
        is_false_buy, buy_false_reason = self._is_false_signal(buy_signals, df, current)
        is_false_sell, sell_false_reason = self._is_false_signal(sell_signals, df, current)
        
        if is_false_buy and buy_signals:
            logger.warning(f"Phát hiện tín hiệu MUA giả: {buy_false_reason}")
            buy_signals = []  # Xóa tất cả tín hiệu mua nếu là tín hiệu giả
            
        if is_false_sell and sell_signals:
            logger.warning(f"Phát hiện tín hiệu BÁN giả: {sell_false_reason}")
            sell_signals = []  # Xóa tất cả tín hiệu bán nếu là tín hiệu giả
            
        # Loại bỏ các tín hiệu không ổn định
        filtered_buy_signals = [s for s in buy_signals if s != "Volume Spike"]
        filtered_sell_signals = [s for s in sell_signals if s != "Volume Spike"]
        
        # Đếm số lượng tín hiệu mua và bán sau khi lọc
        buy_count = len(filtered_buy_signals) 
        sell_count = len(filtered_sell_signals)

        # Yêu cầu tối thiểu cho cả tín hiệu mua và bán
        min_buy_count = 2   # Yêu cầu ít nhất 2 tín hiệu mua
        min_sell_count = 2  # Yêu cầu ít nhất 2 tín hiệu bán
        
        # Tính toán độ mạnh tín hiệu
        buy_strength, buy_confidence = self._calculate_signal_strength(filtered_buy_signals, current)
        sell_strength, sell_confidence = self._calculate_signal_strength(filtered_sell_signals, current)
        
        # Log chi tiết về độ mạnh tín hiệu
        if filtered_buy_signals:
            logger.info(f"Độ mạnh tín hiệu MUA: {buy_strength:.2f}/10, độ tin cậy: {buy_confidence:.2f}")
        if filtered_sell_signals:
            logger.info(f"Độ mạnh tín hiệu BÁN: {sell_strength:.2f}/10, độ tin cậy: {sell_confidence:.2f}")
        
        # Xác định tín hiệu mới với yêu cầu cao hơn
        new_signal = "HOLD"
        
        # Quy tắc ra quyết định mới:
        if buy_count >= min_buy_count and buy_count > sell_count:
            # Phải có ít nhất 2 tín hiệu mua và độ tin cậy đủ cao
            if buy_confidence >= 0.6:  # Yêu cầu độ tin cậy tối thiểu 60%
                new_signal = "BUY"
                logger.info(f"Xác nhận tín hiệu MUA với {buy_count} tín hiệu và độ tin cậy {buy_confidence:.2f}")
            else:
                logger.warning(f"Bỏ qua tín hiệu MUA do độ tin cậy thấp: {buy_confidence:.2f}")
                
        elif sell_count >= min_sell_count and sell_count > buy_count:
            # Phải có ít nhất 2 tín hiệu bán và độ tin cậy đủ cao
            if sell_confidence >= 0.6:
                new_signal = "SELL"
                logger.info(f"Xác nhận tín hiệu BÁN với {sell_count} tín hiệu và độ tin cậy {sell_confidence:.2f}")
            else:
                logger.warning(f"Bỏ qua tín hiệu BÁN do độ tin cậy thấp: {sell_confidence:.2f}")
                
        # Trường hợp đặc biệt - tín hiệu rất mạnh
        elif sell_count >= 1 and sell_strength >= 8.0 and sell_confidence >= 0.8:
            new_signal = "SELL"
            logger.warning(f"Phát hiện tín hiệu BÁN mạnh đặc biệt ({sell_strength:.2f}/10) với độ tin cậy cao ({sell_confidence:.2f})")
            
        # So sánh tín hiệu hiện tại với tín hiệu trước đó
        signal_consistent = False
        
        # Kiểm tra nếu tín hiệu đã được xác định trước đó
        if self.last_signal_type == new_signal and new_signal != "HOLD":
            # Tín hiệu giống nhau, kiểm tra xem danh sách tín hiệu có tương tự không
            # Đếm số lượng tín hiệu giống nhau
            if new_signal == "BUY":
                common_signals = set(filtered_buy_signals).intersection(set(self.last_buy_signals))
                consistency_score = len(common_signals) / max(1, len(set(filtered_buy_signals).union(set(self.last_buy_signals))))
                signal_consistent = consistency_score >= 0.5  # Nếu 50% tín hiệu giống nhau
            elif new_signal == "SELL":
                common_signals = set(filtered_sell_signals).intersection(set(self.last_sell_signals))
                consistency_score = len(common_signals) / max(1, len(set(filtered_sell_signals).union(set(self.last_sell_signals))))
                signal_consistent = consistency_score >= 0.5  # Nếu 50% tín hiệu giống nhau
            
            if signal_consistent:
                logger.debug(f"Tín hiệu nhất quán: {consistency_score:.2f} ({list(common_signals)})")
        
        logger.debug(f"Tín hiệu trước: {self.last_signal_type}, Tín hiệu mới: {new_signal}, Nhất quán: {signal_consistent}")
        
        # Cập nhật biến đếm xác nhận dựa trên tính nhất quán của tín hiệu
        if signal_consistent and new_signal != "HOLD":
            self.confirmation_count += 1
            logger.info(f"Tăng xác nhận liên tiếp lên {self.confirmation_count}/{self.min_confirmation} cho {new_signal}")
        elif new_signal != "HOLD":
            self.confirmation_count = 1
            logger.info(f"Đặt lại đếm xác nhận về 1 cho tín hiệu mới: {new_signal}")
        else:
            # Chỉ reset counter khi thực sự không có tín hiệu
            if buy_count == 0 and sell_count == 0:
                self.confirmation_count = 0
                logger.info("Reset đếm xác nhận về 0 do không có tín hiệu mua/bán")
            
        # Lưu tín hiệu mới vào lịch sử
        self.previous_signals.append(new_signal)
        if len(self.previous_signals) > 5:
            self.previous_signals.pop(0)
        
        # Lưu danh sách tín hiệu chi tiết từ lần phân tích này để so sánh ở lần tiếp theo
        self.last_buy_signals = filtered_buy_signals.copy()
        self.last_sell_signals = filtered_sell_signals.copy()
        self.last_signal_type = new_signal
        
        # THÊM MỚI: Lưu độ mạnh tín hiệu để quyết định mức độ đóng vị thế
        if new_signal == "SELL":
            self.sell_signal_strength = sell_strength
            self.sell_signal_confidence = sell_confidence
        else:
            self.sell_signal_strength = 0
            self.sell_signal_confidence = 0
            
        # Chỉ phát tín hiệu khi đã có đủ xác nhận liên tiếp
        if self.confirmation_count >= self.min_confirmation:
            self.signal = new_signal
            logger.info(f"Đã đủ xác nhận liên tiếp ({self.confirmation_count}/{self.min_confirmation}), phát tín hiệu {new_signal}")
        else:
            logger.info(f"Chưa đủ xác nhận liên tiếp ({self.confirmation_count}/{self.min_confirmation}), giữ tín hiệu HOLD")
            self.signal = "HOLD"
    
    def _add_candlestick_patterns(self, df):
        """Thêm nhận diện mẫu nến Nhật vào DataFrame"""
        # Các mẫu nến tăng
        df['hammer'] = ti.HAMMER(
            df['open'].values, df['high'].values, 
            df['low'].values, df['close'].values
        )
        
        df['bullish_engulfing'] = ti.CDLENGULFING(
            df['open'].values, df['high'].values, 
            df['low'].values, df['close'].values
        )
        # Chuyển đổi giá trị 100 thành 1
        df['bullish_engulfing'] = np.where(df['bullish_engulfing'] > 0, 1, 0)
        
        # Các mẫu nến giảm
        df['shooting_star'] = ti.CDLSHOOTINGSTAR(
            df['open'].values, df['high'].values, 
            df['low'].values, df['close'].values
        )
        # Chuyển đổi giá trị -100 thành 1
        df['shooting_star'] = np.where(df['shooting_star'] < 0, 1, 0)
        
        df['bearish_engulfing'] = ti.CDLENGULFING(
            df['open'].values, df['high'].values, 
            df['low'].values, df['close'].values
        )
        # Chuyển đổi giá trị -100 thành 1
        df['bearish_engulfing'] = np.where(df['bearish_engulfing'] < 0, 1, 0)
    
    def _calculate_signal_strength(self, signals, current):
        """
        Tính toán độ mạnh của tín hiệu dựa trên loại tín hiệu và các yếu tố khác
        
        Args:
            signals: Danh sách các tín hiệu
            current: Dữ liệu hiện tại
            
        Returns:
            tuple: (strength, confidence) - độ mạnh (thang điểm 1-10) và độ tin cậy (0-1)
        """
        if not signals:
            return 0, 0
            
        # Trọng số cho từng loại tín hiệu
        signal_weights = {
            "MA Crossover": 2.0,            # Đường MA cắt nhau - độ tin cậy trung bình
            "RSI Oversold": 2.5,            # RSI thoát khỏi vùng quá bán - độ tin cậy cao
            "RSI Overbought": 2.5,          # RSI thoát khỏi vùng quá mua - độ tin cậy cao
            "MACD Crossover": 2.0,          # MACD cắt Signal - độ tin cậy trung bình
            "BB Lower Bounce": 2.0,         # Giá bật lên từ Band dưới - độ tin cậy trung bình
            "BB Upper Rejection": 2.0,      # Giá bật xuống từ Band trên - độ tin cậy trung bình
            "Volume Spike": 1.5,            # Khối lượng tăng đột biến - độ tin cậy thấp
            "Above Trend MA": 1.0,          # Giá trên MA dài hạn - độ tin cậy thấp
            "Below Trend MA": 1.0,          # Giá dưới MA dài hạn - độ tin cậy thấp
            "Bullish Engulfing": 2.5,       # Mô hình nến nuốt chửng tăng - độ tin cậy cao
            "Bearish Engulfing": 2.5,       # Mô hình nến nuốt chửng giảm - độ tin cậy cao
            "Hammer": 2.0,                  # Mô hình nến búa - độ tin cậy trung bình
            "Shooting Star": 2.0            # Mô hình nến sao băng - độ tin cậy trung bình
        }
        
        # Tính tổng trọng số và điểm
        total_strength = 0
        total_weight = 0
        
        for signal in signals:
            weight = signal_weights.get(signal, 1.0)
            total_strength += weight
            total_weight += 1
        
        # Phân tích khối lượng để xác định độ mạnh tín hiệu
        volume_multiplier = 1.0  # Hệ số nhân mặc định
        
        # Kiểm tra khối lượng giao dịch so với trung bình 
        if 'volume_trend' in current and current['volume_trend'] > 2.0:
            # Khối lượng gấp đôi bình thường - tăng 50% độ mạnh tín hiệu
            volume_multiplier = 1.5
            logger.info(f"Phát hiện khối lượng giao dịch cao (x{current['volume_trend']:.2f}), tăng độ mạnh tín hiệu")
        elif 'volume_trend' in current and current['volume_trend'] > 1.5:
            # Khối lượng cao hơn bình thường 50% - tăng 30% độ mạnh tín hiệu 
            volume_multiplier = 1.3
            logger.info(f"Phát hiện khối lượng giao dịch tăng (x{current['volume_trend']:.2f}), tăng độ mạnh tín hiệu")
        
        # Tính độ mạnh trung bình trên thang điểm 10
        base_strength = (total_strength / max(1, total_weight)) * 3.33  # Chuyển đổi thang điểm
        
        # Áp dụng hệ số nhân khối lượng
        final_strength = min(10, base_strength * volume_multiplier)  # Giới hạn tối đa là 10
        
        # Tính độ tin cậy dựa trên số lượng và đa dạng tín hiệu
        # Số tín hiệu càng nhiều và đa dạng => độ tin cậy càng cao
        unique_signal_types = len(set([s.split()[0] for s in signals]))  # Đếm số loại tín hiệu khác nhau
        confidence = min(1.0, (0.4 * len(signals) + 0.6 * unique_signal_types) / 5)
        
        return final_strength, confidence
    
    def _is_false_signal(self, signals, df, current):
        """
        Kiểm tra các điều kiện để phát hiện tín hiệu giả
        
        Args:
            signals (list): Danh sách tín hiệu cần kiểm tra
            df (DataFrame): DataFrame chứa dữ liệu lịch sử
            current (Series): Dữ liệu hiện tại
            
        Returns:
            tuple: (is_false, reason) - tín hiệu giả hay không và lý do
        """
        # Nếu không có tín hiệu, không cần kiểm tra
        if not signals:
            return False, None
            
        # Kiểm tra khối lượng giao dịch quá thấp
        avg_volume = df['volume'].tail(60).mean()
        volume_ratio = current['volume'] / avg_volume
        if current['volume'] < avg_volume * 0.40:  # Khối lượng < 40% trung bình 60 nến gần nhất
            return True, f"Khối lượng giao dịch quá thấp ({current['volume']:.2f} < {avg_volume * 0.40:.2f}, {volume_ratio:.2%} của trung bình)"
            
        # Kiểm tra biến động giá quá nhỏ
        recent_candles = df.tail(3)
        price_range = (recent_candles['high'].max() - recent_candles['low'].min()) / current['close'] * 100
        if price_range < 0.1:  # Biến động < 0.1%
            return True, f"Biến động giá quá nhỏ ({price_range:.4f}% < 0.1%)"

        # Kiểm tra divergence (phân kỳ) giữa giá và các chỉ báo
        if current['rsi'] > 70 and current['macd'] < current['macd_signal']:
            return True, f"Phân kỳ âm RSI/MACD (RSI: {current['rsi']:.2f}, MACD: {current['macd']:.6f} < Signal: {current['macd_signal']:.6f})"
        if current['rsi'] < 30 and current['macd'] > current['macd_signal']:
            return True, f"Phân kỳ dương RSI/MACD (RSI: {current['rsi']:.2f}, MACD: {current['macd']:.6f} > Signal: {current['macd_signal']:.6f})"

        # Kiểm tra điều kiện thị trường hỗn loạn
        ma_diff_ratio = abs(current['ma_short'] - current['ma_long']) / current['ma_long']
        if ma_diff_ratio < 0.0005:
            # MA quá gần nhau, thị trường đi ngang
            return True, f"MA quá gần nhau, tín hiệu không rõ ràng (chênh lệch: {ma_diff_ratio:.6%})"
            
        # THÊM MỚI: Kiểm tra vùng hỗ trợ/kháng cự
        if 'near_support' in current and 'near_resistance' in current:
            # Tín hiệu MUA gần vùng kháng cự (có nguy cơ giá không vượt qua được)
            if "BUY" in signals[0] and current['near_resistance'] and current['resistance_distance'] < 0.005:
                return True, f"Tín hiệu MUA đang gần vùng kháng cự {current['nearest_resistance']:.6f} (khoảng cách: {current['resistance_distance']:.2%})"
                
            # Tín hiệu BÁN gần vùng hỗ trợ (có nguy cơ giá bật ngược lên)
            if "SELL" in signals[0] and current['near_support'] and current['support_distance'] < 0.005:
                return True, f"Tín hiệu BÁN đang gần vùng hỗ trợ {current['nearest_support']:.6f} (khoảng cách: {current['support_distance']:.2%})"
                
            # Tăng độ tin cậy cho tín hiệu MUA ở vùng hỗ trợ và BÁN ở vùng kháng cự 
            # => không coi là tín hiệu giả, ngược lại còn tốt
        
        # Kiểm tra thêm xem giá hiện tại có phá vỡ vùng hỗ trợ/kháng cự quan trọng không
        if hasattr(self, 'support_levels') and hasattr(self, 'resistance_levels'):
            # Lấy mức giá trước đó để kiểm tra sự phá vỡ
            previous_close = df['close'].iloc[-2]
            
            # Kiểm tra xem các vùng hỗ trợ/kháng cự quan trọng có vừa bị phá vỡ không
            from utils.technical_indicators import TechnicalIndicators as ti
            
            # Kiểm tra phá vỡ kháng cự
            _, nearest_resistance, _ = ti.is_near_level(previous_close, self.resistance_levels, 0.01)
            if nearest_resistance is not None and previous_close < nearest_resistance and current['close'] > nearest_resistance:
                # Vừa phá vỡ kháng cự - tín hiệu MUA có thể tốt hơn
                logger.info(f"Giá vừa phá vỡ vùng kháng cự {nearest_resistance:.6f}")
                
            # Kiểm tra phá vỡ hỗ trợ 
            _, nearest_support, _ = ti.is_near_level(previous_close, self.support_levels, 0.01)
            if nearest_support is not None and previous_close > nearest_support and current['close'] < nearest_support:
                # Vừa phá vỡ hỗ trợ - tín hiệu BÁN có thể tốt hơn
                logger.info(f"Giá vừa phá vỡ vùng hỗ trợ {nearest_support:.6f}")

        return False, None
    
    def get_signal(self):
        """Trả về tín hiệu giao dịch hiện tại"""
        return self.signal
