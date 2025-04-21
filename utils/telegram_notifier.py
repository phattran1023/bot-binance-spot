import logging
import telegram
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
from config.settings import Config
import threading
import queue

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """
    Lớp xử lý thông báo Telegram cho bot giao dịch
    """
    def __init__(self):
        self.bot = None
        self.chat_ids = set()
        self.enabled = False
        self.initialized = False
        self.message_queue = queue.Queue()
        self.updater = None
        self.worker_thread = None
        self.stop_event = threading.Event()
        
        # Cố gắng khởi tạo bot từ cấu hình
        self.initialize()
        
    def initialize(self):
        """Khởi tạo kết nối đến Telegram Bot API"""
        try:
            if not hasattr(Config, 'TELEGRAM_TOKEN') or not Config.TELEGRAM_TOKEN:
                logger.warning("Chưa cấu hình Telegram token, tính năng thông báo Telegram bị tắt")
                return False
                
            # Khởi tạo bot với token từ config
            self.bot = telegram.Bot(token=Config.TELEGRAM_TOKEN)
            self.updater = Updater(token=Config.TELEGRAM_TOKEN, use_context=True)
            dispatcher = self.updater.dispatcher
            
            # Đăng ký các handlers
            dispatcher.add_handler(CommandHandler("start", self._start_command))
            dispatcher.add_handler(CommandHandler("help", self._help_command))
            dispatcher.add_handler(CommandHandler("status", self._status_command))
            dispatcher.add_handler(CommandHandler("trades", self._trades_command))
            
            # Thêm handlers mới cho cài đặt
            dispatcher.add_handler(CommandHandler("settings", self._settings_command))
            dispatcher.add_handler(CommandHandler("strategy", self._strategy_command))
            dispatcher.add_handler(CommandHandler("risk", self._risk_command))
            dispatcher.add_handler(CommandHandler("params", self._params_command))
            dispatcher.add_handler(CommandHandler("set", self._set_param_command, pass_args=True))
            dispatcher.add_handler(CommandHandler("setmode", self._set_mode_command, pass_args=True))
            dispatcher.add_handler(CommandHandler("setrisk", self._set_risk_command, pass_args=True))
            
            dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, self._handle_message))
            
            # Khôi phục chat_ids từ cấu hình (nếu có)
            if hasattr(Config, 'TELEGRAM_CHAT_IDS') and Config.TELEGRAM_CHAT_IDS:
                self.chat_ids = set(Config.TELEGRAM_CHAT_IDS)
                
            # Bắt đầu worker thread để xử lý hàng đợi tin nhắn
            self.worker_thread = threading.Thread(target=self._message_worker, daemon=True)
            self.worker_thread.start()
            
            # Bắt đầu polling trong thread khác để không chặn ứng dụng chính
            self.updater.start_polling(poll_interval=5.0)
            
            logger.info("Khởi tạo thành công kết nối Telegram Bot")
            self.initialized = True
            self.enabled = True
            return True
            
        except Exception as e:
            logger.error(f"Không thể khởi tạo Telegram Bot: {e}")
            self.initialized = False
            self.enabled = False
            return False
    
    def _message_worker(self):
        """Worker thread để xử lý hàng đợi tin nhắn"""
        while not self.stop_event.is_set():
            try:
                # Lấy tin nhắn từ hàng đợi với timeout
                message, chat_id = self.message_queue.get(timeout=1.0)
                
                # Gửi tin nhắn đến người nhận cụ thể hoặc tất cả các chat IDs đã đăng ký
                if chat_id:
                    # Gửi đến một chat ID cụ thể
                    try:
                        self.bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                    except Exception as e:
                        logger.error(f"Lỗi khi gửi tin nhắn Telegram đến {chat_id}: {e}")
                else:
                    # Gửi đến tất cả chat IDs đã đăng ký
                    for cid in self.chat_ids:
                        try:
                            self.bot.send_message(chat_id=cid, text=message, parse_mode='HTML')
                        except Exception as e:
                            logger.error(f"Lỗi khi gửi tin nhắn Telegram đến {cid}: {e}")
                
                # Đánh dấu task đã hoàn thành
                self.message_queue.task_done()
            except queue.Empty:
                # Hết thời gian chờ, tiếp tục vòng lặp
                continue
            except Exception as e:
                logger.error(f"Lỗi trong message worker Telegram: {e}")
    
    def _start_command(self, update, context):
        """Xử lý lệnh /start từ người dùng"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name
        
        # Thêm chat ID vào danh sách
        self.chat_ids.add(chat_id)
        self._save_chat_ids()
        
        # Gửi thông báo chào mừng
        welcome_message = (
            f"Xin chào {user_name}! 👋\n\n"
            f"Bạn đã kết nối thành công với Bot Giao Dịch. "
            f"Bạn sẽ nhận được thông báo về các tín hiệu giao dịch và trạng thái của bot.\n\n"
            f"Sử dụng /help để xem danh sách các lệnh."
        )
        context.bot.send_message(chat_id=chat_id, text=welcome_message)
    
    def _help_command(self, update, context):
        """Xử lý lệnh /help từ người dùng"""
        help_text = (
            "🤖 <b>Danh sách lệnh:</b>\n\n"
            "/start - Bắt đầu nhận thông báo\n"
            "/status - Kiểm tra trạng thái của bot\n"
            "/trades - Xem lịch sử giao dịch gần đây\n"
            "/settings - Xem tất cả cài đặt hiện tại\n"
            "/strategy - Xem cài đặt chiến lược giao dịch\n"
            "/risk - Xem cài đặt quản lý rủi ro\n"
            "/params - Xem danh sách tham số có thể thay đổi\n"
            "/set [tham_số] [giá_trị] - Thay đổi một tham số cụ thể\n"
            "/setmode [demo/live] - Chuyển đổi chế độ DEMO/LIVE\n"
            "/setrisk [giá_trị] - Thay đổi % rủi ro mỗi giao dịch\n"
            "/help - Hiển thị trợ giúp này\n\n"
            "<b>Thông báo bạn sẽ nhận được:</b>\n"
            "• Tín hiệu giao dịch mới\n"
            "• Mở/đóng vị thế\n"
            "• Thông báo quan trọng từ hệ thống"
        )
        context.bot.send_message(chat_id=update.effective_chat.id, text=help_text, parse_mode='HTML')
    
    def _status_command(self, update, context):
        """Xử lý lệnh /status từ người dùng"""
        # Đây sẽ là một stub, sẽ được cập nhật với trạng thái thực tế từ BotController
        status_message = "⏳ Đang lấy trạng thái hệ thống...\n\nSử dụng phương thức register_bot_controller để cập nhật status handler."
        context.bot.send_message(chat_id=update.effective_chat.id, text=status_message)
    
    def _trades_command(self, update, context):
        """Xử lý lệnh /trades để hiển thị lịch sử giao dịch gần đây"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
        
        try:
            # Số lượng giao dịch gần đây để hiển thị
            num_trades = 10
            
            # Lấy lịch sử giao dịch từ trade_controller
            recent_trades = self.bot_controller.trade_controller.get_recent_trades(num_trades)
            
            if not recent_trades or len(recent_trades) == 0:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="📝 <b>Chưa có giao dịch nào được thực hiện.</b>",
                    parse_mode='HTML'
                )
                return
            
            # Tạo thông báo hiển thị lịch sử giao dịch
            trades_message = f"📊 <b>LỊCH SỬ {len(recent_trades)} GIAO DỊCH GẦN ĐÂY</b>\n\n"
            
            # Thêm thông tin về từng giao dịch
            for i, trade in enumerate(recent_trades, 1):
                # Lấy thông tin cơ bản của giao dịch
                symbol = trade.symbol
                trade_type = "LONG" if trade.is_long else "SHORT"
                entry_time = trade.entry_time.strftime("%d/%m %H:%M") if hasattr(trade, 'entry_time') and trade.entry_time else "N/A"
                exit_time = trade.exit_time.strftime("%d/%m %H:%M") if hasattr(trade, 'exit_time') and trade.exit_time else "N/A"
                entry_price = f"{trade.entry_price:.2f}" if hasattr(trade, 'entry_price') else "N/A"
                exit_price = f"{trade.exit_price:.2f}" if hasattr(trade, 'exit_price') and trade.exit_price else "N/A"
                
                # Tính lợi nhuận và emoji tương ứng
                profit = trade.profit if hasattr(trade, 'profit') else 0
                profit_emoji = "✅" if profit > 0 else "❌" if profit < 0 else "➖"
                
                # Thêm thông tin giao dịch vào tin nhắn
                trades_message += (
                    f"{i}. <b>{symbol}</b> ({trade_type})\n"
                    f"   Vào: {entry_price} ({entry_time})\n"
                )
                
                if exit_price != "N/A":
                    trades_message += f"   Ra: {exit_price} ({exit_time})\n"
                    trades_message += f"   P/L: {profit_emoji} {profit:.2f} USDT\n\n"
                else:
                    trades_message += f"   <i>Giao dịch vẫn đang mở</i>\n\n"
            
            # Thêm thông tin thời gian
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            trades_message += f"<i>Cập nhật lúc: {timestamp}</i>"
            
            # Gửi thông báo lịch sử giao dịch
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=trades_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy lịch sử giao dịch: {e}")
            import traceback
            logger.error(traceback.format_exc())
            error_message = f"❌ <b>Lỗi khi lấy lịch sử giao dịch</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def _handle_message(self, update, context):
        """Xử lý tin nhắn văn bản từ người dùng"""
        context.bot.send_message(
            chat_id=update.effective_chat.id, 
            text="Bot này chỉ đáp ứng các lệnh cụ thể. Sử dụng /help để xem danh sách các lệnh."
        )
    
    def _save_chat_ids(self):
        """Lưu danh sách chat IDs vào cấu hình"""
        # Trong triển khai thực tế, bạn có thể muốn lưu các chat IDs vào tệp cấu hình hoặc cơ sở dữ liệu
        if hasattr(Config, 'update_config'):
            Config.update_config('TELEGRAM_CHAT_IDS', list(self.chat_ids))
    
    def send_notification(self, message, chat_id=None, is_urgent=False):
        """
        Gửi thông báo qua Telegram
        
        Parameters:
        -----------
        message : str
            Nội dung tin nhắn cần gửi
        chat_id : int, optional
            Chat ID cụ thể để gửi tin nhắn. Nếu None, gửi đến tất cả các chat IDs đã đăng ký
        is_urgent : bool, optional
            Đánh dấu tin nhắn là khẩn cấp, thêm emoji và formatting thích hợp
        """
        if not self.initialized or not self.enabled:
            logger.debug(f"Bỏ qua thông báo Telegram, bot chưa được khởi tạo hoặc bị tắt: {message}")
            return False
        
        if not self.chat_ids and not chat_id:
            logger.debug("Không có người nhận thông báo Telegram")
            return False
        
        # Định dạng tin nhắn nếu là khẩn cấp
        if is_urgent:
            message = f"🚨 <b>THÔNG BÁO KHẨN CẤP</b> 🚨\n\n{message}"
        
        # Thêm tin nhắn vào hàng đợi để xử lý trong worker thread
        self.message_queue.put((message, chat_id))
        return True
    
    def send_trade_signal(self, symbol, signal_type, entry_price, target_price=None, stop_loss=None, risk_reward=None):
        """
        Gửi thông báo về tín hiệu giao dịch mới
        
        Parameters:
        -----------
        symbol : str
            Mã cặp giao dịch (ví dụ: BTCUSDT)
        signal_type : str
            Loại tín hiệu (LONG/SHORT)
        entry_price : float
            Giá vào lệnh
        target_price : float, optional
            Giá mục tiêu
        stop_loss : float, optional
            Giá dừng lỗ
        risk_reward : float, optional
            Tỷ lệ risk/reward
        """
        # Emoji dựa trên loại tín hiệu
        emoji = "🟢" if signal_type.upper() == "LONG" else "🔴"
        
        # Tạo tin nhắn
        message = (
            f"{emoji} <b>TÍN HIỆU GIAO DỊCH MỚI</b> {emoji}\n\n"
            f"<b>Cặp:</b> {symbol}\n"
            f"<b>Loại:</b> {signal_type.upper()}\n"
            f"<b>Giá vào:</b> {entry_price}\n"
        )
        
        # Thêm thông tin bổ sung nếu có
        if target_price:
            message += f"<b>Mục tiêu:</b> {target_price}\n"
        if stop_loss:
            message += f"<b>Dừng lỗ:</b> {stop_loss}\n"
        if risk_reward:
            message += f"<b>R/R:</b> {risk_reward:.2f}\n"
            
        # Thêm thông tin thời gian
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        message += f"\n<i>Thời gian: {timestamp}</i>"
        
        # Gửi thông báo
        return self.send_notification(message)
    
    def send_position_update(self, symbol, action, entry_price=None, exit_price=None, quantity=None, profit=None, stop_loss=None, take_profit=None, risk_reward=None, closed_count=None):
        """
        Gửi thông báo về cập nhật vị thế (mở/đóng)
        
        Parameters:
        -----------
        symbol : str
            Mã cặp giao dịch (ví dụ: BTCUSDT)
        action : str
            Hành động (OPENED/CLOSED)
        entry_price : float, optional
            Giá vào lệnh (cho OPENED)
        exit_price : float, optional
            Giá ra lệnh (cho CLOSED)
        quantity : float, optional
            Khối lượng giao dịch
        profit : float, optional
            Lợi nhuận/Lỗ (chỉ áp dụng cho hành động CLOSED)
        stop_loss : float, optional
            Giá dừng lỗ (cho OPENED)
        take_profit : float, optional
            Giá chốt lời (cho OPENED)
        risk_reward : float, optional
            Tỷ lệ risk/reward (cho OPENED)
        closed_count : int, optional
            Số lượng vị thế đã đóng (cho CLOSED)
        """
        # Emoji và tiêu đề dựa trên hành động
        if action.upper() == "OPENED":
            emoji = "📈"
            title = "VỊ THẾ MỚI"
        else:  # CLOSED
            emoji = "📉"
            title = "ĐÓNG VỊ THẾ"
            
        # Tạo tin nhắn
        message = f"{emoji} <b>{title}</b> {emoji}\n\n<b>Cặp:</b> {symbol}\n"
        
        # Thêm thông tin chi tiết dựa trên hành động
        if action.upper() == "OPENED":
            message += f"<b>Giá vào:</b> {entry_price}\n"
            if quantity:
                message += f"<b>Số lượng:</b> {quantity}\n"
            if stop_loss:
                message += f"<b>Stop Loss:</b> {stop_loss}\n"
            if take_profit:
                message += f"<b>Take Profit:</b> {take_profit}\n"
            if risk_reward:
                message += f"<b>R/R:</b> {risk_reward:.2f}\n"
        else:  # CLOSED
            message += f"<b>Giá đóng:</b> {exit_price}\n"
            if closed_count:
                message += f"<b>Số vị thế đóng:</b> {closed_count}\n"
            if profit is not None:
                profit_emoji = "✅" if profit >= 0 else "❌"
                message += f"<b>Lợi nhuận:</b> {profit_emoji} {profit:.2f} USDT\n"
            
        # Thêm thông tin thời gian
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        message += f"\n<i>Thời gian: {timestamp}</i>"
        
        # Gửi thông báo
        return self.send_notification(message)
    
    def send_system_notification(self, notification_type, message, severity="info"):
        """
        Gửi thông báo hệ thống
        
        Parameters:
        -----------
        notification_type : str
            Loại thông báo (ERROR, WARNING, INFO, etc.)
        message : str
            Nội dung thông báo
        severity : str, optional
            Mức độ nghiêm trọng của thông báo (info, warning, error)
        """
        # Emoji dựa trên mức độ nghiêm trọng
        severity_emoji = "ℹ️"
        if severity.lower() == "warning":
            severity_emoji = "⚠️"
        elif severity.lower() == "error":
            severity_emoji = "❌"
        elif severity.lower() == "success":
            severity_emoji = "✅"
            
        # Tạo tiêu đề
        title = f"{severity_emoji} {notification_type}"
        
        # Tạo tin nhắn
        full_message = f"<b>{title}</b>\n\n{message}"
        
        # Xác định tính khẩn cấp dựa trên mức độ nghiêm trọng
        is_urgent = severity.lower() in ["error", "critical"]
        
        # Thêm thông tin thời gian
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        full_message += f"\n\n<i>Thời gian: {timestamp}</i>"
        
        # Gửi thông báo
        return self.send_notification(full_message, is_urgent=is_urgent)
    
    def register_bot_controller(self, bot_controller):
        """
        Đăng ký BotController với TelegramNotifier để có thể truy cập dữ liệu trực tiếp
        
        Parameters:
        -----------
        bot_controller : BotController
            Instance của BotController
        """
        self.bot_controller = bot_controller
        logger.info("Đã đăng ký BotController với TelegramNotifier")
        
        # Cập nhật handler cho lệnh status
        if self.updater and self.updater.dispatcher:
            try:
                # Lấy phiên bản python-telegram-bot
                import telegram
                version = telegram.__version__.split('.')
                major_version = int(version[0]) if version else 0
                
                if major_version >= 13:
                    # Python-telegram-bot version 13+
                    # Xóa tất cả các handlers hiện tại cho lệnh status
                    dispatcher = self.updater.dispatcher
                    handlers_to_remove = []
                    
                    # Tìm tất cả handlers cho lệnh status
                    for handler in dispatcher.handlers.get(0, []):
                        if isinstance(handler, CommandHandler) and "status" in handler.command:
                            handlers_to_remove.append(handler)
                    
                    # Xóa các handlers đã tìm thấy
                    for handler in handlers_to_remove:
                        dispatcher.remove_handler(handler)
                else:
                    # Python-telegram-bot version < 13
                    # Xóa tất cả các CommandHandlers hiện tại
                    handlers_to_remove = []
                    for group in self.updater.dispatcher.handlers:
                        for handler in self.updater.dispatcher.handlers[group]:
                            if isinstance(handler, CommandHandler) and "status" in handler.command:
                                handlers_to_remove.append((group, handler))
                    
                    # Xóa các handlers đã tìm thấy
                    for group, handler in handlers_to_remove:
                        self.updater.dispatcher.remove_handler(handler, group)
                
                # Thêm handler mới
                self.updater.dispatcher.add_handler(CommandHandler("status", self._updated_status_command))
                logger.info("Đã cập nhật status handler thành công")
            except Exception as e:
                logger.error(f"Lỗi khi cập nhật status handler: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
    def _updated_status_command(self, update, context):
        """Xử lý lệnh /status từ người dùng với dữ liệu từ BotController"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            return self._status_command(update, context)
        
        try:
            # Lấy trạng thái hệ thống từ BotController
            mode = "DEMO" if hasattr(Config, 'DEMO_MODE') and Config.DEMO_MODE else "LIVE"
            symbol = Config.TRADING_SYMBOL if hasattr(Config, 'TRADING_SYMBOL') else "Không xác định"
            
            # Lấy thông tin về vị thế đang mở
            positions_data = self.bot_controller.position_controller.get_position_data()
            open_positions = positions_data.get('open_count', 0)
            total_pnl = positions_data.get('total_pnl', 0)
            
            # Lấy thông tin về thị trường
            current_price = self.bot_controller.market_controller.get_current_price()
            
            # Tạo thông báo trạng thái
            status_message = (
                f"🤖 <b>TRẠNG THÁI BOT GIAO DỊCH</b>\n\n"
                f"<b>Chế độ:</b> {mode}\n"
                f"<b>Cặp giao dịch:</b> {symbol}\n"
                f"<b>Giá hiện tại:</b> {current_price}\n"
                f"<b>Vị thế đang mở:</b> {open_positions}\n"
                f"<b>Tổng P/L:</b> {total_pnl:.2f} USDT\n\n"
            )
            
            # Thêm thông tin về chiến lược đang sử dụng
            if hasattr(self.bot_controller, 'adaptive_integration') and self.bot_controller.adaptive_integration.initialized:
                strategy = self.bot_controller.adaptive_integration.adaptive_manager.get_current_strategy()
                strategy_name = strategy.__class__.__name__ if strategy else "Không xác định"
                status_message += f"<b>Chiến lược:</b> {strategy_name}\n"
            else:
                status_message += f"<b>Chiến lược:</b> {self.bot_controller.strategy.__class__.__name__}\n"
            
            # Thêm thông tin về thời gian chạy
            import datetime
            uptime = datetime.datetime.now() - self.bot_controller.start_time if hasattr(self.bot_controller, 'start_time') else "Không xác định"
            status_message += f"<b>Thời gian chạy:</b> {str(uptime).split('.')[0]}\n"
            
            # Thêm thông tin thời gian
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            status_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Gửi thông báo trạng thái
            context.bot.send_message(chat_id=update.effective_chat.id, text=status_message, parse_mode='HTML')
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy trạng thái hệ thống: {e}")
            error_message = f"❌ <b>Lỗi khi lấy trạng thái hệ thống</b>\n\n{str(e)}"
            context.bot.send_message(chat_id=update.effective_chat.id, text=error_message, parse_mode='HTML')
    
    def shutdown(self):
        """Đóng kết nối và tắt bot"""
        if self.initialized:
            # Báo hiệu cho worker thread dừng
            self.stop_event.set()
            
            # Dừng updater
            if self.updater:
                self.updater.stop()
                
            # Chờ worker thread kết thúc
            if self.worker_thread and self.worker_thread.is_alive():
                self.worker_thread.join(timeout=5.0)
                
            logger.info("Đã đóng kết nối Telegram Bot")
            self.initialized = False
            self.enabled = False

    def _settings_command(self, update, context):
        """Xem tất cả cài đặt hiện tại"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Lấy thông tin cài đặt từ bot_controller
            trading_params = self.bot_controller.get_trading_params()
            risk_settings = self.bot_controller.get_risk_settings()
            strategy_settings = self.bot_controller.get_strategy_settings()
            mode = "DEMO" if self.bot_controller.get_mode() else "LIVE"
            
            # Tạo thông báo hiển thị cài đặt
            settings_message = f"⚙️ <b>CÀI ĐẶT HIỆN TẠI</b>\n\n"
            
            # Thông tin chung
            settings_message += f"<b>Chế độ:</b> {mode}\n"
            settings_message += f"<b>Cặp giao dịch:</b> {trading_params.get('symbol', 'Chưa thiết lập')}\n\n"
            
            # Thông tin rủi ro
            settings_message += f"<b>Phần trăm rủi ro mỗi giao dịch:</b> {risk_settings.get('risk_percent', 0)}%\n"
            settings_message += f"<b>Stop Loss:</b> {risk_settings.get('stop_loss_percent', 0)*100}%\n"
            settings_message += f"<b>Take Profit:</b> {risk_settings.get('take_profit_percent', 0)*100}%\n"
            settings_message += f"<b>Sử dụng Trailing Stop:</b> {'Có' if risk_settings.get('trailing_stop', False) else 'Không'}\n\n"
            
            # Thông tin chiến lược
            settings_message += f"<b>Chiến lược:</b> {strategy_settings.get('strategy_name', 'enhanced')}\n"
            settings_message += f"<b>MA Ngắn:</b> {strategy_settings.get('ma_short', 0)}\n"
            settings_message += f"<b>MA Dài:</b> {strategy_settings.get('ma_long', 0)}\n"
            settings_message += f"<b>RSI Period:</b> {strategy_settings.get('rsi_period', 0)}\n"
            
            # Thêm thông tin thời gian
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            settings_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Gửi thông báo cài đặt
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=settings_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy thông tin cài đặt: {e}")
            import traceback
            logger.error(traceback.format_exc())
            error_message = f"❌ <b>Lỗi khi lấy thông tin cài đặt</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )

    def _strategy_command(self, update, context):
        """Xem cài đặt chiến lược giao dịch"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Lấy thông tin chiến lược từ bot_controller
            strategy_settings = self.bot_controller.get_strategy_settings()
            
            # Tạo thông báo hiển thị cài đặt chiến lược
            strategy_message = f"📊 <b>CÀI ĐẶT CHIẾN LƯỢC</b>\n\n"
            
            # Thông tin chung về chiến lược
            strategy_message += f"<b>Chiến lược:</b> {strategy_settings.get('strategy_name', 'enhanced')}\n\n"
            
            # Thông tin các tham số Moving Average
            strategy_message += "<b>Moving Average:</b>\n"
            strategy_message += f"• MA Ngắn: {strategy_settings.get('ma_short', 0)}\n"
            strategy_message += f"• MA Dài: {strategy_settings.get('ma_long', 0)}\n"
            strategy_message += f"• MA Trend: {strategy_settings.get('ma_trend', 0)}\n\n"
            
            # Thông tin các tham số RSI
            strategy_message += "<b>RSI:</b>\n"
            strategy_message += f"• Chu kỳ: {strategy_settings.get('rsi_period', 0)}\n"
            strategy_message += f"• Quá mua: {strategy_settings.get('rsi_overbought', 0)}\n"
            strategy_message += f"• Quá bán: {strategy_settings.get('rsi_oversold', 0)}\n\n"
            
            # Thông tin các tham số MACD
            strategy_message += "<b>MACD:</b>\n"
            strategy_message += f"• Fast: {strategy_settings.get('macd_fast', 0)}\n"
            strategy_message += f"• Slow: {strategy_settings.get('macd_slow', 0)}\n"
            strategy_message += f"• Signal: {strategy_settings.get('macd_signal', 0)}\n\n"
            
            # Thông tin các tham số khác
            strategy_message += "<b>Tham số khác:</b>\n"
            strategy_message += f"• Xác nhận tối thiểu: {strategy_settings.get('min_confirmation', 0)}\n"
            strategy_message += f"• Biến động tối thiểu: {strategy_settings.get('min_volatility', 0)}%\n"
            
            # Thêm thông tin thời gian
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            strategy_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Gửi thông báo cài đặt chiến lược
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=strategy_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy thông tin chiến lược: {e}")
            error_message = f"❌ <b>Lỗi khi lấy thông tin chiến lược</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )

    def _risk_command(self, update, context):
        """Xem cài đặt quản lý rủi ro"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Lấy thông tin rủi ro từ bot_controller
            risk_settings = self.bot_controller.get_risk_settings()
            
            # Tạo thông báo hiển thị cài đặt rủi ro
            risk_message = f"🛡️ <b>CÀI ĐẶT QUẢN LÝ RỦI RO</b>\n\n"
            
            # Thông tin rủi ro
            risk_message += f"<b>Phần trăm rủi ro mỗi giao dịch:</b> {risk_settings.get('risk_percent', 0)}%\n"
            risk_message += f"<b>Stop Loss:</b> {risk_settings.get('stop_loss_percent', 0)*100}%\n"
            risk_message += f"<b>Take Profit:</b> {risk_settings.get('take_profit_percent', 0)*100}%\n"
            risk_message += f"<b>Sử dụng SL/TP:</b> {'Có' if risk_settings.get('use_sl_tp', False) else 'Không'}\n"
            risk_message += f"<b>Sử dụng Trailing Stop:</b> {'Có' if risk_settings.get('trailing_stop', False) else 'Không'}\n"
            
            # Thêm thông tin thời gian
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            risk_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Gửi thông báo cài đặt rủi ro
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=risk_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy thông tin rủi ro: {e}")
            error_message = f"❌ <b>Lỗi khi lấy thông tin rủi ro</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )

    def _params_command(self, update, context):
        """Xem danh sách tham số có thể thay đổi"""
        # Tạo thông báo hiển thị danh sách tham số
        params_message = f"📝 <b>DANH SÁCH THAM SỐ CÓ THỂ THAY ĐỔI</b>\n\n"
        
        # Danh sách tham số chung
        params_message += "<b>Tham số chung:</b>\n"
        params_message += "• <code>mode</code> - Chế độ giao dịch (demo/live)\n"
        params_message += "• <code>risk_percent</code> - Phần trăm rủi ro mỗi giao dịch\n\n"
        
        # Danh sách tham số chiến lược
        params_message += "<b>Tham số chiến lược:</b>\n"
        params_message += "• <code>ma_short</code> - MA Ngắn\n"
        params_message += "• <code>ma_long</code> - MA Dài\n"
        params_message += "• <code>ma_trend</code> - MA Trend\n"
        params_message += "• <code>rsi_period</code> - Chu kỳ RSI\n"
        params_message += "• <code>rsi_overbought</code> - Ngưỡng quá mua RSI\n"
        params_message += "• <code>rsi_oversold</code> - Ngưỡng quá bán RSI\n"
        params_message += "• <code>macd_fast</code> - MACD Fast\n"
        params_message += "• <code>macd_slow</code> - MACD Slow\n"
        params_message += "• <code>macd_signal</code> - MACD Signal\n"
        params_message += "• <code>min_confirmation</code> - Xác nhận tối thiểu\n"
        params_message += "• <code>min_volatility</code> - Biến động tối thiểu\n\n"
        
        # Danh sách tham số rủi ro
        params_message += "<b>Tham số rủi ro:</b>\n"
        params_message += "• <code>stop_loss</code> - Phần trăm Stop Loss\n"
        params_message += "• <code>take_profit</code> - Phần trăm Take Profit\n"
        params_message += "• <code>use_sl_tp</code> - Sử dụng SL/TP (true/false)\n"
        params_message += "• <code>trailing_stop</code> - Sử dụng Trailing Stop (true/false)\n\n"
        
        # Ví dụ sử dụng
        params_message += "<b>Cách sử dụng:</b>\n"
        params_message += "• Thay đổi MA Ngắn: <code>/set ma_short 10</code>\n"
        params_message += "• Thay đổi phần trăm rủi ro: <code>/setrisk 2</code>\n"
        params_message += "• Chuyển sang chế độ Demo: <code>/setmode demo</code>\n"
        
        # Gửi thông báo danh sách tham số
        context.bot.send_message(
            chat_id=update.effective_chat.id, 
            text=params_message,
            parse_mode='HTML'
        )

    def _set_param_command(self, update, context):
        """Thay đổi một tham số cụ thể"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Kiểm tra đầu vào
        args = context.args
        if len(args) < 2:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="❌ <b>Thiếu tham số</b>\n\nCú pháp: /set [tham_số] [giá_trị]",
                parse_mode='HTML'
            )
            return
            
        try:
            param_name = args[0].lower()
            param_value = args[1]
            
            # Convert param_value to appropriate type
            if param_value.lower() in ['true', 'yes', 'y', '1']:
                param_value = True
            elif param_value.lower() in ['false', 'no', 'n', '0']:
                param_value = False
            else:
                try:
                    # Try to convert to number if possible
                    if '.' in param_value:
                        param_value = float(param_value)
                    else:
                        param_value = int(param_value)
                except ValueError:
                    # Keep as string if not a number
                    pass
            
            # Xử lý các tham số strategy
            if param_name in ['ma_short', 'ma_long', 'ma_trend', 'rsi_period', 'rsi_overbought', 
                             'rsi_oversold', 'macd_fast', 'macd_slow', 'macd_signal', 
                             'min_confirmation', 'min_volatility']:
                # Lấy các cài đặt hiện tại
                strategy_settings = self.bot_controller.get_strategy_settings()
                
                # Cập nhật tham số mới
                strategy_settings[param_name] = param_value
                
                # Lưu cài đặt mới
                result = self.bot_controller.settings_controller.save_strategy_settings(strategy_settings)
                
                # Khởi tạo lại chiến lược với tham số mới
                self.bot_controller.reinitialize_strategy()
                
                if result:
                    success_message = f"✅ <b>Đã cập nhật thành công</b>\n\n{param_name} = {param_value}"
                    context.bot.send_message(
                        chat_id=update.effective_chat.id, 
                        text=success_message,
                        parse_mode='HTML'
                    )
                else:
                    error_message = f"❌ <b>Không thể cập nhật tham số</b>"
                    context.bot.send_message(
                        chat_id=update.effective_chat.id, 
                        text=error_message,
                        parse_mode='HTML'
                    )
                
            # Xử lý các tham số rủi ro
            elif param_name in ['stop_loss', 'take_profit', 'use_sl_tp', 'trailing_stop']:
                # Lấy các cài đặt hiện tại
                risk_settings = self.bot_controller.get_risk_settings()
                
                # Chuyển đổi tham số % thành decimal
                if param_name in ['stop_loss', 'take_profit'] and isinstance(param_value, (int, float)):
                    param_value = param_value / 100.0
                
                # Tên tham số đúng trong risk_settings
                risk_param_map = {
                    'stop_loss': 'stop_loss_percent',
                    'take_profit': 'take_profit_percent',
                    'use_sl_tp': 'use_sl_tp',
                    'trailing_stop': 'trailing_stop'
                }
                
                # Cập nhật tham số mới
                risk_settings[risk_param_map[param_name]] = param_value
                
                # Lưu cài đặt mới
                result = self.bot_controller.save_risk_settings(
                    risk_settings['risk_percent'],
                    risk_settings['stop_loss_percent'],
                    risk_settings['take_profit_percent'],
                    risk_settings['use_sl_tp'],
                    risk_settings['trailing_stop']
                )
                
                if result:
                    success_message = f"✅ <b>Đã cập nhật thành công</b>\n\n{param_name} = {param_value}"
                    context.bot.send_message(
                        chat_id=update.effective_chat.id, 
                        text=success_message,
                        parse_mode='HTML'
                    )
                else:
                    error_message = f"❌ <b>Không thể cập nhật tham số</b>"
                    context.bot.send_message(
                        chat_id=update.effective_chat.id, 
                        text=error_message,
                        parse_mode='HTML'
                    )
            
            else:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=f"❌ <b>Tham số không hợp lệ</b>\n\nSử dụng /params để xem danh sách tham số hợp lệ",
                    parse_mode='HTML'
                )
            
        except Exception as e:
            logger.error(f"Lỗi khi thay đổi tham số: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi tham số</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )

    def _set_mode_command(self, update, context):
        """Chuyển đổi giữa chế độ DEMO và LIVE"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Kiểm tra đầu vào
        args = context.args
        if not args:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="❌ <b>Thiếu tham số</b>\n\nCú pháp: /setmode [demo/live]",
                parse_mode='HTML'
            )
            return
            
        try:
            mode = args[0].lower()
            
            if mode in ['demo', 'd']:
                # Chuyển sang chế độ DEMO
                result = self.bot_controller.set_mode(True)
                mode_text = "DEMO"
            elif mode in ['live', 'l']:
                # Hiển thị cảnh báo và yêu cầu xác nhận
                warning_message = (
                    "⚠️ <b>CẢNH BÁO</b> ⚠️\n\n"
                    "Bạn đang chuyển sang chế độ LIVE. Điều này có nghĩa là bot sẽ thực hiện giao dịch thật với tiền thật.\n\n"
                    "Để xác nhận, hãy gửi lại lệnh: <code>/setmode live_confirm</code>"
                )
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=warning_message,
                    parse_mode='HTML'
                )
                return
            elif mode == 'live_confirm':
                # Chuyển sang chế độ LIVE
                result = self.bot_controller.set_mode(False)
                mode_text = "LIVE"
            else:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Chế độ không hợp lệ</b>\n\nSử dụng 'demo' hoặc 'live'",
                    parse_mode='HTML'
                )
                return
            
            if result:
                success_message = f"✅ <b>Đã chuyển sang chế độ {mode_text}</b>"
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=success_message,
                    parse_mode='HTML'
                )
            else:
                error_message = f"❌ <b>Không thể chuyển chế độ</b>"
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=error_message,
                    parse_mode='HTML'
                )
            
        except Exception as e:
            logger.error(f"Lỗi khi thay đổi chế độ: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi chế độ</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )

    def _set_risk_command(self, update, context):
        """Thay đổi % rủi ro cho mỗi giao dịch"""
        if not hasattr(self, 'bot_controller') or not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Kiểm tra đầu vào
        args = context.args
        if not args:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="❌ <b>Thiếu tham số</b>\n\nCú pháp: /setrisk [giá_trị]",
                parse_mode='HTML'
            )
            return
            
        try:
            # Đảm bảo giá trị là số
            try:
                risk_value = float(args[0])
            except ValueError:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải là một số",
                    parse_mode='HTML'
                )
                return
            
            # Kiểm tra giới hạn hợp lý
            if risk_value <= 0 or risk_value > 10:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải > 0 và <= 10",
                    parse_mode='HTML'
                )
                return
            
            # Lấy các cài đặt hiện tại
            risk_settings = self.bot_controller.get_risk_settings()
            
            # Lưu cài đặt mới
            result = self.bot_controller.save_risk_settings(
                risk_value,
                risk_settings['stop_loss_percent'],
                risk_settings['take_profit_percent'],
                risk_settings['use_sl_tp'],
                risk_settings['trailing_stop']
            )
            
            if result:
                success_message = f"✅ <b>Đã cập nhật thành công</b>\n\nRủi ro mỗi giao dịch = {risk_value}%"
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=success_message,
                    parse_mode='HTML'
                )
            else:
                error_message = f"❌ <b>Không thể cập nhật rủi ro</b>"
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text=error_message,
                    parse_mode='HTML'
                )
            
        except Exception as e:
            logger.error(f"Lỗi khi thay đổi rủi ro: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi rủi ro</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )