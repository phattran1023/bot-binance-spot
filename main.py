import sys
import os
import platform
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from bot_controller import BotController
from gui.main_window import MainWindow
from utils.logger import logger
import logging
from utils.splash_screen import show_splash_screen

def setup_environment():
    """Thiết lập môi trường làm việc"""
    # Đảm bảo đường dẫn làm việc là thư mục chứa script
    if getattr(sys, 'frozen', False):
        # Nếu đang chạy từ file exe (đã đóng gói)
        application_path = os.path.dirname(sys.executable)
        os.chdir(application_path)
    else:
        # Nếu đang chạy từ script python
        application_path = os.path.dirname(os.path.abspath(__file__))

    # Thiết lập level log phù hợp - Sử dụng try-except để xử lý nếu không có setLevel
    try:
        logger.setLevel(logging.INFO)
    except AttributeError:
        # Nếu logger không có phương thức setLevel, thử dùng phương thức khác
        try:
            logger.logger.setLevel(logging.INFO)  # Thử truy cập logger bên trong nếu có
        except:
            pass  # Bỏ qua nếu không thể đặt level
    
    logger.info(f"Khởi động ứng dụng từ {application_path}")
    logger.info(f"Hệ điều hành: {platform.system()} {platform.release()}")

def main():
    """Hàm chính để khởi động ứng dụng"""
    # Thiết lập môi trường
    setup_environment()
    
    # Khởi tạo ứng dụng Qt
    app = QApplication(sys.argv)
    
    # Hiển thị splash screen
    splash = show_splash_screen(app, "gui/resources/splash.png", "Bot Trading v1.0")
    
    # Khởi tạo bot controller
    logger.info("Khởi tạo Bot Controller...")
    bot_controller = BotController()
    
    # Khởi tạo giao diện chính
    logger.info("Khởi tạo giao diện chính...")
    window = MainWindow(bot_controller)
    
    # Đóng splash screen và hiển thị cửa sổ chính
    splash.finish(window)
    window.show()
    
    # Chạy vòng lặp sự kiện
    sys.exit(app.exec_())

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        # Thêm xử lý lỗi an toàn hơn khi logger gặp vấn đề
        try:
            logger.critical(f"Lỗi nghiêm trọng: {e}")
        except:
            print(f"CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
