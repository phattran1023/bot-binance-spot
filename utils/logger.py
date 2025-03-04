import logging
from datetime import datetime
import os
import sys

# Tạo custom log level cho thông tin quan trọng
IMPORTANT_INFO = 25  # Giữa INFO (20) và WARNING (30)
logging.addLevelName(IMPORTANT_INFO, "IMPORTANT")

# Định nghĩa phương thức cho log level mới
def important(self, message, *args, **kwargs):
    if self.isEnabledFor(IMPORTANT_INFO):
        self._log(IMPORTANT_INFO, message, args, **kwargs)

# Thêm phương thức vào logging.Logger
logging.Logger.important = important

# Tạo class cho định dạng màu trong console
class ColoredFormatter(logging.Formatter):
    """Formatter thêm màu cho output trên console"""
    
    COLORS = {
        'DEBUG': '\033[94m',  # Blue
        'INFO': '\033[92m',   # Green
        'IMPORTANT': '\033[96m',  # Cyan
        'WARNING': '\033[93m',  # Yellow
        'ERROR': '\033[91m',   # Red
        'CRITICAL': '\033[41m\033[97m',  # White on Red background
        'RESET': '\033[0m'    # Reset color
    }
    
    def format(self, record):
        # Lưu trữ level name gốc
        original_levelname = record.levelname
        
        # Thêm màu cho levelname trong console
        if record.levelname in self.COLORS:
            record.levelname = f"{self.COLORS[record.levelname]}{record.levelname}{self.COLORS['RESET']}"
        
        result = super().format(record)
        
        # Khôi phục levelname gốc
        record.levelname = original_levelname
        
        return result

def setup_logger():
    logger = logging.getLogger('trading_bot')
    logger.setLevel(logging.INFO)
    
    # Xóa handlers cũ nếu có
    if logger.hasHandlers():
        logger.handlers.clear()
    
    # Tạo formatter cho file log (không có màu)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Tạo formatter cho console (có màu)
    console_formatter = ColoredFormatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Tạo thư mục logs nếu chưa tồn tại
    logs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)
    
    # File Handler - lưu tất cả các log vào file
    log_file = os.path.join(logs_dir, f'trading_{datetime.now().strftime("%Y%m%d")}.log')
    fh = logging.FileHandler(log_file, encoding='utf-8')
    fh.setLevel(logging.INFO)
    fh.setFormatter(file_formatter)
    
    # Console Handler - hiển thị IMPORTANT và ERROR trở lên
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(IMPORTANT_INFO)  # Chỉ hiển thị IMPORTANT, WARNING, ERROR và CRITICAL
    ch.setFormatter(console_formatter)
    
    # Thêm handlers cho logger
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    # Tạo bộ lọc cho các loại thông tin quan trọng dù ở mức INFO
    class TradeSignalFilter(logging.Filter):
        def filter(self, record):
            if record.levelno == logging.INFO:
                message = record.getMessage().lower()
                # Các từ khóa đánh dấu thông tin quan trọng
                important_keywords = [
                    'signal', 'tín hiệu', 'buy', 'sell', 'mua', 'bán',
                    'thực hiện', 'execute', 'order', 'lệnh',
                    'crossover', 'position size', 'stop loss', 'take profit'
                ]
                return any(keyword in message for keyword in important_keywords)
            return False
    
    # Handler riêng cho các tín hiệu giao dịch quan trọng
    trade_signal_handler = logging.StreamHandler(sys.stdout)
    trade_signal_handler.setLevel(logging.INFO)
    trade_signal_handler.addFilter(TradeSignalFilter())
    trade_signal_handler.setFormatter(console_formatter)
    logger.addHandler(trade_signal_handler)
    
    return logger

# Khởi tạo logger
logger = setup_logger()
