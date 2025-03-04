from bot_controller import BotController
from utils.logger import logger
import time

def main():
    # Khởi tạo controller
    bot_controller = BotController()
    
    print("\nKhởi động Bot Trading...")
    print("Bot sẽ hoạt động ở chế độ", "DEMO" if bot_controller.get_mode() else "LIVE")
    print("Các log quan trọng và lỗi sẽ được hiển thị ở console")
    print("Để dừng bot, nhấn Ctrl+C")
    
    # Khởi động bot
    bot_controller.start()
    
    # Giữ main thread chạy
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng bot...")
        bot_controller.stop()
        print("Bot đã dừng thành công.")

if __name__ == "__main__":
    main()
