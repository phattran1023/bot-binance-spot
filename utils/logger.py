import logging
import os
from datetime import datetime
import sys
import traceback

class ColoredFormatter(logging.Formatter):
    """Formatter that adds colors to log messages"""
    COLORS = {
        'DEBUG': '\033[94m',    # Blue
        'INFO': '\033[92m',     # Green
        'WARNING': '\033[93m',  # Yellow
        'ERROR': '\033[91m',    # Red
        'CRITICAL': '\033[91m', # Red
        'IMPORTANT': '\033[96m', # Cyan
        'RESET': '\033[0m'      # Reset
    }

    def format(self, record):
        # Add custom level name coloring
        if record.levelname in self.COLORS:
            record.levelname_color = f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
        else:
            record.levelname_color = record.levelname
        
        # Format the message
        return super().format(record)

class Logger:
    """Custom logger for the bot"""
    def __init__(self):
        # Create logger
        self.logger = logging.getLogger("BotTrading")
        self.logger.setLevel(logging.DEBUG)
        
        # Add custom level for important notifications
        logging.addLevelName(25, "IMPORTANT")
        
        # Create handler for console output
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        
        # Create handler for file output
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        
        # Create filename with date
        log_file = os.path.join(
            log_dir, 
            f"bot_{datetime.now().strftime('%Y-%m-%d')}.log"
        )
        
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        
        # Create formatters
        console_format = "%(asctime)s - %(levelname_color)s - %(message)s"
        file_format = "%(asctime)s - %(levelname)s - %(message)s"
        
        console_formatter = ColoredFormatter(console_format, datefmt='%Y-%m-%d %H:%M:%S')
        file_formatter = logging.Formatter(file_format, datefmt='%Y-%m-%d %H:%M:%S')
        
        # Set formatters for handlers
        console_handler.setFormatter(console_formatter)
        file_handler.setFormatter(file_formatter)
        
        # Add handlers to logger
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)
        
        # Override phương thức info của logger để định dạng số
        _original_info = self.logger.info
        def info_with_formatting(msg, *args, **kwargs):
            """Định dạng số trong message trước khi ghi log"""
            if isinstance(msg, str):
                # Tìm và định dạng số trong message
                import re
                def replace_number(match):
                    try:
                        value = float(match.group(0))
                        return format_number(value)
                    except:
                        return match.group(0)
                
                # Tìm tất cả số thập phân có dạng khoa học (x.xxe-xx)
                msg = re.sub(r'\d+\.\d+e[+-]\d+', replace_number, msg)
            
            _original_info(msg, *args, **kwargs)

        # Thay thế phương thức gốc bằng phương thức đã được nâng cấp
        self.logger.info = info_with_formatting

        # Bổ sung phương thức important
        def important(msg, *args, **kwargs):
            self.logger.log(25, msg, *args, **kwargs)

        self.logger.important = important
        
    def debug(self, message):
        """Log debug message"""
        self.logger.debug(message)
        
    def info(self, message):
        """Log info message"""
        self.logger.info(message)
        
    def warning(self, message):
        """Log warning message"""
        self.logger.warning(message)
        
    def error(self, message):
        """Log error message"""
        self.logger.error(message)
        
    def critical(self, message):
        """Log critical message"""
        self.logger.critical(message)
        
    def important(self, message):
        """Log important notification (custom level)"""
        self.logger.log(25, message)

# Định dạng số thập phân cho hiển thị logs
def format_number(number):
    """Định dạng số để hiển thị đầy đủ thay vì ký hiệu khoa học"""
    if isinstance(number, float):
        if number < 0.001:
            return f"{number:.8f}"
        elif number < 1:
            return f"{number:.6f}"
        else:
            return f"{number:.4f}"
    return str(number)

# Singleton instance of logger
logger = Logger()
