import os
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QGroupBox, QFormLayout, QSpinBox, 
                            QDoubleSpinBox, QScrollArea, QFrame, QSlider,
                            QMessageBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from utils.logger import logger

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
            
            # Lưu cài đặt vào cài đặt của bot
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
