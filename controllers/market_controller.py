from binance.client import Client
from config.settings import Config
from data.market_data import MarketData
from utils.logger import logger
from threading import Lock

class MarketController:
    def __init__(self, client):
        self.client = client
        self.lock = Lock()
        self.current_price = 0
        self.market_data_dict = {}
        self.market_data_obj = MarketData(client)
        # Thêm dữ liệu cho tín hiệu mua bán
        self.signal_points = {'buys': [], 'sells': [], 'timestamps': []}
    
    def update_market_data(self):
        """Cập nhật dữ liệu thị trường 24h"""
        try:
            if not self.client:
                return
            
            ticker_24h = self.client.get_ticker(symbol=Config.TRADING_SYMBOL)
            if ticker_24h:
                with self.lock:
                    old_price = self.market_data_dict.get('price', 0)
                    new_price = float(ticker_24h['lastPrice']) if 'lastPrice' in ticker_24h else 0
                    
                    # Cập nhật dữ liệu
                    self.market_data_dict.update({
                        'symbol': Config.TRADING_SYMBOL,
                        'price': new_price,
                        'high': float(ticker_24h['highPrice']),
                        'low': float(ticker_24h['lowPrice']),
                        'volume': float(ticker_24h['volume']),
                        'price_change': float(ticker_24h['priceChange']),
                        'price_change_percent': float(ticker_24h['priceChangePercent'])
                    })
                    self.current_price = new_price
                    
                    # Log biến động giá lớn
                    if old_price > 0 and new_price > 0:
                        percent_change = abs((new_price - old_price) / old_price * 100)
                        if percent_change > 1.0:  # Biến động trên 1%
                            direction = "TĂNG" if new_price > old_price else "GIẢM"
                            logger.important(f"⚠️ Giá {Config.TRADING_SYMBOL} {direction} {percent_change:.2f}% từ {old_price} lên {new_price}")
        except Exception as e:
            logger.error(f"Lỗi cập nhật dữ liệu thị trường: {e}")
    
    def update_from_kline(self, symbol, close, high, low, volume):
        """Cập nhật thông tin thị trường từ kline websocket"""
        with self.lock:
            self.current_price = close
            self.market_data_dict = {
                'symbol': symbol,
                'price': close,
                'high': high,
                'low': low,
                'volume': volume
            }
            
            # Phân tích dữ liệu và lưu kết quả
            try:
                # Lấy dữ liệu để phân tích
                chart_data = self.get_chart_data("1m", 50)
                if not chart_data or len(chart_data.get('prices', [])) < 20:
                    return
                    
                # Trích xuất dữ liệu cần thiết để phân tích
                prices = chart_data.get('prices', [])
                short_mas = chart_data.get('short_mas', [])
                long_mas = chart_data.get('long_mas', [])
                
                # Kiểm tra đủ dữ liệu
                if not prices or not short_mas or not long_mas:
                    return
                    
                # Phân tích xu hướng đơn giản
                last_short_ma = short_mas[-1] if short_mas else 0
                last_long_ma = long_mas[-1] if long_mas else 0
                current_price = prices[-1] if prices else 0
                
                # Xác định tín hiệu
                signal = "NEUTRAL"
                if last_short_ma > last_long_ma:
                    if last_short_ma > last_short_ma * 1.001:  # Tín hiệu mạnh
                        signal = "BUY"
                elif last_short_ma < last_long_ma:
                    if last_short_ma < last_short_ma * 0.999:  # Tín hiệu mạnh
                        signal = "SELL"
                
                # Xác định xu hướng
                trend = "SIDEWAY"
                if last_short_ma > last_long_ma:
                    trend = "UPTREND"
                elif last_short_ma < last_long_ma:
                    trend = "DOWNTREND"
                
                # Tính RSI đơn giản (giả lập)
                rsi_value = 50  # Giá trị mặc định cho RSI
                
                # Tạo dict chứa kết quả phân tích
                analysis_result = {
                    'signal': signal,
                    'trend': trend,
                    'short_ma': last_short_ma,
                    'long_ma': last_long_ma,
                    'rsi': rsi_value,
                    'signal_strength': abs((last_short_ma - last_long_ma) / last_long_ma) * 100 if last_long_ma else 0
                }
                
                # Lưu kết quả phân tích
                self.set_analysis_result(analysis_result)
                
            except Exception as e:
                logger.error(f"Lỗi khi phân tích dữ liệu: {e}")
    
    def get_market_data(self):
        """Lấy dữ liệu thị trường"""
        with self.lock:
            return self.market_data_dict.copy()
    
    def get_current_price(self):
        """Lấy giá hiện tại"""
        with self.lock:
            return self.current_price
    
    def get_chart_data(self, timeframe="1m", candle_count=100, include_ohlc=False):
        """Lấy dữ liệu biểu đồ"""
        try:
            # Chuyển candle_count thành string để truyền vào hàm get_historical_klines
            klines = self.market_data_obj.get_historical_klines(
                Config.TRADING_SYMBOL, timeframe, f"{candle_count} candles"
            )
            
            if not klines or len(klines) == 0:
                return {
                    'timestamps': [],
                    'prices': [],
                    'short_mas': [],
                    'long_mas': [],
                    'ohlc_data': []
                }
                
            # Xử lý dữ liệu klines thành định dạng cho biểu đồ
            timestamps = []
            prices = []
            ohlc_data = []
            
            for kline in klines:
                try:
                    # Lấy thời gian và giá từ klines - giữ nguyên độ chính xác
                    timestamp = int(kline[0])  # Thời gian mở nến
                    open_price = float(kline[1])  # Giá mở
                    high_price = float(kline[2])  # Giá cao
                    low_price = float(kline[3])   # Giá thấp
                    close_price = float(kline[4])  # Giá đóng
                    
                    # Format thời gian theo định dạng giờ:phút
                    from datetime import datetime
                    time_str = datetime.fromtimestamp(timestamp / 1000).strftime('%H:%M')
                    
                    timestamps.append(time_str)
                    prices.append(close_price)  # Giữ nguyên độ chính xác
                    
                    if include_ohlc:
                        # Lưu trữ giá trị đầy đủ không làm tròn
                        ohlc_data.append((open_price, high_price, low_price, close_price))
                except (IndexError, ValueError):
                    continue
            
            # Tính MA - sử dụng giá trị không làm tròn
            short_mas = []
            long_mas = []
            
            if len(prices) >= Config.SHORT_MA_PERIOD:
                for i in range(Config.SHORT_MA_PERIOD - 1, len(prices)):
                    short_ma = sum(prices[i - Config.SHORT_MA_PERIOD + 1:i + 1]) / Config.SHORT_MA_PERIOD
                    short_mas.append(short_ma)  # Không làm tròn
            
            if len(prices) >= Config.LONG_MA_PERIOD:
                for i in range(Config.LONG_MA_PERIOD - 1, len(prices)):
                    long_ma = sum(prices[i - Config.LONG_MA_PERIOD + 1:i + 1]) / Config.LONG_MA_PERIOD
                    long_mas.append(long_ma)  # Không làm tròn
            
            result = {
                'timestamps': timestamps,
                'prices': prices,
                'short_mas': short_mas,
                'long_mas': long_mas
            }
            
            if include_ohlc:
                result['ohlc_data'] = ohlc_data
                
            return result
        except Exception as e:
            logger.error(f"Lỗi lấy dữ liệu biểu đồ: {e}")
            return {
                'timestamps': [],
                'prices': [],
                'short_mas': [],
                'long_mas': [],
                'ohlc_data': []
            }

    def get_analysis_data(self):
        """Lấy dữ liệu phân tích hiện tại"""
        return self.analysis_result if hasattr(self, 'analysis_result') else None

    def set_analysis_result(self, analysis):
        """Cập nhật kết quả phân tích"""
        self.analysis_result = analysis

    def register_buy_signal(self, timestamp, price):
        """Đăng ký một tín hiệu mua"""
        with self.lock:
            # Giới hạn số lượng tín hiệu lưu trữ
            if len(self.signal_points['timestamps']) > 500:
                self.signal_points['timestamps'] = self.signal_points['timestamps'][-500:]
                self.signal_points['buys'] = self.signal_points['buys'][-500:]
                self.signal_points['sells'] = self.signal_points['sells'][-500:]
            
            # Thêm tín hiệu mới
            self.signal_points['timestamps'].append(timestamp)
            self.signal_points['buys'].append(price)
            self.signal_points['sells'].append(0)  # Không có tín hiệu bán
    
    def register_sell_signal(self, timestamp, price):
        """Đăng ký một tín hiệu bán"""
        with self.lock:
            # Giới hạn số lượng tín hiệu lưu trữ
            if len(self.signal_points['timestamps']) > 500:
                self.signal_points['timestamps'] = self.signal_points['timestamps'][-500:]
                self.signal_points['buys'] = self.signal_points['buys'][-500:]
                self.signal_points['sells'] = self.signal_points['sells'][-500:]
            
            # Thêm tín hiệu mới
            self.signal_points['timestamps'].append(timestamp)
            self.signal_points['buys'].append(0)  # Không có tín hiệu mua
            self.signal_points['sells'].append(price)

    def get_signal_data(self, timeframe="1m", candle_count=100):
        """Lấy dữ liệu tín hiệu cho biểu đồ"""
        try:
            chart_data = self.get_chart_data(timeframe, candle_count)
            if not chart_data:
                return None
                
            timestamps = chart_data['timestamps']
            prices = chart_data['prices']
            
            # Tạo mảng cho tín hiệu mua/bán ban đầu với giá trị 0
            buys = [0] * len(prices)
            sells = [0] * len(prices)
            
            # Xử lý dữ liệu tín hiệu đã lưu trữ
            with self.lock:
                for i, ts in enumerate(timestamps):
                    # Tìm tín hiệu tương ứng với thời gian
                    for j, signal_ts in enumerate(self.signal_points['timestamps']):
                        if signal_ts == ts:
                            if self.signal_points['buys'][j] > 0:
                                buys[i] = prices[i]  # Gán giá tại điểm đó
                            if self.signal_points['sells'][j] > 0:
                                sells[i] = prices[i]  # Gán giá tại điểm đó
            
            return {
                'timestamps': timestamps,
                'buys': buys,
                'sells': sells
            }
        except Exception as e:
            logger.error(f"Lỗi lấy dữ liệu tín hiệu: {e}")
            return None

    def detect_high_volatility(self, symbol, timeframe='1h'):
        """Phát hiện biến động cao bất thường"""
        try:
            # Lấy dữ liệu 24 giờ qua
            klines = self.market_data_obj.get_historical_klines(
                symbol, timeframe, "24 hours ago UTC"
            )
            
            if not klines:
                return False
            
            # Tính toán biến động trung bình
            price_changes = []
            for i in range(1, len(klines)):
                prev_close = float(klines[i-1][4])
                curr_close = float(klines[i][4])
                price_change = abs((curr_close - prev_close) / prev_close)
                price_changes.append(price_change)
            
            avg_volatility = sum(price_changes) / len(price_changes)
            
            # So sánh với ngưỡng (ví dụ: 3x bình thường)
            threshold = avg_volatility * 3
            current_volatility = price_changes[-1]
            
            if current_volatility > threshold:
                logger.warning(f"High volatility detected: {current_volatility:.2%} (threshold: {threshold:.2%})")
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error detecting volatility: {e}")
            return False
