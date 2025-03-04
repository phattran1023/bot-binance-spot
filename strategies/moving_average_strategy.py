from strategies.base_strategy import BaseStrategy
import pandas as pd
import numpy as np
from utils.logger import logger
from datetime import datetime

class MovingAverageStrategy(BaseStrategy):
    def __init__(self, market_data, trade_executor, short_window=20, long_window=50):
        super().__init__(market_data, trade_executor)
        self.short_window = short_window
        self.long_window = long_window
        self.signal = "HOLD"
        self.last_crossover = None
        self.last_analysis = None  # Lưu kết quả phân tích gần nhất
    
    def analyze(self, symbol, timeframe):
        """Analyze market data using Moving Average Crossover strategy"""
        try:
            # Get historical klines
            klines = self.market_data.get_historical_klines(
                symbol, timeframe, f"{self.long_window + 10} candles"
            )
            
            if not klines:
                logger.error("Failed to get klines data")
                return False
                
            # Process data
            df = pd.DataFrame(klines, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote', 'ignored'])
            df['close'] = df['close'].astype(float)
            
            # Calculate indicators
            df['short_ma'] = df['close'].rolling(window=self.short_window).mean()
            df['long_ma'] = df['close'].rolling(window=self.long_window).mean()
            
            # Calculate crossover
            df['signal'] = 0
            df.loc[df['short_ma'] > df['long_ma'], 'signal'] = 1
            df.loc[df['short_ma'] < df['long_ma'], 'signal'] = -1
            df['position_change'] = df['signal'].diff()
            
            # Get last signal
            last_row = df.iloc[-1]
            
            # Check for crossover
            if last_row['position_change'] == 2:  # Crossover from below to above
                self.signal = "BUY"
                self.last_crossover = "BULLISH"
            elif last_row['position_change'] == -2:  # Crossover from above to below
                self.signal = "SELL"
                self.last_crossover = "BEARISH"
            else:
                self.signal = "HOLD"
                
            # Tạo kết quả phân tích
            analysis_result = {
                'signal': self.signal,
                'short_ma': last_row['short_ma'],
                'long_ma': last_row['long_ma'],
                'last_price': last_row['close'],
                'crossover': self.last_crossover,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Lưu kết quả phân tích
            self.last_analysis = analysis_result
            return analysis_result
                
        except Exception as e:
            logger.error(f"Error in MovingAverageStrategy.analyze: {e}")
            return False
    
    def get_signal(self):
        return self.signal
