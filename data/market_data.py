from binance.client import Client
from utils.logger import logger
from utils.api_retry import api_retry
import pandas as pd
from collections import OrderedDict

class MarketData:
    def __init__(self, client, max_cache_size=20):
        self.client = client
        self.max_cache_size = max_cache_size
        # Sử dụng OrderedDict thay vì dict thông thường để giới hạn kích thước cache
        self.klines_cache = OrderedDict()
    
    def _limit_cache_size(self):
        """Giới hạn kích thước cache bằng cách loại bỏ các mục ít được sử dụng nhất"""
        while len(self.klines_cache) > self.max_cache_size:
            self.klines_cache.popitem(last=False)  # Loại bỏ item đầu tiên (cũ nhất)
    
    def get_current_price(self, symbol):
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Error getting price: {e}")
            return None
    
    @api_retry(retries=3)
    def get_historical_klines(self, symbol, interval, lookback):
        """Get historical klines/candlesticks"""
        try:
            # Tạo cache key
            cache_key = f"{symbol}_{interval}_{lookback}"
            
            # Kiểm tra cache
            if cache_key in self.klines_cache:
                # Nếu yêu cầu giống lần trước, trả về kết quả từ cache
                result = self.klines_cache[cache_key]
                logger.debug(f"Returning cached klines data for {symbol} {interval}")
                return result
                
            logger.debug(f"Fetching klines data for {symbol} {interval} {lookback}")
            
            # Xử lý định dạng tham số lookback đúng cách
            if isinstance(lookback, str) and "candles" in lookback:
                # Trường hợp định dạng "X candles"
                candles = int(lookback.split()[0])
                # Lấy nhiều hơn một chút để đảm bảo đủ dữ liệu
                limit = min(1000, candles + 10)  # Binance API giới hạn 1000 klines
                
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit
                )
                
                # Lưu vào cache
                self.klines_cache[cache_key] = klines
                self._limit_cache_size()
                
                return klines
            else:
                # Định dạng thời gian (ví dụ: "1 day ago UTC")
                lookback_clean = lookback.replace(" ago UTC", "")
                klines = self.client.get_historical_klines(
                    symbol, 
                    interval, 
                    f"{lookback_clean} ago UTC"
                )
                
                # Lưu vào cache
                self.klines_cache[cache_key] = klines
                self._limit_cache_size()
                
                return klines
        except Exception as e:
            logger.error(f"Error getting klines: {e}")
            return []
    
    def get_klines_as_dataframe(self, symbol, interval, lookback):
        """Get klines as pandas DataFrame"""
        try:
            klines = self.get_historical_klines(symbol, interval, lookback)
            if not klines:
                return None
                
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignored'
            ])
            
            # Chuyển đổi kiểu dữ liệu
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'quote_volume']
            df[numeric_columns] = df[numeric_columns].apply(pd.to_numeric)
            
            # Chuyển đổi timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            
            return df
        except Exception as e:
            logger.error(f"Error converting klines to dataframe: {e}")
            return None
            
    @api_retry(retries=2)
    def get_ticker(self, symbol):
        try:
            return self.client.get_ticker(symbol=symbol)
        except Exception as e:
            logger.error(f"Error getting ticker: {e}")
            return None

    @api_retry(retries=3)
    def get_24h_ticker(self, symbol):
        try:
            stats = self.client.get_ticker(symbol=symbol)
            return {
                'high': float(stats['highPrice']),
                'low': float(stats['lowPrice']),
                'volume': float(stats['volume']),
                'price_change': float(stats['priceChange']),
                'price_change_percent': float(stats['priceChangePercent'])
            }
        except Exception as e:
            logger.error(f"Error getting 24h stats: {e}")
            return None
