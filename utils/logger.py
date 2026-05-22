import logging
import os
import sys
from datetime import datetime
import colorama
from colorama import Fore, Style

colorama.init()

LOG_IMPORTANT = 35
logging.addLevelName(LOG_IMPORTANT, "IMPORTANT")

class ColoredFormatter(logging.Formatter):
    """Định dạng logger với màu sắc"""
    
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.WHITE,
        'WARNING': Fore.YELLOW,
        'IMPORTANT': Fore.LIGHTGREEN_EX,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Style.BRIGHT
    }
    
    def format(self, record):
        # Gán màu tương ứng với mức độ log
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{Style.RESET_ALL}"
            record.msg = f"{self.COLORS[levelname]}{record.msg}{Style.RESET_ALL}"
        
        return super().format(record)

class Logger(logging.Logger):
    """Logger tùy chỉnh với màu sắc và các mức độ bổ sung"""
    
    def __init__(self, name):
        super().__init__(name)
        
        # Tạo thư mục logs nếu chưa tồn tại
        os.makedirs('logs', exist_ok=True)
        
        # Đặt mức độ log mặc định
        self.setLevel(logging.DEBUG)
        
        # Định dạng log
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        date_format = '%H:%M:%S'
        
        # Tạo file handler
        log_file = os.path.join('logs', f"{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(log_format, date_format)
        file_handler.setFormatter(file_formatter)
        
        # Tạo console handler với màu sắc
        # Reconfigure stdout de ho tro UTF-8 tren Windows
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = ColoredFormatter(log_format, date_format)
        console_handler.setFormatter(console_formatter)
        
        # Thêm handlers
        self.addHandler(file_handler)
        self.addHandler(console_handler)
    
    def important(self, msg, *args, **kwargs):
        """Phương thức log quan trọng - nổi bật"""
        if self.isEnabledFor(LOG_IMPORTANT):
            self._log(LOG_IMPORTANT, msg, args, **kwargs)

# Khởi tạo logger toàn cục
logging.setLoggerClass(Logger)
logger = logging.getLogger('BotTrading')

# Thêm phương thức important cho logger
setattr(logging.Logger, 'important', Logger.important)
