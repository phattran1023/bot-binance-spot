from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, 
                            QGroupBox, QCheckBox, QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from gui.utils import add_help_button
from utils.logger import logger

# Import các widget con
from .api_settings import APISettingsWidget
from .trading_params import TradingParamsWidget
from .strategy_settings import StrategySettingsWidget
from .risk_settings import RiskSettingsWidget
from .futures_settings import FuturesSettingsWidget

class SettingsTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Header with help button
        header_layout = QHBoxLayout()
        title_label = QLabel("Cài đặt và cấu hình")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.settings")
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        settings_tabs = QTabWidget()
        
        # Tab API Settings
        self.api_settings = APISettingsWidget(self.bot_controller)
        settings_tabs.addTab(self.api_settings, "Cài đặt API")
        
        # Tab Trading Parameters
        self.trading_params = TradingParamsWidget(self.bot_controller)
        settings_tabs.addTab(self.trading_params, "Tham số giao dịch")
        
        # Tab Strategy Settings
        self.strategy_settings = StrategySettingsWidget(self.bot_controller)
        settings_tabs.addTab(self.strategy_settings, "Cài đặt chiến lược")
        
        # Tab Risk Management
        self.risk_settings = RiskSettingsWidget(self.bot_controller)
        settings_tabs.addTab(self.risk_settings, "Quản lý rủi ro")

        # Tab Futures Settings
        self.futures_settings = FuturesSettingsWidget(self.bot_controller)
        settings_tabs.addTab(self.futures_settings, "Futures")

        layout.addWidget(settings_tabs)
        
        # Chế độ Demo/Live
        mode_group = QGroupBox("Chế độ giao dịch")
        mode_layout = QVBoxLayout(mode_group)
        
        self.demo_checkbox = QCheckBox("Chế độ DEMO (không thực hiện giao dịch thật)")
        self.demo_checkbox.setChecked(self.bot_controller.get_mode())
        self.demo_checkbox.stateChanged.connect(self.change_mode)
        
        mode_layout.addWidget(self.demo_checkbox)
        mode_layout.addWidget(QLabel("Chú ý: Chỉ sử dụng chế độ LIVE sau khi đã kiểm tra kỹ chiến lược của bạn."))
        
        layout.addWidget(mode_group)
        
    def change_mode(self, state):
        is_demo = state == Qt.Checked
        
        if not is_demo:  # Nếu chuyển sang LIVE
            confirm = QMessageBox.warning(
                self,
                "Xác nhận chế độ LIVE",
                "Bạn có chắc chắn muốn chuyển sang chế độ LIVE không?\n\n"
                "Chế độ này sẽ thực hiện giao dịch THẬT trên tài khoản Binance của bạn.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if confirm == QMessageBox.Yes:
                # Kiểm tra API key trước khi chuyển sang LIVE
                api_config = self.bot_controller.get_api_config()
                if not api_config.get('api_key') or len(api_config.get('api_key', '')) < 10:
                    QMessageBox.critical(
                        self,
                        "Lỗi: Không thể chuyển sang LIVE",
                        "API key không hợp lệ hoặc chưa được cấu hình.\n\n"
                        "Vui lòng cấu hình API key trước khi chuyển sang chế độ LIVE.",
                    )
                    # Trả lại checkbox về trạng thái DEMO
                    self.demo_checkbox.setChecked(True)
                    return
                    
                # Kiểm tra kết nối API
                connection_test = self.bot_controller.test_connection()
                if not connection_test:
                    QMessageBox.critical(
                        self,
                        "Lỗi: Không thể chuyển sang LIVE",
                        "Không thể kết nối với Binance API.\n\n"
                        "Vui lòng kiểm tra lại API key và kết nối internet.",
                    )
                    # Trả lại checkbox về trạng thái DEMO
                    self.demo_checkbox.setChecked(True)
                    return
                
                # Nếu mọi thứ OK, thì thực hiện chuyển chế độ
                self.bot_controller.set_mode(False)  # LIVE mode
                QMessageBox.information(
                    self,
                    "Chuyển chế độ thành công",
                    "Bot đã chuyển sang chế độ LIVE.\n\nCác giao dịch sẽ được thực hiện THẬT trên Binance!"
                )
            else:
                # Nếu người dùng không xác nhận, trả về trạng thái DEMO
                self.demo_checkbox.setChecked(True)
                
        else:  # Nếu chuyển sang DEMO
            self.bot_controller.set_mode(True)  # DEMO mode
            QMessageBox.information(
                self,
                "Chuyển chế độ thành công",
                "Bot đã chuyển sang chế độ DEMO.\n\nGiao dịch sẽ chỉ được mô phỏng, không có giao dịch thật."
            )
