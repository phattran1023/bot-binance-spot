import os
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                            QGroupBox, QFormLayout, QDoubleSpinBox, QSpinBox, 
                            QCheckBox, QSlider, QFrame, QScrollArea, QMessageBox, QGridLayout)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPixmap
from utils.logger import logger
from gui.dialogs.help_dialog import HelpDialog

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
        self._setup_header(main_layout)
        
        # Sử dụng scroll area cho nội dung
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        
        # Nhóm 1: Thông số rủi ro cơ bản
        risk_group = self._create_basic_risk_group()
        content_layout.addWidget(risk_group)
        
        # Nhóm 2: Tham số bảo vệ vị thế
        protection_group = self._create_position_protection_group()
        content_layout.addWidget(protection_group)
        
        # Nhóm 3: Giới hạn vị thế
        limits_group = self._create_position_limits_group()
        content_layout.addWidget(limits_group)
        
        # Thêm stretch để đẩy các nhóm lên trên
        content_layout.addStretch()
        
        # Đặt content widget vào scroll area
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
        
        # Nút Lưu
        self._add_save_button(main_layout)
    
    def _setup_header(self, parent_layout):
        """Thiết lập phần header cho tab"""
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
        parent_layout.addLayout(header_layout)
        
        description = QLabel("Các thiết lập dưới đây giúp bạn kiểm soát rủi ro và bảo vệ vốn khi giao dịch tự động.")
        description.setWordWrap(True)
        description.setStyleSheet("color: #555; margin-bottom: 10px;")
        parent_layout.addWidget(description)
    
    def _create_basic_risk_group(self):
        """Tạo nhóm cài đặt rủi ro cơ bản"""
        risk_group = self._create_group_box("Tham số rủi ro cơ bản", "QGroupBox { font-weight: bold; }")
        risk_layout = QGridLayout(risk_group)
        risk_layout.setColumnStretch(1, 1)  # Cột giá trị
        risk_layout.setColumnStretch(2, 3)  # Cột slider
        
        # Phần trăm rủi ro
        risk_layout.addWidget(QLabel("% rủi ro cho mỗi giao dịch:"), 0, 0)
        self.risk_percent_input = self._create_double_spinbox(1.0, 100.0, 0.1, "%")  # Thay đổi từ 1-100%
        self.risk_percent_input.setToolTip("Phần trăm tài khoản có thể rủi ro trên mỗi giao dịch")
        risk_layout.addWidget(self.risk_percent_input, 0, 1)
        
        # Điều chỉnh slider cho phù hợp với phạm vi mới
        risk_slider = QSlider(Qt.Horizontal)
        risk_slider.setRange(1, 100)  # Thay đổi range từ 1-100
        risk_slider.setValue(int(self.risk_percent_input.value()))
        risk_slider.valueChanged.connect(self.risk_percent_input.setValue)
        self.risk_percent_input.valueChanged.connect(lambda val: risk_slider.setValue(int(val)))
        risk_layout.addWidget(risk_slider, 0, 2)
        
        # Thêm nhãn thể hiện mức độ rủi ro
        risk_indicators = QHBoxLayout()
        low_risk = QLabel("Thấp (1-3%)")
        low_risk.setStyleSheet("color: green;")
        risk_indicators.addWidget(low_risk)
        
        risk_indicators.addStretch()
        
        medium_risk = QLabel("Trung bình (3-10%)")
        medium_risk.setStyleSheet("color: orange;")
        risk_indicators.addWidget(medium_risk)
        
        risk_indicators.addStretch()
        
        high_risk = QLabel("Cao (>10%)")
        high_risk.setStyleSheet("color: red;")
        risk_indicators.addWidget(high_risk)
        
        risk_layout.addLayout(risk_indicators, 1, 2)
        
        # Thêm cảnh báo rủi ro
        risk_warning = QLabel(
            "<b>Cảnh báo:</b> Đặt mức rủi ro cao có thể dẫn đến thua lỗ nghiêm trọng. "
            "Khuyến nghị giữ mức rủi ro dưới 3% cho mỗi giao dịch."
        )
        risk_warning.setWordWrap(True)
        risk_warning.setStyleSheet("font-size: 11px; color: #e74c3c; font-style: italic;")
        risk_layout.addWidget(risk_warning, 2, 0, 1, 3)
        
        # Cài đặt bảo vệ drawdown tài khoản
        risk_layout.addWidget(QLabel("Bảo vệ drawdown tài khoản:"), 3, 0)
        self.enable_drawdown_protection = QCheckBox("Bật bảo vệ drawdown")
        risk_layout.addWidget(self.enable_drawdown_protection, 3, 1)
        
        drawdown_layout = QHBoxLayout()
        self.max_drawdown_input = self._create_double_spinbox(1.0, 50.0, 1.0, "%")
        self.max_drawdown_input.setToolTip("Phần trăm drawdown tối đa trước khi dừng giao dịch")
        drawdown_layout.addWidget(self.max_drawdown_input)
        
        drawdown_slider = QSlider(Qt.Horizontal)
        drawdown_slider.setRange(1, 50)  # 1% to 50%
        drawdown_slider.setValue(int(self.max_drawdown_input.value()))
        drawdown_slider.valueChanged.connect(self.max_drawdown_input.setValue)
        self.max_drawdown_input.valueChanged.connect(lambda val: drawdown_slider.setValue(int(val)))
        drawdown_layout.addWidget(drawdown_slider, 1)
        
        risk_layout.addLayout(drawdown_layout, 4, 1, 1, 2)
        risk_layout.addWidget(QLabel("Giới hạn drawdown:"), 4, 0)
        
        # Nút reset drawdown tracking
        reset_drawdown_btn = QPushButton("Reset theo dõi drawdown")
        reset_drawdown_btn.setToolTip("Đặt lại theo dõi drawdown (sau khi nạp thêm tiền)")
        reset_drawdown_btn.clicked.connect(self.reset_drawdown_tracking)
        risk_layout.addWidget(reset_drawdown_btn, 5, 1)
        
        # Mô tả drawdown
        drawdown_desc = QLabel(
            "Drawdown là mức giảm tài khoản so với giá trị cao nhất trước đó. "
            "Khi đạt ngưỡng này, bot sẽ tạm ngừng giao dịch mới để bảo vệ tài khoản."
        )
        drawdown_desc.setWordWrap(True)
        drawdown_desc.setStyleSheet("font-size: 11px; color: #666; font-style: italic;")
        risk_layout.addWidget(drawdown_desc, 6, 0, 1, 3)
        
        return risk_group
    
    def _create_position_protection_group(self):
        """Tạo nhóm cài đặt bảo vệ vị thế"""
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
        ratio_frame = self._create_risk_reward_ratio_frame()
        protection_layout.addWidget(ratio_frame, 2, 0, 1, 3)
        
        # Các tùy chọn bảo vệ
        protection_options = self._create_protection_options()
        protection_layout.addLayout(protection_options, 3, 0, 1, 3)
        
        # Thêm cấu hình kiểm tra thanh khoản sau section trailing stop
        liquidity_check_layout = QHBoxLayout()
        self.liquidity_check_checkbox = QCheckBox("Kiểm tra thanh khoản trước khi giao dịch")
        liquidity_check_layout.addWidget(self.liquidity_check_checkbox)
        
        liquidity_help_btn = self._create_help_button("Thông tin về kiểm tra thanh khoản")
        liquidity_help_btn.clicked.connect(self.show_liquidity_help)
        liquidity_check_layout.addWidget(liquidity_help_btn)
        liquidity_check_layout.addStretch()
        
        protection_options.addLayout(liquidity_check_layout)
        
        # Thêm slider cho điểm thanh khoản tối thiểu
        liquidity_layout = QHBoxLayout()
        self.min_liquidity_label = QLabel("Điểm thanh khoản tối thiểu:")
        liquidity_layout.addWidget(self.min_liquidity_label)
        
        self.min_liquidity_input = QSpinBox()
        self.min_liquidity_input.setRange(10, 80)
        self.min_liquidity_input.setValue(40)
        self.min_liquidity_input.setSingleStep(5)
        self.min_liquidity_input.setToolTip("Điểm thanh khoản tối thiểu (0-100) để giao dịch")
        liquidity_layout.addWidget(self.min_liquidity_input)
        
        protection_options.addLayout(liquidity_layout)
        
        # Mô tả về thanh khoản
        liquidity_desc = QLabel("Kiểm tra thanh khoản giúp ngăn ngừa trượt giá lớn khi giao dịch trên các cặp tiền có khối lượng giao dịch thấp.")
        liquidity_desc.setWordWrap(True)
        liquidity_desc.setStyleSheet("font-size: 11px; color: #666; font-style: italic;")
        protection_options.addWidget(liquidity_desc)
        
        return protection_group
    
    def _create_risk_reward_ratio_frame(self):
        """Tạo khung hiển thị tỷ lệ R:R"""
        ratio_frame = QFrame()
        ratio_frame.setFrameShape(QFrame.StyledPanel)
        ratio_frame.setFixedHeight(30)
        ratio_frame.setStyleSheet("background-color: white; border-radius: 3px;")
        
        ratio_label = QLabel("Tỷ lệ R:R = 1:2.0")
        ratio_label.setAlignment(Qt.AlignCenter)
        
        ratio_layout = QVBoxLayout(ratio_frame)
        ratio_layout.setContentsMargins(0, 0, 0, 0)
        ratio_layout.addWidget(ratio_label)
        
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
        
        return ratio_frame
    
    def _create_protection_options(self):
        """Tạo các tùy chọn bảo vệ vị thế"""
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
        
        return protection_options
    
    def _create_position_limits_group(self):
        """Tạo nhóm cài đặt giới hạn vị thế"""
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
        from PyQt5.QtWidgets import QDoubleSpinBox
        self.min_time_input = QDoubleSpinBox()
        self.min_time_input.setRange(0.5, 60)
        self.min_time_input.setSingleStep(0.5)
        self.min_time_input.setDecimals(1)
        self.min_time_input.setValue(2)
        self.min_time_input.setSuffix(" phút")
        self.min_time_input.setToolTip("Thời gian tối thiểu phải chờ giữa các lần mở vị thế mới")
        time_layout.addWidget(self.min_time_input)
        
        # Slider: 0.5 phut increments (value 1-120 -> 0.5-60 phut)
        time_slider = QSlider(Qt.Horizontal)
        time_slider.setRange(1, 120)
        time_slider.setValue(int(self.min_time_input.value() * 2))
        time_slider.valueChanged.connect(lambda v: self.min_time_input.setValue(v / 2.0))
        self.min_time_input.valueChanged.connect(lambda v: time_slider.setValue(int(v * 2)))
        time_layout.addWidget(time_slider, 1)
        
        limits_layout.addRow("Thời gian giữa các vị thế:", time_layout)
        
        # Thêm mô tả
        limits_desc = QLabel("Giới hạn số lượng vị thế để ngăn việc mở quá nhiều vị thế và bảo vệ vốn của bạn.")
        limits_desc.setWordWrap(True)
        limits_desc.setStyleSheet("font-size: 11px; color: #666; font-style: italic;")
        limits_layout.addRow("", limits_desc)
        
        return limits_group
    
    def _add_save_button(self, parent_layout):
        """Thêm nút lưu cài đặt"""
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
        parent_layout.addWidget(self.save_btn)
    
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
            dialog = HelpDialog("sltp_help", self)
            dialog.exec_()
        except Exception as e:
            QMessageBox.warning(self, "Lỗi hiển thị trợ giúp", 
                            f"Không thể hiển thị nội dung trợ giúp: {str(e)}")
    
    def show_trailing_stop_help(self):
        """Hiển thị trợ giúp chi tiết về Trailing Stop"""
        try:
            dialog = HelpDialog("trailing_stop_help", self)
            dialog.exec_()
        except Exception as e:
            QMessageBox.warning(self, "Lỗi hiển thị trợ giúp", 
                            f"Không thể hiển thị nội dung trợ giúp: {str(e)}")
    
    def show_liquidity_help(self):
        """Hiển thị trợ giúp về kiểm tra thanh khoản"""
        try:
            # Tạo dialog thông tin
            msg = QMessageBox(self)
            msg.setWindowTitle("Thông tin về kiểm tra thanh khoản")
            msg.setTextFormat(Qt.RichText)
            msg.setText("""
            <h3>Kiểm tra thanh khoản trước khi giao dịch</h3>
            <p>Chức năng này sẽ đánh giá mức độ thanh khoản của thị trường trước khi thực hiện giao dịch để tránh trượt giá lớn.</p>
            
            <p><b>Thanh khoản</b> là khả năng một tài sản có thể được mua hoặc bán nhanh chóng mà không ảnh hưởng đáng kể đến giá thị trường.</p>
            
            <p>Bot sẽ đánh giá thanh khoản dựa trên:</p>
            <ul>
                <li>Khối lượng giao dịch 24h</li>
                <li>Độ sâu của sổ lệnh</li>
                <li>Spread giữa giá mua tốt nhất và giá bán tốt nhất</li>
            </ul>
            
            <p>Điểm thanh khoản từ 0-100:</p>
            <ul>
                <li><b>70-100</b>: Thanh khoản cao - An toàn để giao dịch</li>
                <li><b>40-69</b>: Thanh khoản trung bình - Cẩn trọng với lệnh lớn</li>
                <li><b>0-39</b>: Thanh khoản thấp - Không nên giao dịch</li>
            </ul>
            """)
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec_()
        except Exception as e:
            QMessageBox.warning(self, "Lỗi hiển thị trợ giúp", 
                                f"Không thể hiển thị nội dung trợ giúp: {str(e)}")
        
    def load_settings(self):
        """Tải các thiết lập rủi ro từ bot_controller"""
        from config.settings import Config
        
        risk_settings = self.bot_controller.get_risk_settings()
        if risk_settings:
            self.risk_percent_input.setValue(risk_settings.get('risk_percent', 1.0))
            self.stop_loss_input.setValue(risk_settings.get('stop_loss_percent', 2.0) * 100)
            self.take_profit_input.setValue(risk_settings.get('take_profit_percent', 4.0) * 100)
            self.use_sl_tp_checkbox.setChecked(risk_settings.get('use_sl_tp', True))
            self.trailing_stop_checkbox.setChecked(risk_settings.get('trailing_stop', False))
            
            self.liquidity_check_checkbox.setChecked(getattr(Config, 'CHECK_LIQUIDITY', True))
            self.min_liquidity_input.setValue(getattr(Config, 'MIN_LIQUIDITY_SCORE', 40))
            
            self.max_positions_input.setValue(getattr(Config, 'MAX_OPEN_TRADES', 3))
            self.min_time_input.setValue(getattr(Config, 'MIN_TIME_BETWEEN_POSITIONS', 10))
            
            # Tải cài đặt drawdown
            self.enable_drawdown_protection.setChecked(getattr(Config, 'ENABLE_DRAWDOWN_PROTECTION', True))
            self.max_drawdown_input.setValue(getattr(Config, 'MAX_ACCOUNT_DRAWDOWN', 10.0))
            
    def save_settings(self):
        """Lưu các thiết lập rủi ro"""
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
        
        Config.CHECK_LIQUIDITY = self.liquidity_check_checkbox.isChecked()
        Config.MIN_LIQUIDITY_SCORE = self.min_liquidity_input.value()
        
        # Lưu cài đặt drawdown
        Config.ENABLE_DRAWDOWN_PROTECTION = self.enable_drawdown_protection.isChecked()
        Config.MAX_ACCOUNT_DRAWDOWN = self.max_drawdown_input.value()
        
        result = self.bot_controller.save_risk_settings(risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop)
        
        if result:
            QMessageBox.information(self, "Thành công", "Thiết lập quản lý rủi ro đã được lưu.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập quản lý rủi ro.")
    
    def reset_drawdown_tracking(self):
        """Reset theo dõi drawdown"""
        confirm = QMessageBox.question(
            self, 
            "Xác nhận reset drawdown",
            "Bạn có chắc chắn muốn đặt lại việc theo dõi drawdown không?\n\n"
            "Điều này nên được thực hiện sau khi bạn đã nạp thêm tiền vào tài khoản.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if confirm == QMessageBox.Yes:
            result = self.bot_controller.trade_controller.reset_drawdown_tracking()
            if result:
                QMessageBox.information(self, "Thành công", "Đã đặt lại theo dõi drawdown.")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể đặt lại theo dõi drawdown.")
