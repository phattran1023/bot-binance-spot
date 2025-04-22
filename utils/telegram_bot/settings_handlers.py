"""
Settings and parameter handlers for the Telegram bot
"""
import logging

logger = logging.getLogger(__name__)

class SettingsHandlers:
    """
    Handles settings-related Telegram commands
    """
    def __init__(self, message_handlers, bot_controller=None):
        self.bot_controller = bot_controller
        self.message_handlers = message_handlers
        
    def register_bot_controller(self, bot_controller):
        """Register a bot controller"""
        self.bot_controller = bot_controller
    
    def settings_command(self, update, context):
        """Handle /settings command to view all current settings"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Get settings from bot_controller
            trading_params = self.bot_controller.get_trading_params()
            risk_settings = self.bot_controller.get_risk_settings()
            strategy_settings = self.bot_controller.get_strategy_settings()
            mode = "DEMO" if self.bot_controller.get_mode() else "LIVE"
            
            # Create settings message
            settings_message = f"⚙️ <b>CÀI ĐẶT HIỆN TẠI</b>\n\n"
            
            # General information
            settings_message += f"<b>Chế độ:</b> {mode}\n"
            settings_message += f"<b>Cặp giao dịch:</b> {trading_params.get('symbol', 'Chưa thiết lập')}\n\n"
            
            # Risk information
            settings_message += f"<b>Phần trăm rủi ro mỗi giao dịch:</b> {risk_settings.get('risk_percent', 0)}%\n"
            settings_message += f"<b>Stop Loss:</b> {risk_settings.get('stop_loss_percent', 0)*100}%\n"
            settings_message += f"<b>Take Profit:</b> {risk_settings.get('take_profit_percent', 0)*100}%\n"
            settings_message += f"<b>Sử dụng Trailing Stop:</b> {'Có' if risk_settings.get('trailing_stop', False) else 'Không'}\n\n"
            
            # Strategy information
            settings_message += f"<b>Chiến lược:</b> {strategy_settings.get('strategy_name', 'enhanced')}\n"
            settings_message += f"<b>MA Ngắn:</b> {strategy_settings.get('ma_short', 0)}\n"
            settings_message += f"<b>MA Dài:</b> {strategy_settings.get('ma_long', 0)}\n"
            settings_message += f"<b>RSI Period:</b> {strategy_settings.get('rsi_period', 0)}\n"
            
            # Add notification interval
            settings_message += f"\n<b>Khoảng thời gian giữa các thông báo tín hiệu:</b> {self.message_handlers.min_time_between_signals} phút\n"
            
            # Add timestamp
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            settings_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Send settings message
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=settings_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Error getting settings: {e}")
            import traceback
            logger.error(traceback.format_exc())
            error_message = f"❌ <b>Lỗi khi lấy thông tin cài đặt</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def strategy_command(self, update, context):
        """Handle /strategy command to view strategy settings"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Get strategy settings from bot_controller
            strategy_settings = self.bot_controller.get_strategy_settings()
            
            # Create strategy message
            strategy_message = f"📊 <b>CÀI ĐẶT CHIẾN LƯỢC</b>\n\n"
            
            # General strategy information
            strategy_message += f"<b>Chiến lược:</b> {strategy_settings.get('strategy_name', 'enhanced')}\n\n"
            
            # Moving Average parameters
            strategy_message += "<b>Moving Average:</b>\n"
            strategy_message += f"• MA Ngắn: {strategy_settings.get('ma_short', 0)}\n"
            strategy_message += f"• MA Dài: {strategy_settings.get('ma_long', 0)}\n"
            strategy_message += f"• MA Trend: {strategy_settings.get('ma_trend', 0)}\n\n"
            
            # RSI parameters
            strategy_message += "<b>RSI:</b>\n"
            strategy_message += f"• Chu kỳ: {strategy_settings.get('rsi_period', 0)}\n"
            strategy_message += f"• Quá mua: {strategy_settings.get('rsi_overbought', 0)}\n"
            strategy_message += f"• Quá bán: {strategy_settings.get('rsi_oversold', 0)}\n\n"
            
            # MACD parameters
            strategy_message += "<b>MACD:</b>\n"
            strategy_message += f"• Fast: {strategy_settings.get('macd_fast', 0)}\n"
            strategy_message += f"• Slow: {strategy_settings.get('macd_slow', 0)}\n"
            strategy_message += f"• Signal: {strategy_settings.get('macd_signal', 0)}\n\n"
            
            # Other parameters
            strategy_message += "<b>Tham số khác:</b>\n"
            strategy_message += f"• Xác nhận tối thiểu: {strategy_settings.get('min_confirmation', 0)}\n"
            strategy_message += f"• Biến động tối thiểu: {strategy_settings.get('min_volatility', 0)}%\n"
            
            # Add timestamp
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            strategy_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Send strategy message
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=strategy_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Error getting strategy information: {e}")
            error_message = f"❌ <b>Lỗi khi lấy thông tin chiến lược</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def risk_command(self, update, context):
        """Handle /risk command to view risk management settings"""
        if not self.bot_controller:
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text="⚠️ Bot chưa được khởi tạo đầy đủ. Vui lòng thử lại sau.",
                parse_mode='HTML'
            )
            return
            
        try:
            # Get risk settings from bot_controller
            risk_settings = self.bot_controller.get_risk_settings()
            
            # Create risk message
            risk_message = f"🛡️ <b>CÀI ĐẶT QUẢN LÝ RỦI RO</b>\n\n"
            
            # Risk information
            risk_message += f"<b>Phần trăm rủi ro mỗi giao dịch:</b> {risk_settings.get('risk_percent', 0)}%\n"
            risk_message += f"<b>Stop Loss:</b> {risk_settings.get('stop_loss_percent', 0)*100}%\n"
            risk_message += f"<b>Take Profit:</b> {risk_settings.get('take_profit_percent', 0)*100}%\n"
            risk_message += f"<b>Sử dụng SL/TP:</b> {'Có' if risk_settings.get('use_sl_tp', False) else 'Không'}\n"
            risk_message += f"<b>Sử dụng Trailing Stop:</b> {'Có' if risk_settings.get('trailing_stop', False) else 'Không'}\n"
            
            # Add timestamp
            import datetime
            timestamp = datetime.datetime.now().strftime("%H:%M:%S %d/%m/%Y")
            risk_message += f"\n<i>Cập nhật lúc: {timestamp}</i>"
            
            # Send risk message
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=risk_message,
                parse_mode='HTML'
            )
            
        except Exception as e:
            logger.error(f"Error getting risk information: {e}")
            error_message = f"❌ <b>Lỗi khi lấy thông tin rủi ro</b>\n\n{str(e)}"
            context.bot.send_message(
                chat_id=update.effective_chat.id, 
                text=error_message,
                parse_mode='HTML'
            )
    
    def params_command(self, update, context):
        """Handle /params command to view list of changeable parameters"""
        # Create parameters message
        params_message = f"📝 <b>DANH SÁCH THAM SỐ CÓ THỂ THAY ĐỔI</b>\n\n"
        
        # General parameters list
        params_message += "<b>Tham số chung:</b>\n"
        params_message += "• <code>mode</code> - Chế độ giao dịch (demo/live)\n"
        params_message += "• <code>risk_percent</code> - Phần trăm rủi ro mỗi giao dịch\n"
        params_message += "• <code>min_time_between_signals</code> - Khoảng thời gian giữa các thông báo tín hiệu (phút)\n\n"
        
        # Strategy parameters list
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
        
        # Risk parameters list
        params_message += "<b>Tham số rủi ro:</b>\n"
        params_message += "• <code>stop_loss</code> - Phần trăm Stop Loss\n"
        params_message += "• <code>take_profit</code> - Phần trăm Take Profit\n"
        params_message += "• <code>use_sl_tp</code> - Sử dụng SL/TP (true/false)\n"
        params_message += "• <code>trailing_stop</code> - Sử dụng Trailing Stop (true/false)\n\n"
        
        # Usage examples
        params_message += "<b>Cách sử dụng:</b>\n"
        params_message += "• Thay đổi MA Ngắn: <code>/set ma_short 10</code>\n"
        params_message += "• Thay đổi phần trăm rủi ro: <code>/setrisk 2</code>\n"
        params_message += "• Chuyển sang chế độ Demo: <code>/setmode demo</code>\n"
        params_message += "• Thay đổi khoảng thời gian thông báo: <code>/setinterval 30</code>\n"
        
        # Send parameters message
        context.bot.send_message(
            chat_id=update.effective_chat.id, 
            text=params_message,
            parse_mode='HTML'
        )