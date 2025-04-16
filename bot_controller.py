import time
from datetime import datetime, timedelta
from binance.client import Client
from threading import Thread, Lock
from config.settings import Config
from data.websocket_client import BinanceWebsocket
from utils.logger import logger
from collections import deque

# Import các controller con
from controllers.market_controller import MarketController
from controllers.trade_controller import TradeController
from controllers.position_controller import PositionController  
from controllers.settings_controller import SettingsController

# Import StrategyFactory
from strategies.strategy_factory import StrategyFactory

# Thêm import
from analysis.advanced_analyzer import AdvancedAnalyzer

# Thêm import mới
from adaptive.adaptive_integration import AdaptiveIntegration

# Import TimingOptimizer
from adaptive.timing_optimizer import TimingOptimizer

from trading.fee_calculator import FeeCalculator

class BotController:
    def __init__(self):
        # Trạng thái của bot
        self.running = False
        self.client = None
        self.thread = None
        self.lock = Lock()  # Khóa để đồng bộ hóa truy cập dữ liệu
        self.recent_signals = deque(maxlen=20)  # Lưu 20 tín hiệu gần nhất
        self.ws_client = None
        self.strategy = None
        
        # Khởi tạo advanced analyzer
        self.advanced_analyzer = AdvancedAnalyzer()
        
        # Kết nối và khởi tạo các controller con
        self.connect()
        
        # Khởi tạo module tham số động sau khi đã kết nối
        self.adaptive_integration = AdaptiveIntegration(self)
        
        # Khởi tạo tích hợp thích ứng ngay lập tức thay vì chờ bot chạy
        self.adaptive_integration.initialize()
        
        # Khởi tạo TimingOptimizer
        self.timing_optimizer = TimingOptimizer(self)
    
    def connect(self):
        """Kết nối tới Binance API"""
        try:
            # Kiểm tra xem API key có hợp lệ không
            if not Config.API_KEY or len(Config.API_KEY) < 10 or not Config.API_SECRET:
                logger.warning("API key hoặc secret không hợp lệ hoặc chưa được cấu hình. Chuyển sang chế độ DEMO.")
                # Vẫn tạo client nhưng với chế độ demo
                self.client = Client("", "")
                Config.DEMO_MODE = True  # Tự động chuyển sang chế độ demo
            else:
                # Khởi tạo client
                self.client = Client(Config.API_KEY, Config.API_SECRET)
                
                # Đồng bộ thời gian với máy chủ Binance
                try:
                    server_time = self.client.get_server_time()
                    self.client.timestamp_offset = server_time['serverTime'] - int(time.time() * 1000)
                    logger.info(f"Đồng bộ thời gian với Binance: offset = {self.client.timestamp_offset}ms")
                except Exception as e:
                    logger.warning(f"Không thể đồng bộ thời gian với Binance: {e}")
                    
                logger.info("Kết nối thành công với Binance API")
            
            # Khởi tạo các controller con
            self.market_controller = MarketController(self.client)
            self.trade_controller = TradeController(self.client, self.market_controller)
            self.position_controller = PositionController(self.client)
            self.settings_controller = SettingsController()
            
            # Thiết lập trade_executor cho position_controller
            self.position_controller.set_trade_executor(self.trade_controller.trade_executor)
            
            # Thiết lập tham chiếu market_controller cho position_controller
            self.position_controller.market_controller = self.market_controller
            
            # Khởi tạo chiến lược - Luôn sử dụng Enhanced Strategy
            strategy_name = "enhanced"
            
            # Chuẩn bị tham số cho Enhanced Strategy
            strategy_params = {
                'ma_short': Config.ENHANCED_MA_SHORT,
                'ma_long': Config.ENHANCED_MA_LONG,
                'ma_trend': Config.ENHANCED_MA_TREND,
                'rsi_period': Config.ENHANCED_RSI_PERIOD,
                'rsi_overbought': Config.ENHANCED_RSI_OVERBOUGHT,
                'rsi_oversold': Config.ENHANCED_RSI_OVERSOLD,
                'macd_fast': Config.ENHANCED_MACD_FAST,
                'macd_slow': Config.ENHANCED_MACD_SLOW,
                'macd_signal': Config.ENHANCED_MACD_SIGNAL,
                'bb_period': Config.ENHANCED_BB_PERIOD,
                'bb_std': Config.ENHANCED_BB_STD,
                'min_confirmation': Config.ENHANCED_MIN_CONFIRMATION,
                'min_volatility': Config.ENHANCED_MIN_VOLATILITY
            }
            
            self.strategy = StrategyFactory.create_strategy(
                strategy_name,
                self.market_controller.market_data_obj,
                self.trade_controller.trade_executor,
                **strategy_params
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
        
        # Cập nhật phân tích thời gian trước khi bắt đầu
        self.timing_optimizer.update_timing_analysis()
        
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
            # Kiểm tra xem WebSocket client đã được khởi tạo chưa
            if self.ws_client:
                logger.info("Đóng kết nối WebSocket hiện tại trước khi tạo mới")
                self.ws_client.stop_socket()
                self.ws_client = None
            
            # Khởi tạo websocket
            self.ws_client = BinanceWebsocket(self.client)
            socket_started = self.ws_client.start_kline_socket(
                Config.TRADING_SYMBOL,
                '1m',  # Interval
                self._process_kline_message
            )
            
            if not socket_started:
                logger.error("Không thể khởi động WebSocket. Bot sẽ dừng.")
                self.running = False
                return
            
            logger.info(f"WebSocket đã được khởi động thành công cho {Config.TRADING_SYMBOL}")
            
            # Đảm bảo tích hợp thích ứng đã được khởi tạo
            if not self.adaptive_integration.initialized:
                self.adaptive_integration.initialize()
            
            # Thử phân tích lần đầu để đảm bảo mọi thứ hoạt động
            self._analyze_and_trade(Config.TRADING_SYMBOL)
            
            # Loop chính của bot
            while self.running:
                # Cập nhật thông tin thị trường và lệnh mở
                self.market_controller.update_market_data()
                self.trade_controller.update_open_orders()
                
                # Cập nhật chiến lược thích ứng định kỳ
                self.adaptive_integration.update_check()
                
                # Trạng thái timing optimizer - không cần cập nhật liên tục
                if not hasattr(self, '_last_timing_check') or datetime.now() - self._last_timing_check > timedelta(minutes=10):
                    should_trade, reason = self.timing_optimizer.should_trade_now()
                    logger.info(f"Trạng thái timing optimizer: {should_trade}, Lý do: {reason}")
                    self._last_timing_check = datetime.now()
                
                # Ngủ một lúc để tránh quá tải
                time.sleep(10)
        
        except Exception as e:
            logger.error(f"Lỗi trong vòng lặp chính của bot: {e}")
            import traceback
            traceback.print_exc()
            self.running = False
    
    def _process_kline_message(self, msg):
        """Xử lý tin nhắn websocket từ Binance"""
        try:
            if (msg.get('e') == 'kline'):
                kline = msg['k']
                symbol = kline['s']
                close = float(kline['c'])
                high = float(kline['h'])
                low = float(kline['l'])
                volume = float(kline['v'])
                is_closed = kline['x']
                
                # Cập nhật thông tin thị trường
                self.market_controller.update_from_kline(symbol, close, high, low, volume)
                
                # Cập nhật trạng thái các vị thế mở
                self.position_controller.update_positions(symbol, close)
                
                # Debug: In thông tin về các nến đang nhận được
                logger.debug(f"WebSocket: Nhận dữ liệu {symbol} | Close: {close} | Is closed: {is_closed}")
                
                # Nếu nến đóng, phân tích và tạo tín hiệu
                if is_closed:
                    logger.info(f"Phát hiện nến đóng cho {symbol}: {close} | H: {high} | L: {low}")
                    self._analyze_and_trade(symbol)
        except Exception as e:
            logger.error(f"Lỗi xử lý dữ liệu kline: {e}")
    
    def _get_mode_indicator(self):
        """Return the appropriate mode indicator for logging"""
        return "[DEMO]" if Config.DEMO_MODE else "[LIVE]"

    def _analyze_and_trade(self, symbol):
        """Phân tích và tạo tín hiệu giao dịch khi có nến mới"""
        try:
            # Kiểm tra biến động thị trường cao bất thường
            if self.market_controller.detect_high_volatility(symbol):
                logger.important(f"⚠️ Phát hiện biến động thị trường cao cho {symbol}, tạm dừng giao dịch tự động")
                return
            
            # THÊM MỚI: Kiểm tra drawdown tài khoản
            if self.trade_controller.is_drawdown_limit_exceeded():
                drawdown_info = self.trade_controller.get_account_drawdown()
                logger.important(f"⚠️ Đã đạt giới hạn drawdown tài khoản: {drawdown_info['drawdown_pct']:.2f}% > {drawdown_info['max_drawdown']:.2f}%. Tạm dừng giao dịch tự động")
                return
            
            # Kiểm tra thời điểm giao dịch trước khi phân tích
            should_trade, reason = self.timing_optimizer.should_trade_now()
            if not should_trade:
                logger.warning(f"Bỏ qua giao dịch: {reason}")
                return
                
            # Phân tích sentiment nếu có
            sentiment_data = None
            if hasattr(self, 'sentiment_analyzer') and self.sentiment_analyzer:
                sentiment_data = self.sentiment_analyzer.get_symbol_sentiment(symbol, lookback_hours=12)
            
            # Phân tích dữ liệu thị trường với sentiment
            if self.adaptive_integration.initialized:
                strategy = self.adaptive_integration.adaptive_manager.get_current_strategy()
                analysis = strategy.analyze(symbol, Client.KLINE_INTERVAL_1MINUTE, sentiment_data)
            else:
                analysis = self.strategy.analyze(symbol, Client.KLINE_INTERVAL_1MINUTE, sentiment_data)
                
            if analysis:
                # Điều chỉnh độ tin cậy của tín hiệu dựa trên sentiment
                if sentiment_data and sentiment_data.get('magnitude') > 0.3:
                    sentiment_class = sentiment_data.get('classification')
                    signal = analysis.get('signal')
                    
                    # Tăng tin cậy khi sentiment phù hợp với tín hiệu
                    if (signal == 'BUY' and sentiment_class == 'positive') or \
                       (signal == 'SELL' and sentiment_class == 'negative'):
                        analysis['confidence'] = min(1.0, analysis.get('confidence', 0.5) * 1.2)
                        logger.info(f"Tăng độ tin cậy của tín hiệu {signal} do sentiment phù hợp ({sentiment_class})")
                        
                    # Giảm tin cậy khi sentiment mâu thuẫn với tín hiệu
                    elif (signal == 'BUY' and sentiment_class == 'negative') or \
                         (signal == 'SELL' and sentiment_class == 'positive'):
                        analysis['confidence'] = analysis.get('confidence', 0.5) * 0.8
                        logger.warning(f"Giảm độ tin cậy của tín hiệu {signal} do sentiment mâu thuẫn ({sentiment_class})")
                
                # Lấy timestamp hiện tại định dạng HH:MM
                current_time = datetime.now().strftime('%H:%M')
                
                # Lưu tín hiệu
                signal_info = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': symbol,
                    'signal': analysis['signal'],
                    'price': self.market_controller.get_current_price(),
                    'short_ma': analysis.get('short_ma', 0),
                    'long_ma': analysis.get('long_ma', 0),
                    'rsi': analysis.get('rsi', 0),  # Thêm giá trị RSI
                    'volatility': analysis.get('volatility', 0),  # Thêm biến động
                    'buy_signals': analysis.get('buy_signals', 0),  # Số tín hiệu mua
                    'sell_signals': analysis.get('sell_signals', 0),  # Số tín hiệu bán
                    'confidence': analysis.get('confidence', 0),  # Độ tin cậy của tín hiệu
                }
                self.recent_signals.append(signal_info)
                
                # Tự động lưu tín hiệu vào JSON sau mỗi 100 tín hiệu
                if len(self.recent_signals) % 100 == 0:
                    self.save_signals_to_json()
                
                # Log tín hiệu quan trọng
                if analysis['signal'] in ['BUY', 'SELL']:
                    logger.important(f"📊 PHÁT HIỆN TÍN HIỆU {analysis['signal']} cho {symbol} tại giá {self.market_controller.get_current_price()}")
                    
                    # Ghi log thông tin MA nếu có
                    if 'short_ma' in analysis and 'long_ma' in analysis:
                        # Xác định số chữ số thập phân phù hợp dựa trên giá trị
                        short_ma = analysis['short_ma']
                        decimal_places = 5  # Mặc định 5 chữ số thập phân cho DOGE
                        
                        if short_ma >= 1000:  # BTC và các coin đắt tiền
                            decimal_places = 2
                        elif short_ma >= 100:  # ETH và các coin trung bình
                            decimal_places = 3
                        elif short_ma >= 1:  # Các coin giá thấp hơn
                            decimal_places = 4
                            
                        format_str = f"{{:.{decimal_places}f}}"
                        logger.important(f"📈 MA ngắn: {format_str.format(analysis['short_ma'])}, MA dài: {format_str.format(analysis['long_ma'])}")
                    elif 'rsi' in analysis:
                        logger.important(f"📈 RSI: {analysis['rsi']:.2f}")
                    
                    # Đăng ký tín hiệu để hiển thị trên biểu đồ
                    if analysis['signal'] == 'BUY':
                        self.market_controller.register_buy_signal(current_time, self.market_controller.get_current_price())
                    elif analysis['signal'] == 'SELL':
                        self.market_controller.register_sell_signal(current_time, self.market_controller.get_current_price())
                
                # Thực hiện giao dịch nếu có tín hiệu và đang ở chế độ LIVE
                if analysis['signal'] in ['BUY', 'SELL'] and not Config.DEMO_MODE:
                    try:
                        # THÊM MỚI: Kiểm tra số lượng vị thế mở hiện tại
                        open_positions = self.position_controller.get_open_positions(symbol)
                        if len(open_positions) >= Config.MAX_OPEN_TRADES and analysis['signal'] == 'BUY':
                            logger.warning(f"Bỏ qua tín hiệu MUA - Đã đạt giới hạn vị thế mở tối đa ({len(open_positions)}/{Config.MAX_OPEN_TRADES})")
                            return
                        
                        # CHỈNH SỬA: Kiểm tra thời gian từ vị thế cuối cùng thay vì tín hiệu cuối
                        if analysis['signal'] == 'BUY':
                            current_time = datetime.now()
                            # Kiểm tra trong position_controller xem có vị thế nào được mở gần đây không
                            if symbol in self.position_controller.last_position_time:
                                last_position_time = self.position_controller.last_position_time[symbol]
                                time_diff = (current_time - last_position_time).total_seconds() / 60.0
                                if time_diff < Config.MIN_TIME_BETWEEN_POSITIONS:
                                    logger.warning(f"Bỏ qua tín hiệu MUA - Đã mở vị thế trước đó cách đây {time_diff:.1f} phút (cần chờ tối thiểu {Config.MIN_TIME_BETWEEN_POSITIONS} phút)")
                                    return
                        
                        # Tính position_size với tối ưu thời gian
                        base_position_size = self.position_controller.calculate_position_size(symbol, Config.RISK_PERCENT_PER_TRADE)
                        
                        # Điều chỉnh kích thước vị thế dựa trên phân tích thời gian
                        position_size_factor = self.timing_optimizer.get_position_size_factor()
                        position_size = base_position_size * position_size_factor
                        
                        if position_size_factor != 1.0:
                            logger.info(f"Điều chỉnh kích thước vị thế: {base_position_size:.4f} -> {position_size:.4f} (hệ số: {position_size_factor:.2f})")
                        
                        # THÊM MỚI: Kiểm tra thanh khoản trước khi thực hiện giao dịch
                        if Config.CHECK_LIQUIDITY:
                            # Kiểm tra thanh khoản với kích thước giao dịch dự kiến
                            liquidity_ok = self.market_controller.is_liquidity_sufficient(symbol, position_size)
                            if not liquidity_ok:
                                logger.warning(f"Bỏ qua giao dịch do thanh khoản không đủ cho {symbol} với kích thước {position_size}")
                                return
                        
                        if position_size and analysis['signal'] == 'BUY':
                            order = self.trade_controller.trade_executor.place_market_buy(symbol, position_size)
                            if order:
                                entry_price = float(order['fills'][0]['price'])
                                
                                # Tính toán phí từ thông tin fills
                                fee_amount = 0
                                for fill in order.get('fills', []):
                                    if 'commission' in fill:
                                        fee_amount += float(fill['commission'])
                                
                                # Tính kích thước thực tế từ fills (thay vì chỉ trừ phí)
                                actual_quantity = 0
                                for fill in order.get('fills', []):
                                    actual_quantity += float(fill.get('qty', 0))
                                
                                # Tạo vị thế mới với trailing stop và lưu thông tin phí
                                position = self.position_controller.create_position(
                                    symbol,
                                    entry_price,
                                    actual_quantity,  # Sử dụng số lượng thực tế từ lệnh
                                    fee=fee_amount
                                )
                                
                                # Ghi lại giao dịch với thông tin phí
                                self.trade_controller.trade_tracker.add_trade(
                                    symbol, 'BUY', actual_quantity, entry_price, 
                                    order['orderId'], fee=fee_amount
                                )
                                
                                logger.important(f"Giá vào lệnh: {entry_price}, Stop Loss: {position.stop_loss}, Take Profit: {position.take_profit}, Phí: {fee_amount}")
                        
                        elif position_size and analysis['signal'] == 'SELL':
                            # NÂNG CẤP: Đóng vị thế thông minh dựa trên độ mạnh tín hiệu
                            sell_strength = 0
                            sell_confidence = 0
                            
                            # Nếu có chế độ Enhanced Strategy, lấy độ mạnh tín hiệu từ đó
                            if hasattr(self.strategy, 'sell_signal_strength'):
                                sell_strength = getattr(self.strategy, 'sell_signal_strength', 0)
                                sell_confidence = getattr(self.strategy, 'sell_signal_confidence', 0)
                            else:
                                # Nếu không có thông tin từ strategy, tính dựa trên số lượng tín hiệu bán
                                sell_signals = analysis.get('sell_signals', 0)
                                if sell_signals >= 3:
                                    sell_strength = 8.0  # Tín hiệu bán mạnh
                                    sell_confidence = 0.8
                                elif sell_signals >= 2:
                                    sell_strength = 6.0  # Tín hiệu bán trung bình
                                    sell_confidence = 0.6
                                else:
                                    sell_strength = 4.0  # Tín hiệu bán yếu
                                    sell_confidence = 0.4
                                    
                            # Sử dụng phương thức smart_close_positions để đóng vị thế thông minh
                            closed_count = self.position_controller.smart_close_positions(
                                symbol, 
                                self.market_controller.get_current_price(),
                                sell_strength=sell_strength,
                                sell_confidence=sell_confidence
                            )
                            
                            if closed_count > 0:
                                logger.important(f"💰 {self._get_mode_indicator()} Đã đóng {closed_count} vị thế cho {symbol} tại giá {self.market_controller.get_current_price()}")
                    except Exception as e:
                        logger.error(f"Lỗi khi đóng vị thế thông minh: {e}")
                
                # Trong chế độ DEMO, chỉ ghi lại giao dịch
                elif analysis['signal'] in ['BUY', 'SELL'] and Config.DEMO_MODE:
                    try:
                        # THÊM MỚI: Kiểm tra số lượng vị thế mở hiện tại
                        open_positions = self.position_controller.get_open_positions(symbol)
                        if len(open_positions) >= Config.MAX_OPEN_TRADES and analysis['signal'] == 'BUY':
                            logger.warning(f"[DEMO] Bỏ qua tín hiệu MUA - Đã đạt giới hạn vị thế mở tối đa ({len(open_positions)}/{Config.MAX_OPEN_TRADES})")
                            return
                        
                        # CHỈNH SỬA: Kiểm tra thời gian từ vị thế cuối cùng thay vì tín hiệu cuối
                        if analysis['signal'] == 'BUY':
                            current_time = datetime.now()
                            # Kiểm tra trong position_controller xem có vị thế nào được mở gần đây không
                            if symbol in self.position_controller.last_position_time:
                                last_position_time = self.position_controller.last_position_time[symbol]
                                time_diff = (current_time - last_position_time).total_seconds() / 60.0
                                if time_diff < Config.MIN_TIME_BETWEEN_POSITIONS:
                                    logger.warning(f"[DEMO] Bỏ qua tín hiệu MUA - Đã mở vị thế trước đó cách đây {time_diff:.1f} phút (cần chờ tối thiểu {Config.MIN_TIME_BETWEEN_POSITIONS} phút)")
                                    return
                        
                        # Tính position_size với tối ưu thời gian
                        base_position_size = self.position_controller.calculate_position_size(symbol, Config.RISK_PERCENT_PER_TRADE)
                        
                        # Kiểm tra base_position_size trước khi điều chỉnh
                        if base_position_size is None:
                            logger.warning(f"Kích thước vị thế cơ sở là None, sử dụng giá trị mặc định 0.001")
                            base_position_size = 0.001
                        
                        # Điều chỉnh kích thước vị thế dựa trên phân tích thời gian
                        position_size_factor = self.timing_optimizer.get_position_size_factor()
                        position_size = base_position_size * position_size_factor
                        
                        if position_size_factor != 1.0:
                            logger.info(f"[DEMO] Điều chỉnh kích thước vị thế: {base_position_size:.4f} -> {position_size:.4f} (hệ số: {position_size_factor:.2f})")
                        
                        # THÊM MỚI: Kiểm tra thanh khoản ngay cả trong chế độ DEMO
                        if Config.CHECK_LIQUIDITY:
                            # Kiểm tra thanh khoản với kích thước giao dịch dự kiến
                            liquidity_ok = self.market_controller.is_liquidity_sufficient(symbol, position_size)
                            if not liquidity_ok:
                                logger.warning(f"[DEMO] Bỏ qua giao dịch do thanh khoản không đủ cho {symbol} với kích thước {position_size}")
                                return
                        
                        if position_size and analysis['signal'] == 'BUY':
                            entry_price = self.market_controller.get_current_price()
                            
                            # Tạo vị thế mới với trailing stop
                            position = self.position_controller.create_position(
                                symbol,
                                entry_price,
                                position_size
                            )
                            
                            # Ghi lại giao dịch
                            self.trade_controller.trade_tracker.add_trade(symbol, 'BUY', position_size, entry_price)
                            logger.important(f"🔄 {self._get_mode_indicator()} BUY {position_size} {symbol} tại giá {entry_price}")
                            
                        elif position_size and analysis['signal'] == 'SELL':
                            # Đóng tất cả vị thế mở
                            closed_count = self.position_controller.close_all_positions(symbol, self.market_controller.get_current_price())
                            
                            if closed_count == 0:  # Nếu không có vị thế nào được đóng
                                logger.warning(f"{self._get_mode_indicator()} Nhận tín hiệu SELL nhưng không có vị thế nào để đóng cho {symbol}")
                            else:
                                logger.important(f"🔄 {self._get_mode_indicator()} Đã đóng {closed_count} vị thế cho {symbol} tại giá {self.market_controller.get_current_price()}")
                                
                    except Exception as e:
                        logger.error(f"Error recording demo trade: {e}")
    
        except Exception as e:
            logger.error(f"Error in analyze_and_trade: {e}")
    
    def reinitialize_strategy(self):
        """Khởi tạo lại chiến lược với tham số mới từ Config"""
        try:
            from config.settings import Config
            
            with self.lock:
                # Lấy tham số mới từ Config
                strategy_name = Config.STRATEGY_NAME
                
                # Tạo một đối tượng chiến lược mới
                from strategies.strategy_factory import StrategyFactory
                new_strategy = StrategyFactory.create_strategy(
                    strategy_name,
                    self.market_controller.market_data_obj,
                    self.trade_controller.trade_executor
                )
                
                # Thay thế chiến lược hiện tại
                self.strategy = new_strategy
                
                # Gọi phương thức on_params_updated nếu có
                if hasattr(self.strategy, 'on_params_updated'):
                    self.strategy.on_params_updated()
                    
                logger.important(f"Đã khởi tạo lại chiến lược {strategy_name} với tham số mới")
                return True
        except Exception as e:
            logger.error(f"Lỗi khi khởi tạo lại chiến lược: {e}")
            return False
    
    # --- Các phương thức cho giao diện GUI ---
    
    def get_market_data(self):
        """Lấy dữ liệu thị trường cho UI"""
        return self.market_controller.get_market_data()
    
    def get_analysis_data(self):
        """Lấy kết quả phân tích cho UI"""
        return self.market_controller.get_analysis_data()
    
    def get_recent_trades(self, limit=10):
        """Lấy danh sách giao dịch gần đây cho UI"""
        return self.trade_controller.get_recent_trades(limit)
    
    def get_pnl_data(self):
        """Lấy dữ liệu lãi/lỗ cho UI"""
        return self.trade_controller.get_pnl_data()
    
    def get_signal_history(self, limit=None):
        """Lấy lịch sử tín hiệu cho UI
        
        Parameters:
        -----------
        limit : int, optional
            Số lượng tín hiệu tối đa cần trả về. Mặc định trả về tất cả tín hiệu.
            
        Returns:
        --------
        list
            Danh sách tín hiệu giao dịch
        """
        with self.lock:
            signals = list(self.recent_signals)
            if limit is not None and isinstance(limit, int) and limit > 0:
                return signals[:limit]
            return signals
    
    def get_open_orders(self):
        """Lấy danh sách lệnh đang mở cho UI"""
        return self.trade_controller.get_open_orders()
    
    def get_chart_data(self, timeframe="1m", candle_count=100, include_ohlc=False):
        """Lấy dữ liệu biểu đồ cho UI"""
        return self.market_controller.get_chart_data(timeframe, candle_count, include_ohlc)
    
    def get_signal_data(self, timeframe="1m", candle_count=100):
        """Lấy dữ liệu tín hiệu cho biểu đồ"""
        return self.market_controller.get_signal_data(timeframe, candle_count)
    
    def get_signals(self, limit=20):
        """
        Lấy danh sách tín hiệu giao dịch gần đây
        
        Parameters:
        -----------
        limit : int or None, optional
            Số lượng tín hiệu tối đa để trả về. Nếu là None, trả về tất cả tín hiệu.
        
        Returns:
        --------
        list
            Danh sách tín hiệu giao dịch
        """
        try:
            # Lấy tất cả tín hiệu từ TradeController
            all_signals = self.trade_controller.get_signals()
            
            # Sắp xếp tín hiệu theo thời gian giảm dần (mới nhất trước)
            all_signals.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
            
            # Trả về số lượng tín hiệu tùy theo limit
            if limit is None:
                return all_signals
            else:
                return all_signals[:limit]
        except Exception as e:
            logger.error(f"Lỗi khi lấy tín hiệu: {e}")
            return []

    # --- Phương thức cấu hình ---
    
    def get_api_config(self):
        """Lấy cấu hình API"""
        return self.settings_controller.get_api_config()
    
    def save_api_config(self, api_key, api_secret):
        """Lưu cấu hình API"""
        return self.settings_controller.save_api_config(api_key, api_secret)
    
    def test_connection(self):
        """Kiểm tra kết nối tới Binance API"""
        return self.settings_controller.test_connection()
    
    def get_trading_params(self):
        """Lấy tham số giao dịch"""
        return self.settings_controller.get_trading_params()
    
    def save_trading_params(self, symbol, quantity):
        """Lưu tham số giao dịch"""
        return self.settings_controller.save_trading_params(symbol, quantity)
    
    def get_strategy_settings(self):
        """Lấy cài đặt chiến lược"""
        return self.settings_controller.get_strategy_settings()
    
    def save_strategy_settings(self, strategy, short_ma, long_ma, rsi_period):
        """Lưu cài đặt chiến lược"""
        return self.settings_controller.save_strategy_settings(strategy, short_ma, long_ma, rsi_period)
    
    def get_risk_settings(self):
        """Lấy cài đặt quản lý rủi ro"""
        return self.settings_controller.get_risk_settings()
    
    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop=False):
        """Lưu cài đặt quản lý rủi ro"""
        return self.settings_controller.save_risk_settings(risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop)
    
    def get_mode(self):
        """Lấy chế độ bot (DEMO/LIVE)"""
        return self.settings_controller.get_mode()
    
    def set_mode(self, is_demo):
        """Đặt chế độ bot (DEMO/LIVE)"""
        return self.settings_controller.set_mode(is_demo)
    
    # --- Phương thức giao dịch thủ công cho GUI ---
    def execute_buy(self, quantity=None):
        """Thực hiện lệnh mua thủ công"""
        try:
            # Nếu không truyền quantity, sẽ tính theo rủi ro và có điều chỉnh thời điểm
            if quantity is None:
                symbol = self.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
                risk_percent = self.settings_controller.get_risk_settings().get('risk_percent', 1.0)
                
                # Lấy thông tin vị thế với điều chỉnh thời điểm
                position_info = self.calculate_position_size_with_timing(symbol, risk_percent)
                quantity = position_info['adjusted_size']
                
                # Log thông tin điều chỉnh
                if position_info['factor'] != 1.0:
                    logger.info(f"Điều chỉnh vị thế: {position_info['base_size']:.6f} -> {quantity:.6f} (hệ số: {position_info['factor']:.2f}x)")
            
            result = self.trade_controller.execute_buy(quantity)
            
            # Ghi log với chỉ số chế độ động
            if isinstance(result, dict) and result.get('success'):
                mode = self._get_mode_indicator()
                logger.important(f"🔄 {mode} Mua thủ công {quantity} {result.get('symbol', 'unknown')} tại giá {result.get('price', 0)}")
            
            if isinstance(result, dict) and 'success' in result and result['success'] == False:
                logger.warning(f"Buy execution returned error: {result.get('error', 'Unknown error')}")
            
            return result
        except Exception as e:
            logger.error(f"Exception in execute_buy: {str(e)}")
            return {'success': False, 'error': f"Lỗi: {str(e)}"}

    def execute_sell(self, quantity):
        """Thực hiện lệnh bán thủ công"""
        try:
            result = self.trade_controller.execute_sell(quantity)
            
            # Ghi log với chỉ số chế độ động
            if isinstance(result, dict) and result.get('success'):
                mode = self._get_mode_indicator()
                logger.important(f"🔄 {mode} Bán thủ công {quantity} {result.get('symbol', 'unknown')} tại giá {result.get('price', 0)}")
            
            # Log the result for debugging
            if isinstance(result, dict) and 'success' in result and result['success'] == False:
                logger.warning(f"Sell execution returned error: {result.get('error', 'Unknown error')}")
                
            return result
        except Exception as e:
            logger.error(f"Exception in execute_sell: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_current_price(self):
        """Lấy giá hiện tại của symbol đang giao dịch"""
        market_data = self.market_controller.get_market_data()
        if (market_data and 'price' in market_data and market_data['price'] > 0):
            return float(market_data['price'])
            
        # Nếu không lấy được từ market_data, thử lấy từ market_controller.current_price
        price = self.market_controller.get_current_price()
        if price and price > 0:
            return float(price)
            8
        # Nếu vẫn không được, thử lấy từ API trực tiếp
        try:
            symbol = self.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            if ticker and 'price' in ticker:
                price = float(ticker['price'])
                if price > 0:
                    return price
        except Exception as e:
            logger.warning(f"Không thể lấy giá từ API: {e}")
            
        # Nếu tất cả đều thất bại, log cảnh báo và return None
        logger.warning("Không thể lấy giá hiện tại cho DOGEUSDT, không thể thực hiện giao dịch")
        return None
        
    # --- Thêm các phương thức liên quan đến vị thế ---
        
    def get_open_positions(self, symbol=None):
        """Lấy danh sách các vị thế đang mở"""
        return self.position_controller.get_open_positions(symbol)
    
    def get_closed_positions(self, symbol=None):
        """Lấy danh sách các vị thế đã đóng"""
        return self.position_controller.get_closed_positions(symbol)
    
    def get_position_data(self):
        """Lấy dữ liệu vị thế cho GUI"""
        return self.position_controller.get_position_data()
    
    # --- Reset methods ---

    def reset_trade_history(self):
        """Reset trade history"""
        return self.trade_controller.reset_trades()
    
    def reset_positions(self):
        """Reset all positions"""
        return self.position_controller.reset_positions()
    
    def reset_signals(self):
        """Reset signal history"""
        with self.lock:
            self.recent_signals.clear()
        logger.important("Signal history has been reset")
        return True
    
    def reset_pnl(self):
        """Đặt lại thông tin lãi/lỗ về 0"""
        try:
            # Reset các biến theo dõi lãi/lỗ
            if hasattr(self, 'trade_controller') and self.trade_controller:
                # Reset trong trade_controller
                if hasattr(self.trade_controller, 'trade_tracker'):
                    self.trade_controller.trade_tracker.reset_performance_stats()
                
            # Thêm reset cho các thành phần khác nếu cần
            
            # Ghi log
            logger.info("Đã reset thông tin lãi/lỗ về 0")
            return True
        except Exception as e:
            logger.error(f"Lỗi khi reset lãi/lỗ: {e}")
            return False
    
    def reset_all_history(self):
        """Reset all trading history, positions and signals"""
        results = [
            self.reset_trade_history(),
            self.reset_positions(),
            self.reset_signals()
        ]
        return all(results)
    
    # Thêm phương thức mới để chạy backtest từ giao diện

    def run_backtest(self, strategy_name, symbol, timeframe, start_date, end_date, params):
        """Chạy backtest từ giao diện"""
        try:
            import logging
            from backtest.backtest_runner import BacktestRunner
            
            # Đảm bảo luôn có strategy_name và luôn sử dụng Enhanced
            if not strategy_name or strategy_name.strip() == '':
                strategy_name = 'enhanced'
            
            # Tạm thời giảm cấp độ log trong quá trình backtest để tránh spam console
            original_levels = {}
            for handler in logger.handlers:
                original_levels[handler] = handler.level
                handler.setLevel(logging.WARNING)  # Chỉ hiển thị warning và error
            
            try:
                runner = BacktestRunner(self.client)
                results = runner.run_test(
                    strategy_name, 
                    symbol, 
                    timeframe, 
                    start_date, 
                    end_date, 
                    params
                )
                
                return results
            finally:
                # Khôi phục cấp độ log ban đầu sau khi hoàn tất
                for handler, level in original_levels.items():
                    handler.setLevel(level)
                    
        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            return None
            
    def get_backtest_results_path(self):
        """Lấy đường dẫn đến thư mục kết quả backtest"""
        import os
        
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "backtest_results")
        os.makedirs(path, exist_ok=True)
        return path

    def analyze_backtest_results(self, backtest_results):
        """Phân tích nâng cao kết quả backtest"""
        try:
            symbol = self.settings_controller.get_trading_params()['symbol']
            
            # Xác định timeframe từ dữ liệu hoặc cài đặt
            timeframe = "1h"  # Mặc định
            chart_data = self.market_controller.get_chart_data()
            if (chart_data and 'timeframe' in chart_data):
                timeframe = chart_data['timeframe']
            
            # Lấy thông tin chiến lược
            strategy_settings = self.settings_controller.get_strategy_settings()
            strategy_name = Config.STRATEGY_NAME if hasattr(Config, 'STRATEGY_NAME') else "moving_average"
            
            # Tạo strategy_params dựa trên loại chiến lược
            strategy_params = {}
            if (strategy_name == "moving_average"):
                strategy_params = {
                    'short_window': strategy_settings.get('short_ma_period', 9),
                    'long_window': strategy_settings.get('long_ma_period', 20)
                }
            elif (strategy_name == "rsi"):
                strategy_params = {
                    'period': strategy_settings.get('rsi_period', 14),
                    'overbought': Config.RSI_OVERBOUGHT if hasattr(Config, 'RSI_OVERBOUGHT') else 70,
                    'oversold': Config.RSI_OVERSOLD if hasattr(Config, 'RSI_OVERSOLD') else 30
                }
            
            # Phân tích kết quả backtest
            analysis_results = self.advanced_analyzer.analyze_backtest_results(
                backtest_results,
                symbol,
                timeframe,
                strategy_name,
                strategy_params
            )
            
            return analysis_results
        except Exception as e:
            logger.error(f"Error analyzing backtest results: {e}")
            return {"success": False, "message": f"Lỗi phân tích: {str(e)}"}
    
    def generate_advanced_report(self, analysis_results, symbol, timeframe, strategy_name):
        """Tạo báo cáo phân tích nâng cao"""
        return self.advanced_analyzer.generate_advanced_report(
            analysis_results, symbol, timeframe, strategy_name
        )
        
    def get_adaptive_status(self):
        """Lấy trạng thái hệ thống tham số động"""
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return {
                'enabled': False,
                'initialized': False,
                'current_regime': None,
                'message': 'Chức năng thích ứng chưa được khởi tạo',
                'available_regimes': []
            }
            
        if not self.adaptive_integration.initialized:
            return {
                'enabled': False,
                'initialized': False,
                'current_regime': None,
                'message': 'Chức năng thích ứng chưa được khởi tạo',
                'available_regimes': []
            }
            
        # Lấy tất cả thông tin về các giai đoạn thị trường có thể có
        all_regimes = self.adaptive_integration.get_all_regimes() if hasattr(self.adaptive_integration, 'get_all_regimes') else []
        
        # Danh sách tên các giai đoạn
        available_regimes = [regime['regime_name'] for regime in all_regimes if 'regime_name' in regime]
        
        # Nếu không có dữ liệu từ hàm trên, sử dụng danh sách mặc định
        if not available_regimes:
            available_regimes = [
                "Tăng giá ổn định",
                "Tăng giá biến động cao",
                "Giảm giá ổn định",
                "Giảm giá biến động cao",
                "Sideway biến động thấp",
                "Sideway biến động cao"
            ]
        
        return {
            'enabled': self.adaptive_integration.enabled,
            'initialized': self.adaptive_integration.initialized,
            'current_regime': self.adaptive_integration.get_current_regime(),
            'market_conditions': self.adaptive_integration.get_market_conditions(),
            'available_regimes': available_regimes,
            'regimes_data': all_regimes
        }
        
    def set_adaptive_mode(self, enabled=True, update_interval_minutes=None):
        """Bật/tắt chế độ tham số động và cập nhật thời gian cập nhật"""
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return False
        
        # Cập nhật thời gian nếu được chỉ định
        if update_interval_minutes is not None and hasattr(self.adaptive_integration, 'set_update_interval'):
            self.adaptive_integration.set_update_interval(update_interval_minutes)
        
        return self.adaptive_integration.set_enabled(enabled)
        
    def detect_market_regime(self, force_update=False):
        """Phát hiện giai đoạn thị trường thủ công"""
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return {
                'success': False,
                'message': 'Chức năng thích ứng chưa được khởi tạo'
            }
        return self.adaptive_integration.manual_detect_regime(force_update)
        
    def get_regime_history(self):
        """Lấy lịch sử thay đổi giai đoạn thị trường"""
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return []
        return self.adaptive_integration.get_regime_change_history()
    
    def process_signals(self):
        """Xử lý các tín hiệu giao dịch"""
        # Kiểm tra thời điểm giao dịch trước khi xử lý tín hiệu
        should_trade, reason = self.timing_optimizer.should_trade_now()
        if not should_trade:
            logger.warning(f"Bỏ qua tín hiệu giao dịch: {reason}")
            return
        
        # Lấy kích thước vị thế với tối ưu thời gian
        position_info = self.calculate_position_size_with_timing(
            Config.TRADING_SYMBOL, 
            Config.RISK_PERCENT_PER_TRADE
        )
        
        # Log thông tin điều chỉnh nếu cần
        if position_info['factor'] != 1.0:
            logger.info(f"Điều chỉnh kích thước vị thế: {position_info['factor']:.2f}x (dựa trên phân tích thời điểm)")
        
    def get_trade_history(self):
        """Lấy lịch sử giao dịch để phân tích"""
        return self.trade_controller.get_recent_trades(limit=100)
    
    def get_user_spot_balances(self):
        """Lấy tất cả số dư spot từ tài khoản Binance"""
        try:
            if not self.client or not self.client.API_KEY:
                logger.warning("Không thể lấy số dư spot: Chưa kết nối API")
                return []
                
            # Lấy thông tin tài khoản từ API
            account_info = self.client.get_account()
            
            # Lọc các coin có số dư > 0
            balances = [
                {
                    'asset': balance['asset'],
                    'free': float(balance['free']),
                    'locked': float(balance['locked']),
                    'total': float(balance['free']) + float(balance['locked'])
                }
                for balance in account_info['balances']
                if float(balance['free']) > 0 or float(balance['locked']) > 0
            ]
            
            # Sắp xếp theo tổng số dư giảm dần
            balances.sort(key=lambda x: x['total'], reverse=True)
            
            # Lấy giá trị USD cho từng coin
            for balance in balances:
                try:
                    if balance['asset'] == 'USDT':
                        balance['usd_value'] = balance['total']
                    else:
                        # Lấy giá với USDT
                        try:
                            symbol = f"{balance['asset']}USDT"
                            ticker = self.client.get_symbol_ticker(symbol=symbol)
                            price = float(ticker['price'])
                            balance['usd_value'] = balance['total'] * price
                        except:
                            # Thử với BUSD nếu không có cặp USDT
                            try:
                                symbol = f"{balance['asset']}BUSD"
                                ticker = self.client.get_symbol_ticker(symbol=symbol)
                                price = float(ticker['price'])
                                balance['usd_value'] = balance['total'] * price
                            except:
                                balance['usd_value'] = 0
                except Exception as e:
                    logger.debug(f"Không thể lấy giá cho {balance['asset']}: {e}")
                    balance['usd_value'] = 0
            
            return balances
        except Exception as e:
            logger.error(f"Lỗi khi lấy số dư spot: {e}")
            return []

    def get_available_trading_pairs(self):
        """Lấy danh sách các cặp giao dịch có thể chạy demo từ số dư spot"""
        try:
            # Lấy số dư spot
            balances = self.get_user_spot_balances()
            
            # Lấy thông tin exchange info từ Binance để biết các cặp giao dịch khả dụng
            exchange_info = self.client.get_exchange_info()
            
            # Lấy ticker prices
            all_tickers = self.client.get_all_tickers()
            price_dict = {ticker['symbol']: float(ticker['price']) for ticker in all_tickers}
            
            # Tạo danh sách các cặp có thể giao dịch
            available_pairs = []
            
            # Lọc các asset có số dư > 0
            assets_with_balance = [balance['asset'] for balance in balances if balance['total'] > 0]
            
            # Tìm các cặp giao dịch khả dụng
            for symbol_info in exchange_info['symbols']:
                symbol = symbol_info['symbol']
                base_asset = symbol_info['baseAsset']
                quote_asset = symbol_info['quoteAsset']
                
                # Chỉ quan tâm các cặp với USDT hoặc BUSD
                if quote_asset in ['USDT', 'BUSD'] and base_asset in assets_with_balance:
                    # Kiểm tra xem cặp này có thể giao dịch không
                    if symbol_info['status'] == 'TRADING':
                        # Lấy giá hiện tại
                        price = price_dict.get(symbol, 0)
                        
                        # Tìm số dư cho asset này
                        for balance in balances:
                            if balance['asset'] == base_asset:
                                # Lấy 24h volume từ ticker
                                try:
                                    ticker_24h = self.client.get_ticker(symbol=symbol)
                                    volume_24h = float(ticker_24h['volume']) * price
                                except:
                                    volume_24h = 0
                                
                                # Nếu khối lượng giao dịch 24h đủ lớn
                                if volume_24h >= Config.MIN_VOLUME_24H:
                                    available_pairs.append({
                                        'symbol': symbol,
                                        'asset': base_asset,
                                        'quote': quote_asset,
                                        'balance': balance['total'],
                                        'usd_value': balance['usd_value'],
                                        'price': price,
                                        'volume_24h': volume_24h
                                    })
                                break
            
            # Sắp xếp theo giá trị USD giảm dần
            available_pairs.sort(key=lambda x: x['usd_value'], reverse=True)
            
            return available_pairs
        except Exception as e:
            logger.error(f"Lỗi khi lấy danh sách cặp giao dịch: {e}")
            return []

    def calculate_position_size_with_timing(self, symbol, risk_percent):
        """Tính toán kích thước vị thế với điều chỉnh thời điểm"""
        try:
            # Tính toán kích thước vị thế cơ sở
            base_size = self.position_controller.calculate_position_size(symbol, risk_percent)
            
            # Đảm bảo base_size luôn là một số hợp lệ
            if base_size is None or base_size <= 0:
                base_size = 0.001  # Giá trị mặc định an toàn
                logger.warning(f"Sử dụng kích thước vị thế mặc định: {base_size}")
            
            # Lấy hệ số điều chỉnh từ timing optimizer
            factor = self.timing_optimizer.get_position_size_factor()
            if factor is None:
                factor = 1.0  # Giá trị mặc định nếu timing optimizer trả về None
                logger.warning("Timing optimizer trả về hệ số None, sử dụng hệ số mặc định 1.0")
            
            # Điều chỉnh kích thước vị thế
            adjusted_size = base_size * factor
            
            # Đảm bảo kết quả là số dương
            if adjusted_size <= 0:
                adjusted_size = 0.001
                logger.warning(f"Kích thước vị thế sau điều chỉnh không hợp lệ, sử dụng giá trị mặc định: {adjusted_size}")
            
            return {
                'base_size': base_size,
                'adjusted_size': adjusted_size,
                'factor': factor
            }
        except Exception as e:
            logger.error(f"Lỗi khi tính toán kích thước vị thế: {e}")
            return {
                'base_size': 0.001,  # Mặc định
                'adjusted_size': 0.001,
                'factor': 1.0
            }
    
    def save_signals_to_json(self, filename=None):
        """Lưu lịch sử tín hiệu vào file JSON để phân tích sau này"""
        try:
            import json
            from datetime import datetime
            import os
            
            # Tạo thư mục data nếu chưa tồn tại
            data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'signals')
            os.makedirs(data_dir, exist_ok=True)
            
            # Tạo tên file mặc định nếu không có
            if not filename:
                current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
                symbol = self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN')
                filename = f"signals_{symbol}_{current_time}.json"
            
            # Lấy danh sách tín hiệu
            signals = list(self.recent_signals)
            
            # Thêm metadata
            data_to_save = {
                'metadata': {
                    'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN'),
                    'strategy': Config.STRATEGY_NAME,
                    'count': len(signals)
                },
                'signals': signals
            }
            
            # Lưu vào file
            filepath = os.path.join(data_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=4, default=str)
            
            logger.info(f"Đã lưu {len(signals)} tín hiệu vào {filepath}")
            return {
                'success': True,
                'filepath': filepath,
                'count': len(signals)
            }
        except Exception as e:
            logger.error(f"Lỗi khi lưu tín hiệu: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def load_signals_from_json(self, filepath):
        """Tải lịch sử tín hiệu từ file JSON"""
        try:
            import json
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Đã tải {len(data.get('signals', []))} tín hiệu từ {filepath}")
            return data
        except Exception as e:
            logger.error(f"Lỗi khi tải tín hiệu: {e}")
            return None

    def get_usdt_balance(self):
        """Lấy số dư USDT từ tài khoản Binance
        
        Returns:
        --------
        float
            Số dư USDT có sẵn
        """
        return self.trade_controller.get_usdt_balance()
    
    def get_user_spot_balances(self):
        """Lấy tất cả số dư spot từ tài khoản Binance"""
        try:
            if not self.client or not self.client.API_KEY:
                logger.warning("Không thể lấy số dư spot: Chưa kết nối API")
                return []
                
            # Lấy thông tin tài khoản từ API
            account_info = self.client.get_account()
            
            # Lọc các coin có số dư > 0
            balances = [
                {
                    'asset': balance['asset'],
                    'free': float(balance['free']),
                    'locked': float(balance['locked']),
                    'total': float(balance['free']) + float(balance['locked'])
                }
                for balance in account_info['balances']
                if float(balance['free']) > 0 or float(balance['locked']) > 0
            ]
            
            # Sắp xếp theo tổng số dư giảm dần
            balances.sort(key=lambda x: x['total'], reverse=True)
            
            # Lấy giá trị USD cho từng coin
            for balance in balances:
                try:
                    if balance['asset'] == 'USDT':
                        balance['usd_value'] = balance['total']
                    else:
                        # Lấy giá với USDT
                        try:
                            symbol = f"{balance['asset']}USDT"
                            ticker = self.client.get_symbol_ticker(symbol=symbol)
                            price = float(ticker['price'])
                            balance['usd_value'] = balance['total'] * price
                        except:
                            # Thử với BUSD nếu không có cặp USDT
                            try:
                                symbol = f"{balance['asset']}BUSD"
                                ticker = self.client.get_symbol_ticker(symbol=symbol)
                                price = float(ticker['price'])
                                balance['usd_value'] = balance['total'] * price
                            except:
                                balance['usd_value'] = 0
                except Exception as e:
                    logger.debug(f"Không thể lấy giá cho {balance['asset']}: {e}")
                    balance['usd_value'] = 0
            
            return balances
        except Exception as e:
            logger.error(f"Lỗi khi lấy số dư spot: {e}")
            return []

    def get_available_trading_pairs(self):
        """Lấy danh sách các cặp giao dịch có thể chạy demo từ số dư spot"""
        try:
            # Lấy số dư spot
            balances = self.get_user_spot_balances()
            
            # Lấy thông tin exchange info từ Binance để biết các cặp giao dịch khả dụng
            exchange_info = self.client.get_exchange_info()
            
            # Lấy ticker prices
            all_tickers = self.client.get_all_tickers()
            price_dict = {ticker['symbol']: float(ticker['price']) for ticker in all_tickers}
            
            # Tạo danh sách các cặp có thể giao dịch
            available_pairs = []
            
            # Lọc các asset có số dư > 0
            assets_with_balance = [balance['asset'] for balance in balances if balance['total'] > 0]
            
            # Tìm các cặp giao dịch khả dụng
            for symbol_info in exchange_info['symbols']:
                symbol = symbol_info['symbol']
                base_asset = symbol_info['baseAsset']
                quote_asset = symbol_info['quoteAsset']
                
                # Chỉ quan tâm các cặp với USDT hoặc BUSD
                if quote_asset in ['USDT', 'BUSD'] and base_asset in assets_with_balance:
                    # Kiểm tra xem cặp này có thể giao dịch không
                    if symbol_info['status'] == 'TRADING':
                        # Lấy giá hiện tại
                        price = price_dict.get(symbol, 0)
                        
                        # Tìm số dư cho asset này
                        for balance in balances:
                            if balance['asset'] == base_asset:
                                # Lấy 24h volume từ ticker
                                try:
                                    ticker_24h = self.client.get_ticker(symbol=symbol)
                                    volume_24h = float(ticker_24h['volume']) * price
                                except:
                                    volume_24h = 0
                                
                                # Nếu khối lượng giao dịch 24h đủ lớn
                                if volume_24h >= Config.MIN_VOLUME_24H:
                                    available_pairs.append({
                                        'symbol': symbol,
                                        'asset': base_asset,
                                        'quote': quote_asset,
                                        'balance': balance['total'],
                                        'usd_value': balance['usd_value'],
                                        'price': price,
                                        'volume_24h': volume_24h
                                    })
                                break
            
            # Sắp xếp theo giá trị USD giảm dần
            available_pairs.sort(key=lambda x: x['usd_value'], reverse=True)
            
            return available_pairs
        except Exception as e:
            logger.error(f"Lỗi khi lấy danh sách cặp giao dịch: {e}")
            return []

    def calculate_position_size_with_timing(self, symbol, risk_percent):
        """Tính toán kích thước vị thế với điều chỉnh thời điểm"""
        try:
            # Tính toán kích thước vị thế cơ sở
            base_size = self.position_controller.calculate_position_size(symbol, risk_percent)
            
            # Đảm bảo base_size luôn là một số hợp lệ
            if base_size is None or base_size <= 0:
                base_size = 0.001  # Giá trị mặc định an toàn
                logger.warning(f"Sử dụng kích thước vị thế mặc định: {base_size}")
            
            # Lấy hệ số điều chỉnh từ timing optimizer
            factor = self.timing_optimizer.get_position_size_factor()
            if factor is None:
                factor = 1.0  # Giá trị mặc định nếu timing optimizer trả về None
                logger.warning("Timing optimizer trả về hệ số None, sử dụng hệ số mặc định 1.0")
            
            # Điều chỉnh kích thước vị thế
            adjusted_size = base_size * factor
            
            # Đảm bảo kết quả là số dương
            if adjusted_size <= 0:
                adjusted_size = 0.001
                logger.warning(f"Kích thước vị thế sau điều chỉnh không hợp lệ, sử dụng giá trị mặc định: {adjusted_size}")
            
            return {
                'base_size': base_size,
                'adjusted_size': adjusted_size,
                'factor': factor
            }
        except Exception as e:
            logger.error(f"Lỗi khi tính toán kích thước vị thế: {e}")
            return {
                'base_size': 0.001,  # Mặc định
                'adjusted_size': 0.001,
                'factor': 1.0
            }
    
    def save_signals_to_json(self, filename=None):
        """Lưu lịch sử tín hiệu vào file JSON để phân tích sau này"""
        try:
            import json
            from datetime import datetime
            import os
            
            # Tạo thư mục data nếu chưa tồn tại
            data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'signals')
            os.makedirs(data_dir, exist_ok=True)
            
            # Tạo tên file mặc định nếu không có
            if not filename:
                current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
                symbol = self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN')
                filename = f"signals_{symbol}_{current_time}.json"
            
            # Lấy danh sách tín hiệu
            signals = list(self.recent_signals)
            
            # Thêm metadata
            data_to_save = {
                'metadata': {
                    'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN'),
                    'strategy': Config.STRATEGY_NAME,
                    'count': len(signals)
                },
                'signals': signals
            }
            
            # Lưu vào file
            filepath = os.path.join(data_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=4, default=str)
            
            logger.info(f"Đã lưu {len(signals)} tín hiệu vào {filepath}")
            return {
                'success': True,
                'filepath': filepath,
                'count': len(signals)
            }
        except Exception as e:
            logger.error(f"Lỗi khi lưu tín hiệu: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def load_signals_from_json(self, filepath):
        """Tải lịch sử tín hiệu từ file JSON"""
        try:
            import json
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Đã tải {len(data.get('signals', []))} tín hiệu từ {filepath}")
            return data
        except Exception as e:
            logger.error(f"Lỗi khi tải tín hiệu: {e}")
            return None

    def get_usdt_balance(self):
        """Lấy số dư USDT từ tài khoản Binance
        
        Returns:
        --------
        float
            Số dư USDT có sẵn
        """
        return self.trade_controller.get_usdt_balance()
    
    # Thêm phương thức đóng vị thế có lời
    def close_profitable_positions(self, min_profit_percent=0.5, symbol=None):
        """Đóng các vị thế có lời đạt ngưỡng cụ thể
        
        Args:
            min_profit_percent (float): Phần trăm lợi nhuận tối thiểu để đóng vị thế
            symbol (str, optional): Symbol cụ thể, mặc định là None (áp dụng cho tất cả)
            
        Returns:
            int: Số vị thế đã đóng
        """
        return self.position_controller.close_profitable_positions(symbol, min_profit_percent)
    
    def emergency_close_all_positions(self):
        """Đóng tất cả vị thế khẩn cấp
        
        Returns:
            dict: Kết quả với thông tin về số vị thế đã đóng và chi tiết
        """
        result = self.position_controller.emergency_close_all_positions()
        
        # Log thông báo kết quả
        if result['closed_count'] > 0:
            logger.critical(f"🚨 Đã đóng khẩn cấp {result['closed_count']}/{result['total_positions']} vị thế!")
        
        return result
    
    def calculate_position_size_with_timing(self, symbol, risk_percent):
        """Tính toán kích thước vị thế với điều chỉnh thời điểm"""
        try:
            # Tính toán kích thước vị thế cơ sở
            base_size = self.position_controller.calculate_position_size(symbol, risk_percent)
            
            # Đảm bảo base_size luôn là một số hợp lệ
            if base_size is None or base_size <= 0:
                base_size = 0.001  # Giá trị mặc định an toàn
                logger.warning(f"Sử dụng kích thước vị thế mặc định: {base_size}")
            
            # Lấy hệ số điều chỉnh từ timing optimizer
            factor = self.timing_optimizer.get_position_size_factor()
            if factor is None:
                factor = 1.0  # Giá trị mặc định nếu timing optimizer trả về None
                logger.warning("Timing optimizer trả về hệ số None, sử dụng hệ số mặc định 1.0")
            
            # Điều chỉnh kích thước vị thế
            adjusted_size = base_size * factor
            
            # Đảm bảo kết quả là số dương
            if adjusted_size <= 0:
                adjusted_size = 0.001
                logger.warning(f"Kích thước vị thế sau điều chỉnh không hợp lệ, sử dụng giá trị mặc định: {adjusted_size}")
            
            return {
                'base_size': base_size,
                'adjusted_size': adjusted_size,
                'factor': factor
            }
        except Exception as e:
            logger.error(f"Lỗi khi tính toán kích thước vị thế: {e}")
            return {
                'base_size': 0.001,  # Mặc định
                'adjusted_size': 0.001,
                'factor': 1.0
            }
    
    def save_signals_to_json(self, filename=None):
        """Lưu lịch sử tín hiệu vào file JSON để phân tích sau này"""
        try:
            import json
            from datetime import datetime
            import os
            
            # Tạo thư mục data nếu chưa tồn tại
            data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'signals')
            os.makedirs(data_dir, exist_ok=True)
            
            # Tạo tên file mặc định nếu không có
            if not filename:
                current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
                symbol = self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN')
                filename = f"signals_{symbol}_{current_time}.json"
            
            # Lấy danh sách tín hiệu
            signals = list(self.recent_signals)
            
            # Thêm metadata
            data_to_save = {
                'metadata': {
                    'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': self.settings_controller.get_trading_params().get('symbol', 'UNKNOWN'),
                    'strategy': Config.STRATEGY_NAME,
                    'count': len(signals)
                },
                'signals': signals
            }
            
            # Lưu vào file
            filepath = os.path.join(data_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=4, default=str)
            
            logger.info(f"Đã lưu {len(signals)} tín hiệu vào {filepath}")
            return {
                'success': True,
                'filepath': filepath,
                'count': len(signals)
            }
        except Exception as e:
            logger.error(f"Lỗi khi lưu tín hiệu: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def load_signals_from_json(self, filepath):
        """Tải lịch sử tín hiệu từ file JSON"""
        try:
            import json
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Đã tải {len(data.get('signals', []))} tín hiệu từ {filepath}")
            return data
        except Exception as e:
            logger.error(f"Lỗi khi tải tín hiệu: {e}")
            return None