from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, 
                            QLineEdit, QPushButton, QComboBox, QDoubleSpinBox,
                            QCheckBox, QGroupBox, QFormLayout, QSpinBox, QMessageBox,
                            QDialog)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QIcon
from gui.utils import create_label, StyleSheet, add_help_button
from utils.logger import logger
import os
from gui.dialogs.help_dialog import HelpDialog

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


class TradingParamsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Cặp tiền - điều chỉnh thành HBoxLayout để thêm nút bên cạnh
        symbol_layout = QHBoxLayout()
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTCUSDT", "ETHUSDT", "BNBUSDT", "DOGEUSDT", "XRPUSDT", "FLOKIUSDT"])
        symbol_layout.addWidget(self.symbol_combo)
        
        # Thêm nút chọn từ số dư spot
        self.select_from_spot_btn = QPushButton("Chọn từ số dư spot")
        self.select_from_spot_btn.setToolTip("Hiển thị các cặp giao dịch từ số dư spot của bạn")
        self.select_from_spot_btn.clicked.connect(self.show_spot_balances_dialog)
        symbol_layout.addWidget(self.select_from_spot_btn)
        
        layout.addRow("Cặp tiền:", symbol_layout)
        
        # Số lượng
        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setRange(0.0001, 1000000)
        self.quantity_input.setDecimals(4)
        layout.addRow("Số lượng mặc định:", self.quantity_input)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.clicked.connect(self.save_settings)
        layout.addRow("", self.save_btn)
        
        # Thêm label trạng thái
        self.status_label = QLabel("")
        layout.addRow("", self.status_label)
        
    def load_settings(self):
        trading_params = self.bot_controller.get_trading_params()
        if trading_params:
            # Tìm index của symbol trong combo box
            index = self.symbol_combo.findText(trading_params.get('symbol', 'BTCUSDT'))
            if index >= 0:
                self.symbol_combo.setCurrentIndex(index)
            
            # Kiểm tra và xử lý khi quantity là None
            quantity = trading_params.get('quantity', 1)
            if quantity is not None:
                self.quantity_input.setValue(quantity)
            else:
                # Sử dụng giá trị mặc định nếu quantity là None
                self.quantity_input.setValue(0.001)
                logger.debug("Quantity được trả về là None, sử dụng giá trị mặc định 0.001")
            
    def save_settings(self):
        symbol = self.symbol_combo.currentText()
        quantity = self.quantity_input.value()
        
        result = self.bot_controller.save_trading_params(symbol, quantity)
        
        if result:
            QMessageBox.information(self, "Thành công", "Thiết lập giao dịch đã được lưu.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập giao dịch.")
            
    def show_spot_balances_dialog(self):
        """Hiển thị dialog chọn cặp giao dịch từ số dư spot"""
        try:
            from gui.dialogs.spot_balances_dialog import SpotBalancesDialog
            dialog = SpotBalancesDialog(self.bot_controller, self)
            if dialog.exec_():
                # Nếu đã chọn cặp giao dịch, cập nhật UI
                if dialog.selected_pair:
                    # Tìm index hoặc thêm vào combo box nếu không tìm thấy
                    index = self.symbol_combo.findText(dialog.selected_pair)
                    if index >= 0:
                        self.symbol_combo.setCurrentIndex(index)
                    else:
                        self.symbol_combo.addItem(dialog.selected_pair)
                        self.symbol_combo.setCurrentText(dialog.selected_pair)
                    
                    # Hiển thị thông báo đã chọn
                    self.status_label.setText(f"Đã chọn cặp giao dịch {dialog.selected_pair} từ số dư spot")
                    self.status_label.setStyleSheet("color: green")
        except Exception as e:
            from utils.logger import logger
            logger.error(f"Lỗi khi mở dialog số dư spot: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể mở dialog số dư spot: {str(e)}")


class StrategySettingsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Chiến lược
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["Moving Average Crossover", "RSI", "Enhanced Strategy"])
        self.strategy_combo.currentIndexChanged.connect(self.on_strategy_changed)
        layout.addRow("Chiến lược:", self.strategy_combo)
        
        # Tạo một widget để chứa các tham số chiến lược
        self.strategy_params_widget = QWidget()
        self.strategy_params_layout = QFormLayout(self.strategy_params_widget)
        
        # MA ngắn
        self.short_ma_input = QSpinBox()
        self.short_ma_input.setRange(2, 50)
        self.strategy_params_layout.addRow("MA ngắn (giá trị):", self.short_ma_input)
        
        # MA dài
        self.long_ma_input = QSpinBox()
        self.long_ma_input.setRange(5, 200)
        self.strategy_params_layout.addRow("MA dài (giá trị):", self.long_ma_input)
        
        # RSI
        self.rsi_input = QSpinBox()
        self.rsi_input.setRange(2, 30)
        self.strategy_params_layout.addRow("RSI (chu kỳ):", self.rsi_input)
        
        # RSI Overbought
        self.rsi_overbought_input = QSpinBox()
        self.rsi_overbought_input.setRange(50, 90)
        self.rsi_overbought_input.setValue(70)
        self.strategy_params_layout.addRow("RSI quá mua:", self.rsi_overbought_input)
        
        # RSI Oversold
        self.rsi_oversold_input = QSpinBox()
        self.rsi_oversold_input.setRange(10, 50)
        self.rsi_oversold_input.setValue(30)
        self.strategy_params_layout.addRow("RSI quá bán:", self.rsi_oversold_input)
        
        # Enhanced Strategy Parameters
        self.ma_trend_input = QSpinBox()
        self.ma_trend_input.setRange(20, 200)
        self.ma_trend_input.setValue(50)
        self.strategy_params_layout.addRow("MA xu hướng:", self.ma_trend_input)
        
        self.macd_fast_input = QSpinBox()
        self.macd_fast_input.setRange(5, 20)
        self.macd_fast_input.setValue(12)
        self.strategy_params_layout.addRow("MACD Fast:", self.macd_fast_input)
        
        self.macd_slow_input = QSpinBox()
        self.macd_slow_input.setRange(10, 40)
        self.macd_slow_input.setValue(26)
        self.strategy_params_layout.addRow("MACD Slow:", self.macd_slow_input)
        
        self.macd_signal_input = QSpinBox()
        self.macd_signal_input.setRange(5, 15)
        self.macd_signal_input.setValue(9)
        self.strategy_params_layout.addRow("MACD Signal:", self.macd_signal_input)
        
        self.min_confirmation_input = QSpinBox()
        self.min_confirmation_input.setRange(1, 5)
        self.min_confirmation_input.setValue(3)
        self.strategy_params_layout.addRow("Xác nhận tối thiểu:", self.min_confirmation_input)
        
        self.min_volatility_input = QDoubleSpinBox()
        self.min_volatility_input.setRange(0.1, 3.0)
        self.min_volatility_input.setSingleStep(0.1)
        self.min_volatility_input.setValue(0.5)
        self.strategy_params_layout.addRow("Biến động tối thiểu (%):", self.min_volatility_input)
        
        layout.addRow("", self.strategy_params_widget)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.clicked.connect(self.save_settings)
        layout.addRow("", self.save_btn)
        
        # Hiển thị tham số thích hợp dựa trên chiến lược được chọn
        self.on_strategy_changed(0)  # Mặc định là MA

    def on_strategy_changed(self, index):
        """Xử lý khi chiến lược thay đổi"""
        # Ẩn tất cả tham số
        for i in range(self.strategy_params_layout.rowCount()):
            row_item = self.strategy_params_layout.itemAt(i, QFormLayout.LabelRole)
            if row_item:
                row_item.widget().setVisible(False)
            row_item = self.strategy_params_layout.itemAt(i, QFormLayout.FieldRole)
            if row_item:
                row_item.widget().setVisible(False)
        
        # Hiển thị tham số phù hợp với chiến lược được chọn
        if index == 0:  # Moving Average
            self.strategy_params_layout.labelForField(self.short_ma_input).setVisible(True)
            self.short_ma_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.long_ma_input).setVisible(True)
            self.long_ma_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.rsi_input).setVisible(False)
            self.rsi_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_overbought_input).setVisible(False)
            self.rsi_overbought_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_oversold_input).setVisible(False)
            self.rsi_oversold_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.ma_trend_input).setVisible(False)
            self.ma_trend_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_fast_input).setVisible(False)
            self.macd_fast_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_slow_input).setVisible(False)
            self.macd_slow_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_signal_input).setVisible(False)
            self.macd_signal_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.min_confirmation_input).setVisible(False)
            self.min_confirmation_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.min_volatility_input).setVisible(False)
            self.min_volatility_input.setVisible(False)
        elif index == 1:  # RSI
            self.strategy_params_layout.labelForField(self.short_ma_input).setVisible(False)
            self.short_ma_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.long_ma_input).setVisible(False)
            self.long_ma_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_input).setVisible(True)
            self.rsi_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.rsi_overbought_input).setVisible(True)
            self.rsi_overbought_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.rsi_oversold_input).setVisible(True)
            self.rsi_oversold_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.ma_trend_input).setVisible(False)
            self.ma_trend_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_fast_input).setVisible(False)
            self.macd_fast_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_slow_input).setVisible(False)
            self.macd_slow_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.macd_signal_input).setVisible(False)
            self.macd_signal_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.min_confirmation_input).setVisible(False)
            self.min_confirmation_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.min_volatility_input).setVisible(False)
            self.min_volatility_input.setVisible(False)
        elif index == 2:  # Enhanced Strategy
            self.strategy_params_layout.labelForField(self.short_ma_input).setVisible(False)
            self.short_ma_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.long_ma_input).setVisible(False)
            self.long_ma_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_input).setVisible(False)
            self.rsi_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_overbought_input).setVisible(False)
            self.rsi_overbought_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.rsi_oversold_input).setVisible(False)
            self.rsi_oversold_input.setVisible(False)
            self.strategy_params_layout.labelForField(self.ma_trend_input).setVisible(True)
            self.ma_trend_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.macd_fast_input).setVisible(True)
            self.macd_fast_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.macd_slow_input).setVisible(True)
            self.macd_slow_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.macd_signal_input).setVisible(True)
            self.macd_signal_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.min_confirmation_input).setVisible(True)
            self.min_confirmation_input.setVisible(True)
            self.strategy_params_layout.labelForField(self.min_volatility_input).setVisible(True)
            self.min_volatility_input.setVisible(True)
        
    def load_settings(self):
        """Tải cài đặt chiến lược"""
        try:
            settings = self.bot_controller.get_strategy_settings()
            
            # Thiết lập combo box chiến lược
            strategy_name = settings.get('strategy_name', 'moving_average')
            
            # Map internal strategy name to UI display name
            strategy_display_name = self._map_strategy_to_display_name(strategy_name)
            
            # Find index in combo box
            strategy_index = self.strategy_combo.findText(strategy_display_name)
            if strategy_index >= 0:
                self.strategy_combo.setCurrentIndex(strategy_index)
            else:
                logger.warning(f"Strategy name '{strategy_name}' not found in combo box")
            
            # Thiết lập các tham số
            self.short_ma_input.setValue(settings.get('short_ma_period', 9))
            self.long_ma_input.setValue(settings.get('long_ma_period', 21))
            self.rsi_input.setValue(settings.get('rsi_period', 14))
            
            # Cập nhật UI dựa trên chiến lược đã chọn
            self._update_strategy_ui(strategy_display_name)
            
            logger.info(f"Đã tải cài đặt chiến lược: {strategy_display_name} | {settings}")
        except Exception as e:
            logger.error(f"Lỗi khi tải cài đặt chiến lược: {e}")

    def _map_strategy_to_display_name(self, strategy_name):
        """Map internal strategy name to UI display name"""
        name_mapping = {
            "moving_average": "Moving Average Crossover",
            "rsi": "RSI",
            "enhanced": "Enhanced Strategy"
        }
        return name_mapping.get(strategy_name, "Moving Average Crossover")  # Default to MA if not found

    def _update_strategy_ui(self, strategy_name):
        """Cập nhật UI dựa trên chiến lược"""
        index = 0  # Default to Moving Average
        
        if strategy_name == "RSI":
            index = 1
        elif strategy_name == "Enhanced Strategy":
            index = 2
            
        # Call the existing method to update UI
        self.on_strategy_changed(index)

    def save_settings(self):
        strategy = self.strategy_combo.currentText()
        short_ma = self.short_ma_input.value()
        long_ma = self.long_ma_input.value()
        rsi_period = self.rsi_input.value()
        
        if short_ma >= long_ma:
            QMessageBox.warning(self, "Lỗi", "MA ngắn phải nhỏ hơn MA dài.")
            return
        
        result = self.bot_controller.save_strategy_settings(strategy, short_ma, long_ma, rsi_period)
        
        if result:
            QMessageBox.information(self, "Thành công", "Thiết lập chiến lược đã được lưu.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập chiến lược.")


class RiskSettingsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Phần trăm rủi ro
        self.risk_percent_input = QDoubleSpinBox()
        self.risk_percent_input.setRange(0.1, 5)
        self.risk_percent_input.setSingleStep(0.1)
        self.risk_percent_input.setSuffix("%")
        layout.addRow("% rủi ro cho mỗi giao dịch:", self.risk_percent_input)
        
        # Stop Loss
        self.stop_loss_input = QDoubleSpinBox()
        self.stop_loss_input.setRange(0.1, 10)
        self.stop_loss_input.setSingleStep(0.1)
        self.stop_loss_input.setSuffix("%")
        layout.addRow("Stop Loss (%):", self.stop_loss_input)
        
        # Take Profit
        self.take_profit_input = QDoubleSpinBox()
        self.take_profit_input.setRange(0.1, 50)
        self.take_profit_input.setSingleStep(0.1)
        self.take_profit_input.setSuffix("%")
        layout.addRow("Take Profit (%):", self.take_profit_input)
        
        # Sử dụng SL/TP - với nút trợ giúp
        sl_tp_layout = QHBoxLayout()
        self.use_sl_tp_checkbox = QCheckBox("Sử dụng Stop Loss và Take Profit tự động")
        sl_tp_layout.addWidget(self.use_sl_tp_checkbox)
        
        # Thêm nút trợ giúp chi tiết bên cạnh checkbox với kết nối đúng
        help_btn = QPushButton()
        help_btn.setFixedSize(22, 22)
        help_btn.setToolTip("Trợ giúp về Stop Loss và Take Profit")
        help_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)
        
        # Kiểm tra và tải biểu tượng trợ giúp
        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'help_icon.png')
        if os.path.exists(icon_path):
            help_btn.setIcon(QIcon(icon_path))
        else:
            help_btn.setText("?")
        
        # Đảm bảo phương thức show_sltp_help được gọi khi nhấp vào nút
        help_btn.clicked.connect(self.show_sltp_help)
        sl_tp_layout.addWidget(help_btn)
        sl_tp_layout.addStretch()
        
        layout.addRow("", sl_tp_layout)
        
        # Trailing Stop
        trailing_stop_layout = QHBoxLayout()
        self.trailing_stop_checkbox = QCheckBox("Sử dụng Trailing Stop")
        trailing_stop_layout.addWidget(self.trailing_stop_checkbox)
        
        # Thêm nút trợ giúp Trailing Stop
        ts_help_btn = QPushButton()
        ts_help_btn.setFixedSize(22, 22)
        ts_help_btn.setToolTip("Trợ giúp về Trailing Stop")
        ts_help_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)
        
        if os.path.exists(icon_path):
            ts_help_btn.setIcon(QIcon(icon_path))
        else:
            ts_help_btn.setText("?")
        
        ts_help_btn.clicked.connect(self.show_trailing_stop_help)
        trailing_stop_layout.addWidget(ts_help_btn)
        trailing_stop_layout.addStretch()
        
        layout.addRow("", trailing_stop_layout)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.clicked.connect(self.save_settings)
        layout.addRow("", self.save_btn)
    
    def show_sltp_help(self):
        """Hiển thị trợ giúp chi tiết về Stop Loss và Take Profit"""
        try:
            from gui.dialogs.help_dialog import HelpDialog
            
            # Đảm bảo HelpDialog được import đúng cách
            dialog = HelpDialog("sltp_help", self)
            dialog.exec_()
        except Exception as e:
            # Hiển thị thông báo lỗi nếu có vấn đề
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Lỗi hiển thị trợ giúp", 
                              f"Không thể hiển thị nội dung trợ giúp: {str(e)}")
    
    def show_trailing_stop_help(self):
        """Hiển thị trợ giúp chi tiết về Trailing Stop"""
        try:
            from gui.dialogs.help_dialog import HelpDialog
            dialog = HelpDialog("trailing_stop_help", self)
            dialog.exec_()
        except Exception as e:
            # Hiển thị thông báo lỗi nếu có vấn đề
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Lỗi hiển thị trợ giúp", 
                              f"Không thể hiển thị nội dung trợ giúp: {str(e)}")
        
    def load_settings(self):
        risk_settings = self.bot_controller.get_risk_settings()
        if risk_settings:
            self.risk_percent_input.setValue(risk_settings.get('risk_percent', 1.0))
            self.stop_loss_input.setValue(risk_settings.get('stop_loss_percent', 2.0) * 100)
            self.take_profit_input.setValue(risk_settings.get('take_profit_percent', 4.0) * 100)
            self.use_sl_tp_checkbox.setChecked(risk_settings.get('use_sl_tp', True))
            self.trailing_stop_checkbox.setChecked(risk_settings.get('trailing_stop', False))
            
    def save_settings(self):
        risk_percent = self.risk_percent_input.value()
        stop_loss = self.stop_loss_input.value() / 100.0
        take_profit = self.take_profit_input.value() / 100.0
        use_sl_tp = self.use_sl_tp_checkbox.isChecked()
        trailing_stop = self.trailing_stop_checkbox.isChecked()
        
        result = self.bot_controller.save_risk_settings(risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop)
        
        if result:
            QMessageBox.information(self, "Thành công", "Thiết lập quản lý rủi ro đã được lưu.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập quản lý rủi ro.")


class ConnectionTestThread(QThread):
    finished = pyqtSignal(bool)
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
    def run(self):
        result = self.bot_controller.test_connection()
        self.finished.emit(result)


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

    def show_spot_balances_dialog(self):
        """Hiển thị dialog chọn cặp giao dịch từ số dư spot"""
        try:
            from gui.dialogs.spot_balances_dialog import SpotBalancesDialog
            dialog = SpotBalancesDialog(self.bot_controller, self)
            if dialog.exec_():
                # Nếu đã chọn cặp giao dịch, cập nhật UI
                if dialog.selected_pair:
                    self.symbol_input.setText(dialog.selected_pair)
                    # Hiển thị thông báo đã chọn
                    self.status_label.setText(f"Đã chọn cặp giao dịch {dialog.selected_pair} từ số dư spot")
                    # Cập nhật giao diện để hiển thị giá trị mới
                    self.update_settings_ui()
        except Exception as e:
            logger.error(f"Lỗi khi mở dialog số dư spot: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể mở dialog số dư spot: {str(e)}")