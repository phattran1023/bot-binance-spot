import time
import threading
import msvcrt
import os
from bot_controller import BotController
from utils.logger import logger

def keyboard_input_handler(bot_controller):
    """Xử lý đầu vào từ bàn phím để điều khiển bot"""
    print("\nPhím điều khiển:")
    print("  D - Chuyển đổi chế độ Demo/Live")
    print("  R - Reset dữ liệu giao dịch")
    print("  H - Hiển thị trợ giúp")
    print("  Q - Thoát")
    
    while True:
        if msvcrt.kbhit():
            key = msvcrt.getch().decode('utf-8', errors='ignore').upper()
            
            if key == 'D':
                is_demo = bot_controller.get_mode()
                bot_controller.set_mode(not is_demo)
                mode_str = 'DEMO' if not is_demo else 'LIVE'
                print(f"\nĐã chuyển sang chế độ {mode_str}")
            
            elif key == 'R':
                confirm = input("\nBạn có chắc chắn muốn xóa lịch sử giao dịch? (y/n): ")
                if confirm.lower() == 'y':
                    bot_controller.reset_all_history()
                    print("Đã reset tất cả dữ liệu giao dịch")
            
            elif key == 'H':
                print("\n=== TRỢ GIÚP ===")
                print("Bot này chạy tự động dựa trên chiến lược đã cấu hình.")
                print("Ở chế độ DEMO, giao dịch được mô phỏng và ghi lại nhưng không thực hiện.")
                print("Ở chế độ LIVE, giao dịch thực sẽ được thực hiện qua tài khoản Binance của bạn.")
                print("\nPhím điều khiển:")
                print("  D - Chuyển đổi chế độ Demo/Live")
                print("  R - Reset dữ liệu giao dịch")
                print("  H - Hiển thị trợ giúp")
                print("  Q - Thoát")
            
            elif key == 'Q':
                print("\nĐang thoát...")
                bot_controller.stop()
                os._exit(0)  # Thoát bắt buộc
        
        time.sleep(0.1)

def main():
    print("==================================")
    print("      CRYPTOCURRENCY TRADING BOT      ")
    print("==================================")
    print("\nĐang khởi tạo bot...")
    
    # Khởi tạo controller
    bot_controller = BotController()
    
    # Bắt đầu luồng xử lý đầu vào từ bàn phím
    input_thread = threading.Thread(
        target=keyboard_input_handler, 
        args=(bot_controller,),
        daemon=True
    )
    input_thread.start()
    
    print("\nBot đang chạy ở chế độ", "DEMO" if bot_controller.get_mode() else "LIVE")
    print("Điều khiển tương tác đã bật. Nhấn 'H' để xem trợ giúp.")
    print("Nhấn Ctrl+C để dừng")
    
    # Khởi động bot
    bot_controller.start()
    
    # Giữ main thread chạy
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nBắt đầu tắt bot...")
        bot_controller.stop()
        print("Bot đã dừng thành công.")

if __name__ == "__main__":
    main()
