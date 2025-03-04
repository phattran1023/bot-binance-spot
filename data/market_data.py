from binance.client import Client
from utils.logger import logger

class MarketData:
    def __init__(self, client):
        self.client = client
    
    def get_current_price(self, symbol):
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Error getting price: {e}")
            return None
    
    def get_historical_klines(self, symbol, interval, lookback):
        try:
            # Xử lý định dạng tham số lookback đúng cách
            if isinstance(lookback, str) and "candles" in lookback:
                # Trường hợp định dạng "X candles"
                candles = int(lookback.split()[0])
                # Lấy nhiều hơn một chút để đảm bảo đủ dữ liệu
                limit = candles + 10
                klines = self.client.get_klines(
                    symbol=symbol,
                    interval=interval,
                    limit=limit
                )
                return klines
            else:
                # Định dạng thời gian (ví dụ: "1 day ago UTC")
                lookback = lookback.replace(" ago UTC", "")
                klines = self.client.get_historical_klines(
                    symbol, 
                    interval, 
                    f"{lookback} ago UTC"
                )
                return klines
        except Exception as e:
            logger.error(f"Error getting klines: {e}")
            return None
            
    def get_24h_stats(self, symbol):
        """Get 24 hour price statistics"""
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
