import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler

class Logger:
    """Custom logger class for the application"""
    
    def __init__(self, name="BotTrading", log_level=logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(log_level)
        self.setup_handlers()
        
        # Thêm các phương thức thiếu cho tương thích
        self.INFO = logging.INFO
        self.DEBUG = logging.DEBUG
        self.WARNING = logging.WARNING
        self.ERROR = logging.ERROR
        self.CRITICAL = logging.CRITICAL
        
    def setLevel(self, level):
        """Adds compatibility with standard logging"""
        self.logger.setLevel(level)
    
    def setup_handlers(self):
        # Tạo thư mục logs nếu chưa có
        if not os.path.exists('logs'):
            os.makedirs('logs')
        
        # Tạo tên file log dựa trên ngày
        log_file = f"logs/bot_{datetime.now().strftime('%Y%m%d')}.log"
        
        # Handler file
        file_handler = RotatingFileHandler(
            log_file, maxBytes=5*1024*1024, backupCount=5, encoding='utf-8'
        )
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        
        # Handler console
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        
        # Thêm handlers vào logger
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def debug(self, message):
        self.logger.debug(message)
    
    def info(self, message):
        self.logger.info(message)
    
    def warning(self, message):
        self.logger.warning(message)
    
    def error(self, message):
        self.logger.error(message)
    
    def critical(self, message):
        self.logger.critical(message)
    
    def important(self, message):
        """Log important messages with distinct formatting"""
        self.logger.info(f"!!! {message} !!!")
    
    def transaction(self, message):
        """Log transaction related messages"""
        self.logger.info(f"💰 {message}")


# Tạo instance logger toàn cục
logger = Logger()
