from PyQt5.QtWidgets import (QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                             QComboBox, QStatusBar, QMessageBox, QAction, QApplication)
from PyQt5.QtCore import Qt, QTimer, QSettings
from PyQt5.QtGui import QIcon, QFont

from gui.market_tab import MarketTab
from gui.chart_tab import ChartTab
from gui.signals_tab import SignalsTab
from gui.settings_tab import SettingsTab
from gui.utils import create_label, StyleSheet
from gui.positions_tab import PositionsTab
from gui.dialogs.help_dialog import MainHelpDialog
from utils.logger import logger
from gui.sentiment_tab import SentimentTab
from datetime import datetime
from gui.adaptive_tab import AdaptiveTab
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
        
        # Tạo các nút điều khiển
        self.btn_start = QPushButton("Bắt đầu")
        self.btn_start.clicked.connect(self.start_bot)
        header_layout.addWidget(self.btn_start)
        
        self.btn_stop = QPushButton("Dừng")
        self.btn_stop.clicked.connect(self.stop_bot)
        self.btn_stop.setEnabled(False)
        header_layout.addWidget(self.btn_stop)
        
        self.btn_toggle_mode = QPushButton("Chuyển chế độ")
        self.btn_toggle_mode.clicked.connect(self.toggle_mode)
        header_layout.addWidget(self.btn_toggle_mode)
        
        main_layout.addLayout(header_layout)
        
        # Tạo tabwidget
        self.tabs = QTabWidget()
        self.market_tab = MarketTab(self.bot_controller)
        self.chart_tab = ChartTab(self.bot_controller)
        self.signals_tab = SignalsTab(self.bot_controller)
        self.settings_tab = SettingsTab(self.bot_controller)
        
        self.tabs.addTab(self.market_tab, "Thông tin thị trường")
        self.tabs.addTab(self.chart_tab, "Biểu đồ")
        self.tabs.addTab(self.signals_tab, "Tín hiệu & Giao dịch")
        self.tabs.addTab(self.settings_tab, "Cài đặt")
        self.positions_tab = PositionsTab(self.bot_controller)
        self.tabs.addTab(self.positions_tab, "Vị thế")

        # Thêm tab Tham số động sau tab Giao dịch
        self.adaptive_tab = AdaptiveTab(self.bot_controller)
        self.tabs.addTab(self.adaptive_tab, "Tham số động")
        
        # Thêm tab Sentiment
        self.sentiment_tab = SentimentTab(self.bot_controller)
        self.tabs.addTab(self.sentiment_tab, "Sentiment")
        
        # Kết nối sự kiện chuyển tab để quản lý cập nhật biểu đồ
        self.tabs.currentChanged.connect(self.handle_tab_change)
        
        main_layout.addWidget(self.tabs)
        
        # Tạo menu bar
        menubar = self.menuBar()
        
        # Menu File
        fileMenu = menubar.addMenu('Tệp')
        
        settingsAction = QAction('Cài đặt', self)
        settingsAction.triggered.connect(lambda: self.tabs.setCurrentWidget(self.settings_tab))
        fileMenu.addAction(settingsAction)
        
        exitAction = QAction('Thoát', self)
        exitAction.triggered.connect(self.close)
        fileMenu.addAction(exitAction)
        
        # Menu Help
        helpMenu = menubar.addMenu('Trợ giúp')
        
        helpAction = QAction('Hướng dẫn sử dụng', self)
        helpAction.triggered.connect(self.show_help)
        helpMenu.addAction(helpAction)
        
        aboutAction = QAction('Giới thiệu', self)
        aboutAction.triggered.connect(self.show_about)
        helpMenu.addAction(aboutAction)

        # Menu Tools
        toolsMenu = menubar.addMenu('Công cụ')

        backtestAction = QAction('Backtest', self)
        backtestAction.triggered.connect(self.show_backtest)
        toolsMenu.addAction(backtestAction)
        
        # Thêm tùy chọn chạy chẩn đoán
        diagnosticsAction = QAction('Chẩn đoán hệ thống', self)
        diagnosticsAction.triggered.connect(self.run_diagnostics)
        toolsMenu.addAction(diagnosticsAction)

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
            
    def start_bot(self):
        reply = QMessageBox.question(self, "Xác nhận", 
                                    "Bạn có chắc chắn muốn bắt đầu bot?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.btn_start.setEnabled(False)
            self.btn_stop.setEnabled(True)
            self.bot_controller.start()
            
    def stop_bot(self):
        reply = QMessageBox.question(self, "Xác nhận", 
                                    "Bạn có chắc chắn muốn dừng bot?",
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(False)
            self.bot_controller.stop()
            
    def toggle_mode(self):
        current_mode = self.bot_controller.get_mode()
        if current_mode:  # Nếu đang ở chế độ DEMO
            reply = QMessageBox.warning(self, "Chuyển sang LIVE", 
                                     "Bạn sắp chuyển sang chế độ LIVE với giao dịch thật. Bạn có chắc chắn?",
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                self.bot_controller.set_mode(False)
                self.update_mode(False)
        else:  # Nếu đang ở chế độ LIVE
            self.bot_controller.set_mode(True)
            self.update_mode(True)
            QMessageBox.information(self, "Chuyển sang DEMO", "Đã chuyển sang chế độ DEMO an toàn.")
            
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
        # Dừng cập nhật biểu đồ khi chuyển sang tab khác để tiết kiệm tài nguyên
        if hasattr(self, 'chart_tab') and hasattr(self.chart_tab, 'stop_updates'):
            self.chart_tab.stop_updates()
            
        # Bật lại cập nhật khi chuyển về tab biểu đồ
        if index == 1 and hasattr(self.chart_tab, 'start_updates'):  # Index 1 là tab Biểu đồ
            self.chart_tab.start_updates()
            
    def show_backtest(self):
        """Hiển thị hộp thoại backtest"""
        try:
            from gui.dialogs.backtest_dialog import BacktestDialog
            dialog = BacktestDialog(self.bot_controller, self)
            dialog.exec_()
        except ImportError as e:
            logger.error(f"Không thể mở dialog backtest: {e}")
            QMessageBox.warning(self, "Lỗi", "Chức năng backtest chưa được cài đặt đầy đủ. Vui lòng kiểm tra logs.")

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
