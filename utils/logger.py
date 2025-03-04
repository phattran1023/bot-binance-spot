import logging
from datetime import datetime
import os

def setup_logger():
    logger = logging.getLogger('trading_bot')
    logger.setLevel(logging.INFO)
    
    # Tạo formatter cho log
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    
    # Tạo thư mục logs nếu chưa tồn tại
    logs_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)
    
    # File Handler - lưu tất cả các log vào file
    log_file = os.path.join(logs_dir, f'trading_{datetime.now().strftime("%Y%m%d")}.log')
    fh = logging.FileHandler(log_file)
    fh.setLevel(logging.INFO)  # Lưu tất cả các loại log vào file
    fh.setFormatter(formatter)
    
    # Console Handler - chỉ hiển thị WARNING và ERROR trở lên
    ch = logging.StreamHandler()
    ch.setLevel(logging.WARNING)  # Chỉ hiển thị WARNING, ERROR và CRITICAL
    ch.setFormatter(formatter)
    
    # Thêm handlers cho logger
    logger.addHandler(fh)
    logger.addHandler(ch)
    
    # Tạo một handler riêng cho các log INFO quan trọng
    class ImportantInfoFilter(logging.Filter):
        def filter(self, record):
            return record.levelno == logging.INFO and 'important' in record.msg.lower()
    
    important_info_handler = logging.StreamHandler()
    important_info_handler.setLevel(logging.INFO)
    important_info_handler.addFilter(ImportantInfoFilter())
    important_info_handler.setFormatter(formatter)
    logger.addHandler(important_info_handler)
    
    return logger

logger = setup_logger()
