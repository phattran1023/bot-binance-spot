"""
Parameter setting commands for the Telegram bot
"""
import logging

logger = logging.getLogger(__name__)

class ParameterHandlers:
    """
    Handles parameter change commands
    """
    def __init__(self, message_handlers, bot_controller=None):
        self.bot_controller = bot_controller
        self.message_handlers = message_handlers
        
    def register_bot_controller(self, bot_controller):
        """Register a bot controller"""
        self.bot_controller = bot_controller
    
    def set_param_command(self, update, context):
        """Handle /set command to change a specific parameter"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Check input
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
            
            # Handle strategy parameters
            if param_name in ['ma_short', 'ma_long', 'ma_trend', 'rsi_period', 'rsi_overbought', 
                             'rsi_oversold', 'macd_fast', 'macd_slow', 'macd_signal', 
                             'min_confirmation', 'min_volatility']:
                # Get current settings
                strategy_settings = self.bot_controller.get_strategy_settings()
                
                # Update new parameter
                strategy_settings[param_name] = param_value
                
                # Save new settings
                result = self.bot_controller.settings_controller.save_strategy_settings(strategy_settings)
                
                # Reinitialize strategy with new parameters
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
                
            # Handle risk parameters
            elif param_name in ['stop_loss', 'take_profit', 'use_sl_tp', 'trailing_stop']:
                # Get current settings
                risk_settings = self.bot_controller.get_risk_settings()
                
                # Convert percentage parameters to decimal
                if param_name in ['stop_loss', 'take_profit'] and isinstance(param_value, (int, float)):
                    param_value = param_value / 100.0
                
                # Map parameter names to actual risk_settings keys
                risk_param_map = {
                    'stop_loss': 'stop_loss_percent',
                    'take_profit': 'take_profit_percent',
                    'use_sl_tp': 'use_sl_tp',
                    'trailing_stop': 'trailing_stop'
                }
                
                # Update new parameter
                risk_settings[risk_param_map[param_name]] = param_value
                
                # Save new settings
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
            logger.error(f"Error changing parameter: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi tham số</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def set_mode_command(self, update, context):
        """Handle /setmode command to switch between DEMO and LIVE modes"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Check input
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
                # Switch to DEMO mode
                result = self.bot_controller.set_mode(True)
                mode_text = "DEMO"
            elif mode in ['live', 'l']:
                # Display warning and ask for confirmation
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
                # Switch to LIVE mode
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
            logger.error(f"Error changing mode: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi chế độ</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def set_risk_command(self, update, context):
        """Handle /setrisk command to change risk percentage per trade"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        # Check input
        args = context.args
        if not args:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="❌ <b>Thiếu tham số</b>\n\nCú pháp: /setrisk [giá_trị]",
                parse_mode='HTML'
            )
            return
            
        try:
            # Ensure value is a number
            try:
                risk_value = float(args[0])
            except ValueError:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải là một số",
                    parse_mode='HTML'
                )
                return
            
            # Check reasonable limits
            if risk_value <= 0 or risk_value > 10:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải > 0 và <= 10",
                    parse_mode='HTML'
                )
                return
            
            # Get current settings
            risk_settings = self.bot_controller.get_risk_settings()
            
            # Save new settings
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
            logger.error(f"Error changing risk: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi rủi ro</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def set_notification_interval(self, update, context):
        """Handle /setinterval command to change minimum time between signal notifications"""
        # Check input
        args = context.args
        if not args:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="❌ <b>Thiếu tham số</b>\n\nCú pháp: /setinterval [phút]\nVí dụ: /setinterval 30",
                parse_mode='HTML'
            )
            return
            
        try:
            # Ensure value is a number
            try:
                minutes = int(args[0])
            except ValueError:
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải là một số nguyên",
                    parse_mode='HTML'
                )
                return
            
            # Check reasonable limits
            if minutes < 1 or minutes > 1440:  # 1440 minutes = 24 hours
                context.bot.send_message(
                    chat_id=update.effective_chat.id, 
                    text="❌ <b>Giá trị không hợp lệ</b>\n\nGiá trị phải từ 1 đến 1440 phút (24 giờ)",
                    parse_mode='HTML'
                )
                return
            
            # Update interval
            old_interval = self.message_handlers.min_time_between_signals
            self.message_handlers.min_time_between_signals = minutes
            
            # Send success message
            success_message = f"✅ <b>Đã cập nhật thành công</b>\n\nKhoảng cách giữa các thông báo tín hiệu: {minutes} phút (trước đó: {old_interval} phút)"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=success_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Error changing notification interval: {e}")
            error_message = f"❌ <b>Lỗi khi thay đổi khoảng thời gian thông báo</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )