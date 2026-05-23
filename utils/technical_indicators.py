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

