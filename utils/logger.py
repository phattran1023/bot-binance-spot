import logging
import os
from datetime import datetime
import sys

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

# Singleton instance of logger
logger = Logger()
