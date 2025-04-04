from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel, 
                            QLineEdit, QPushButton, QComboBox, QDoubleSpinBox,
                            QCheckBox, QGroupBox, QFormLayout, QSpinBox, QMessageBox,
                            QSlider, QScrollArea, QFrame,QGridLayout)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QIcon, QPixmap
from gui.utils import add_help_button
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
        main_layout = QVBoxLayout(self)
        
        # Tiêu đề chiến lược
        strategy_header = QHBoxLayout()
        
        # Prevent pixmap error - check if file exists first
        strategy_logo = QLabel()
        icon_path = "gui/resources/strategy_icon.png"
        if os.path.exists(icon_path):
            strategy_logo.setPixmap(QPixmap(icon_path).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            strategy_header.addWidget(strategy_logo)
        
        self.strategy_label = QLabel("Enhanced Strategy")
        self.strategy_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2980b9;")
        strategy_header.addWidget(self.strategy_label)
        strategy_header.addStretch()
        
        # Nút Reset
        self.reset_btn = QPushButton("Đặt lại mặc định")
        self.reset_btn.setToolTip("Đặt lại tất cả tham số về giá trị mặc định")
        self.reset_btn.clicked.connect(self.reset_to_defaults)
        strategy_header.addWidget(self.reset_btn)
        
        main_layout.addLayout(strategy_header)
        
        # Thêm mô tả ngắn về chiến lược
        description = QLabel("Chiến lược Enhanced kết hợp nhiều chỉ báo kỹ thuật và cơ chế xác nhận để cải thiện độ chính xác của tín hiệu.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #555; margin-bottom: 10px;")
        main_layout.addWidget(description)
        
        # Tạo scroll area để chứa tất cả các tham số
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        # Widget chứa tất cả các tham số
        container = QWidget()
        parameters_layout = QVBoxLayout(container)
        
        # ===== NHÓM 1: Moving Averages =====
        ma_group = QGroupBox("Đường trung bình động (MA)")
        ma_group.setStyleSheet("QGroupBox { font-weight: bold; }")
        ma_layout = QFormLayout(ma_group)
        
        # MA ngắn
        self.ma_short_input = QSpinBox()
        self.ma_short_input.setRange(2, 50)
        self.ma_short_input.setValue(9)
        self.ma_short_input.setToolTip("Chu kỳ MA ngắn - đường MA phản ứng nhanh với thay đổi giá")
        ma_layout.addRow("MA ngắn:", self.ma_short_input)
        
        # MA dài
        self.ma_long_input = QSpinBox()
        self.ma_long_input.setRange(5, 200)
        self.ma_long_input.setValue(21)
        self.ma_long_input.setToolTip("Chu kỳ MA dài - đường MA phản ánh xu hướng lâu hơn")
        ma_layout.addRow("MA dài:", self.ma_long_input)
        
        # MA xu hướng
        self.ma_trend_input = QSpinBox()
        self.ma_trend_input.setRange(20, 200)
        self.ma_trend_input.setValue(50)
        self.ma_trend_input.setToolTip("Chu kỳ MA xu hướng - xác định xu hướng thị trường tổng thể")
        ma_layout.addRow("MA xu hướng:", self.ma_trend_input)
        
        # Fix pixmap loading for MA chart
        ma_image_label = QLabel()
        ma_chart_path = "gui/resources/ma_chart.png"
        if os.path.exists(ma_chart_path):
            ma_image_label.setPixmap(QPixmap(ma_chart_path).scaled(300, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            ma_image_label.setAlignment(Qt.AlignCenter)
            ma_layout.addRow("", ma_image_label)
        
        parameters_layout.addWidget(ma_group)
        
        # ===== NHÓM 2: RSI =====
        rsi_group = QGroupBox("Chỉ báo RSI")
        rsi_group.setStyleSheet("QGroupBox { font-weight: bold; }")
        rsi_layout = QFormLayout(rsi_group)
        
        # RSI period
        self.rsi_period_input = QSpinBox()
        self.rsi_period_input.setRange(2, 30)
        self.rsi_period_input.setValue(14)
        self.rsi_period_input.setToolTip("Chu kỳ tính RSI - 14 là giá trị phổ biến")
        rsi_layout.addRow("Chu kỳ RSI:", self.rsi_period_input)
        
        # RSI Overbought 
        self.rsi_overbought_input = QSpinBox()
        self.rsi_overbought_input.setRange(50, 90)
        self.rsi_overbought_input.setValue(70)
        self.rsi_overbought_input.setToolTip("Ngưỡng quá mua - khi RSI vượt ngưỡng này có thể xuất hiện tín hiệu bán")
        rsi_layout.addRow("Ngưỡng quá mua:", self.rsi_overbought_input)
        
        # RSI Oversold
        self.rsi_oversold_input = QSpinBox()
        self.rsi_oversold_input.setRange(10, 50)
        self.rsi_oversold_input.setValue(30)
        self.rsi_oversold_input.setToolTip("Ngưỡng quá bán - khi RSI xuống dưới ngưỡng này có thể xuất hiện tín hiệu mua")
        rsi_layout.addRow("Ngưỡng quá bán:", self.rsi_oversold_input)
        
        # Thêm slider để trực quan hơn
        rsi_slider_layout = QHBoxLayout()
        rsi_slider_layout.addWidget(QLabel("0"))
        
        rsi_slider = QSlider(Qt.Horizontal)
        rsi_slider.setRange(0, 100)
        rsi_slider.setValue(50)
        rsi_slider.setEnabled(False)  # Chỉ để minh họa
        rsi_slider_layout.addWidget(rsi_slider, 1)
        
        rsi_slider_layout.addWidget(QLabel("100"))
        
        # Thêm các đánh dấu ngưỡng
        oversold_marker = QLabel("↑ Quá bán")
        oversold_marker.setAlignment(Qt.AlignCenter)
        oversold_marker.setStyleSheet("color: green;")
        
        overbought_marker = QLabel("↓ Quá mua")
        overbought_marker.setAlignment(Qt.AlignCenter)
        overbought_marker.setStyleSheet("color: red;")
        
        markers_layout = QHBoxLayout()
        markers_layout.addWidget(oversold_marker)
        markers_layout.addStretch(1)
        markers_layout.addWidget(overbought_marker)
        
        rsi_layout.addRow("Minh họa:", rsi_slider_layout)
        rsi_layout.addRow("", markers_layout)
        
        parameters_layout.addWidget(rsi_group)
        
        # ===== NHÓM 3: MACD =====
        macd_group = QGroupBox("Chỉ báo MACD")
        macd_group.setStyleSheet("QGroupBox { font-weight: bold; }")
        macd_layout = QFormLayout(macd_group)
        
        # MACD Fast
        self.macd_fast_input = QSpinBox()
        self.macd_fast_input.setRange(5, 20)
        self.macd_fast_input.setValue(12)
        self.macd_fast_input.setToolTip("Chu kỳ EMA nhanh cho MACD")
        macd_layout.addRow("MACD Fast:", self.macd_fast_input)
        
        # MACD Slow
        self.macd_slow_input = QSpinBox()
        self.macd_slow_input.setRange(10, 40)
        self.macd_slow_input.setValue(26)
        self.macd_slow_input.setToolTip("Chu kỳ EMA chậm cho MACD")
        macd_layout.addRow("MACD Slow:", self.macd_slow_input)
        
        # MACD Signal
        self.macd_signal_input = QSpinBox()
        self.macd_signal_input.setRange(5, 15)
        self.macd_signal_input.setValue(9)
        self.macd_signal_input.setToolTip("Chu kỳ đường tín hiệu MACD")
        macd_layout.addRow("MACD Signal:", self.macd_signal_input)
        
        parameters_layout.addWidget(macd_group)
        
        # ===== NHÓM 4: Các tham số xác nhận =====
        confirm_group = QGroupBox("Tham số xác nhận & Tín hiệu")
        confirm_group.setStyleSheet("QGroupBox { font-weight: bold; }")
        confirm_layout = QFormLayout(confirm_group)
        
        # Xác nhận tối thiểu
        self.min_confirmation_input = QSpinBox()
        self.min_confirmation_input.setRange(1, 5)
        self.min_confirmation_input.setValue(3)
        self.min_confirmation_input.setToolTip("Số tín hiệu tối thiểu cần cho một quyết định mua/bán")
        confirm_layout.addRow("Xác nhận tối thiểu:", self.min_confirmation_input)
        
        confirmation_explanation = QLabel("Số lượng tín hiệu xác nhận cần thiết trước khi thực hiện giao dịch. Giá trị cao hơn = an toàn hơn, ít tín hiệu hơn.")
        confirmation_explanation.setWordWrap(True)
        confirmation_explanation.setStyleSheet("font-size: 11px; color: #666;")
        confirm_layout.addRow("", confirmation_explanation)
        
        # Biến động tối thiểu
        self.min_volatility_input = QDoubleSpinBox()
        self.min_volatility_input.setRange(0.01, 3.0)
        self.min_volatility_input.setDecimals(2)
        self.min_volatility_input.setSingleStep(0.01)
        self.min_volatility_input.setValue(0.5)
        self.min_volatility_input.setToolTip("Biến động % tối thiểu của thị trường cần thiết để giao dịch")
        confirm_layout.addRow("Biến động tối thiểu (%):", self.min_volatility_input)
        
        volatility_explanation = QLabel("Biến động tối thiểu để kích hoạt giao dịch. Giá trị thấp = nhiều tín hiệu nhưng có thể có nhiều tín hiệu giả.")
        volatility_explanation.setWordWrap(True)
        volatility_explanation.setStyleSheet("font-size: 11px; color: #666;")
        confirm_layout.addRow("", volatility_explanation)
        
        parameters_layout.addWidget(confirm_group)
        
        # Thêm stretch để đẩy các nhóm lên trên
        parameters_layout.addStretch()
        
        # Đặt container vào scroll area
        scroll_area.setWidget(container)
        main_layout.addWidget(scroll_area)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #2980b9;
                color: white;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3498db;
            }
        """)
        self.save_btn.clicked.connect(self.save_settings)
        main_layout.addWidget(self.save_btn)

    def reset_to_defaults(self):
        """Đặt lại tất cả tham số về giá trị mặc định"""
        try:
            # Hiển thị hộp thoại xác nhận
            confirm = QMessageBox.question(
                self,
                "Xác nhận đặt lại",
                "Bạn có chắc chắn muốn đặt lại tất cả tham số về giá trị mặc định không?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if confirm == QMessageBox.Yes:
                # Đặt lại các giá trị mặc định
                self.ma_short_input.setValue(9)
                self.ma_long_input.setValue(21)
                self.ma_trend_input.setValue(50)
                self.rsi_period_input.setValue(14)
                self.rsi_overbought_input.setValue(70)
                self.rsi_oversold_input.setValue(30)
                self.macd_fast_input.setValue(12)
                self.macd_slow_input.setValue(26)
                self.macd_signal_input.setValue(9)
                self.min_confirmation_input.setValue(3)
                self.min_volatility_input.setValue(0.5)
                
                QMessageBox.information(self, "Thành công", "Đã đặt lại tất cả tham số về giá trị mặc định.")
        except Exception as e:
            logger.error(f"Lỗi khi đặt lại tham số mặc định: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể đặt lại tham số mặc định: {str(e)}")

    def load_settings(self):
        """Tải cài đặt chiến lược"""
        try:
            from config.settings import Config
            
            # Tải các tham số Enhanced Strategy
            self.ma_short_input.setValue(Config.ENHANCED_MA_SHORT)
            self.ma_long_input.setValue(Config.ENHANCED_MA_LONG)
            self.ma_trend_input.setValue(Config.ENHANCED_MA_TREND)
            self.rsi_period_input.setValue(Config.ENHANCED_RSI_PERIOD)
            self.rsi_overbought_input.setValue(Config.ENHANCED_RSI_OVERBOUGHT)
            self.rsi_oversold_input.setValue(Config.ENHANCED_RSI_OVERSOLD)
            self.macd_fast_input.setValue(Config.ENHANCED_MACD_FAST)
            self.macd_slow_input.setValue(Config.ENHANCED_MACD_SLOW)
            self.macd_signal_input.setValue(Config.ENHANCED_MACD_SIGNAL)
            self.min_confirmation_input.setValue(Config.ENHANCED_MIN_CONFIRMATION)
            self.min_volatility_input.setValue(Config.ENHANCED_MIN_VOLATILITY)
            
            logger.info(f"Đã tải cài đặt chiến lược Enhanced Strategy")
        except Exception as e:
            logger.error(f"Lỗi khi tải cài đặt chiến lược: {e}")

    def save_settings(self):
        """Lưu cài đặt chiến lược Enhanced"""
        try:
            # Lấy tham số từ UI
            enhanced_params = {
                'ma_short': self.ma_short_input.value(),
                'ma_long': self.ma_long_input.value(),
                'ma_trend': self.ma_trend_input.value(),
                'rsi_period': self.rsi_period_input.value(),
                'rsi_overbought': self.rsi_overbought_input.value(),
                'rsi_oversold': self.rsi_oversold_input.value(),
                'macd_fast': self.macd_fast_input.value(),
                'macd_slow': self.macd_slow_input.value(),
                'macd_signal': self.macd_signal_input.value(),
                'min_confirmation': self.min_confirmation_input.value(),
                'min_volatility': self.min_volatility_input.value()
            }
            
            # Kiểm tra tham số hợp lệ
            if enhanced_params['ma_short'] >= enhanced_params['ma_long']:
                QMessageBox.warning(self, "Lỗi", "MA ngắn phải nhỏ hơn MA dài.")
                return
                
            if enhanced_params['macd_fast'] >= enhanced_params['macd_slow']:
                QMessageBox.warning(self, "Lỗi", "MACD Fast phải nhỏ hơn MACD Slow.")
                return
            
            # Lưu cài đặt vào cài đặt của bot - SỬA ĐỔI: Truyền toàn bộ params object
            result = self.bot_controller.settings_controller.save_strategy_settings(enhanced_params)
            
            if result:
                # Áp dụng tham số mới ngay lập tức cho chiến lược đang chạy
                reinit_result = self.bot_controller.reinitialize_strategy()
                
                if reinit_result:
                    QMessageBox.information(self, "Thành công", "Thiết lập chiến lược đã được lưu và áp dụng ngay lập tức.")
                else:
                    QMessageBox.warning(self, "Cảnh báo", 
                                      "Đã lưu thiết lập nhưng không thể áp dụng ngay lập tức. Hãy khởi động lại bot để áp dụng tham số mới.")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập chiến lược.")
                
        except Exception as e:
            logger.error(f"Lỗi khi lưu cài đặt Enhanced Strategy: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể lưu cài đặt: {str(e)}")


class RiskSettingsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(15)
        
        # Thêm tiêu đề và mô tả
        header_layout = QHBoxLayout()
        icon_label = QLabel()
        icon_path = "gui/resources/risk_icon.png"
        if os.path.exists(icon_path):
            icon_label.setPixmap(QPixmap(icon_path).scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            header_layout.addWidget(icon_label)
        
        title_label = QLabel("Quản lý rủi ro & Bảo vệ tài khoản")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #2980b9;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        main_layout.addLayout(header_layout)
        
        description = QLabel("Các thiết lập dưới đây giúp bạn kiểm soát rủi ro và bảo vệ vốn khi giao dịch tự động.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #555; margin-bottom: 10px;")
        main_layout.addWidget(description)
        
        # Sử dụng scroll area cho nội dung
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        
        # Nhóm 1: Thông số rủi ro cơ bản
        risk_group = self._create_group_box("Tham số rủi ro cơ bản", "QGroupBox { font-weight: bold; }")
        risk_layout = QGridLayout(risk_group)
        risk_layout.setColumnStretch(1, 1)  # Cột giá trị
        risk_layout.setColumnStretch(2, 3)  # Cột slider
        
        # Phần trăm rủi ro
        risk_layout.addWidget(QLabel("% rủi ro cho mỗi giao dịch:"), 0, 0)
        self.risk_percent_input = self._create_double_spinbox(0.1, 5, 0.1, "%")
        risk_layout.addWidget(self.risk_percent_input, 0, 1)
        
        risk_slider = QSlider(Qt.Horizontal)
        risk_slider.setRange(1, 50)  # 0.1% to 5.0%
        risk_slider.setValue(int(self.risk_percent_input.value() * 10))
        risk_slider.valueChanged.connect(lambda val: self.risk_percent_input.setValue(val / 10))
        self.risk_percent_input.valueChanged.connect(lambda val: risk_slider.setValue(int(val * 10)))
        risk_layout.addWidget(risk_slider, 0, 2)
        
        # Thêm nhãn thể hiện mức độ rủi ro
        risk_indicators = QHBoxLayout()
        low_risk = QLabel("Thấp")
        low_risk.setStyleSheet("color: green;")
        risk_indicators.addWidget(low_risk)
        
        risk_indicators.addStretch()
        
        medium_risk = QLabel("Trung bình")
        medium_risk.setStyleSheet("color: orange;")
        risk_indicators.addWidget(medium_risk)
        
        risk_indicators.addStretch()
        
        high_risk = QLabel("Cao")
        high_risk.setStyleSheet("color: red;")
        risk_indicators.addWidget(high_risk)
        
        risk_layout.addLayout(risk_indicators, 1, 2)
        
        # Thêm mô tả rủi ro
        risk_desc = QLabel("% tài khoản tối đa bạn chấp nhận mất cho mỗi giao dịch. Khuyến nghị: 1-2%.")
        risk_desc.setWordWrap(True)
        risk_desc.setStyleSheet("font-size: 11px; color: #666; font-style: italic;")
        risk_layout.addWidget(risk_desc, 2, 0, 1, 3)
        
        content_layout.addWidget(risk_group)
        
        # Nhóm 2: Tham số bảo vệ vị thế
        protection_group = self._create_group_box("Bảo vệ và đóng vị thế", "QGroupBox { font-weight: bold; }")
        protection_layout = QGridLayout(protection_group)
        protection_layout.setColumnStretch(1, 1)
        protection_layout.setColumnStretch(2, 3)
        
        # Stop Loss
        protection_layout.addWidget(QLabel("Stop Loss (%):"), 0, 0)
        self.stop_loss_input = self._create_double_spinbox(0.1, 10, 0.1, "%")
        protection_layout.addWidget(self.stop_loss_input, 0, 1)
        
        sl_slider = QSlider(Qt.Horizontal)
        sl_slider.setRange(1, 100)  # 0.1% to 10%
        sl_slider.valueChanged.connect(lambda val: self.stop_loss_input.setValue(val / 10))
        self.stop_loss_input.valueChanged.connect(lambda val: sl_slider.setValue(int(val * 10)))
        protection_layout.addWidget(sl_slider, 0, 2)
        
        # Take Profit
        protection_layout.addWidget(QLabel("Take Profit (%):"), 1, 0)
        self.take_profit_input = self._create_double_spinbox(0.1, 50, 0.1, "%") 
        protection_layout.addWidget(self.take_profit_input, 1, 1)
        
        tp_slider = QSlider(Qt.Horizontal)
        tp_slider.setRange(1, 500)  # 0.1% to 50%
        tp_slider.valueChanged.connect(lambda val: self.take_profit_input.setValue(val / 10))
        self.take_profit_input.valueChanged.connect(lambda val: tp_slider.setValue(int(val * 10)))
        protection_layout.addWidget(tp_slider, 1, 2)
        
        # Visual representation of risk/reward ratio
        ratio_frame = QFrame()
        ratio_frame.setFrameShape(QFrame.StyledPanel)
        ratio_frame.setFixedHeight(30)
        ratio_frame.setStyleSheet("background-color: white; border-radius: 3px;")
        
        def update_ratio_display():
            sl = self.stop_loss_input.value()
            tp = self.take_profit_input.value()
            ratio = tp / sl if sl > 0 else 0
            # Update label
            ratio_label.setText(f"Tỷ lệ R:R = 1:{ratio:.1f}")
            # Update visual ratio
            if sl > 0 and tp > 0:
                total_width = ratio_frame.width() - 4  # Subtract border
                sl_width = int(total_width * (sl / (sl + tp)))
                tp_width = total_width - sl_width
                ratio_frame.setStyleSheet(
                    f"background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, "
                    f"stop:{sl_width/total_width} #ffcccc, "
                    f"stop:{sl_width/total_width + 0.001} #ccffcc);"
                    f"border-radius: 3px; border: 1px solid #ddd;"
                )
        
        self.stop_loss_input.valueChanged.connect(update_ratio_display)
        self.take_profit_input.valueChanged.connect(update_ratio_display)
        ratio_frame.resizeEvent = lambda e: update_ratio_display()
        
        ratio_label = QLabel("Tỷ lệ R:R = 1:2.0")
        ratio_label.setAlignment(Qt.AlignCenter)
        
        ratio_layout = QVBoxLayout(ratio_frame)
        ratio_layout.setContentsMargins(0, 0, 0, 0)
        ratio_layout.addWidget(ratio_label)
        
        protection_layout.addWidget(ratio_frame, 2, 0, 1, 3)
        
        # Các tùy chọn bảo vệ
        protection_options = QVBoxLayout()
        
        # Sử dụng SL/TP checkbox với nút trợ giúp
        sl_tp_layout = QHBoxLayout()
        self.use_sl_tp_checkbox = QCheckBox("Sử dụng Stop Loss và Take Profit tự động")
        sl_tp_layout.addWidget(self.use_sl_tp_checkbox)
        
        help_btn = self._create_help_button("Trợ giúp về Stop Loss và Take Profit")
        help_btn.clicked.connect(self.show_sltp_help)
        sl_tp_layout.addWidget(help_btn)
        sl_tp_layout.addStretch()
        
        protection_options.addLayout(sl_tp_layout)
        
        # Trailing Stop checkbox với nút trợ giúp
        trailing_stop_layout = QHBoxLayout()
        self.trailing_stop_checkbox = QCheckBox("Sử dụng Trailing Stop (đưa SL theo khi giá tăng)")
        trailing_stop_layout.addWidget(self.trailing_stop_checkbox)
        
        ts_help_btn = self._create_help_button("Trợ giúp về Trailing Stop")
        ts_help_btn.clicked.connect(self.show_trailing_stop_help)
        trailing_stop_layout.addWidget(ts_help_btn)
        trailing_stop_layout.addStretch()
        
        protection_options.addLayout(trailing_stop_layout)
        
        protection_layout.addLayout(protection_options, 3, 0, 1, 3)
        
        content_layout.addWidget(protection_group)
        
        # Nhóm 3: Giới hạn vị thế
        limits_group = self._create_group_box("Giới hạn vị thế", "QGroupBox { font-weight: bold; }")
        limits_layout = QFormLayout(limits_group)
        
        # Số lượng vị thế tối đa
        self.max_positions_input = QSpinBox()
        self.max_positions_input.setRange(1, 10)
        self.max_positions_input.setValue(3)
        self.max_positions_input.setToolTip("Số lượng vị thế mở tối đa được phép cho mỗi cặp giao dịch")
        limits_layout.addRow("Số vị thế tối đa:", self.max_positions_input)
        
        # Thời gian tối thiểu giữa các vị thế
        time_layout = QHBoxLayout()
        self.min_time_input = QSpinBox()
        self.min_time_input.setRange(1, 60)
        self.min_time_input.setValue(10)
        self.min_time_input.setSuffix(" phút")
        self.min_time_input.setToolTip("Thời gian tối thiểu phải chờ giữa các lần mở vị thế mới")
        time_layout.addWidget(self.min_time_input)
        
        # Add visual representation of time
        time_slider = QSlider(Qt.Horizontal)
        time_slider.setRange(1, 60)
        time_slider.setValue(self.min_time_input.value())
        time_slider.valueChanged.connect(self.min_time_input.setValue)
        self.min_time_input.valueChanged.connect(time_slider.setValue)
        time_layout.addWidget(time_slider, 1)
        
        limits_layout.addRow("Thời gian giữa các vị thế:", time_layout)
        
        # Thêm mô tả
        limits_desc = QLabel("Giới hạn số lượng vị thế để ngăn việc mở quá nhiều vị thế và bảo vệ vốn của bạn.")
        limits_desc.setWordWrap(True)
        limits_desc.setStyleSheet("font-size: 11px; color: #666; font-style: italic;")
        limits_layout.addRow("", limits_desc)
        
        content_layout.addWidget(limits_group)
        
        # Thêm stretch để đẩy các nhóm lên trên
        content_layout.addStretch()
        
        # Đặt content widget vào scroll area
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #2980b9;
                color: white;
                padding: 8px;
                font-weight: bold;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #3498db;
            }
        """)
        self.save_btn.setMinimumHeight(40)
        self.save_btn.clicked.connect(self.save_settings)
        main_layout.addWidget(self.save_btn)
        
    def _create_group_box(self, title, style=""):
        """Tạo group box với style nhất định"""
        group = QGroupBox(title)
        if style:
            group.setStyleSheet(style)
        return group
    
    def _create_double_spinbox(self, min_val, max_val, step, suffix=""):
        """Tạo double spin box với các thuộc tính cần thiết"""
        spinbox = QDoubleSpinBox()
        spinbox.setRange(min_val, max_val)
        spinbox.setSingleStep(step)
        if suffix:
            spinbox.setSuffix(suffix)
        return spinbox
    
    def _create_help_button(self, tooltip):
        """Tạo nút trợ giúp với icon"""
        help_btn = QPushButton()
        help_btn.setFixedSize(22, 22)
        help_btn.setToolTip(tooltip)
        help_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: #f0f0f0;
            }
        """)
        
        icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'help_icon.png')
        if os.path.exists(icon_path):
            help_btn.setIcon(QIcon(icon_path))
        else:
            help_btn.setText("?")
            
        return help_btn
    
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
            
            from config.settings import Config
            self.max_positions_input.setValue(getattr(Config, 'MAX_OPEN_TRADES', 3))
            self.min_time_input.setValue(getattr(Config, 'MIN_TIME_BETWEEN_POSITIONS', 10))
            
    def save_settings(self):
        risk_percent = self.risk_percent_input.value()
        stop_loss = self.stop_loss_input.value() / 100.0
        take_profit = self.take_profit_input.value() / 100.0
        use_sl_tp = self.use_sl_tp_checkbox.isChecked()
        trailing_stop = self.trailing_stop_checkbox.isChecked()
        
        max_positions = self.max_positions_input.value()
        min_time = self.min_time_input.value()
        
        from config.settings import Config
        Config.MAX_OPEN_TRADES = max_positions
        Config.MIN_TIME_BETWEEN_POSITIONS = min_time
        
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