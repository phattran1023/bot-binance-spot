
import logging

# Tạo và cấu hình logger
logger = logging.getLogger('BotTrading')
logger.setLevel(logging.INFO)

# Tạo console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)

# Tạo formatter
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)

# Thêm handler vào logger
logger.addHandler(console_handler)

# Thêm các phương thức tiện ích
def important(msg, *args, **kwargs):
    logger.log(25, msg, *args, **kwargs)  # Mức độ giữa WARNING và INFO

# Thêm mức độ IMPORTANT
logging.addLevelName(25, 'IMPORTANT')
logger.important = important
