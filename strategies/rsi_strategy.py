from strategies.base_strategy import BaseStrategy
import pandas as pd
import numpy as np
from utils.logger import logger
from datetime import datetime

class RSIStrategy(BaseStrategy):
    def __init__(self, market_data, trade_executor, period=14, overbought=70, oversold=30):
        super().__init__(market_data, trade_executor)
        self.period = period
        self.overbought = overbought
        self.oversold = oversold
        self.signal = "HOLD"
        self.last_analysis = None
    
    def analyze(self, symbol, timeframe):
        """Analyze market data using RSI strategy"""
        try:
            # Get historical klines
            klines = self.market_data.get_historical_klines(
                symbol, timeframe, f"{self.period + 10} candles"
            )
            
            if not klines:
                logger.error("Failed to get klines data")
                return False
                
            # Process data
            df = pd.DataFrame(klines, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'close_time', 'quote_volume', 'trades', 'taker_buy_base', 'taker_buy_quote', 'ignored'])
            df['close'] = df['close'].astype(float)
            
            # Calculate RSI
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0)
            loss = -delta.where(delta < 0, 0)
            
            avg_gain = gain.rolling(window=self.period).mean()
            avg_loss = loss.rolling(window=self.period).mean()
            
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            
            # Get the last RSI value
            last_rsi = rsi.iloc[-1]
            
            # Generate signals
            if last_rsi <= self.oversold:
                self.signal = "BUY"
            elif last_rsi >= self.overbought:
                self.signal = "SELL"
            else:
                self.signal = "HOLD"
                
            # Tạo kết quả phân tích
            analysis_result = {
                'signal': self.signal,
                'rsi': last_rsi,
                'last_price': df['close'].iloc[-1],
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                # Thêm các trường giống như MovingAverageStrategy để giữ tương thích
                'short_ma': 0,  # Placeholder
                'long_ma': 0    # Placeholder
            }
            
            # Lưu kết quả phân tích
            self.last_analysis = analysis_result
            return analysis_result
                
        except Exception as e:
            logger.error(f"Error in RSIStrategy.analyze: {e}")
            return False
    
    def get_signal(self):
        return self.signal
