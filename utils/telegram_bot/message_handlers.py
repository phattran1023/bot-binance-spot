"""
Message handlers for the Telegram bot
"""
import logging
import datetime
from utils.telegram_bot.base import format_timestamp

logger = logging.getLogger(__name__)

class MessageHandlers:
    """
    Handles all Telegram notification messages
    """
    def __init__(self):
        # Variables to control notification frequency
        self.last_signal_time = {}  # Store timestamp of last signal by type
        self.min_time_between_signals = 15  # Minimum time between signals (minutes)
        
    def set_notification_interval(self, minutes):
        """Set the minimum time between signal notifications"""
        self.min_time_between_signals = minutes
        return self.min_time_between_signals
        
    def send_notification(self, notification_func, message, chat_id=None, is_urgent=False):
        """
        Send notification via Telegram
        
        Parameters:
        -----------
        notification_func : function
            The function to call to send the actual notification
        message : str
            Message content to send
        chat_id : int, optional
            Specific chat ID to send message to. If None, send to all registered chat IDs
        is_urgent : bool, optional
            Mark message as urgent, add emoji and appropriate formatting
        """
        # Format message if urgent
        if is_urgent:
            message = f"🚨 <b>THÔNG BÁO KHẨN CẤP</b> 🚨\n\n{message}"
        
        # Send to queue for processing
        return notification_func(message, chat_id)
    
    def send_trade_signal(self, notification_func, symbol, signal_type, entry_price, target_price=None, stop_loss=None, risk_reward=None):
        """
        Send notification about new trading signal
        
        Parameters:
        -----------
        notification_func : function
            The function to call to send the actual notification
        symbol : str
            Trading pair code (e.g. BTCUSDT)
        signal_type : str
            Signal type (LONG/SHORT)
        entry_price : float
            Entry price
        target_price : float, optional
            Target price
        stop_loss : float, optional
            Stop loss price
        risk_reward : float, optional
            Risk/reward ratio
        """
        # Check last notification time
        current_time = datetime.datetime.now()
        signal_key = f"{symbol}_{signal_type}"
        
        # If first signal or enough time has passed since last signal
        if (signal_key not in self.last_signal_time or 
            (current_time - self.last_signal_time[signal_key]).total_seconds() / 60 >= self.min_time_between_signals):
            
            # Update last signal time
            self.last_signal_time[signal_key] = current_time
            
            # Emoji based on signal type
            emoji = "🟢" if signal_type.upper() == "LONG" else "🔴"
            
            # Create message
            message = (
                f"{emoji} <b>TÍN HIỆU GIAO DỊCH MỚI</b> {emoji}\n\n"
                f"<b>Cặp:</b> {symbol}\n"
                f"<b>Loại:</b> {signal_type.upper()}\n"
                f"<b>Giá vào:</b> {entry_price}\n"
            )
            
            # Add additional information if available
            if target_price:
                message += f"<b>Mục tiêu:</b> {target_price}\n"
            if stop_loss:
                message += f"<b>Dừng lỗ:</b> {stop_loss}\n"
            if risk_reward:
                message += f"<b>R/R:</b> {risk_reward:.2f}\n"
                
            # Add timestamp
            message += f"\n<i>Thời gian: {format_timestamp()}</i>"
            
            # Send notification
            return notification_func(message, None)
        else:
            # Log skipped notification due to time constraint
            time_since_last = (current_time - self.last_signal_time[signal_key]).total_seconds() / 60
            logger.info(f"Skipping {signal_type} signal for {symbol}: Only {time_since_last:.1f} minutes since last notification (need {self.min_time_between_signals} minutes)")
            return False
    
    def send_position_update(self, notification_func, symbol, action, entry_price=None, exit_price=None, quantity=None, profit=None, stop_loss=None, take_profit=None, risk_reward=None, closed_count=None):
        """
        Send notification about position update (open/close)
        
        Parameters:
        -----------
        notification_func : function
            The function to call to send the actual notification
        symbol : str
            Trading pair code (e.g. BTCUSDT)
        action : str
            Action (OPENED/CLOSED)
        entry_price : float, optional
            Entry price (for OPENED)
        exit_price : float, optional
            Exit price (for CLOSED)
        quantity : float, optional
            Trading quantity
        profit : float, optional
            Profit/Loss (only for CLOSED)
        stop_loss : float, optional
            Stop loss price (for OPENED)
        take_profit : float, optional
            Take profit price (for OPENED)
        risk_reward : float, optional
            Risk/reward ratio (for OPENED)
        closed_count : int, optional
            Number of positions closed (for CLOSED)
        """
        # Emoji and title based on action
        if action.upper() == "OPENED":
            emoji = "📈"
            title = "VỊ THẾ MỚI"
        else:  # CLOSED
            emoji = "📉"
            title = "ĐÓNG VỊ THẾ"
            
        # Create message
        message = f"{emoji} <b>{title}</b> {emoji}\n\n<b>Cặp:</b> {symbol}\n"
        
        # Add details based on action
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
            
        # Add timestamp
        message += f"\n<i>Thời gian: {format_timestamp()}</i>"
        
        # Send notification
        return notification_func(message, None)
    
    def send_system_notification(self, notification_func, notification_type, message, severity="info"):
        """
        Send system notification
        
        Parameters:
        -----------
        notification_func : function
            The function to call to send the actual notification
        notification_type : str
            Notification type (ERROR, WARNING, INFO, etc.)
        message : str
            Notification content
        severity : str, optional
            Severity level (info, warning, error)
        """
        # Skip notification for Binance "insufficient balance" errors (code -2010)
        if "insufficient balance" in message.lower() or "-2010" in message:
            logger.info(f"Skipping Telegram notification for insufficient balance error: {message}")
            return False
            
        # Emoji based on severity
        severity_emoji = "ℹ️"
        if severity.lower() == "warning":
            severity_emoji = "⚠️"
        elif severity.lower() == "error":
            severity_emoji = "❌"
        elif severity.lower() == "success":
            severity_emoji = "✅"
            
        # Create title
        title = f"{severity_emoji} {notification_type}"
        
        # Create message
        full_message = f"<b>{title}</b>\n\n{message}"
        
        # Determine urgency based on severity
        is_urgent = severity.lower() in ["error", "critical"]
        
        # Add timestamp
        full_message += f"\n\n<i>Thời gian: {format_timestamp()}</i>"
        
        # Send notification
        return self.send_notification(notification_func, full_message, is_urgent=is_urgent)