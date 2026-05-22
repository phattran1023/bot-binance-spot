import pandas as pd
import numpy as np

class TechnicalIndicators:
    """
    Lớp cung cấp các chỉ báo kỹ thuật thay thế cho TA-Lib
    sử dụng pandas và numpy thuần túy
    """
    
    @staticmethod
    def SMA(values, period):
        """
        Simple Moving Average (SMA)
        """
        return pd.Series(values).rolling(window=period).mean().values
    
    @staticmethod
    def EMA(values, period):
        """
        Exponential Moving Average (EMA)
        """
        return pd.Series(values).ewm(span=period, adjust=False).mean().values
    
    @staticmethod
    def RSI(values, period=14):
        """
        Relative Strength Index (RSI)
        """
        # Tính toán thay đổi giá
        deltas = np.diff(values)
        # Thêm một giá trị 0 vào đầu để giữ nguyên độ dài mảng
        deltas = np.insert(deltas, 0, 0)
        
        # Phân tách giá trị dương và âm
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        # Tính trung bình động của gains và losses
        avg_gain = pd.Series(gains).rolling(window=period).mean().values
        avg_loss = pd.Series(losses).rolling(window=period).mean().values
        
        # Tránh chia cho 0
        avg_loss = np.where(avg_loss == 0, 0.001, avg_loss)
        
        # Tính RS và RSI
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def MACD(values, fast_period=12, slow_period=26, signal_period=9):
        """
        Moving Average Convergence Divergence (MACD)
        """
        # Tính EMA nhanh và chậm
        ema_fast = pd.Series(values).ewm(span=fast_period, adjust=False).mean()
        ema_slow = pd.Series(values).ewm(span=slow_period, adjust=False).mean()
        
        # MACD Line = EMA nhanh - EMA chậm
        macd_line = ema_fast - ema_slow
        
        # Signal Line = EMA của MACD Line
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        
        # Histogram = MACD Line - Signal Line
        histogram = macd_line - signal_line
        
        return macd_line.values, signal_line.values, histogram.values
    
    @staticmethod
    def BBANDS(values, period=20, std_dev=2.0):
        """
        Bollinger Bands
        """
        # Tính SMA cho middle band
        middle = pd.Series(values).rolling(window=period).mean()
        
        # Tính độ lệch chuẩn
        std = pd.Series(values).rolling(window=period).std()
        
        # Tính upper và lower bands
        upper = middle + std_dev * std
        lower = middle - std_dev * std
        
        return upper.values, middle.values, lower.values
    
    @staticmethod
    def STOCH(high_values, low_values, close_values, k_period=14, d_period=3, slowing=3):
        """
        Stochastic Oscillator
        """
        # Tạo DataFrame để tính toán dễ dàng hơn
        df = pd.DataFrame({
            'high': high_values,
            'low': low_values,
            'close': close_values
        })
        
        # Tính %K
        # Công thức: %K = (Giá đóng cửa hiện tại - Giá thấp nhất trong k_period) / 
        #            (Giá cao nhất trong k_period - Giá thấp nhất trong k_period) * 100
        lowest_low = df['low'].rolling(window=k_period).min()
        highest_high = df['high'].rolling(window=k_period).max()
        
        # Tránh chia cho 0
        denominator = highest_high - lowest_low
        denominator = np.where(denominator == 0, 0.001, denominator)
        
        k = 100 * ((df['close'] - lowest_low) / denominator)
        
        # Tính %D (SMA của %K với độ trễ d_period)
        d = k.rolling(window=d_period).mean()
        
        return k.values, d.values
    
    @staticmethod
    def ADX(high_values, low_values, close_values, period=14):
        """
        Average Directional Index (ADX)
        """
        # Tạo DataFrame để tính toán
        df = pd.DataFrame({
            'high': high_values,
            'low': low_values,
            'close': close_values
        })
        
        # Tính +DM và -DM
        df['high_shift'] = df['high'].shift(1)
        df['low_shift'] = df['low'].shift(1)
        
        df['up_move'] = df['high'] - df['high_shift']
        df['down_move'] = df['low_shift'] - df['low']
        
        df['+DM'] = np.where((df['up_move'] > df['down_move']) & (df['up_move'] > 0), df['up_move'], 0)
        df['-DM'] = np.where((df['down_move'] > df['up_move']) & (df['down_move'] > 0), df['down_move'], 0)
        
        # Tính True Range (TR)
        df['tr1'] = df['high'] - df['low']
        df['tr2'] = abs(df['high'] - df['close'].shift(1))
        df['tr3'] = abs(df['low'] - df['close'].shift(1))
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        
        # Tính +DI và -DI sử dụng Wilder's smoothing
        df['smoothed_tr'] = df['tr'].rolling(window=period).sum()
        df['smoothed_+DM'] = df['+DM'].rolling(window=period).sum()
        df['smoothed_-DM'] = df['-DM'].rolling(window=period).sum()
        
        # Tránh chia cho 0
        df['smoothed_tr'] = np.where(df['smoothed_tr'] == 0, 0.001, df['smoothed_tr'])
        
        df['+DI'] = 100 * df['smoothed_+DM'] / df['smoothed_tr']
        df['-DI'] = 100 * df['smoothed_-DM'] / df['smoothed_tr']
        
        # Tính DX
        df['DI_diff'] = abs(df['+DI'] - df['-DI'])
        df['DI_sum'] = df['+DI'] + df['-DI']
        
        # Tránh chia cho 0
        df['DI_sum'] = np.where(df['DI_sum'] == 0, 0.001, df['DI_sum'])
        
        df['DX'] = 100 * df['DI_diff'] / df['DI_sum']
        
        # Tính ADX (SMA của DX)
        df['ADX'] = df['DX'].rolling(window=period).mean()
        
        return df['ADX'].values, df['+DI'].values, df['-DI'].values
    
    @staticmethod
    def HAMMER(open_values, high_values, low_values, close_values):
        """
        Hammer candlestick pattern
        Returns 1 if pattern is found, 0 otherwise
        """
        result = np.zeros(len(close_values))
        for i in range(len(close_values)):
            # Bỏ qua giá trị đầu tiên
            if i == 0:
                continue
                
            body_size = abs(open_values[i] - close_values[i])
            range_size = high_values[i] - low_values[i]
            
            # Tránh chia cho 0
            if range_size == 0:
                continue
                
            body_ratio = body_size / range_size
            
            # Định nghĩa Hammer: thân nhỏ, bóng dưới dài, bóng trên ngắn
            if body_ratio < 0.3:  # Thân nhỏ
                if open_values[i] > close_values[i]:  # Nến đỏ
                    upper_shadow = high_values[i] - open_values[i]
                    lower_shadow = close_values[i] - low_values[i]
                else:  # Nến xanh
                    upper_shadow = high_values[i] - close_values[i]
                    lower_shadow = open_values[i] - low_values[i]
                    
                if upper_shadow < 0.1 * range_size and lower_shadow > 0.6 * range_size:
                    # Tìm thấy mẫu Hammer
                    result[i] = 1
        
        return result
    
    @staticmethod
    def CDLENGULFING(open_values, high_values, low_values, close_values):
        """
        Engulfing candlestick pattern
        Returns 100 for bullish engulfing, -100 for bearish engulfing, 0 for no pattern
        """
        result = np.zeros(len(close_values))
        for i in range(1, len(close_values)):
            # Bỏ qua nếu không đủ dữ liệu
            if i == 0:
                continue
                
            # Bullish Engulfing
            if (open_values[i-1] > close_values[i-1] and  # Nến trước đỏ
                close_values[i] > open_values[i] and      # Nến hiện tại xanh
                open_values[i] <= close_values[i-1] and   # Thân nến hiện tại bao phủ
                close_values[i] >= open_values[i-1]):     # thân nến trước
                result[i] = 100
            
            # Bearish Engulfing
            elif (open_values[i-1] < close_values[i-1] and  # Nến trước xanh
                close_values[i] < open_values[i] and      # Nến hiện tại đỏ
                open_values[i] >= close_values[i-1] and   # Thân nến hiện tại bao phủ
                close_values[i] <= open_values[i-1]):     # thân nến trước
                result[i] = -100
        
        return result
    
    @staticmethod
    def CDLMORNINGSTAR(open_values, high_values, low_values, close_values):
        """
        Morning Star candlestick pattern (đơn giản hóa)
        Returns 100 if pattern is found, 0 otherwise
        """
        result = np.zeros(len(close_values))
        for i in range(2, len(close_values)):
            # Cần ít nhất 3 nến
            if i < 2:
                continue
                
            # Nến 1: Nến đỏ lớn
            is_first_bearish = open_values[i-2] > close_values[i-2]
            first_body_size = abs(open_values[i-2] - close_values[i-2])
            first_range_size = high_values[i-2] - low_values[i-2]
            is_first_large = first_body_size > 0.6 * first_range_size
            
            # Nến 2: Nến nhỏ (đỏ hoặc xanh)
            second_body_size = abs(open_values[i-1] - close_values[i-1])
            second_range_size = high_values[i-1] - low_values[i-1]
            is_second_small = second_body_size < 0.3 * second_range_size
            is_gap_down = max(open_values[i-1], close_values[i-1]) < close_values[i-2]
            
            # Nến 3: Nến xanh lớn
            is_third_bullish = close_values[i] > open_values[i]
            third_body_size = abs(open_values[i] - close_values[i])
            third_range_size = high_values[i] - low_values[i]
            is_third_large = third_body_size > 0.6 * third_range_size
            is_close_above_first = close_values[i] > (open_values[i-2] + close_values[i-2])/2
            
            # Xác định mẫu Morning Star
            if (is_first_bearish and is_first_large and 
                is_second_small and is_gap_down and
                is_third_bullish and is_third_large and is_close_above_first):
                result[i] = 100
        
        return result
    
    @staticmethod
    def CDLSHOOTINGSTAR(open_values, high_values, low_values, close_values):
        """
        Shooting Star candlestick pattern
        Returns -100 if pattern is found, 0 otherwise
        """
        result = np.zeros(len(close_values))
        for i in range(len(close_values)):
            # Bỏ qua giá trị đầu tiên
            if i == 0:
                continue
                
            body_size = abs(open_values[i] - close_values[i])
            range_size = high_values[i] - low_values[i]
            
            # Tránh chia cho 0
            if range_size == 0:
                continue
                
            body_ratio = body_size / range_size
            
            # Định nghĩa Shooting Star: thân nhỏ, bóng trên dài, bóng dưới ngắn hoặc không có
            if body_ratio < 0.3:  # Thân nhỏ
                if open_values[i] > close_values[i]:  # Nến đỏ
                    upper_shadow = high_values[i] - open_values[i]
                    lower_shadow = close_values[i] - low_values[i]
                else:  # Nến xanh
                    upper_shadow = high_values[i] - close_values[i]
                    lower_shadow = open_values[i] - low_values[i]
                    
                if upper_shadow > 0.6 * range_size and lower_shadow < 0.1 * range_size:
                    # Tìm thấy mẫu Shooting Star
                    result[i] = -100
        
        return result
    
    @staticmethod
    def CDLEVENINGSTAR(open_values, high_values, low_values, close_values):
        """
        Evening Star candlestick pattern (đơn giản hóa)
        Returns -100 if pattern is found, 0 otherwise
        """
        result = np.zeros(len(close_values))
        for i in range(2, len(close_values)):
            # Cần ít nhất 3 nến
            if i < 2:
                continue
                
            # Nến 1: Nến xanh lớn
            is_first_bullish = close_values[i-2] > open_values[i-2]
            first_body_size = abs(open_values[i-2] - close_values[i-2])
            first_range_size = high_values[i-2] - low_values[i-2]
            is_first_large = first_body_size > 0.6 * first_range_size
            
            # Nến 2: Nến nhỏ (đỏ hoặc xanh)
            second_body_size = abs(open_values[i-1] - close_values[i-1])
            second_range_size = high_values[i-1] - low_values[i-1]
            is_second_small = second_body_size < 0.3 * second_range_size
            is_gap_up = min(open_values[i-1], close_values[i-1]) > close_values[i-2]
            
            # Nến 3: Nến đỏ lớn
            is_third_bearish = close_values[i] < open_values[i]
            third_body_size = abs(open_values[i] - close_values[i])
            third_range_size = high_values[i] - low_values[i]
            is_third_large = third_body_size > 0.6 * third_range_size
            is_close_below_first = close_values[i] < (open_values[i-2] + close_values[i-2])/2
            
            # Xác định mẫu Evening Star
            if (is_first_bullish and is_first_large and 
                is_second_small and is_gap_up and
                is_third_bearish and is_third_large and is_close_below_first):
                result[i] = -100
        
        return result
    
    @staticmethod
    def find_support_resistance(prices, window=20, price_threshold=0.005, touch_count=2):
        """
        Tìm các vùng hỗ trợ/kháng cự dựa trên lịch sử giá
        
        Args:
            prices (numpy.ndarray): Mảng giá đóng cửa
            window (int): Kích thước cửa sổ để xác định đỉnh và đáy cục bộ
            price_threshold (float): Ngưỡng tính tương đối (%) để nhóm các mức giá gần nhau
            touch_count (int): Số lần giá đã chạm vùng để coi là có ý nghĩa
            
        Returns:
            tuple: (support_levels, resistance_levels) - danh sách các vùng hỗ trợ và kháng cự
        """
        # Chuyển đổi thành mảng numpy nếu chưa phải
        if not isinstance(prices, np.ndarray):
            prices = np.array(prices)
            
        # Khởi tạo danh sách chứa đỉnh và đáy
        resistance_levels = []
        support_levels = []
        
        # Tìm đỉnh và đáy cục bộ
        for i in range(window, len(prices) - window):
            # Điểm cao nhất trong cửa sổ
            if all(prices[i] > prices[i-j] for j in range(1, window+1)) and all(prices[i] > prices[i+j] for j in range(1, window+1)):
                resistance_levels.append(prices[i])
                
            # Điểm thấp nhất trong cửa sổ
            if all(prices[i] < prices[i-j] for j in range(1, window+1)) and all(prices[i] < prices[i+j] for j in range(1, window+1)):
                support_levels.append(prices[i])
                
        # Thêm các mức giá cao nhất và thấp nhất
        if len(prices) > 0:
            resistance_levels.append(np.max(prices))
            support_levels.append(np.min(prices))
            
        # Nhóm các mức giá gần nhau
        clustered_resistance = TechnicalIndicators._cluster_levels(resistance_levels, price_threshold)
        clustered_support = TechnicalIndicators._cluster_levels(support_levels, price_threshold)
        
        # Lọc theo số lần giá đã chạm vào vùng
        validated_resistance = TechnicalIndicators._validate_levels(prices, clustered_resistance, price_threshold, touch_count)
        validated_support = TechnicalIndicators._validate_levels(prices, clustered_support, price_threshold, touch_count)
        
        return validated_support, validated_resistance
    
    @staticmethod
    def _cluster_levels(levels, threshold):
        """Nhóm các mức giá gần nhau thành một vùng"""
        if not levels:
            return []
            
        # Sắp xếp các mức
        levels = sorted(levels)
        
        # Khởi tạo các nhóm
        clusters = []
        current_cluster = [levels[0]]
        
        # Nhóm các mức gần nhau
        for i in range(1, len(levels)):
            # Nếu mức hiện tại đủ gần với trung bình nhóm hiện tại
            avg_cluster = sum(current_cluster) / len(current_cluster)
            if (levels[i] - avg_cluster) / avg_cluster < threshold:
                current_cluster.append(levels[i])
            else:
                # Thêm trung bình của nhóm vào kết quả và bắt đầu nhóm mới
                clusters.append(sum(current_cluster) / len(current_cluster))
                current_cluster = [levels[i]]
                
        # Thêm nhóm cuối cùng
        if current_cluster:
            clusters.append(sum(current_cluster) / len(current_cluster))
            
        return clusters
    
    @staticmethod
    def _validate_levels(prices, levels, threshold, min_touches):
        """Xác nhận các vùng giá thực sự quan trọng dựa trên số lần giá chạm vào vùng"""
        validated = []
        
        for level in levels:
            # Đếm số lần giá chạm vào vùng này
            touches = 0
            for price in prices:
                # Nếu giá nằm trong vùng threshold của level
                if abs(price - level) / level < threshold:
                    touches += 1
                    
            # Nếu đủ số lần chạm, thêm vào danh sách được xác nhận
            if touches >= min_touches:
                validated.append(level)
                
        return validated
    
    @staticmethod
    def is_near_level(price, levels, threshold=0.01):
        """
        Kiểm tra xem giá có gần với một mức hỗ trợ/kháng cự nào không
        
        Args:
            price (float): Giá hiện tại
            levels (list): Danh sách các mức giá hỗ trợ/kháng cự
            threshold (float): Ngưỡng tính tương đối (%) để coi là gần
            
        Returns:
            tuple: (is_near, nearest_level, distance_percent) - có gần, mức gần nhất, khoảng cách (%)
        """
        if not levels:
            return False, None, float('inf')
            
        # Tìm mức gần nhất và khoảng cách
        nearest_level = min(levels, key=lambda x: abs(price - x))
        distance = abs(price - nearest_level)
        distance_percent = distance / nearest_level
        
        # Kiểm tra xem có nằm trong ngưỡng không
        is_near = distance_percent < threshold

        return is_near, nearest_level, distance_percent

    @staticmethod
    def VWAP(high, low, close, volume):
        """
        Volume Weighted Average Price (VWAP)

        Args:
            high (np.array): Gia cao
            low (np.array): Gia thap
            close (np.array): Gia dong cua
            volume (np.array): Khoi luong

        Returns:
            np.array: VWAP
        """
        typical_price = (high + low + close) / 3.0
        cum_vp = np.cumsum(typical_price * volume)
        cum_vol = np.cumsum(volume)
        cum_vol = np.where(cum_vol == 0, 1, cum_vol)
        return cum_vp / cum_vol

    @staticmethod
    def OBV(close, volume):
        """
        On-Balance Volume (OBV)

        Args:
            close (np.array): Gia dong cua
            volume (np.array): Khoi luong

        Returns:
            np.array: OBV
        """
        obv = np.zeros(len(close))
        obv[0] = volume[0]
        for i in range(1, len(close)):
            if close[i] > close[i-1]:
                obv[i] = obv[i-1] + volume[i]
            elif close[i] < close[i-1]:
                obv[i] = obv[i-1] - volume[i]
            else:
                obv[i] = obv[i-1]
        return obv
