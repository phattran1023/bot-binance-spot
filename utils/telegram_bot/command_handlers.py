"""
Command handlers for the Telegram bot
"""
import logging
import datetime
from utils.telegram_bot.base import format_timestamp

logger = logging.getLogger(__name__)

class CommandHandlers:
    """
    Handles all Telegram bot commands
    """
    def __init__(self, bot_controller=None):
        self.bot_controller = bot_controller
        
    def register_bot_controller(self, bot_controller):
        """Register a bot controller"""
        self.bot_controller = bot_controller
        
    def start_command(self, update, context, save_chat_id_callback):
        """Handle /start command from user"""
        chat_id = update.effective_chat.id
        user_name = update.effective_user.first_name
        
        # Add chat ID to list
        save_chat_id_callback(chat_id)
        
        # Send welcome message
        welcome_message = (
            f"Xin chào {user_name}! 👋\n\n"
            f"Bạn đã kết nối thành công với Bot Giao Dịch. "
            f"Bạn sẽ nhận được thông báo về các tín hiệu giao dịch và trạng thái của bot.\n\n"
            f"Sử dụng /help để xem danh sách các lệnh."
        )
        context.bot.send_message(chat_id=chat_id, text=welcome_message)
    
    def help_command(self, update, context):
        """Handle /help command from user"""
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
            "/setinterval [phút] - Thay đổi khoảng thời gian giữa các thông báo tín hiệu\n"
            "/help - Hiển thị trợ giúp này\n\n"
            "<b>Thông báo bạn sẽ nhận được:</b>\n"
            "• Tín hiệu giao dịch mới\n"
            "• Mở/đóng vị thế\n"
            "• Thông báo quan trọng từ hệ thống"
        )
        context.bot.send_message(chat_id=update.effective_chat.id, text=help_text, parse_mode='HTML')
    
    def status_command(self, update, context):
        """Default status command when bot controller is not registered"""
        status_message = "⏳ Đang lấy trạng thái hệ thống...\n\nSử dụng phương thức register_bot_controller để cập nhật status handler."
        context.bot.send_message(chat_id=update.effective_chat.id, text=status_message)
    
    def updated_status_command(self, update, context):
        """Handle /status command with data from BotController"""
        if not self.bot_controller:
            return self.status_command(update, context)
        
        try:
            from config.settings import Config
            
            # Get system status from BotController
            mode = "DEMO" if hasattr(Config, 'DEMO_MODE') and Config.DEMO_MODE else "LIVE"
            symbol = Config.TRADING_SYMBOL if hasattr(Config, 'TRADING_SYMBOL') else "Không xác định"
            
            # Get position information
            positions_data = self.bot_controller.position_controller.get_position_data()
            open_positions = positions_data.get('open_count', 0)
            total_pnl = positions_data.get('total_pnl', 0)
            
            # Get market information
            current_price = self.bot_controller.market_controller.get_current_price()
            
            # Create status message
            status_message = (
                f"🤖 <b>TRẠNG THÁI BOT GIAO DỊCH</b>\n\n"
                f"<b>Chế độ:</b> {mode}\n"
                f"<b>Cặp giao dịch:</b> {symbol}\n"
                f"<b>Giá hiện tại:</b> {current_price}\n"
                f"<b>Vị thế đang mở:</b> {open_positions}\n"
                f"<b>Tổng P/L:</b> {total_pnl:.2f} USDT\n\n"
            )
            
            # Add information about current strategy
            if hasattr(self.bot_controller, 'adaptive_integration') and self.bot_controller.adaptive_integration.initialized:
                strategy = self.bot_controller.adaptive_integration.adaptive_manager.get_current_strategy()
                strategy_name = strategy.__class__.__name__ if strategy else "Không xác định"
                status_message += f"<b>Chiến lược:</b> {strategy_name}\n"
            else:
                status_message += f"<b>Chiến lược:</b> {self.bot_controller.strategy.__class__.__name__}\n"
            
            # Add uptime information
            uptime = datetime.datetime.now() - self.bot_controller.start_time if hasattr(self.bot_controller, 'start_time') else "Không xác định"
            status_message += f"<b>Thời gian chạy:</b> {str(uptime).split('.')[0]}\n"
            
            # Add timestamp
            status_message += f"\n<i>Cập nhật lúc: {format_timestamp()}</i>"
            
            # Send status message
            context.bot.send_message(chat_id=update.effective_chat.id, text=status_message, parse_mode='HTML')
            
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            error_message = f"❌ <b>Lỗi khi lấy trạng thái hệ thống</b>\n\n{str(e)}"
            context.bot.send_message(chat_id=update.effective_chat.id, text=error_message, parse_mode='HTML')
    
    def handle_message(self, update, context):
        """Handle text messages from user"""
        context.bot.send_message(
            chat_id=update.effective_chat.id, 
            text="Bot này chỉ đáp ứng các lệnh cụ thể. Sử dụng /help để xem danh sách các lệnh."
        )