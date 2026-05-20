from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QTableWidget, QTableWidgetItem, QGroupBox,
                            QCheckBox, QTabWidget, QComboBox,
                            QHeaderView, QFrame,
                            QFormLayout, QMessageBox, QSpacerItem, QSizePolicy, QSpinBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
import pandas as pd
from datetime import datetime, timedelta
from utils.logger import logger
from gui.utils import create_label, StyleSheet, add_help_button
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

from gui.adaptive.overview_tab import OverviewTab
from gui.adaptive.history_tab import HistoryTab
from gui.adaptive.regimes_tab import RegimesTab
from gui.adaptive.settings_tab import SettingsTab
from gui.adaptive.timing_tab import TimingTab

class AdaptiveTab(QWidget):
    """Tab hiển thị và điều khiển chức năng tham số động"""
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
        # Khởi tạo các thành phần con
        self.overview_tab_widget = None
        self.history_tab_widget = None
        self.regimes_tab_widget = None
        self.settings_tab_widget = None
        self.timing_tab_widget = None
        
        self.initUI()
        
        # Cập nhật UI mỗi 30 giây
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_ui)
        self.timer.start(30000)  # 30 giây
        
        # Cập nhật lần đầu
        QTimer.singleShot(1000, self.update_ui)
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tiêu đề và nút trợ giúp
        header_layout = QHBoxLayout()
        title_label = QLabel("Quản lý Tham Số Động")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp sử dụng hàm chung
        add_help_button(self, header_layout, "tabs.adaptive")
        
        layout.addLayout(header_layout)
        
        # Tab cho các tính năng con
        self.tab_widget = QTabWidget()
        
        # Khởi tạo các tab con
        self.initialize_tabs()
        
        layout.addWidget(self.tab_widget)
        
        # Thanh trạng thái
        self.create_status_bar(layout)
        
    def initialize_tabs(self):
        """Khởi tạo các tab con"""
        # Tab Tổng quan
        self.overview_tab_widget = OverviewTab(self.bot_controller)
        self.tab_widget.addTab(self.overview_tab_widget, "Tổng quan")
        
        # Tab Lịch sử thay đổi
        self.history_tab_widget = HistoryTab(self.bot_controller)
        self.tab_widget.addTab(self.history_tab_widget, "Lịch sử")
        
        # Tab Giai đoạn thị trường
        self.regimes_tab_widget = RegimesTab(self.bot_controller)
        self.tab_widget.addTab(self.regimes_tab_widget, "Giai đoạn thị trường")
        
        # Tab Cài đặt
        self.settings_tab_widget = SettingsTab(self.bot_controller)
        self.tab_widget.addTab(self.settings_tab_widget, "Cài đặt")
        
        # Tab Tối ưu hóa thời điểm giao dịch
        self.timing_tab_widget = TimingTab(self.bot_controller)
        self.tab_widget.addTab(self.timing_tab_widget, "Tối ưu hóa thời điểm")
    
    def create_status_bar(self, layout):
        """Tạo thanh trạng thái"""
        status_frame = QFrame()
        status_frame.setFrameShape(QFrame.StyledPanel)
        status_layout = QHBoxLayout(status_frame)
        
        self.status_label = QLabel("Đang tải...")
        status_layout.addWidget(self.status_label)
        
        self.detect_button = QPushButton("Phát hiện giai đoạn")
        self.detect_button.setToolTip("Phát hiện giai đoạn thị trường hiện tại")
        self.detect_button.clicked.connect(self.detect_regime)
        status_layout.addWidget(self.detect_button)
        
        layout.addWidget(status_frame)
        
    def update_ui(self):
        """Cập nhật thông tin hiển thị UI cho tất cả các tab"""
        try:
            # Lấy thông tin trạng thái từ controller
            status = self.bot_controller.get_adaptive_status()
            
            # Cập nhật các tab con
            self.overview_tab_widget.update_tab(status)
            self.history_tab_widget.update_tab()
            self.regimes_tab_widget.update_tab()
            self.settings_tab_widget.update_tab(status)
            
            # Cập nhật trạng thái
            enabled = status.get('enabled', False)
            mode_text = "bật" if enabled else "tắt"
            self.status_label.setText(f"Chế độ tham số động đang {mode_text}")
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật UI tab thích ứng: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
    
    def detect_regime(self):
        """Phát hiện giai đoạn thị trường thủ công"""
        try:
            self.detect_button.setEnabled(False)
            self.detect_button.setText("Đang phát hiện...")
            
            # Thực hiện phát hiện giai đoạn
            result = self.bot_controller.detect_market_regime(force_update=True)
            
            if result['success']:
                self.handle_successful_detection(result)
            else:
                self.handle_failed_detection(result)
            
        except Exception as e:
            self.handle_detection_error(e)
            
        finally:
            self.detect_button.setEnabled(True)
            self.detect_button.setText("Phát hiện giai đoạn")
    
    def handle_successful_detection(self, result):
        """Xử lý khi phát hiện giai đoạn thành công"""
        regime_name = result.get('regime_name', 'Unknown')
        confidence = result.get('confidence', 0)
        
        self.status_label.setText(f"Phát hiện: {regime_name} (độ tin cậy: {confidence:.2f})")
        
        # Hiển thị thông báo
        QMessageBox.information(
            self,
            "Phát hiện giai đoạn thị trường",
            f"Đã phát hiện giai đoạn thị trường hiện tại là: {regime_name}\n"
            f"Độ tin cậy: {confidence:.2f}\n\n"
            f"{result.get('message', '')}"
        )
        
        # Cập nhật UI
        self.update_ui()
    
    def handle_failed_detection(self, result):
        """Xử lý khi phát hiện giai đoạn thất bại"""
        self.status_label.setText(f"Lỗi: {result.get('message', 'Unknown error')}")
        
        # Nếu lỗi là do chưa khởi tạo, hỏi người dùng có muốn khởi tạo không
        if "chưa được khởi tạo" in result.get('message', ''):
            reply = QMessageBox.question(
                self,
                "Chức năng chưa khởi tạo",
                "Chức năng thích ứng chưa được khởi tạo. Bạn có muốn khởi tạo ngay không?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.Yes
            )
            
            if reply == QMessageBox.Yes:
                # Khởi tạo thủ công
                if self.bot_controller.adaptive_integration.initialize():
                    # Thử lại phát hiện
                    QTimer.singleShot(500, self.detect_regime)
                    return  # Thoát sớm để không reset detect_button
        else:
            QMessageBox.warning(
                self,
                "Lỗi phát hiện giai đoạn",
                f"Không thể phát hiện giai đoạn thị trường hiện tại.\n"
                f"{result.get('message', 'Unknown error')}"
            )
    
    def handle_detection_error(self, error):
        """Xử lý lỗi khi phát hiện giai đoạn"""
        logger.error(f"Lỗi khi phát hiện giai đoạn: {error}")
        self.status_label.setText(f"Lỗi: {str(error)}")
        
        QMessageBox.critical(
            self,
            "Lỗi hệ thống",
            f"Đã xảy ra lỗi khi phát hiện giai đoạn thị trường:\n{str(error)}"
        )
