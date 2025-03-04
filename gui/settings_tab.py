from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                            QCheckBox, QComboBox, QPushButton, QGroupBox, QFormLayout,
                            QSpinBox, QDoubleSpinBox, QMessageBox, QTabWidget, QApplication)
from PyQt5.QtCore import Qt, pyqtSignal
from gui.utils import create_label, StyleSheet

class ApiConfigWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # API Key
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        layout.addRow("API Key:", self.api_key_edit)
        
        # API Secret
        self.api_secret_edit = QLineEdit()
        self.api_secret_edit.setEchoMode(QLineEdit.Password)
        layout.addRow("API Secret:", self.api_secret_edit)
        
        # Nút lưu cấu hình API
        save_btn = QPushButton("Lưu cấu hình API")
        save_btn.clicked.connect(self.save_api_config)
        layout.addRow("", save_btn)
        
        # Nút test kết nối
        test_btn = QPushButton("Kiểm tra kết nối")
        test_btn.clicked.connect(self.test_connection)
        layout.addRow("", test_btn)
        
        # Trạng thái
        self.status_label = QLabel("Trạng thái: Chưa kết nối")
        layout.addRow("", self.status_label)
        
        # Load cấu hình hiện tại
        api_config = self.bot_controller.get_api_config()
        if api_config:
            self.api_key_edit.setText(api_config.get('api_key', ''))
            self.api_secret_edit.setText(api_config.get('api_secret', ''))
    
    def save_api_config(self):
        api_key = self.api_key_edit.text()
        api_secret = self.api_secret_edit.text()
        
        if not api_key or not api_secret:
            QMessageBox.warning(self, "Cảnh báo", "Vui lòng nhập đầy đủ API Key và Secret")
            return
            
        if len(api_key) < 10 or len(api_secret) < 10:
            QMessageBox.warning(self, "Cảnh báo", "API Key và Secret có vẻ không đúng định dạng. Vui lòng kiểm tra lại.")
            return
            
        # Hiển thị thông báo cho người dùng biết đang kiểm tra
        self.status_label.setText("Trạng thái: Đang kiểm tra kết nối...")
        self.status_label.setStyleSheet("color: orange;")
        QApplication.processEvents()  # Cập nhật UI ngay lập tức
        
        result = self.bot_controller.save_api_config(api_key, api_secret)
        if result:
            QMessageBox.information(self, "Thành công", "Đã lưu cấu hình API và xác thực thành công")
            self.status_label.setText("Trạng thái: Kết nối thành công")
            self.status_label.setStyleSheet("color: green;")
        else:
            QMessageBox.critical(self, "Lỗi", "Không thể kết nối với API. Vui lòng kiểm tra lại key và secret.")
            self.status_label.setText("Trạng thái: Kết nối thất bại")
            self.status_label.setStyleSheet("color: red;")
    
    def test_connection(self):
        result = self.bot_controller.test_connection()
        if result:
            self.status_label.setText("Trạng thái: Kết nối thành công")
            self.status_label.setStyleSheet("color: green;")
        else:
            self.status_label.setText("Trạng thái: Kết nối thất bại")
            self.status_label.setStyleSheet("color: red;")


class TradingParamsWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Chọn cặp tiền giao dịch
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTCUSDT", "ETHUSDT", "BNBUSDT", "DOGEUSDT", "ADAUSDT"])
        self.symbol_combo.setEditable(True)
        layout.addRow("Cặp tiền:", self.symbol_combo)
        
        # Số lượng giao dịch
        self.quantity_spin = QDoubleSpinBox()
        self.quantity_spin.setDecimals(6)
        self.quantity_spin.setMinimum(0.000001)
        self.quantity_spin.setMaximum(100)
        self.quantity_spin.setSingleStep(0.001)
        self.quantity_spin.setValue(0.001)
        layout.addRow("Số lượng mặc định:", self.quantity_spin)
        
        # Load cấu hình hiện tại
        trading_params = self.bot_controller.get_trading_params()
        if trading_params:
            self.symbol_combo.setCurrentText(trading_params.get('symbol', 'BTCUSDT'))
            self.quantity_spin.setValue(trading_params.get('quantity', 0.001))
        
        # Nút lưu tham số
        save_btn = QPushButton("Lưu tham số")
        save_btn.clicked.connect(self.save_params)
        layout.addRow("", save_btn)
    
    def save_params(self):
        symbol = self.symbol_combo.currentText()
        quantity = self.quantity_spin.value()
        
        result = self.bot_controller.save_trading_params(symbol, quantity)
        if result:
            QMessageBox.information(self, "Thành công", "Đã lưu tham số giao dịch")
        else:
            QMessageBox.critical(self, "Lỗi", "Không thể lưu tham số giao dịch")


class StrategySettingsWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Chiến lược
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["Moving Average Crossover", "RSI", "MACD"])
        layout.addRow("Chiến lược:", self.strategy_combo)
        
        # Tham số MA ngắn
        self.short_ma_spin = QSpinBox()
        self.short_ma_spin.setMinimum(1)
        self.short_ma_spin.setMaximum(50)
        self.short_ma_spin.setValue(9)
        layout.addRow("MA ngắn:", self.short_ma_spin)
        
        # Tham số MA dài
        self.long_ma_spin = QSpinBox()
        self.long_ma_spin.setMinimum(10)
        self.long_ma_spin.setMaximum(200)
        self.long_ma_spin.setValue(20)
        layout.addRow("MA dài:", self.long_ma_spin)
        
        # Tham số RSI
        self.rsi_spin = QSpinBox()
        self.rsi_spin.setMinimum(1)
        self.rsi_spin.setMaximum(30)
        self.rsi_spin.setValue(14)
        layout.addRow("Chu kỳ RSI:", self.rsi_spin)
        
        # Load cấu hình hiện tại
        strategy_settings = self.bot_controller.get_strategy_settings()
        if strategy_settings:
            self.short_ma_spin.setValue(strategy_settings.get('short_ma_period', 9))
            self.long_ma_spin.setValue(strategy_settings.get('long_ma_period', 20))
            self.rsi_spin.setValue(strategy_settings.get('rsi_period', 14))
        
        # Nút lưu cài đặt
        save_btn = QPushButton("Lưu cài đặt chiến lược")
        save_btn.clicked.connect(self.save_settings)
        layout.addRow("", save_btn)
    
    def save_settings(self):
        strategy = self.strategy_combo.currentText()
        short_ma = self.short_ma_spin.value()
        long_ma = self.long_ma_spin.value()
        rsi_period = self.rsi_spin.value()
        
        result = self.bot_controller.save_strategy_settings(
            strategy, short_ma, long_ma, rsi_period
        )
        
        if result:
            QMessageBox.information(self, "Thành công", "Đã lưu cài đặt chiến lược")
        else:
            QMessageBox.critical(self, "Lỗi", "Không thể lưu cài đặt chiến lược")


class RiskSettingsWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Phần trăm rủi ro mỗi giao dịch
        self.risk_percent_spin = QDoubleSpinBox()
        self.risk_percent_spin.setMinimum(0.1)
        self.risk_percent_spin.setMaximum(10)
        self.risk_percent_spin.setSingleStep(0.1)
        self.risk_percent_spin.setValue(1.0)
        layout.addRow("% rủi ro mỗi giao dịch:", self.risk_percent_spin)
        
        # Stop loss phần trăm
        self.stop_loss_spin = QDoubleSpinBox()
        self.stop_loss_spin.setMinimum(0.1)
        self.stop_loss_spin.setMaximum(10)
        self.stop_loss_spin.setSingleStep(0.1)
        self.stop_loss_spin.setValue(2.0)
        layout.addRow("% Stop Loss:", self.stop_loss_spin)
        
        # Take profit phần trăm
        self.take_profit_spin = QDoubleSpinBox()
        self.take_profit_spin.setMinimum(0.1)
        self.take_profit_spin.setMaximum(20)
        self.take_profit_spin.setSingleStep(0.1)
        self.take_profit_spin.setValue(4.0)
        layout.addRow("% Take Profit:", self.take_profit_spin)
        
        # Sử dụng stop loss và take profit
        self.use_sl_tp_check = QCheckBox("Sử dụng Stop Loss & Take Profit tự động")
        self.use_sl_tp_check.setChecked(True)
        layout.addRow("", self.use_sl_tp_check)
        
        # Load cấu hình hiện tại
        risk_settings = self.bot_controller.get_risk_settings()
        if risk_settings:
            self.risk_percent_spin.setValue(risk_settings.get('risk_percent', 1.0))
            self.stop_loss_spin.setValue(risk_settings.get('stop_loss_percent', 2.0))
            self.take_profit_spin.setValue(risk_settings.get('take_profit_percent', 4.0))
            self.use_sl_tp_check.setChecked(risk_settings.get('use_sl_tp', True))
        
        # Nút lưu cài đặt
        save_btn = QPushButton("Lưu cài đặt rủi ro")
        save_btn.clicked.connect(self.save_settings)
        layout.addRow("", save_btn)
    
    def save_settings(self):
        risk_percent = self.risk_percent_spin.value()
        stop_loss = self.stop_loss_spin.value()
        take_profit = self.take_profit_spin.value()
        use_sl_tp = self.use_sl_tp_check.isChecked()
        
        result = self.bot_controller.save_risk_settings(
            risk_percent, stop_loss, take_profit, use_sl_tp
        )
        
        if result:
            QMessageBox.information(self, "Thành công", "Đã lưu cài đặt quản lý rủi ro")
        else:
            QMessageBox.critical(self, "Lỗi", "Không thể lưu cài đặt quản lý rủi ro")


class SettingsTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo tabs cho các nhóm cài đặt
        settings_tabs = QTabWidget()
        
        # Tab API
        api_tab = QWidget()
        api_layout = QVBoxLayout(api_tab)
        self.api_config = ApiConfigWidget("Cấu hình API Binance", self.bot_controller)
        api_layout.addWidget(self.api_config)
        api_layout.addStretch(1)
        settings_tabs.addTab(api_tab, "API")
        
        # Tab giao dịch
        trading_tab = QWidget()
        trading_layout = QVBoxLayout(trading_tab)
        self.trading_params = TradingParamsWidget("Tham số giao dịch", self.bot_controller)
        trading_layout.addWidget(self.trading_params)
        trading_layout.addStretch(1)
        settings_tabs.addTab(trading_tab, "Giao dịch")
        
        # Tab chiến lược
        strategy_tab = QWidget()
        strategy_layout = QVBoxLayout(strategy_tab)
        self.strategy_settings = StrategySettingsWidget("Cài đặt chiến lược", self.bot_controller)
        strategy_layout.addWidget(self.strategy_settings)
        strategy_layout.addStretch(1)
        settings_tabs.addTab(strategy_tab, "Chiến lược")
        
        # Tab quản lý rủi ro
        risk_tab = QWidget()
        risk_layout = QVBoxLayout(risk_tab)
        self.risk_settings = RiskSettingsWidget("Quản lý rủi ro", self.bot_controller)
        risk_layout.addWidget(self.risk_settings)
        risk_layout.addStretch(1)
        settings_tabs.addTab(risk_tab, "Rủi ro")
        
        layout.addWidget(settings_tabs)
