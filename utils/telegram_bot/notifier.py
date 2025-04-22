"""
Main Telegram notifier class that integrates all the specialized handlers
"""
import logging
import telegram
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters
import functools

from config.settings import Config
from utils.telegram_bot.base import MessageWorker
from utils.telegram_bot.command_handlers import CommandHandlers
from utils.telegram_bot.message_handlers import MessageHandlers
from utils.telegram_bot.settings_handlers import SettingsHandlers
from utils.telegram_bot.parameter_handlers import ParameterHandlers

logger = logging.getLogger(__name__)

class TelegramNotifier:
    """
    Main class for Telegram bot integration with Bot Trading
    Handles initialization, command registration, and communication with the bot controller
    """
    def __init__(self):
        # Core attributes
        self.bot = None
        self.chat_ids = set()
        self.enabled = False
        self.initialized = False
        self.updater = None
        
        # Sub-modules
        self.message_worker = None
        self.command_handlers = CommandHandlers()
        self.message_handlers = MessageHandlers()
        self.settings_handlers = SettingsHandlers(self.message_handlers)
        self.parameter_handlers = ParameterHandlers(self.message_handlers)
        
        # Bot controller reference (will be set later)
        self.bot_controller = None
        
        # Try to initialize bot from configuration
        self.initialize()
    
    def initialize(self):
        """Initialize connection to Telegram Bot API"""
        try:
            if not hasattr(Config, 'TELEGRAM_TOKEN') or not Config.TELEGRAM_TOKEN:
                logger.warning("No Telegram token configured, Telegram notification feature is disabled")
                return False
                
            # Initialize bot with token from config
            self.bot = telegram.Bot(token=Config.TELEGRAM_TOKEN)
            self.updater = Updater(token=Config.TELEGRAM_TOKEN, use_context=True)
            dispatcher = self.updater.dispatcher
            
            # Bind methods for message worker
            self.message_worker = MessageWorker(
                self.bot, 
                # Use a lambda to always get the latest chat_ids
                lambda: self.chat_ids
            )
            
            # Register command handlers
            self._register_command_handlers(dispatcher)
            
            # Set bot commands for menu suggestions
            self._set_bot_commands()
            
            # Restore chat_ids from configuration (if any)
            if hasattr(Config, 'TELEGRAM_CHAT_IDS') and Config.TELEGRAM_CHAT_IDS:
                self.chat_ids = set(Config.TELEGRAM_CHAT_IDS)
                
            # Start message worker thread
            self.message_worker.start()
            
            # Start polling in a separate thread to avoid blocking the main application
            self.updater.start_polling(poll_interval=5.0)
            
            logger.info("Successfully initialized Telegram Bot connection")
            self.initialized = True
            self.enabled = True
            return True
            
        except Exception as e:
            logger.error(f"Could not initialize Telegram Bot: {e}")
            self.initialized = False
            self.enabled = False
            return False
    
    def _register_command_handlers(self, dispatcher):
        """Register all command handlers with the dispatcher"""
        # Create a save_chat_id callback for the start_command
        save_chat_id = lambda chat_id: self._save_chat_id(chat_id)
        
        # Basic commands
        dispatcher.add_handler(CommandHandler(
            "start", 
            lambda update, context: self.command_handlers.start_command(update, context, save_chat_id)
        ))
        dispatcher.add_handler(CommandHandler("help", self.command_handlers.help_command))
        dispatcher.add_handler(CommandHandler("status", self.command_handlers.status_command))
        
        # Settings and information commands
        dispatcher.add_handler(CommandHandler("settings", self.settings_handlers.settings_command))
        dispatcher.add_handler(CommandHandler("strategy", self.settings_handlers.strategy_command))
        dispatcher.add_handler(CommandHandler("risk", self.settings_handlers.risk_command))
        dispatcher.add_handler(CommandHandler("params", self.settings_handlers.params_command))
        dispatcher.add_handler(CommandHandler("trades", self._trades_command))
        
        # Parameter change commands
        dispatcher.add_handler(CommandHandler("set", self.parameter_handlers.set_param_command, pass_args=True))
        dispatcher.add_handler(CommandHandler("setmode", self.parameter_handlers.set_mode_command, pass_args=True))
        dispatcher.add_handler(CommandHandler("setrisk", self.parameter_handlers.set_risk_command, pass_args=True))
        dispatcher.add_handler(CommandHandler("setinterval", self.parameter_handlers.set_notification_interval, pass_args=True))
        
        # Text message handler
        dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, self.command_handlers.handle_message))
    
    def _save_chat_id(self, chat_id):
        """Save a chat ID to the list and persist to configuration"""
        self.chat_ids.add(chat_id)
        self._save_chat_ids()
    
    def _save_chat_ids(self):
        """Save chat IDs list to configuration"""
        if hasattr(Config, 'update_config'):
            Config.update_config('TELEGRAM_CHAT_IDS', list(self.chat_ids))
    
    def _trades_command(self, update, context):
        """Handle /trades command to view recent trading history"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
        
        try:
            # Number of recent trades to display
            num_trades = 10
            
            # Get trade history from trade_controller
            recent_trades = self.bot_controller.trade_controller.get_recent_trades(num_trades)
            
            if not recent_trades or len(recent_trades) == 0:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="📝 <b>Chưa có giao dịch nào được thực hiện.</b>",
                    parse_mode='HTML'
                )
                return
            
            # Create message to display trade history
            trades_message = f"📊 <b>LỊCH SỬ {len(recent_trades)} GIAO DỊCH GẦN ĐÂY</b>\n\n"
            
            # Add information about each trade
            for i, trade in enumerate(recent_trades, 1):
                # Get basic trade information
                symbol = trade.symbol
                trade_type = "LONG" if trade.is_long else "SHORT"
                entry_time = trade.entry_time.strftime("%d/%m %H:%M") if hasattr(trade, 'entry_time') and trade.entry_time else "N/A"
                exit_time = trade.exit_time.strftime("%d/%m %H:%M") if hasattr(trade, 'exit_time') and trade.exit_time else "N/A"
                entry_price = f"{trade.entry_price:.2f}" if hasattr(trade, 'entry_price') else "N/A"
                exit_price = f"{trade.exit_price:.2f}" if hasattr(trade, 'exit_price') and trade.exit_price else "N/A"
                
                # Calculate profit and corresponding emoji
                profit = trade.profit if hasattr(trade, 'profit') else 0
                profit_emoji = "✅" if profit > 0 else "❌" if profit < 0 else "➖"
                
                # Add trade information to message
                trades_message += (
                    f"{i}. <b>{symbol}</b> ({trade_type})\n"
                    f"   Vào: {entry_price} ({entry_time})\n"
                )
                
                if exit_price != "N/A":
                    trades_message += f"   Ra: {exit_price} ({exit_time})\n"
                    trades_message += f"   P/L: {profit_emoji} {profit:.2f} USDT\n\n"
                else:
                    trades_message += f"   <i>Giao dịch vẫn đang mở</i>\n\n"
            
            # Add timestamp
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            trades_message += f"<i>Cập nhật lúc: {timestamp}</i>"
            
            # Send trade history message
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=trades_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Error getting trade history: {e}")
            import traceback
            logger.error(traceback.format_exc())
            error_message = f"❌ <b>Lỗi khi lấy lịch sử giao dịch</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def _set_bot_commands(self):
        """Set the list of commands that will be shown in the Telegram chat input field"""
        try:
            # Check if bot is initialized
            if not self.bot:
                logger.warning("Cannot set bot commands: Bot not initialized")
                return False
                
            # Define commands with descriptions in Vietnamese
            commands = [
                ('start', 'Bắt đầu nhận thông báo'),
                ('status', 'Kiểm tra trạng thái của bot'),
                ('trades', 'Xem lịch sử giao dịch gần đây'),
                ('settings', 'Xem tất cả cài đặt hiện tại'),
                ('strategy', 'Xem cài đặt chiến lược giao dịch'),
                ('risk', 'Xem cài đặt quản lý rủi ro'),
                ('params', 'Xem danh sách tham số có thể thay đổi'),
                ('set', 'Thay đổi một tham số cụ thể'),
                ('setmode', 'Chuyển đổi chế độ DEMO/LIVE'),
                ('setrisk', 'Thay đổi % rủi ro mỗi giao dịch'),
                ('setinterval', 'Thay đổi khoảng thời gian giữa các thông báo tín hiệu'),
                ('help', 'Hiển thị trợ giúp')
            ]
            
            # Check if commands need to be updated
            try:
                # Get current commands from Telegram
                from telegram import BotCommand
                current_commands = self.bot.get_my_commands()
                
                # Check if commands match the current set
                current_commands_dict = {cmd.command: cmd.description for cmd in current_commands}
                commands_dict = {cmd[0]: cmd[1] for cmd in commands}
                
                # If commands are identical, no need to update
                if current_commands_dict == commands_dict and len(current_commands) == len(commands):
                    logger.debug("Bot commands không thay đổi và không cần cập nhật")
                    return True
                
                logger.info("Bot commands đã thay đổi, tiến hành cập nhật ...")
            except Exception as e:
                # If we can't get current commands, just set them
                logger.debug(f"Could not check existing commands, will set them: {e}")
            
            # Convert to BotCommand objects
            from telegram import BotCommand
            bot_commands = [BotCommand(command, description) for command, description in commands]
            
            # Set commands for the bot
            self.bot.set_my_commands(bot_commands)
            logger.info(f"Đăng ký {len(bot_commands)} bot commands thành công")
            return True
            
        except Exception as e:
            logger.error(f"Error setting bot commands: {e}")
            return False
    
    def send_notification(self, message, chat_id=None, is_urgent=False):
        """Convenience method to send a notification"""
        if not self.initialized or not self.enabled:
            logger.debug(f"Skipping Telegram notification, bot not initialized or disabled: {message}")
            return False
        
        if not self.chat_ids and not chat_id:
            logger.debug("No recipients for Telegram notification")
            return False
            
        return self.message_worker.queue_message(message, chat_id)
    
    def send_trade_signal(self, symbol, signal_type, entry_price, target_price=None, stop_loss=None, risk_reward=None):
        """Send notification about new trading signal"""
        if not self.initialized or not self.enabled:
            return False
            
        return self.message_handlers.send_trade_signal(
            self.send_notification,
            symbol, 
            signal_type, 
            entry_price, 
            target_price, 
            stop_loss, 
            risk_reward
        )
    
    def send_position_update(self, symbol, action, entry_price=None, exit_price=None, quantity=None, profit=None, stop_loss=None, take_profit=None, risk_reward=None, closed_count=None):
        """Send notification about position update (open/close)"""
        if not self.initialized or not self.enabled:
            return False
            
        return self.message_handlers.send_position_update(
            self.send_notification,
            symbol, 
            action, 
            entry_price, 
            exit_price, 
            quantity, 
            profit, 
            stop_loss, 
            take_profit, 
            risk_reward, 
            closed_count
        )
    
    def send_system_notification(self, notification_type, message, severity="info"):
        """Send system notification"""
        if not self.initialized or not self.enabled:
            return False
            
        return self.message_handlers.send_system_notification(
            self.send_notification,
            notification_type, 
            message, 
            severity
        )
    
    def register_bot_controller(self, bot_controller):
        """Register a bot controller to access data directly"""
        self.bot_controller = bot_controller
        
        # Register with all handlers
        self.command_handlers.register_bot_controller(bot_controller)
        self.settings_handlers.register_bot_controller(bot_controller)
        self.parameter_handlers.register_bot_controller(bot_controller)
        
        logger.info("Registered BotController with TelegramNotifier")
        
        # Update handler for status command
        if self.updater and self.updater.dispatcher:
            try:
                # Get python-telegram-bot version
                import telegram
                version = telegram.__version__.split('.')
                major_version = int(version[0]) if version else 0
                
                # Find and replace the status command handler
                dispatcher = self.updater.dispatcher
                
                if major_version >= 13:
                    # Python-telegram-bot version 13+
                    handlers_to_remove = []
                    
                    # Find all handlers for status command
                    for handler in dispatcher.handlers.get(0, []):
                        if isinstance(handler, CommandHandler) and "status" in handler.command:
                            handlers_to_remove.append(handler)
                    
                    # Remove found handlers
                    for handler in handlers_to_remove:
                        dispatcher.remove_handler(handler)
                else:
                    # Python-telegram-bot version < 13
                    handlers_to_remove = []
                    for group in self.updater.dispatcher.handlers:
                        for handler in self.updater.dispatcher.handlers[group]:
                            if isinstance(handler, CommandHandler) and "status" in handler.command:
                                handlers_to_remove.append((group, handler))
                    
                    # Remove found handlers
                    for group, handler in handlers_to_remove:
                        self.updater.dispatcher.remove_handler(handler, group)
                
                # Add new handler
                self.updater.dispatcher.add_handler(CommandHandler("status", self.command_handlers.updated_status_command))
            except Exception as e:
                logger.error(f"Error updating status handler: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
    def shutdown(self):
        """Close connection and shutdown bot"""
        if self.initialized:
            # Stop message worker
            if self.message_worker:
                self.message_worker.stop()
                
            # Stop updater
            if self.updater:
                self.updater.stop()
                
            logger.info("Closed Telegram Bot connection")
            self.initialized = False
            self.enabled = False