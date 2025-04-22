from binance.client import Client
from config.settings import Config
from data.market_data import MarketData
from utils.logger import logger
from threading import Lock
from utils.api_retry import api_retry

class MarketController:
    def __init__(self, client):
        self.client = client
        self.lock = Lock()
        self.current_price = 0
        self.market_data_dict = {}
        self.market_data_obj = MarketData(client)
        # Thêm dữ liệu cho tín hiệu mua bán
        self.signal_points = {'buys': [], 'sells': [], 'timestamps': []}
    
    @api_retry(retries=2)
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
                        ohlc_data.append((open_price, high_price, low_price, close_price))
                except (IndexError, ValueError):
                    continue
            
            # Tính MA - sử dụng giá trị không làm tròn
            short_mas = []
            long_mas = []
            
            if len(prices) >= Config.SHORT_MA_PERIOD:
                for i in range(Config.SHORT_MA_PERIOD - 1, len(prices)):
                    short_ma = sum(prices[i - Config.SHORT_MA_PERIOD + 1:i + 1]) / Config.SHORT_MA_PERIOD
                    short_mas.append(short_ma)
            
            if len(prices) >= Config.LONG_MA_PERIOD:
                for i in range(Config.LONG_MA_PERIOD - 1, len(prices)):
                    long_ma = sum(prices[i - Config.LONG_MA_PERIOD + 1:i + 1]) / Config.LONG_MA_PERIOD
                    long_mas.append(long_ma)
            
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
            threshold = avg_volatility * 4
            current_volatility = price_changes[-1]
            
            if current_volatility > threshold:
                logger.warning(f"High volatility detected: {current_volatility:.2%} (threshold: {threshold:.2%})")
                return True
            
            return False
        except Exception as e:
            logger.error(f"Error detecting volatility: {e}")
            return False

    @api_retry(retries=3)
    def check_liquidity(self, symbol, timeframe='1h', periods=24):
        """
        Kiểm tra thanh khoản của thị trường dựa trên volume và order book
        
        Parameters:
        -----------
        symbol : str
            Cặp giao dịch cần kiểm tra
        timeframe : str, default='1h'
            Khung thời gian để kiểm tra
        periods : int, default=24
            Số khoảng thời gian để phân tích
            
        Returns:
        --------
        dict
            Kết quả đánh giá thanh khoản với các thông số và mức độ khuyến nghị
        """
        try:
            # Lấy dữ liệu giao dịch trong 24h qua
            klines = self.market_data_obj.get_historical_klines(
                symbol, timeframe, f"{periods} candles ago UTC"
            )
            
            if not klines or len(klines) < periods // 2:
                logger.warning(f"Không đủ dữ liệu để đánh giá thanh khoản cho {symbol}")
                return {
                    'status': 'insufficient_data',
                    'liquidity_score': 0,
                    'avg_volume': 0,
                    'spread': 0,
                    'recommendation': 'avoid'
                }
            
            # Tính volume trung bình
            total_volume = 0
            total_quote_volume = 0
            
            for kline in klines:
                total_volume += float(kline[5])  # Volume
                total_quote_volume += float(kline[7])  # Quote volume
            
            avg_volume = total_volume / len(klines)
            avg_quote_volume = total_quote_volume / len(klines)
            
            # Lấy thông tin order book để tính spread và độ sâu
            try:
                order_book = self.client.get_order_book(symbol=symbol, limit=20)
                
                # Tính spread
                best_ask = float(order_book['asks'][0][0])
                best_bid = float(order_book['bids'][0][0])
                spread = (best_ask - best_bid) / best_ask * 100  # Spread dưới dạng %
                
                # Tính độ sâu của order book (tổng volume tại 5 mức giá đầu tiên)
                ask_depth = sum([float(ask[1]) for ask in order_book['asks'][:5]])
                bid_depth = sum([float(bid[1]) for bid in order_book['bids'][:5]])
                book_depth = min(ask_depth, bid_depth)  # Lấy giá trị nhỏ hơn để đảm bảo an toàn
                
            except Exception as e:
                logger.warning(f"Không thể lấy dữ liệu order book cho {symbol}: {e}")
                spread = 0.5  # Giả định spread mặc định 0.5%
                book_depth = avg_volume * 0.1  # Giả định độ sâu bằng 10% volume trung bình
            
            # Tính điểm thanh khoản (0-100)
            # Các yếu tố cân nhắc: volume, spread, độ sâu sổ lệnh, biến động giá
            
            # 1. Điểm cho volume - cặp có volume cao hơn được điểm cao hơn
            volume_score = min(50, avg_quote_volume / 100000)  # Tối đa 50 điểm, $100k = 50 điểm
            
            # 2. Điểm cho spread - spread càng thấp càng tốt
            spread_score = max(0, 25 - (spread * 50))  # Tối đa 25 điểm
            
            # 3. Điểm cho độ sâu sổ lệnh - càng sâu càng tốt
            depth_ratio = book_depth / avg_volume
            depth_score = min(25, depth_ratio * 50)  # Tối đa 25 điểm
            
            liquidity_score = volume_score + spread_score + depth_score
            
            # Xác định khuyến nghị dựa trên điểm thanh khoản
            if liquidity_score >= 70:
                recommendation = 'high'  # Thanh khoản cao
            elif liquidity_score >= 40:
                recommendation = 'medium'  # Thanh khoản trung bình
            else:
                recommendation = 'low'  # Thanh khoản thấp
            
            # Tính kích thước giao dịch tối đa an toàn (để tránh trượt giá > 1%)
            # Ước tính đơn giản: 10% độ sâu order book
            safe_trade_size = book_depth * 0.1
            
            result = {
                'status': 'success',
                'liquidity_score': liquidity_score,
                'avg_volume': avg_volume,
                'avg_quote_volume': avg_quote_volume,
                'spread': spread,
                'book_depth': book_depth,
                'volume_score': volume_score,
                'spread_score': spread_score,
                'depth_score': depth_score,
                'recommendation': recommendation,
                'safe_trade_size': safe_trade_size
            }
            
            logger.info(f"Đánh giá thanh khoản cho {symbol}: Điểm {liquidity_score:.1f}/100, Khuyến nghị: {recommendation}")
            
            return result
            
        except Exception as e:
            logger.error(f"Lỗi khi kiểm tra thanh khoản cho {symbol}: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'liquidity_score': 0,
                'recommendation': 'avoid'
            }
    
    def is_liquidity_sufficient(self, symbol, trade_size, min_score=None):
        """
        Kiểm tra xem thanh khoản có đủ để thực hiện giao dịch an toàn không
        
        Parameters:
        -----------
        symbol : str
            Cặp giao dịch cần kiểm tra
        trade_size : float
            Kích thước giao dịch dự kiến
        min_score : float or None
            Điểm thanh khoản tối thiểu cần đạt, nếu None sẽ dùng giá trị cấu hình
            
        Returns:
        --------
        bool
            True nếu thanh khoản đủ để giao dịch an toàn, False nếu không
        """
        try:
            from config.settings import Config
            
            # Sử dụng ngưỡng từ cài đặt nếu không được chỉ định
            if min_score is None:
                min_score = Config.MIN_LIQUIDITY_SCORE
                
            # Kiểm tra thanh khoản
            liquidity = self.check_liquidity(symbol)
            
            if liquidity['status'] != 'success':
                logger.warning(f"Không thể đánh giá thanh khoản cho {symbol}")
                return False
                
            # Kiểm tra điểm thanh khoản
            if liquidity['liquidity_score'] < min_score:
                logger.warning(f"Thanh khoản không đủ cho {symbol}: {liquidity['liquidity_score']:.1f} < {min_score}")
                return False
                
            # Kiểm tra kích thước giao dịch an toàn
            if 'safe_trade_size' in liquidity and trade_size > liquidity['safe_trade_size']:
                logger.warning(f"Kích thước giao dịch quá lớn cho thanh khoản hiện tại: {trade_size} > {liquidity['safe_trade_size']:.4f}")
                return False
                
            logger.info(f"Thanh khoản đủ để giao dịch {symbol} với kích thước {trade_size}")
            return True
            
        except Exception as e:
            logger.error(f"Lỗi khi kiểm tra mức độ thanh khoản: {e}")
            return False

    @api_retry(retries=2)
    def get_available_symbols(self):
        """Lấy danh sách các cặp giao dịch có sẵn từ Binance
        
        Returns:
        --------
        list
            Danh sách các cặp giao dịch có sẵn
        """
        try:
            # Lấy thông tin tất cả các đồng tiền
            exchange_info = self.client.get_exchange_info()
            
            # Lọc ra các cặp giao dịch
            symbols = []
            for symbol_info in exchange_info['symbols']:
                if symbol_info['status'] == 'TRADING':  # Chỉ lấy những cặp đang giao dịch
                    symbols.append(symbol_info['symbol'])
            
            # Sắp xếp danh sách
            symbols.sort()
            return symbols
        except Exception as e:
            logger.error(f"Lỗi khi lấy danh sách cặp giao dịch: {e}")
            # Trả về danh sách mặc định nếu có lỗi
            return ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT', 'DOTUSDT']

    @api_retry(retries=2)
    def get_historical_klines(self, symbol, interval, limit):
        """
        Lấy dữ liệu lịch sử từ Binance thông qua MarketData
        
        Parameters:
        -----------
        symbol : str
            Cặp giao dịch cần lấy dữ liệu
        interval : str
            Khung thời gian (1m, 5m, 15m, 1h, 4h, 1d, ...)
        limit : str or int
            Số lượng nến cần lấy hoặc chuỗi chỉ định thời gian (ví dụ: "500 candles", "7 days ago UTC")
            
        Returns:
        --------
        list
            Danh sách dữ liệu nến định dạng OHLCV
        """
        try:
            return self.market_data_obj.get_historical_klines(symbol, interval, limit)
        except Exception as e:
            logger.error(f"Lỗi khi lấy dữ liệu lịch sử: {e}")
            return []
