import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget
from bot_controller import BotController
from gui.main_window import MainWindow

def main():
    # Khởi tạo ứng dụng PyQt5
    app = QApplication(sys.argv)
    app.setStyle('Fusion')  # Sử dụng style Fusion cho giao diện đồng nhất
    
    try:
        # Khởi tạo controller
        bot_controller = BotController()
        
        # Khởi tạo giao diện
        main_window = MainWindow(bot_controller)
        main_window.show()
        
        # Cập nhật trạng thái kết nối
        connection_status = bot_controller.test_connection()
        main_window.update_connection_status(connection_status)
        
        # Thoát ứng dụng khi đóng cửa sổ
        sys.exit(app.exec_())
    except Exception as e:
        # Hiển thị lỗi nếu có
        error_window = QMainWindow()
        error_window.setWindowTitle("Lỗi khởi động")
        error_window.setGeometry(300, 300, 600, 200)
        
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Có lỗi xảy ra khi khởi động ứng dụng: {e}"))
        layout.addWidget(QLabel("Vui lòng kiểm tra đã cài đặt đầy đủ thư viện: PyQt5 và pyqtgraph"))
        
        central_widget = QWidget()
        central_widget.setLayout(layout)
        error_window.setCentralWidget(central_widget)
        
        error_window.show()
        sys.exit(app.exec_())

if __name__ == "__main__":
    main()
