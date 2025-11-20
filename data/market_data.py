from binance.client import Client
from utils.logger import logger
from utils.api_retry import api_retry
import pandas as pd
from collections import OrderedDict
import time

class MarketData:
    def __init__(self, client, max_cache_size=20, cache_ttl=60):
        self.client = client
        self.max_cache_size = max_cache_size
        self.cache_ttl = cache_ttl  # Time to live in seconds (default 60s)
        # Sử dụng OrderedDict thay vì dict thông thường để giới hạn kích thước cache
        # Value format: (data, timestamp)
        self.klines_cache = OrderedDict()
    
    def _limit_cache_size(self):
        """Giới hạn kích thước cache bằng cách loại bỏ các mục ít được sử dụng nhất"""
        while len(self.klines_cache) > self.max_cache_size:
            self.klines_cache.popitem(last=False)  # Loại bỏ item đầu tiên (cũ nhất)
            
    def _is_cache_valid(self, timestamp):
        """Kiểm tra xem cache có còn hạn sử dụng không"""
        return (time.time() - timestamp) < self.cache_ttl
    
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
                data, timestamp = self.klines_cache[cache_key]
                if self._is_cache_valid(timestamp):
                    # Nếu yêu cầu giống lần trước và còn hạn, trả về kết quả từ cache
                    logger.debug(f"Returning cached klines data for {symbol} {interval}")
                    return data
                else:
                    # Cache hết hạn, xóa đi
                    logger.debug(f"Cache expired for {symbol} {interval}")
                    del self.klines_cache[cache_key]
                
            logger.debug(f"Fetching klines data for {symbol} {interval} {lookback}")
            
            klines = []
            
            # Xử lý định dạng tham số lookback đúng cách
            if isinstance(lookback, int):
                # Trường hợp là số nguyên, trực tiếp sử dụng làm limit
                limit = min(1000, lookback)  # Binance API giới hạn 1000 klines
                
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit
                )
                
            elif isinstance(lookback, str) and "candles" in lookback:
                # Trường hợp định dạng "X candles"
                candles = int(lookback.split()[0])
                # Lấy nhiều hơn một chút để đảm bảo đủ dữ liệu
                limit = min(1000, candles + 10)  # Binance API giới hạn 1000 klines
                
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit
                )
                
            elif isinstance(lookback, str):
                # Định dạng thời gian (ví dụ: "1 day ago UTC")
                if " ago UTC" in lookback:
                    lookback_clean = lookback.replace(" ago UTC", "")
                    time_str = f"{lookback_clean} ago UTC"
                else:
                    # Nếu không có định dạng rõ ràng, giả sử là thời gian như "1 day"
                    time_str = f"{lookback} ago UTC"
                
                klines = self.client.get_historical_klines(
                    symbol, 
                    interval, 
                    time_str
                )
                
            else:
                # Xử lý trường hợp không rõ ràng - có thể là float hoặc kiểu khác
                # Chuyển đổi thành chuỗi để xử lý an toàn
                logger.warning(f"Kiểu dữ liệu không rõ ràng cho lookback: {type(lookback)}, đang chuyển đổi thành số nguyên")
                try:
                    limit = min(1000, int(lookback))  # Binance API giới hạn 1000 klines
                    
                    klines = self.client.get_klines(
                        symbol=symbol,
                        interval=interval,
                        limit=limit
                    )
                except (ValueError, TypeError):
                    logger.error(f"Không thể chuyển đổi lookback thành số nguyên: {lookback}")
                    return []
            
            # Lưu vào cache với timestamp hiện tại
            if klines:
                self.klines_cache[cache_key] = (klines, time.time())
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
