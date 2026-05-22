from PyQt5.QtWidgets import (QMainWindow, QTabWidget, QWidget, 
                            QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                            QComboBox, QStatusBar, QMessageBox, QAction, QApplication)
from PyQt5.QtCore import Qt, QTimer, QSettings
from PyQt5.QtGui import QIcon, QFont

from gui.chart_tab import ChartTab
from gui.settings_tab import SettingsTab
from gui.utils import create_label, StyleSheet
from gui.positions_tab import PositionsTab
from gui.dialogs.help_dialog import MainHelpDialog
from utils.logger import logger
from gui.adaptive_tab import AdaptiveTab
from datetime import datetime
import os

class MainWindow(QMainWindow):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
        # Set window icon
        icon_path = os.path.join('gui', 'resources', 'logo.ico')
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
            # Đặt icon cho taskbar
            import ctypes
            myappid = 'phatn00b.botspottrading.1.0'  # Định danh ứng dụng Windows
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        else:
            logger.warning(f"Không thể tải icon từ {icon_path}")
        
        # Khởi tạo settings lưu các tùy chọn UI
        self.settings = QSettings("BotTrading", "App")
        
        # Khởi tạo tiêu đề cửa sổ mặc định
        self.base_title = "Bot Trading - Binance"
        self.setWindowTitle(self.base_title)
        
        # Setup UI
        self.initUI()
        
        # Kiểm tra trạng thái API key khi khởi động
        self.check_api_key_status()
        
    def initUI(self):
        # Thiết lập cửa sổ chính
        self.setWindowTitle('Bot Trading - Binance')
        self.setGeometry(100, 100, 1200, 800)
        self.setWindowIcon(QIcon('gui/resources/logo.ico'))
        
        # Tạo thanh trạng thái
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.status_connection = QLabel("Trạng thái kết nối: Chưa kết nối")
        self.status_mode = QLabel("Chế độ: DEMO")
        self.status_time = QLabel(f"Thời gian: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        self.status_bar.addPermanentWidget(self.status_connection)
        self.status_bar.addPermanentWidget(self.status_mode)
        self.status_bar.addPermanentWidget(self.status_time)
        
        # Tạo widget trung tâm và layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        
        # Tạo header
        header_layout = QHBoxLayout()
        
        logo_label = QLabel("Binance Trading Bot")
        logo_label.setFont(QFont("Arial", 16, QFont.Bold))
        header_layout.addWidget(logo_label)
        
        header_layout.addStretch(1)
        
        # Nút Bật/Tắt duy nhất
        self.btn_toggle_bot = QPushButton("Bật Bot")
        self.btn_toggle_bot.setStyleSheet("""
            QPushButton {
                background-color: #27ae60; color: white; font-weight: bold;
                padding: 6px 20px; border-radius: 4px; font-size: 13px;
            }
            QPushButton:hover { background-color: #2ecc71; }
        """)
        self.btn_toggle_bot.clicked.connect(self.toggle_bot)
        header_layout.addWidget(self.btn_toggle_bot)
        
        main_layout.addLayout(header_layout)
        
        # Tạo tabwidget — 3 tab chính
        self.tabs = QTabWidget()

        # Tab 1: Giao dịch (Chart + market info + signals)
        self.chart_tab = ChartTab(self.bot_controller)
        self.tabs.addTab(self.chart_tab, "Giao dịch")

        # Tab 2: Vị thế
        self.positions_tab = PositionsTab(self.bot_controller)
        self.tabs.addTab(self.positions_tab, "Vị thế")

        # Tab 3: Cài đặt (Settings + Adaptive)
        self.settings_container = QWidget()
        settings_layout = QVBoxLayout(self.settings_container)
        settings_layout.setContentsMargins(0, 0, 0, 0)

        self.settings_sub_tabs = QTabWidget()
        self.settings_tab = SettingsTab(self.bot_controller)
        self.adaptive_tab = AdaptiveTab(self.bot_controller)
        self.settings_sub_tabs.addTab(self.settings_tab, "Cơ bản")
        self.settings_sub_tabs.addTab(self.adaptive_tab, "Tham số động")
        settings_layout.addWidget(self.settings_sub_tabs)

        self.tabs.addTab(self.settings_container, "Cài đặt")
        
        # Kết nối sự kiện chuyển tab để quản lý cập nhật biểu đồ
        self.tabs.currentChanged.connect(self.handle_tab_change)
        
        main_layout.addWidget(self.tabs)
        
        # Tạo menu bar đơn giản
        menubar = self.menuBar()

        helpMenu = menubar.addMenu('Trợ giúp')
        helpAction = QAction('Hướng dẫn sử dụng', self)
        helpAction.triggered.connect(self.show_help)
        helpMenu.addAction(helpAction)
        aboutAction = QAction('Giới thiệu', self)
        aboutAction.triggered.connect(self.show_about)
        helpMenu.addAction(aboutAction)

        # Thiết lập bộ định thời để cập nhật thời gian
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_time)
        self.timer.start(1000)  # Cập nhật mỗi giây
        
        # Áp dụng stylesheet
        self.setStyleSheet(StyleSheet.MAIN_STYLE)

        # Cập nhật trạng thái ban đầu
        current_mode = self.bot_controller.get_mode()
        self.update_mode(current_mode)
        
    def update_time(self):
        self.status_time.setText(f"Thời gian: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    def update_connection_status(self, connected):
        if connected:
            self.status_connection.setText("Trạng thái kết nối: Đã kết nối")
            self.status_connection.setStyleSheet("color: green;")
        else:
            self.status_connection.setText("Trạng thái kết nối: Mất kết nối")
            self.status_connection.setStyleSheet("color: red;")
            
    def update_mode(self, is_demo):
        if is_demo:
            self.status_mode.setText("Chế độ: DEMO")
        else:
            self.status_mode.setText("Chế độ: LIVE")
            
    def toggle_bot(self):
        """Bật/tắt bot với một nút duy nhất"""
        if self.bot_controller.state.is_running():
            # Đang chạy -> dừng
            reply = QMessageBox.question(self, "Xác nhận",
                                        "Dừng bot?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.bot_controller.stop()
                self.btn_toggle_bot.setText("Bật Bot")
                self.btn_toggle_bot.setStyleSheet("""
                    QPushButton {
                        background-color: #27ae60; color: white; font-weight: bold;
                        padding: 6px 20px; border-radius: 4px; font-size: 13px;
                    }
                    QPushButton:hover { background-color: #2ecc71; }
                """)
        else:
            # Đang dừng -> chạy
            reply = QMessageBox.question(self, "Xác nhận",
                                        "Bắt đầu bot?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.bot_controller.start()
                self.btn_toggle_bot.setText("Dừng Bot")
                self.btn_toggle_bot.setStyleSheet("""
                    QPushButton {
                        background-color: #e74c3c; color: white; font-weight: bold;
                        padding: 6px 20px; border-radius: 4px; font-size: 13px;
                    }
                    QPushButton:hover { background-color: #c0392b; }
                """)
            
    def closeEvent(self, event):
        reply = QMessageBox.question(self, "Xác nhận thoát", 
                                    "Bạn có chắc chắn muốn thoát? Bot sẽ dừng hoạt động.",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.bot_controller.stop()
            event.accept()
        else:
            event.ignore()
            
    def check_api_key_status(self):
        """Kiểm tra và hiển thị thông báo về trạng thái API key"""
        api_config = self.bot_controller.get_api_config()
        
        if not api_config.get('api_key') or len(api_config.get('api_key', '')) < 10:
            from PyQt5.QtWidgets import QMessageBox
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Warning)
            msg.setText("Chưa cấu hình API key")
            msg.setInformativeText("API key không hợp lệ hoặc chưa được cấu hình. Bot sẽ chạy ở chế độ DEMO.\n\nVui lòng vào tab Cài đặt -> API để cấu hình API key.")
            msg.setWindowTitle("Cảnh báo")
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec_()

    def show_help(self):
        """Hiển thị hộp thoại trợ giúp chính"""
        help_dialog = MainHelpDialog(self)
        help_dialog.exec_()
        
    def show_about(self):
        """Hiển thị thông tin về phần mềm"""
        QMessageBox.about(self, "Giới thiệu Bot Trading", 
                        "Bot Trading v1.0\n\n"
                        "Phần mềm giao dịch tự động tiền điện tử\n"
                        "© 2023 BotTrading Team")
    
    def handle_tab_change(self, index):
        """Xử lý sự kiện khi người dùng chuyển tab"""
        if hasattr(self, 'chart_tab') and hasattr(self.chart_tab, 'stop_updates'):
            self.chart_tab.stop_updates()

        if index == 0 and hasattr(self.chart_tab, 'start_updates'):
            self.chart_tab.start_updates()
            
    def update_window_title(self):
        """Thiết lập tiêu đề cửa sổ cố định"""
        self.setWindowTitle(self.base_title)

    def run_diagnostics(self):
        """Chạy công cụ chẩn đoán hệ thống"""
        try:
            from utils.diagnostics import BotDiagnostics
            from gui.dialogs.diagnostics_dialog import DiagnosticsDialog
            
            # Tạo và hiển thị dialog "Đang chạy chẩn đoán"
            from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QProgressBar
            progress_dialog = QDialog(self)
            progress_dialog.setWindowTitle("Đang chẩn đoán hệ thống")
            layout = QVBoxLayout(progress_dialog)
            layout.addWidget(QLabel("Đang chạy chẩn đoán hệ thống. Vui lòng đợi..."))
            progress = QProgressBar()
            progress.setRange(0, 0)  # Chế độ hoạt động liên tục
            layout.addWidget(progress)
            progress_dialog.setFixedSize(300, 100)
            progress_dialog.show()
            
            # Cập nhật UI
            QApplication.processEvents()
            
            # Chạy chẩn đoán
            diagnostics = BotDiagnostics(self.bot_controller)
            results = diagnostics.run_diagnostics()
            
            # Lưu báo cáo
            report_file = diagnostics.save_report()
            
            # Đóng dialog tiến trình
            progress_dialog.accept()
            
            # Hiển thị kết quả
            dialog = DiagnosticsDialog(results, report_file, self)
            dialog.exec_()
            
        except ImportError:
            # Nếu chưa có module, tạo file mới
            QMessageBox.warning(self, "Chức năng chưa sẵn sàng", 
                                "Tính năng chẩn đoán chưa được cài đặt đầy đủ.\n"
                                "Hãy tạo module utils.diagnostics và gui.dialogs.diagnostics_dialog để sử dụng.")
