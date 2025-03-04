import time
import json
import os
from datetime import datetime
from binance.client import Client
from threading import Thread, Lock
from config.settings import Config
from data.market_data import MarketData
from data.websocket_client import BinanceWebsocket
from trading.executor import TradeExecutor
from trading.trade_tracker import TradeTracker
from strategies.moving_average_strategy import MovingAverageStrategy
from risk.risk_manager import RiskManager
from trading.position_manager import PositionManager
from utils.logger import logger
from collections import deque

class BotController:
    def __init__(self):
        # Trạng thái của bot
        self.running = False
        self.client = None
        self.thread = None
        self.lock = Lock()  # Khóa để đồng bộ hóa truy cập dữ liệu
        
        # Dữ liệu thị trường
        self.current_price = 0
        self.market_data_obj = None
        self.market_data_dict = {}
        self.recent_trades = []
        self.recent_signals = deque(maxlen=20)  # Lưu 20 tín hiệu gần nhất
        self.analysis_result = None
        self.open_orders = []
        self.ws_client = None
        
        # Quản lý vị thế
        self.position_manager = PositionManager()
        
        # Khởi tạo các thành phần bot
        self.connect()
    
    def connect(self):
        """Kết nối tới Binance API"""
        try:
            # Kiểm tra xem API key có hợp lệ không
            if not Config.API_KEY or len(Config.API_KEY) < 10 or not Config.API_SECRET:
                logger.warning("API key hoặc secret không hợp lệ hoặc chưa được cấu hình. Chuyển sang chế độ DEMO.")
                # Vẫn tạo client nhưng với chế độ demo
                self.client = Client("", "")
                Config.DEMO_MODE = True  # Tự động chuyển sang chế độ demo
                
                # Khởi tạo các thành phần cơ bản
                self.market_data_obj = MarketData(self.client)
                self.trade_executor = TradeExecutor(self.client)
                self.risk_manager = RiskManager(self.client, Config)
                self.trade_tracker = TradeTracker(Config)
                
                # Khởi tạo chiến lược
                self.strategy = MovingAverageStrategy(
                    self.market_data_obj, 
                    self.trade_executor,
                    short_window=Config.SHORT_MA_PERIOD,
                    long_window=Config.LONG_MA_PERIOD
                )
                
                return False
            else:
                self.client = Client(Config.API_KEY, Config.API_SECRET)
                logger.info("Kết nối thành công với Binance API")
                
                # Khởi tạo các thành phần
                self.market_data_obj = MarketData(self.client)
                self.trade_executor = TradeExecutor(self.client)
                self.risk_manager = RiskManager(self.client, Config)
                self.trade_tracker = TradeTracker(Config)
                
                # Khởi tạo chiến lược
                self.strategy = MovingAverageStrategy(
                    self.market_data_obj, 
                    self.trade_executor,
                    short_window=Config.SHORT_MA_PERIOD,
                    long_window=Config.LONG_MA_PERIOD
                )
                
                return True
        except Exception as e:
            logger.error(f"Lỗi kết nối đến Binance: {e}")
            self.client = Client("", "")  # Tạo client rỗng để tránh lỗi
            Config.DEMO_MODE = True  # Tự động chuyển sang chế độ demo
            return False
    
    def start(self):
        """Bắt đầu bot"""
        if self.running:
            return False
        
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        
        if self.ws_client:
            self.ws_client.stop_socket()
            self.ws_client = None
        
        self.running = True
        self.thread = Thread(target=self._run_bot)
        self.thread.daemon = True
        self.thread.start()
        logger.info(f"Bot đã khởi động ở chế độ {'DEMO' if Config.DEMO_MODE else 'LIVE'}")
        return True
    
    def stop(self):
        """Dừng bot"""
        if not self.running:
            return False
        
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        
        if self.ws_client:
            self.ws_client.stop_socket()
            self.ws_client = None
        
        logger.info("Bot đã dừng lại")
        return True
    
    def _run_bot(self):
        """Hàm chính của bot, chạy trong một thread riêng"""
        try:
            # Khởi tạo websocket
            self.ws_client = BinanceWebsocket(self.client)
            self.ws_client.start_kline_socket(
                Config.TRADING_SYMBOL,
                '1m',  # Interval
                self._process_kline_message
            )
            
            # Loop chính của bot
            while self.running:
                # Cập nhật thông tin thị trường mỗi 10 giây
                self._update_market_data()
                self._update_open_orders()
                
                # Ngủ một lúc để tránh quá tải
                time.sleep(10)
        
        except Exception as e:
            logger.error(f"Lỗi trong vòng lặp chính của bot: {e}")
            self.running = False
    
    def _process_kline_message(self, msg):
        """Xử lý tin nhắn websocket từ Binance"""
        try:
            if msg.get('e') == 'kline':
                kline = msg['k']
                symbol = kline['s']
                close = float(kline['c'])
                high = float(kline['h'])
                low = float(kline['l'])
                volume = float(kline['v'])
                is_closed = kline['x']
                
                # Cập nhật thông tin thị trường
                with self.lock:
                    self.current_price = close
                    self.market_data_dict = {
                        'symbol': symbol,
                        'price': close,
                        'high': high,
                        'low': low,
                        'volume': volume
                    }
                
                # Cập nhật trạng thái các vị thế mở
                self.position_manager.update_positions(symbol, close)
                
                # Nếu nến đóng, phân tích và tạo tín hiệu
                if is_closed:
                    self._analyze_and_trade(symbol)
                    logger.info(f"Cập nhật giá {symbol}: {close} | H: {high} | L: {low}")
        except Exception as e:
            logger.error(f"Lỗi xử lý dữ liệu kline: {e}")
    
    def _analyze_and_trade(self, symbol):
        """Phân tích và tạo tín hiệu giao dịch khi có nến mới"""
        try:
            # Phân tích dữ liệu thị trường
            analysis = self.strategy.analyze(symbol, Client.KLINE_INTERVAL_1MINUTE)
            if analysis:
                with self.lock:
                    self.analysis_result = analysis
                
                # Lưu tín hiệu
                signal_info = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': symbol,
                    'signal': analysis['signal'],
                    'price': self.current_price,
                    'short_ma': analysis['short_ma'],
                    'long_ma': analysis['long_ma']
                }
                self.recent_signals.append(signal_info)
                
                # Log tín hiệu quan trọng với mức IMPORTANT
                if analysis['signal'] in ['BUY', 'SELL']:
                    logger.important(f"📊 PHÁT HIỆN TÍN HIỆU {analysis['signal']} cho {symbol} tại giá {self.current_price}")
                    logger.important(f"📈 MA ngắn: {analysis['short_ma']:.2f}, MA dài: {analysis['long_ma']:.2f}")
                
                # Thực hiện giao dịch nếu có tín hiệu và đang ở chế độ LIVE
                if analysis['signal'] in ['BUY', 'SELL'] and not Config.DEMO_MODE:
                    try:
                        position_size = self.risk_manager.calculate_position_size(symbol, Config.RISK_PERCENT_PER_TRADE)
                        
                        if position_size and analysis['signal'] == 'BUY':
                            order = self.trade_executor.place_market_buy(symbol, position_size)
                            if order:
                                entry_price = float(order['fills'][0]['price'])
                                
                                # Tính stop loss và take profit
                                stop_loss_price = self.risk_manager.set_stop_loss(symbol, entry_price, Config.STOP_LOSS_PERCENT)
                                take_profit_price = self.risk_manager.set_take_profit(symbol, entry_price, Config.TAKE_PROFIT_PERCENT)
                                
                                # Tạo vị thế mới với trailing stop
                                position = self.position_manager.create_position(
                                    symbol,
                                    entry_price,
                                    position_size,
                                    stop_loss=stop_loss_price,
                                    take_profit=take_profit_price,
                                    trailing_stop=Config.USE_TRAILING_STOP
                                )
                                
                                # Ghi lại giao dịch
                                self.trade_tracker.add_trade(symbol, 'BUY', position_size, self.current_price, order['orderId'])
                                
                                logger.important(f"Giá vào lệnh: {entry_price}, Stop Loss: {stop_loss_price}, Take Profit: {take_profit_price}")
                        
                        elif position_size and analysis['signal'] == 'SELL':
                            # Đóng tất cả vị thế mở
                            closed_count = self.position_manager.close_all_positions(symbol, self.current_price)
                            
                            if closed_count == 0:  # Nếu không có vị thế nào được đóng, tạo lệnh bán mới
                                order = self.trade_executor.place_market_sell(symbol, position_size)
                                if order:
                                    self.trade_tracker.add_trade(symbol, 'SELL', position_size, self.current_price, order['orderId'])
                                    logger.important(f"💰 [LIVE] ĐÃ BÁN {position_size} {symbol} tại giá {self.current_price}")
                    except Exception as e:
                        logger.error(f"Error executing trade: {e}")
                
                # Trong chế độ DEMO, chỉ ghi lại giao dịch
                elif analysis['signal'] in ['BUY', 'SELL'] and Config.DEMO_MODE:
                    try:
                        position_size = self.risk_manager.calculate_position_size(symbol, Config.RISK_PERCENT_PER_TRADE)
                        
                        if position_size and analysis['signal'] == 'BUY':
                            entry_price = self.current_price
                            
                            # Tính stop loss và take profit
                            stop_loss_price = self.risk_manager.set_stop_loss(symbol, entry_price, Config.STOP_LOSS_PERCENT)
                            take_profit_price = self.risk_manager.set_take_profit(symbol, entry_price, Config.TAKE_PROFIT_PERCENT)
                            
                            # Tạo vị thế mới với trailing stop
                            position = self.position_manager.create_position(
                                symbol,
                                entry_price,
                                position_size,
                                stop_loss=stop_loss_price,
                                take_profit=take_profit_price,
                                trailing_stop=Config.USE_TRAILING_STOP
                            )
                            
                            # Ghi lại giao dịch
                            self.trade_tracker.add_trade(symbol, 'BUY', position_size, self.current_price)
                            logger.important(f"🔄 [DEMO] BUY {position_size} {symbol} tại giá {entry_price}")
                            
                        elif position_size and analysis['signal'] == 'SELL':
                            # Đóng tất cả vị thế mở
                            closed_count = self.position_manager.close_all_positions(symbol, self.current_price)
                            
                            if closed_count == 0:  # Nếu không có vị thế nào được đóng, tạo lệnh bán mới
                                self.trade_tracker.add_trade(symbol, 'SELL', position_size, self.current_price)
                                logger.important(f"🔄 [DEMO] SELL {position_size} {symbol} tại giá {self.current_price}")
                                
                    except Exception as e:
                        logger.error(f"Error recording demo trade: {e}")
    
        except Exception as e:
            logger.error(f"Error in analyze_and_trade: {e}")
    
    def _update_market_data(self):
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
                        'high': float(ticker_24h['highPrice']),
                        'low': float(ticker_24h['lowPrice']),
                        'volume': float(ticker_24h['volume']),
                        'price_change': float(ticker_24h['priceChange']),
                        'price_change_percent': float(ticker_24h['priceChangePercent'])
                    })
                    
                    # Log biến động giá lớn
                    if old_price > 0 and new_price > 0:
                        percent_change = abs((new_price - old_price) / old_price * 100)
                        if percent_change > 1.0:  # Biến động trên 1%
                            direction = "TĂNG" if new_price > old_price else "GIẢM"
                            logger.important(f"⚠️ Giá {Config.TRADING_SYMBOL} {direction} {percent_change:.2f}% từ {old_price} lên {new_price}")
        except Exception as e:
            logger.error(f"Lỗi cập nhật dữ liệu thị trường: {e}")
    
    def _update_open_orders(self):
        """Cập nhật danh sách lệnh đang mở"""
        try:
            if not self.client or not self.client.API_KEY or Config.DEMO_MODE:
                # Bỏ qua nếu không có API key hoặc đang trong chế độ demo
                return
            
            orders = self.client.get_open_orders(symbol=Config.TRADING_SYMBOL)
            with self.lock:
                self.open_orders = orders
            
            # Log nếu có lệnh đang mở
            if orders:
                logger.info(f"Có {len(orders)} lệnh đang mở cho {Config.TRADING_SYMBOL}")
        except Exception as e:
            logger.error(f"Lỗi cập nhật lệnh đang mở: {e}")
    
    # --- Các phương thức cho giao diện GUI ---
    
    def get_market_data(self):
        """Lấy dữ liệu thị trường cho UI"""
        with self.lock:
            return self.market_data_dict.copy()
    
    def get_analysis_data(self):
        """Lấy kết quả phân tích cho UI"""
        with self.lock:
            return self.analysis_result
    
    def get_recent_trades(self, limit=10):
        """Lấy danh sách giao dịch gần đây cho UI"""
        return self.trade_tracker.get_trades(Config.TRADING_SYMBOL, limit)
    
    def get_pnl_data(self):
        """Lấy dữ liệu lãi/lỗ cho UI"""
        return self.trade_tracker.calculate_pnl(Config.TRADING_SYMBOL)
    
    def get_signal_history(self):
        """Lấy lịch sử tín hiệu cho UI"""
        with self.lock:
            return list(self.recent_signals)
    
    def get_open_orders(self):
        """Lấy danh sách lệnh đang mở cho UI"""
        with self.lock:
            return self.open_orders
    
    def get_chart_data(self, timeframe="1m", candle_count=100, include_ohlc=False):
        """Lấy dữ liệu biểu đồ cho UI"""
        try:
            if not self.client or not self.market_data_obj:
                return None
            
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
                
            timestamps = []
            prices = []
            ohlc_data = []  # Dữ liệu OHLC cho biểu đồ nến
            
            for kline in klines:
                try:
                    # Lấy thời gian và giá từ klines
                    timestamp = int(kline[0])  # Thời gian mở nến
                    open_price = float(kline[1])  # Giá mở
                    high_price = float(kline[2])  # Giá cao
                    low_price = float(kline[3])   # Giá thấp
                    close_price = float(kline[4])  # Giá đóng
                    
                    # Format thời gian theo định dạng giờ:phút
                    from datetime import datetime
                    time_str = datetime.fromtimestamp(timestamp / 1000).strftime('%H:%M')
                    
                    timestamps.append(time_str)
                    prices.append(close_price)
                    
                    if include_ohlc:
                        ohlc_data.append((open_price, high_price, low_price, close_price))
                except (IndexError, ValueError):
                    continue
            
            # Tính MA
            short_mas = []
            long_mas = []
            
            if len(prices) >= Config.SHORT_MA_PERIOD:
                for i in range(Config.SHORT_MA_PERIOD - 1, len(prices)):
                    short_mas.append(sum(prices[i - Config.SHORT_MA_PERIOD + 1:i + 1]) / Config.SHORT_MA_PERIOD)
            
            if len(prices) >= Config.LONG_MA_PERIOD:
                for i in range(Config.LONG_MA_PERIOD - 1, len(prices)):
                    long_mas.append(sum(prices[i - Config.LONG_MA_PERIOD + 1:i + 1]) / Config.LONG_MA_PERIOD)
            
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
    
    def get_signal_data(self, timeframe="1m", candle_count=100):
        """Lấy dữ liệu tín hiệu cho biểu đồ"""
        try:
            chart_data = self.get_chart_data(timeframe, candle_count)
            if not chart_data:
                return None
                
            prices = chart_data['prices']
            timestamps = chart_data['timestamps']
            
            # Tạo mảng cho tín hiệu mua/bán
            buys = [0] * len(prices)
            sells = [0] * len(prices)
            
            # Lấy các tín hiệu từ signal history
            signal_history = self.get_signal_history()
            
            for signal in signal_history:
                # Tìm xem tín hiệu này thuộc nến nào
                signal_time = datetime.strptime(signal['timestamp'], '%Y-%m-%d %H:%M:%S')
                
                for i, ts in enumerate(timestamps):
                    if ts == signal_time.strftime('%H:%M'):
                        if signal['signal'] == 'BUY':
                            buys[i] = prices[i]
                        elif signal['signal'] == 'SELL':
                            sells[i] = prices[i]
                        break
            
            return {
                'timestamps': timestamps,
                'buys': buys,
                'sells': sells
            }
        except Exception as e:
            logger.error(f"Lỗi lấy dữ liệu tín hiệu: {e}")
            return None
    
    # --- Phương thức cấu hình ---
    # ... (giữ nguyên các phương thức cho giao diện GUI) ...
    
    def get_api_config(self):
        """Lấy cấu hình API"""
        return {
            'api_key': Config.API_KEY,
            'api_secret': Config.API_SECRET
        }
    
    def save_api_config(self, api_key, api_secret):
        """Lưu cấu hình API"""
        try:
            # Kiểm tra API key trước khi lưu
            test_client = Client(api_key, api_secret)
            test_client.get_account()
            
            # Nếu không có lỗi, cập nhật file .env
            with open('.env', 'w') as f:
                f.write(f"BINANCE_API_KEY={api_key}\n")
                f.write(f"BINANCE_API_SECRET={api_secret}\n")
            
            # Cập nhật cấu hình
            Config.API_KEY = api_key
            Config.API_SECRET = api_secret
            
            # Kết nối lại
            self.connect()
            
            return True
        except Exception as e:
            logger.error(f"Error saving API config: {e}")
            return False
    
    def test_connection(self):
        """Kiểm tra kết nối tới Binance API"""
        try:
            if self.client:
                self.client.get_account()
                return True
            else:
                return self.connect()
        except Exception:
            return False
    
    def get_trading_params(self):
        """Lấy tham số giao dịch"""
        return {
            'symbol': Config.TRADING_SYMBOL,
            'quantity': Config.QUANTITY
        }
    
    def save_trading_params(self, symbol, quantity):
        """Lưu tham số giao dịch"""
        try:
            Config.TRADING_SYMBOL = symbol
            Config.QUANTITY = quantity
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving trading params: {e}")
            return False
    
    def get_strategy_settings(self):
        """Lấy cài đặt chiến lược"""
        return {
            'short_ma_period': Config.SHORT_MA_PERIOD,
            'long_ma_period': Config.LONG_MA_PERIOD,
            'rsi_period': Config.RSI_PERIOD
        }
    
    def save_strategy_settings(self, strategy, short_ma, long_ma, rsi_period):
        """Lưu cài đặt chiến lược"""
        try:
            Config.SHORT_MA_PERIOD = short_ma
            Config.LONG_MA_PERIOD = long_ma
            Config.RSI_PERIOD = rsi_period
            
            # Cập nhật chiến lược
            if self.strategy:
                self.strategy.short_window = short_ma
                self.strategy.long_window = long_ma
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving strategy settings: {e}")
            return False
    
    def get_risk_settings(self):
        """Lấy cài đặt quản lý rủi ro"""
        return {
            'risk_percent': Config.RISK_PERCENT_PER_TRADE,
            'stop_loss_percent': Config.STOP_LOSS_PERCENT,
            'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
            'use_sl_tp': Config.USE_STOP_LOSS and Config.USE_TAKE_PROFIT
        }
    
    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp):
        """Lưu cài đặt quản lý rủi ro"""
        try:
            Config.RISK_PERCENT_PER_TRADE = risk_percent
            Config.STOP_LOSS_PERCENT = stop_loss
            Config.TAKE_PROFIT_PERCENT = take_profit
            Config.USE_STOP_LOSS = use_sl_tp
            Config.USE_TAKE_PROFIT = use_sl_tp
            
            # Lưu vào file cấu hình
            self._save_config_to_file()
            
            return True
        except Exception as e:
            logger.error(f"Error saving risk settings: {e}")
            return False
    
    def get_mode(self):
        """Lấy chế độ bot (DEMO/LIVE)"""
        return Config.DEMO_MODE
    
    def set_mode(self, is_demo):
        """Đặt chế độ bot (DEMO/LIVE)"""
        Config.DEMO_MODE = is_demo
        logger.info(f"Đã chuyển sang chế độ {'DEMO' if is_demo else 'LIVE'}")
        return True
    
    def _save_config_to_file(self):
        """Lưu cấu hình vào file"""
        try:
            config_data = {
                'TRADING_SYMBOL': Config.TRADING_SYMBOL,
                'QUANTITY': Config.QUANTITY,
                'SHORT_MA_PERIOD': Config.SHORT_MA_PERIOD,
                'LONG_MA_PERIOD': Config.LONG_MA_PERIOD,
                'RSI_PERIOD': Config.RSI_PERIOD,
                'RISK_PERCENT_PER_TRADE': Config.RISK_PERCENT_PER_TRADE,
                'STOP_LOSS_PERCENT': Config.STOP_LOSS_PERCENT,
                'TAKE_PROFIT_PERCENT': Config.TAKE_PROFIT_PERCENT,
                'USE_STOP_LOSS': Config.USE_STOP_LOSS,
                'USE_TAKE_PROFIT': Config.USE_TAKE_PROFIT,
                'DEMO_MODE': Config.DEMO_MODE
            }
            
            with open('config_backup.json', 'w') as f:
                json.dump(config_data, f, indent=4)
                
            return True
        except Exception as e:
            logger.error(f"Error saving config to file: {e}")
            return False
    
    # --- Phương thức giao dịch thủ công cho GUI ---
    def execute_buy(self, quantity):
        """Thực hiện lệnh mua thủ công"""
        try:
            if Config.DEMO_MODE:
                # Giả lập mua trong chế độ demo
                price = self.current_price
                trade = self.trade_tracker.add_trade(
                    Config.TRADING_SYMBOL, 'BUY', quantity, price
                )
                logger.info(f"[DEMO] Thực hiện MUA thủ công {quantity} {Config.TRADING_SYMBOL} tại giá {price}")
                return {'price': price, 'quantity': quantity, 'trade_id': trade['id']}
            else:
                # Thực hiện giao dịch thật
                order = self.trade_executor.place_market_buy(Config.TRADING_SYMBOL, quantity)
                if order:
                    price = float(order['fills'][0]['price'])
                    trade = self.trade_tracker.add_trade(
                        Config.TRADING_SYMBOL, 'BUY', quantity, price, order['orderId']
                    )
                    logger.info(f"[LIVE] Thực hiện MUA thủ công {quantity} {Config.TRADING_SYMBOL} tại giá {price}")
                    return {'price': price, 'quantity': quantity, 'order_id': order['orderId']}
                return None
        except Exception as e:
            logger.error(f"Lỗi thực hiện lệnh mua: {e}")
            return None
    
    def execute_sell(self, quantity):
        """Thực hiện lệnh bán thủ công"""
        try:
            if Config.DEMO_MODE:
                # Giả lập bán trong chế độ demo
                price = self.current_price
                trade = self.trade_tracker.add_trade(
                    Config.TRADING_SYMBOL, 'SELL', quantity, price
                )
                logger.info(f"[DEMO] Thực hiện BÁN thủ công {quantity} {Config.TRADING_SYMBOL} tại giá {price}")
                return {'price': price, 'quantity': quantity, 'trade_id': trade['id']}
            else:
                # Thực hiện giao dịch thật
                order = self.trade_executor.place_market_sell(Config.TRADING_SYMBOL, quantity)
                if order:
                    price = float(order['fills'][0]['price'])
                    trade = self.trade_tracker.add_trade(
                        Config.TRADING_SYMBOL, 'SELL', quantity, price, order['orderId']
                    )
                    logger.info(f"[LIVE] Thực hiện BÁN thủ công {quantity} {Config.TRADING_SYMBOL} tại giá {price}")
                    return {'price': price, 'quantity': quantity, 'order_id': order['orderId']}
                return None
        except Exception as e:
            logger.error(f"Lỗi thực hiện lệnh bán: {e}")
            return None
    
    # --- Thêm các phương thức liên quan đến vị thế ---
    
    def get_open_positions(self, symbol=None):
        """Lấy danh sách các vị thế đang mở"""
        return self.position_manager.get_open_positions(symbol)

    def get_closed_positions(self, symbol=None):
        """Lấy danh sách các vị thế đã đóng"""
        return self.position_manager.get_closed_positions(symbol)

    def get_position_data(self):
        """Lấy dữ liệu vị thế cho GUI"""
        open_positions = self.position_manager.get_open_positions()
        total_value = self.position_manager.get_total_value()
        total_pnl = self.position_manager.get_total_pnl()
        
        return {
            'open_positions': [p.to_dict() for p in open_positions],
            'open_count': len(open_positions),
            'total_value': total_value,
            'total_pnl': total_pnl,
            'total_pnl_percent': (total_pnl / total_value * 100) if total_value else 0
        }

    # --- Reset methods ---

    def reset_trade_history(self):
        """Reset trade history"""
        if self.trade_tracker:
            return self.trade_tracker.reset_trades()
        return False

    def reset_positions(self):
        """Reset all positions"""
        if self.position_manager:
            return self.position_manager.reset_positions()
        return False

    def reset_signals(self):
        """Reset signal history"""
        with self.lock:
            self.recent_signals.clear()
        logger.important("Signal history has been reset")
        return True

    def reset_all_history(self):
        """Reset all trading history, positions and signals"""
        results = [
            self.reset_trade_history(),
            self.reset_positions(),
            self.reset_signals()
        ]
        return all(results)