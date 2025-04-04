from PyQt5.QtWidgets import (QWidget, QFormLayout, QLineEdit, 
                            QPushButton, QHBoxLayout, QMessageBox)
from PyQt5.QtCore import Qt
from utils.logger import logger
from .connection_test import ConnectionTestThread

class APISettingsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # API Key input
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        layout.addRow("API Key:", self.api_key_input)
        
        # API Secret input
        self.api_secret_input = QLineEdit()
        self.api_secret_input.setEchoMode(QLineEdit.Password)
        layout.addRow("API Secret:", self.api_secret_input)
        
        # Test and Save buttons
        buttons_layout = QHBoxLayout()
        
        self.test_btn = QPushButton("Kiểm tra kết nối")
        self.test_btn.clicked.connect(self.test_connection)
        buttons_layout.addWidget(self.test_btn)
        
        self.save_btn = QPushButton("Lưu API Key")
        self.save_btn.clicked.connect(self.save_settings)
        buttons_layout.addWidget(self.save_btn)
        
        layout.addRow("", buttons_layout)
        
    def load_settings(self):
        api_config = self.bot_controller.get_api_config()
        if api_config:
            self.api_key_input.setText(api_config.get('api_key', ''))
            self.api_secret_input.setText(api_config.get('api_secret', ''))
            
    def save_settings(self):
        api_key = self.api_key_input.text()
        api_secret = self.api_secret_input.text()
        
        result = self.bot_controller.save_api_config(api_key, api_secret)
        
        if result:
            QMessageBox.information(self, "Thành công", "API key đã được lưu thành công.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu API key. Vui lòng kiểm tra lại.")
            
    def test_connection(self):
        self.test_btn.setEnabled(False)
        self.test_btn.setText("Đang kiểm tra...")
        
        api_key = self.api_key_input.text()
        api_secret = self.api_secret_input.text()
        
        # Lưu API key tạm thời trước khi kiểm tra
        self.bot_controller.save_api_config(api_key, api_secret)
        
        # Khởi tạo worker thread
        self.test_thread = ConnectionTestThread(self.bot_controller)
        self.test_thread.finished.connect(self.on_test_finished)
        self.test_thread.start()
        
    def on_test_finished(self, success):
        self.test_btn.setEnabled(True)
        self.test_btn.setText("Kiểm tra kết nối")
        
        if success:
            QMessageBox.information(self, "Kết nối thành công", "Kết nối với Binance API thành công!")
        else:
            QMessageBox.warning(self, "Lỗi kết nối", "Không thể kết nối với Binance API. Vui lòng kiểm tra lại API key và API secret.")
