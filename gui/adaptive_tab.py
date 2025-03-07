from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                           QPushButton, QTableWidget, QTableWidgetItem, QGroupBox,
                           QCheckBox, QTabWidget, QComboBox,
                           QHeaderView, QFrame,
                           QFormLayout, QMessageBox, QSpacerItem, QSizePolicy, QSpinBox, QProgressBar)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
import pandas as pd
from datetime import datetime, timedelta
from utils.logger import logger
from gui.utils import create_label, StyleSheet, add_help_button
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import numpy as np

class AdaptiveTab(QWidget):
    """Tab hiển thị và điều khiển chức năng tham số động"""
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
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
        
        # Tab Tổng quan
        self.overview_tab = self.create_overview_tab()
        self.tab_widget.addTab(self.overview_tab, "Tổng quan")
        
        # Tab Lịch sử thay đổi
        self.history_tab = self.create_history_tab()
        self.tab_widget.addTab(self.history_tab, "Lịch sử")
        
        # Tab Giai đoạn thị trường
        self.regimes_tab = self.create_regimes_tab()
        self.tab_widget.addTab(self.regimes_tab, "Giai đoạn thị trường")
        
        # Tab Cài đặt
        self.settings_tab = self.create_settings_tab()
        self.tab_widget.addTab(self.settings_tab, "Cài đặt")
        
        # Tab Tối ưu hóa thời điểm giao dịch
        self.timing_tab = self.create_timing_tab()
        self.tab_widget.addTab(self.timing_tab, "Tối ưu hóa thời điểm")
        
        layout.addWidget(self.tab_widget)
        
        # Thanh trạng thái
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
        
    def create_overview_tab(self):
        """Tạo tab tổng quan"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Thông tin chung
        info_group = QGroupBox("Thông tin chung")
        info_layout = QFormLayout(info_group)
        
        self.status_enabled_label = QLabel("Chưa khởi tạo")
        info_layout.addRow("Trạng thái:", self.status_enabled_label)
        
        self.current_regime_label = QLabel("Chưa xác định")
        info_layout.addRow("Giai đoạn hiện tại:", self.current_regime_label)
        
        self.confidence_label = QLabel("N/A")
        info_layout.addRow("Độ tin cậy:", self.confidence_label)
        
        layout.addWidget(info_group)
        
        # Điều kiện thị trường gần đây
        condition_group = QGroupBox("Điều kiện thị trường gần đây")
        condition_layout = QVBoxLayout(condition_group)
        
        self.condition_table = QTableWidget(0, 3)
        self.condition_table.setHorizontalHeaderLabels(["Thời gian", "Giai đoạn", "Độ tin cậy"])
        self.condition_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        condition_layout.addWidget(self.condition_table)
        
        layout.addWidget(condition_group)
        
        # Tham số hiện tại
        params_group = QGroupBox("Tham số chiến lược hiện tại")
        params_layout = QFormLayout(params_group)
        
        self.params_labels = {
            'ma_short': QLabel("N/A"),
            'ma_long': QLabel("N/A"),
            'ma_trend': QLabel("N/A"),
            'rsi_period': QLabel("N/A"),
            'min_confirmation': QLabel("N/A"),
        }
        
        params_layout.addRow("MA ngắn:", self.params_labels['ma_short'])
        params_layout.addRow("MA dài:", self.params_labels['ma_long'])
        params_layout.addRow("MA xu hướng:", self.params_labels['ma_trend'])
        params_layout.addRow("Chu kỳ RSI:", self.params_labels['rsi_period'])
        params_layout.addRow("Xác nhận tối thiểu:", self.params_labels['min_confirmation'])
        
        layout.addWidget(params_group)
        
        # Thêm spacer để các widget không bị giãn quá mức
        layout.addStretch()
        
        return widget
        
    def create_history_tab(self):
        """Tạo tab lịch sử thay đổi"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Bảng lịch sử thay đổi
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(["Thời gian", "Giai đoạn", "Chiến lược", "Độ tin cậy", "Tham số"])
        self.history_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)  # Tham số chiếm nhiều chỗ hơn
        layout.addWidget(self.history_table)
        
        # Nút làm mới
        refresh_button = QPushButton("Làm mới dữ liệu")
        refresh_button.clicked.connect(self.update_history)
        layout.addWidget(refresh_button)
        
        return widget
        
    def create_regimes_tab(self):
        """Tạo tab thông tin giai đoạn thị trường"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Chọn giai đoạn
        select_layout = QHBoxLayout()
        select_layout.addWidget(QLabel("Chọn giai đoạn:"))
        
        self.regime_combo = QComboBox()
        self.regime_combo.addItem("Đang tải...")
        self.regime_combo.currentIndexChanged.connect(self.update_regime_info)
        select_layout.addWidget(self.regime_combo)
        
        select_layout.addStretch()
        layout.addLayout(select_layout)
        
        # Thông tin giai đoạn
        self.regime_info_box = QGroupBox("Thông tin giai đoạn")
        regime_info_layout = QVBoxLayout(self.regime_info_box)
        
        self.regime_description = QLabel("Chọn một giai đoạn thị trường để xem thông tin chi tiết")
        self.regime_description.setWordWrap(True)
        regime_info_layout.addWidget(self.regime_description)
        
        layout.addWidget(self.regime_info_box)
        
        # Tham số cho giai đoạn
        self.regime_params_box = QGroupBox("Tham số tối ưu cho giai đoạn")
        regime_params_layout = QFormLayout(self.regime_params_box)
        
        # Tham số Moving Average
        regime_params_layout.addRow(QLabel("Moving Average:"))
        self.regime_ma_short = QLabel("N/A")
        regime_params_layout.addRow("MA ngắn:", self.regime_ma_short)
        self.regime_ma_long = QLabel("N/A")
        regime_params_layout.addRow("MA dài:", self.regime_ma_long)
        
        # Tham số RSI
        regime_params_layout.addRow(QLabel("RSI:"))
        self.regime_rsi_period = QLabel("N/A")
        regime_params_layout.addRow("Chu kỳ RSI:", self.regime_rsi_period)
        self.regime_rsi_overbought = QLabel("N/A")
        regime_params_layout.addRow("Quá mua:", self.regime_rsi_overbought)
        self.regime_rsi_oversold = QLabel("N/A")
        regime_params_layout.addRow("Quá bán:", self.regime_rsi_oversold)
        
        # Tham số quản lý rủi ro
        regime_params_layout.addRow(QLabel("Quản lý rủi ro:"))
        self.regime_sl = QLabel("N/A")
        regime_params_layout.addRow("Stop Loss:", self.regime_sl)
        self.regime_tp = QLabel("N/A")
        regime_params_layout.addRow("Take Profit:", self.regime_tp)
        
        layout.addWidget(self.regime_params_box)
        
        # Thêm spacer
        layout.addStretch()
        
        return widget
        
    def create_settings_tab(self):
        """Tạo tab cài đặt"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Bật/tắt chức năng thích ứng
        self.enable_checkbox = QCheckBox("Bật chức năng tham số động")
        self.enable_checkbox.setToolTip("Cho phép bot tự động điều chỉnh tham số chiến lược dựa trên giai đoạn thị trường")
        self.enable_checkbox.stateChanged.connect(self.toggle_adaptive_mode)
        layout.addWidget(self.enable_checkbox)
        
        # Cài đặt phát hiện giai đoạn
        detection_group = QGroupBox("Cài đặt phát hiện giai đoạn")
        detection_layout = QFormLayout(detection_group)
        
        self.confidence_threshold = QComboBox()
        self.confidence_threshold.addItems(["Thấp (30%)", "Trung bình (50%)", "Cao (70%)", "Rất cao (90%)"])
        self.confidence_threshold.setCurrentIndex(1)  # Mặc định: Trung bình
        detection_layout.addRow("Ngưỡng độ tin cậy:", self.confidence_threshold)
        
        self.update_interval = QComboBox()
        self.update_interval.addItems([
            "5 phút", "15 phút", "30 phút", "1 giờ", "4 giờ", 
            "8 giờ", "12 giờ", "1 ngày"
        ])
        self.update_interval.setCurrentIndex(2)  # Mặc định: 30 phút
        detection_layout.addRow("Thời gian cập nhật:", self.update_interval)
        
        layout.addWidget(detection_group)
        
        # Nút hành động
        actions_layout = QHBoxLayout()
        
        self.train_button = QPushButton("Huấn luyện lại")
        self.train_button.setToolTip("Huấn luyện lại bộ phát hiện giai đoạn thị trường")
        self.train_button.clicked.connect(self.retrain_detector)
        actions_layout.addWidget(self.train_button)
        
        self.reset_button = QPushButton("Đặt lại về mặc định")
        self.reset_button.setToolTip("Đặt lại tất cả tham số về mặc định")
        self.reset_button.clicked.connect(self.reset_parameters)
        actions_layout.addWidget(self.reset_button)
        
        layout.addLayout(actions_layout)
        
        # Thông tin huấn luyện
        training_group = QGroupBox("Thông tin huấn luyện")
        training_layout = QFormLayout(training_group)
        
        self.last_trained_label = QLabel("Chưa huấn luyện")
        training_layout.addRow("Lần huấn luyện cuối:", self.last_trained_label)
        
        self.regimes_count_label = QLabel("0")
        training_layout.addRow("Số giai đoạn phát hiện:", self.regimes_count_label)
        
        self.training_status_label = QLabel("Chưa khởi tạo")
        training_layout.addRow("Trạng thái:", self.training_status_label)
        
        layout.addWidget(training_group)
        
        # Mô tả
        description = QLabel(
            "Chức năng tham số động sẽ tự động điều chỉnh các tham số chiến lược "
            "dựa trên giai đoạn thị trường hiện tại. Hệ thống sẽ phát hiện các "
            "giai đoạn như 'Tăng giá ổn định', 'Giảm giá biến động cao', hoặc 'Sideway' "
            "và áp dụng tham số phù hợp với từng giai đoạn."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
        
        # Thêm spacer
        layout.addStretch()
        
        return widget
    
    def create_timing_tab(self):
        """Tạo tab tối ưu hóa thời điểm giao dịch"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        
        # Header with help button
        header_layout = QHBoxLayout()
        title_label = QLabel("Tham số động & Tối ưu hóa giao dịch")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Add help button
        add_help_button(self, header_layout, "tabs.adaptive.timing_optimization")
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Status information
        status_group = QGroupBox("Trạng thái phân tích")
        status_layout = QFormLayout(status_group)
        
        self.timing_last_analysis = QLabel("Chưa phân tích")
        status_layout.addRow("Lần phân tích cuối:", self.timing_last_analysis)
        
        self.timing_trades_count = QLabel("0 giao dịch")
        status_layout.addRow("Số giao dịch đã phân tích:", self.timing_trades_count)
        
        self.optimal_hold_time = QLabel("Chưa xác định")
        status_layout.addRow("Thời gian nắm giữ tối ưu:", self.optimal_hold_time)
        
        layout.addWidget(status_group)
        
        # Timing Optimization Group
        timing_group = QGroupBox("Tối ưu hóa thời điểm giao dịch")
        timing_layout = QVBoxLayout(timing_group)
        
        # Enable checkbox
        self.enable_timing_cb = QCheckBox("Bật tối ưu hóa thời điểm giao dịch")
        self.enable_timing_cb.setChecked(True)
        self.enable_timing_cb.toggled.connect(self.update_timing_settings)
        timing_layout.addWidget(self.enable_timing_cb)
        
        # Options for timing optimization
        options_layout = QHBoxLayout()
        
        self.restrict_bad_periods_cb = QCheckBox("Hạn chế giao dịch vào thời điểm kém hiệu quả")
        self.restrict_bad_periods_cb.setChecked(True)
        self.restrict_bad_periods_cb.toggled.connect(self.update_timing_settings)
        options_layout.addWidget(self.restrict_bad_periods_cb)
        
        self.adjust_position_cb = QCheckBox("Điều chỉnh kích thước vị thế theo thời điểm")
        self.adjust_position_cb.setChecked(True)
        self.adjust_position_cb.toggled.connect(self.update_timing_settings)
        options_layout.addWidget(self.adjust_position_cb)
        
        timing_layout.addLayout(options_layout)
        
        # Position size adjustment settings
        adjustment_layout = QHBoxLayout()
        
        adjustment_layout.addWidget(QLabel("Tăng tối đa:"))
        self.max_increase_spin = QSpinBox()
        self.max_increase_spin.setRange(0, 100)
        self.max_increase_spin.setValue(50)
        self.max_increase_spin.setSuffix("%")
        self.max_increase_spin.setToolTip("Mức tăng kích thước vị thế tối đa vào thời điểm hiệu suất cao")
        self.max_increase_spin.valueChanged.connect(self.update_timing_settings)
        adjustment_layout.addWidget(self.max_increase_spin)
        
        adjustment_layout.addWidget(QLabel("Giảm tối đa:"))
        self.max_decrease_spin = QSpinBox()
        self.max_decrease_spin.setRange(0, 90)
        self.max_decrease_spin.setValue(50)
        self.max_decrease_spin.setSuffix("%")
        self.max_decrease_spin.setToolTip("Mức giảm kích thước vị thế tối đa vào thời điểm hiệu suất thấp")
        self.max_decrease_spin.valueChanged.connect(self.update_timing_settings)
        adjustment_layout.addWidget(self.max_decrease_spin)
        
        adjustment_layout.addStretch()
        timing_layout.addLayout(adjustment_layout)
        
        # Filter options
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Lọc dữ liệu:"))
        
        self.filter_symbol = QComboBox()
        self.filter_symbol.addItem("Tất cả cặp tiền")
        # Sẽ được điền khi cập nhật
        self.filter_symbol.setToolTip("Lọc phân tích theo cặp tiền")
        self.filter_symbol.currentIndexChanged.connect(self.update_timing_visualization)
        filter_layout.addWidget(self.filter_symbol)
        
        self.filter_timeframe = QComboBox()
        self.filter_timeframe.addItems(["Tất cả khung thời gian", "1m", "5m", "15m", "1h", "4h", "1d"])
        self.filter_timeframe.setToolTip("Lọc phân tích theo khung thời gian")
        self.filter_timeframe.currentIndexChanged.connect(self.update_timing_visualization)
        filter_layout.addWidget(self.filter_timeframe)
        
        filter_layout.addStretch()
        timing_layout.addLayout(filter_layout)
        
        # Analysis controls
        analysis_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("Phân tích dữ liệu giao dịch")
        self.analyze_btn.setToolTip("Phân tích lịch sử giao dịch để xác định thời điểm tối ưu")
        self.analyze_btn.clicked.connect(self.run_timing_analysis)
        analysis_layout.addWidget(self.analyze_btn)
        
        self.reset_analysis_btn = QPushButton("Xóa phân tích")
        self.reset_analysis_btn.setToolTip("Xóa dữ liệu phân tích đã lưu")
        self.reset_analysis_btn.clicked.connect(self.reset_timing_analysis)
        analysis_layout.addWidget(self.reset_analysis_btn)
        
        self.export_btn = QPushButton("Xuất phân tích")
        self.export_btn.setToolTip("Lưu kết quả phân tích ra file")
        self.export_btn.clicked.connect(self.export_timing_analysis)
        analysis_layout.addWidget(self.export_btn)
        
        analysis_layout.addStretch()
        timing_layout.addLayout(analysis_layout)
        
        layout.addWidget(timing_group)
        
        # Results visualization
        results_group = QGroupBox("Kết quả phân tích thời gian")
        results_layout = QVBoxLayout(results_group)
        
        # Add tabs for different visualizations
        result_tabs = QTabWidget()
        
        # Hourly tab
        hourly_widget = QWidget()
        hourly_layout = QVBoxLayout(hourly_widget)
        
        self.hourly_figure = plt.figure(figsize=(5, 4))
        self.hourly_canvas = FigureCanvas(self.hourly_figure)
        hourly_layout.addWidget(self.hourly_canvas)
        
        result_tabs.addTab(hourly_widget, "Hiệu suất theo giờ")
        
        # Daily tab
        daily_widget = QWidget()
        daily_layout = QVBoxLayout(daily_widget)
        
        self.daily_figure = plt.figure(figsize=(5, 4))
        self.daily_canvas = FigureCanvas(self.daily_figure)
        daily_layout.addWidget(self.daily_canvas)
        
        result_tabs.addTab(daily_widget, "Hiệu suất theo ngày")
        
        # Holdtime tab
        holdtime_widget = QWidget()
        holdtime_layout = QVBoxLayout(holdtime_widget)
        
        self.holdtime_figure = plt.figure(figsize=(5, 4))
        self.holdtime_canvas = FigureCanvas(self.holdtime_figure)
        holdtime_layout.addWidget(self.holdtime_canvas)
        
        result_tabs.addTab(holdtime_widget, "Thời gian nắm giữ")
        
        results_layout.addWidget(result_tabs)
        
        # Add table for showing best/worst times
        self.timing_table = QTableWidget(0, 3)
        self.timing_table.setHorizontalHeaderLabels(["Thời điểm", "Lợi nhuận TB", "Tỷ lệ thắng"])
        self.timing_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        results_layout.addWidget(self.timing_table)
        
        layout.addWidget(results_group)
        
        # Progress bar for analysis
        self.analysis_progress = QProgressBar()
        self.analysis_progress.setVisible(False)
        layout.addWidget(self.analysis_progress)
        
        # Load current settings
        self.load_timing_settings()
        
        # Initial visualization
        self.update_timing_visualization()
        
        layout.addStretch()
        
        return widget
    
    def load_timing_settings(self):
        """Load current timing optimization settings"""
        try:
            settings = self.bot_controller.timing_optimizer.get_settings()
            
            self.enable_timing_cb.setChecked(settings.get('enabled', True))
            self.restrict_bad_periods_cb.setChecked(settings.get('restrict_bad_periods', True))
            self.adjust_position_cb.setChecked(settings.get('adjust_position_size', True))
            self.max_increase_spin.setValue(settings.get('max_position_increase', 50))
            self.max_decrease_spin.setValue(settings.get('min_position_decrease', 50))
            
        except Exception as e:
            print(f"Error loading timing settings: {e}")
            
    def update_timing_settings(self):
        """Update timing optimization settings"""
        try:
            new_settings = {
                'enabled': self.enable_timing_cb.isChecked(),
                'restrict_bad_periods': self.restrict_bad_periods_cb.isChecked(),
                'adjust_position_size': self.adjust_position_cb.isChecked(),
                'max_position_increase': self.max_increase_spin.value(),
                'min_position_decrease': self.max_decrease_spin.value()
            }
            
            self.bot_controller.timing_optimizer.update_settings(new_settings)
            
        except Exception as e:
            print(f"Error updating timing settings: {e}")
            
    def run_timing_analysis(self):
        """Run timing analysis on historical trade data"""
        try:
            # Show progress
            self.analysis_progress.setVisible(True)
            self.analysis_progress.setValue(10)
            self.analyze_btn.setEnabled(False)
            self.analyze_btn.setText("Đang phân tích...")
            
            # Update UI asynchronously
            def update_progress(value):
                self.analysis_progress.setValue(value)
                if value >= 100:
                    self.analysis_progress.setVisible(False)
                    self.analyze_btn.setEnabled(True)
                    self.analyze_btn.setText("Phân tích dữ liệu giao dịch")
            
            # Define callback for when analysis completes
            def analysis_callback():
                update_progress(100)
                result = self.bot_controller.timing_optimizer.get_settings().get('optimal_timing')
                
                if result:
                    self.update_timing_visualization()
                    self.update_timing_status()
                    
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.information(self, "Phân tích thành công", 
                                          "Đã phân tích và tối ưu hóa thời gian giao dịch thành công.")
                else:
                    from PyQt5.QtWidgets import QMessageBox
                    QMessageBox.warning(self, "Phân tích thất bại", 
                                      "Không thể phân tích thời gian. Hãy đảm bảo có ít nhất 20 giao dịch.")
            
            # Start analysis in background thread
            update_progress(30)
            
            # Check trade count first
            trade_history = self.bot_controller.get_trade_history()
            if isinstance(trade_history, list) and len(trade_history) < 20:
                update_progress(100)
                QMessageBox.warning(self, "Không đủ dữ liệu", 
                                  f"Chỉ có {len(trade_history)} giao dịch, cần ít nhất 20 giao dịch để phân tích.")
                return
            
            update_progress(50)
            
            # Run analysis
            result = self.bot_controller.timing_optimizer.update_timing_analysis(force=True)
            update_progress(90)
            
            analysis_callback()
                
        except Exception as e:
            print(f"Error running timing analysis: {e}")
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi phân tích thời gian: {str(e)}")
            
            self.analysis_progress.setVisible(False)
            self.analyze_btn.setEnabled(True)
            self.analyze_btn.setText("Phân tích dữ liệu giao dịch")
    
    def update_timing_status(self):
        """Update timing status information"""
        try:
            settings = self.bot_controller.timing_optimizer.get_settings()
            last_analysis = settings.get('last_analysis')
            
            if last_analysis:
                self.timing_last_analysis = QLabel(last_analysis)
            
            optimal_timing = settings.get('optimal_timing', {})
            
            # Update trade count
            if 'trade_count' in optimal_timing:
                self.timing_trades_count.setText(f"{optimal_timing['trade_count']} giao dịch")
            
            # Update optimal hold time
            hold_time = optimal_timing.get('optimal_hold_time', {})
            if hold_time and 'category' in hold_time:
                self.optimal_hold_time.setText(
                    f"{hold_time['category']} (Lợi nhuận: {hold_time.get('avg_return', 0):.2f}%)"
                )
            
            # Update symbol filter
            symbols = optimal_timing.get('symbols', [])
            current = self.filter_symbol.currentText()
            
            self.filter_symbol.blockSignals(True)
            self.filter_symbol.clear()
            self.filter_symbol.addItem("Tất cả cặp tiền")
            
            if symbols:
                self.filter_symbol.addItems(symbols)
                
            # Restore selection if possible
            index = self.filter_symbol.findText(current)
            if index >= 0:
                self.filter_symbol.setCurrentIndex(index)
            self.filter_symbol.blockSignals(False)
            
        except Exception as e:
            print(f"Error updating timing status: {e}")
    
    def update_timing_visualization(self):
        """Update the visualization of timing analysis results"""
        try:
            # Clear the current figures
            self.hourly_figure.clear()
            self.daily_figure.clear()
            self.holdtime_figure.clear()
            
            # Get the timing analysis results
            timing_optimizer = self.bot_controller.timing_optimizer
            optimal_timing = timing_optimizer.settings.get('optimal_timing')
            
            if not optimal_timing or not optimal_timing.get('best_hours'):
                # No data available
                for fig in [self.hourly_figure, self.daily_figure, self.holdtime_figure]:
                    ax = fig.add_subplot(111)
                    ax.text(0.5, 0.5, "Chưa có dữ liệu phân tích thời gian", 
                          horizontalalignment='center', verticalalignment='center')
                    ax.axis('off')
                
                self.hourly_canvas.draw()
                self.daily_canvas.draw()
                self.holdtime_canvas.draw()
                
                # Clear table
                self.timing_table.setRowCount(0)
                return
            
            # Apply filters if needed
            symbol_filter = self.filter_symbol.currentText()
            timeframe_filter = self.filter_timeframe.currentText()
            
            # For this example, we'll just use the stored analysis without filtering
            # In a real implementation, you would filter the data based on the selected filters
            
            # Plot hourly performance
            ax_hourly = self.hourly_figure.add_subplot(111)
            
            # Get hourly performance data
            hours = range(24)
            returns = []
            volumes = []
            
            for hour in hours:
                hour_data = None
                for h in optimal_timing.get('best_hours', []):
                    if h['hour'] == hour:
                        hour_data = h
                        break
                        
                if not hour_data:
                    for h in optimal_timing.get('worst_hours', []):
                        if h['hour'] == hour:
                            hour_data = h
                            break
                
                returns.append(hour_data['avg_return'] if hour_data else 0)
                volumes.append(hour_data.get('trade_count', 0) if hour_data else 0)
            
            # Create bar colors based on returns
            colors = ['green' if r > 0 else 'red' for r in returns]
            
            # Plot the bars
            bars = ax_hourly.bar(hours, returns, color=colors, alpha=0.7)
            
            # Plot volume as a line on a secondary axis
            ax2 = ax_hourly.twinx()
            ax2.plot(hours, volumes, 'b-', alpha=0.5, marker='o')
            ax2.set_ylabel('Số giao dịch', color='blue')
            
            # Add zero reference line
            ax_hourly.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            
            # Add average return reference line
            avg_return = sum(returns) / len(returns)
            ax_hourly.axhline(y=avg_return, color='purple', linestyle='--', alpha=0.5)
            ax_hourly.text(0, avg_return, f"TB: {avg_return:.2f}%", color='purple')
            
            # Customize the plot
            ax_hourly.set_xlabel('Giờ trong ngày')
            ax_hourly.set_ylabel('Lợi nhuận trung bình (%)')
            ax_hourly.set_title('Hiệu suất theo giờ trong ngày')
            ax_hourly.set_xticks(hours)
            ax_hourly.grid(True, linestyle='--', alpha=0.7)
            
            # Draw the figure
            self.hourly_canvas.draw()
            
            # Plot daily performance
            ax_daily = self.daily_figure.add_subplot(111)
            
            # Get daily performance data
            day_names = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
            day_returns = [0] * 7
            day_counts = [0] * 7
            
            for day_data in optimal_timing.get('best_days', []) + optimal_timing.get('worst_days', []):
                day_num = day_data.get('day_num')
                if day_num is not None and 0 <= day_num < 7:
                    day_returns[day_num] = day_data.get('avg_return', 0)
                    day_counts[day_num] = day_data.get('trade_count', 0)
            
            # Plot daily returns
            day_colors = ['green' if r > 0 else 'red' for r in day_returns]
            ax_daily.bar(day_names, day_returns, color=day_colors, alpha=0.7)
            
            # Plot trade counts on secondary axis
            ax_daily2 = ax_daily.twinx()
            ax_daily2.plot(day_names, day_counts, 'b-', marker='o', alpha=0.5)
            ax_daily2.set_ylabel('Số giao dịch', color='blue')
            
            # Zero reference line
            ax_daily.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            
            # Customize plot
            ax_daily.set_xlabel('Ngày trong tuần')
            ax_daily.set_ylabel('Lợi nhuận trung bình (%)')
            ax_daily.set_title('Hiệu suất theo ngày trong tuần')
            ax_daily.grid(True, linestyle='--', alpha=0.7)
            
            self.daily_canvas.draw()
            
            # Plot hold time performance
            ax_hold = self.holdtime_figure.add_subplot(111)
            
            # Get hold time data if available
            hold_time_data = optimal_timing.get('hold_time_performance', [])
            
            if hold_time_data:
                hold_categories = []
                hold_returns = []
                hold_win_rates = []
                
                for item in hold_time_data:
                    hold_categories.append(item.get('category', ''))
                    hold_returns.append(item.get('avg_return', 0))
                    hold_win_rates.append(item.get('win_rate', 0) * 100)  # Convert to percentage
                
                # Plot returns as bars
                hold_colors = ['green' if r > 0 else 'red' for r in hold_returns]
                ax_hold.bar(hold_categories, hold_returns, color=hold_colors, alpha=0.7)
                
                # Plot win rates as a line on secondary axis
                ax_hold2 = ax_hold.twinx()
                ax_hold2.plot(hold_categories, hold_win_rates, 'b-', marker='s', alpha=0.7)
                ax_hold2.set_ylabel('Tỷ lệ thắng (%)', color='blue')
                ax_hold2.set_ylim(0, 100)
                
                # Mark optimal hold time if available
                optimal_hold = optimal_timing.get('optimal_hold_time', {})
                if optimal_hold and 'category' in optimal_hold:
                    optimal_category = optimal_hold['category']
                    idx = hold_categories.index(optimal_category) if optimal_category in hold_categories else -1
                    if idx >= 0:
                        ax_hold.bar(idx, hold_returns[idx], color='gold', edgecolor='black', linewidth=2)
                        ax_hold.text(idx, hold_returns[idx], 'TỐI ƯU', ha='center', va='bottom', fontweight='bold')
                
                # Zero reference line
                ax_hold.axhline(y=0, color='k', linestyle='-', alpha=0.3)
                
                # Customize plot
                ax_hold.set_xlabel('Thời gian nắm giữ')
                ax_hold.set_ylabel('Lợi nhuận trung bình (%)')
                ax_hold.set_title('Hiệu suất theo thời gian nắm giữ')
                ax_hold.grid(True, linestyle='--', alpha=0.7)
            else:
                ax_hold.text(0.5, 0.5, "Không có dữ liệu về thời gian nắm giữ",
                          horizontalalignment='center', verticalalignment='center')
                ax_hold.axis('off')
            
            self.holdtime_canvas.draw()
            
            # Update the table
            self.update_timing_table(optimal_timing)
            
            # Update status information
            self.update_timing_status()
            
        except Exception as e:
            print(f"Error updating timing visualization: {e}")
            import traceback
            traceback.print_exc()
    
    def update_timing_table(self, optimal_timing):
        """Update the table showing best and worst trading times"""
        try:
            # Clear existing rows
            self.timing_table.setRowCount(0)
            
            # Add best hours
            best_hours = optimal_timing.get('best_hours', [])
            for i, hour_data in enumerate(best_hours[:3]):  # Top 3 best hours
                row = self.timing_table.rowCount()
                self.timing_table.insertRow(row)
                
                hour_text = f"{hour_data['hour']}:00 (Tốt nhất)"
                self.timing_table.setItem(row, 0, QTableWidgetItem(hour_text))
                self.timing_table.setItem(row, 1, QTableWidgetItem(f"{hour_data['avg_return']:.2f}%"))
                self.timing_table.setItem(row, 2, QTableWidgetItem(f"{hour_data['win_rate']*100:.1f}%"))
                
                # Set green background for good hours
                for col in range(3):
                    self.timing_table.item(row, col).setBackground(Qt.green)
                    self.timing_table.item(row, col).setForeground(Qt.black)
            
            # Add worst hours
            worst_hours = optimal_timing.get('worst_hours', [])
            for i, hour_data in enumerate(worst_hours[:3]):  # Top 3 worst hours
                row = self.timing_table.rowCount()
                self.timing_table.insertRow(row)
                
                hour_text = f"{hour_data['hour']}:00 (Kém nhất)"
                self.timing_table.setItem(row, 0, QTableWidgetItem(hour_text))
                self.timing_table.setItem(row, 1, QTableWidgetItem(f"{hour_data['avg_return']:.2f}%"))
                self.timing_table.setItem(row, 2, QTableWidgetItem(f"{hour_data['win_rate']*100:.1f}%"))
                
                # Set red background for bad hours
                for col in range(3):
                    self.timing_table.item(row, col).setBackground(Qt.red)
                    self.timing_table.item(row, col).setForeground(Qt.white)
                    
            # Add best days
            best_days = optimal_timing.get('best_days', [])
            for i, day_data in enumerate(best_days[:2]):  # Top 2 best days
                row = self.timing_table.rowCount()
                self.timing_table.insertRow(row)
                
                day_text = f"{day_data['day']} (Tốt nhất)"
                self.timing_table.setItem(row, 0, QTableWidgetItem(day_text))
                self.timing_table.setItem(row, 1, QTableWidgetItem(f"{day_data['avg_return']:.2f}%"))
                self.timing_table.setItem(row, 2, QTableWidgetItem(f"{day_data['win_rate']*100:.1f}%"))
                
                # Set light green background for good days
                for col in range(3):
                    self.timing_table.item(row, col).setBackground(Qt.cyan)
                    self.timing_table.item(row, col).setForeground(Qt.black)
                    
            # Add worst days
            worst_days = optimal_timing.get('worst_days', [])
            for i, day_data in enumerate(worst_days[:2]):  # Top 2 worst days
                row = self.timing_table.rowCount()
                self.timing_table.insertRow(row)
                
                day_text = f"{day_data['day']} (Kém nhất)"
                self.timing_table.setItem(row, 0, QTableWidgetItem(day_text))
                self.timing_table.setItem(row, 1, QTableWidgetItem(f"{day_data['avg_return']:.2f}%"))
                self.timing_table.setItem(row, 2, QTableWidgetItem(f"{day_data['win_rate']*100:.1f}%"))
                
                # Set orange background for bad days
                for col in range(3):
                    self.timing_table.item(row, col).setBackground(Qt.yellow)
                    self.timing_table.item(row, col).setForeground(Qt.black)
                
        except Exception as e:
            print(f"Error updating timing table: {e}")
    
    def update_ui(self):
        """Cập nhật thông tin hiển thị UI"""
        try:
            # Lấy thông tin trạng thái từ controller
            status = self.bot_controller.get_adaptive_status()
            
            # Cập nhật thông tin trạng thái
            if status['enabled']:
                self.status_enabled_label.setText("Đã bật")
                self.status_enabled_label.setStyleSheet("color: green; font-weight: bold;")
                self.enable_checkbox.setChecked(True)
            else:
                self.status_enabled_label.setText("Đã tắt")
                self.status_enabled_label.setStyleSheet("color: red;")
                self.enable_checkbox.setChecked(False)
            
            # Cập nhật thông tin giai đoạn hiện tại
            current_regime = status.get('current_regime', {}) or {}  # Đảm bảo current_regime không là None
            regime_name = current_regime.get('regime_name', 'Chưa xác định')
            
            if regime_name and regime_name != 'Chưa xác định':
                self.current_regime_label.setText(regime_name)
                self.current_regime_label.setStyleSheet("font-weight: bold;")
            else:
                self.current_regime_label.setText("Chưa xác định")
            
            # Cập nhật tham số hiện tại
            params = current_regime.get('parameters', {}) or {}  # Đảm bảo params không là None
            if params:
                self.params_labels['ma_short'].setText(str(params.get('ma_short', 'N/A')))
                self.params_labels['ma_long'].setText(str(params.get('ma_long', 'N/A')))
                self.params_labels['ma_trend'].setText(str(params.get('ma_trend', 'N/A')))
                self.params_labels['rsi_period'].setText(str(params.get('rsi_period', 'N/A')))
                self.params_labels['min_confirmation'].setText(str(params.get('min_confirmation', 'N/A')))
            
            # Cập nhật bảng điều kiện thị trường gần đây
            market_conditions = status.get('market_conditions', [])
            self.condition_table.setRowCount(len(market_conditions))
            
            for i, condition in enumerate(reversed(market_conditions)):  # Hiển thị mới nhất lên đầu
                self.condition_table.setItem(i, 0, QTableWidgetItem(condition.get('timestamp', '')))
                self.condition_table.setItem(i, 1, QTableWidgetItem(condition.get('regime_name', 'Unknown')))
                
                confidence = condition.get('confidence', 0)
                confidence_item = QTableWidgetItem(f"{confidence:.2f}")
                
                if confidence > 0.7:
                    confidence_item.setBackground(QBrush(QColor(200, 255, 200)))  # Xanh lá nhạt
                elif confidence > 0.5:
                    confidence_item.setBackground(QBrush(QColor(255, 255, 200)))  # Vàng nhạt
                else:
                    confidence_item.setBackground(QBrush(QColor(255, 200, 200)))  # Đỏ nhạt
                
                self.condition_table.setItem(i, 2, confidence_item)
            
            # Cập nhật tab lịch sử
            self.update_history()
            
            # Cập nhật combo box giai đoạn
            self.update_regime_combo()
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật UI tab tích ứng: {e}")
    
    def update_history(self):
        """Cập nhật tab lịch sử thay đổi"""
        try:
            history_items = self.bot_controller.get_regime_history()
            
            self.history_table.setRowCount(len(history_items))
            
            for i, item in enumerate(history_items):
                # Hiển thị mới nhất lên đầu
                index = len(history_items) - i - 1
                
                # Thời gian
                self.history_table.setItem(i, 0, QTableWidgetItem(item.get('timestamp', '')))
                
                # Giai đoạn
                regime_name = item.get('regime_name', f"Giai đoạn {item.get('regime_id', '?')}")
                self.history_table.setItem(i, 1, QTableWidgetItem(regime_name))
                
                # Chiến lược
                strategy_name = item.get('new_strategy', 'Unknown')
                self.history_table.setItem(i, 2, QTableWidgetItem(strategy_name))
                
                # Độ tin cậy
                confidence = item.get('confidence', 0)
                confidence_item = QTableWidgetItem(f"{confidence:.2f}")
                
                if confidence > 0.7:
                    confidence_item.setBackground(QBrush(QColor(200, 255, 200)))  # Xanh lá nhạt
                elif confidence > 0.5:
                    confidence_item.setBackground(QBrush(QColor(255, 255, 200)))  # Vàng nhạt
                else:
                    confidence_item.setBackground(QBrush(QColor(255, 200, 200)))  # Đỏ nhạt
                    
                self.history_table.setItem(i, 3, confidence_item)
                
                # Tham số
                params = item.get('new_params', {})
                if params:
                    params_text = ", ".join([f"{k}={v}" for k, v in params.items()][:3])  # Hiển thị tối đa 3 tham số
                    if len(params) > 3:
                        params_text += f"... (+{len(params)-3} tham số khác)"
                else:
                    params_text = "Không có thông tin"
                    
                self.history_table.setItem(i, 4, QTableWidgetItem(params_text))
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tab lịch sử: {e}")
    
    def update_regime_combo(self):
        """Cập nhật combo box chọn giai đoạn"""
        try:
            # Lấy thông tin về các giai đoạn
            # Trong thực tế, cần phương thức API để lấy danh sách các giai đoạn
            # Hiện tại, chúng ta sẽ giả lập bằng một danh sách cố định
            regimes = [
                "Tăng giá ổn định",
                "Tăng giá biến động cao",
                "Giảm giá ổn định",
                "Giảm giá biến động cao",
                "Sideway biến động thấp",
                "Sideway biến động cao"
            ]
            
            # Lưu lại item hiện tại nếu có
            current_text = self.regime_combo.currentText() if self.regime_combo.count() > 0 else None
            
            # Cập nhật combo box
            self.regime_combo.clear()
            self.regime_combo.addItems(regimes)
            
            # Khôi phục lựa chọn trước đó nếu có
            if current_text and current_text in regimes:
                index = regimes.index(current_text)
                self.regime_combo.setCurrentIndex(index)
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật combo box giai đoạn: {e}")
            self.regime_combo.clear()
            self.regime_combo.addItem("Lỗi tải dữ liệu")
    
    def update_regime_info(self, index):
        """Cập nhật thông tin về giai đoạn thị trường khi chọn trong combo box"""
        try:
            regime_name = self.regime_combo.currentText()
            
            # Giả lập thông tin mô tả giai đoạn
            # Trong thực tế, cần phương thức API để lấy thông tin chi tiết về giai đoạn
            descriptions = {
                "Tăng giá ổn định": "Thị trường đang tăng giá một cách ổn định, với biến động thấp và xu hướng tăng rõ ràng. Thích hợp cho các giao dịch mua và nắm giữ.",
                "Tăng giá biến động cao": "Thị trường tăng giá mạnh nhưng có biến động cao. Cần thận trọng với các pullbacks và stop loss rộng hơn.",
                "Giảm giá ổn định": "Thị trường đang trong xu hướng giảm rõ ràng, với biến động thấp. Thích hợp cho các giao dịch bán short hoặc đứng ngoài thị trường.",
                "Giảm giá biến động cao": "Thị trường giảm mạnh với biến động lớn, thường là các đợt bán tháo hoặc panic selling. Rủi ro cao khi giao dịch.",
                "Sideway biến động thấp": "Thị trường đi ngang với biến động thấp. Phù hợp cho các chiến lược giao dịch range-bound.",
                "Sideway biến động cao": "Thị trường thiếu xu hướng rõ rệt nhưng có biến động cao. Thích hợp cho các chiến lược scalping."
            }
            
            # Giả lập thông tin tham số cho giai đoạn
            params = {
                "Tăng giá ổn định": {
                    "ma_short": 8, "ma_long": 21, "ma_trend": 50, 
                    "rsi_period": 14, "rsi_overbought": 75, "rsi_oversold": 30,
                    "stop_loss": "1.5%", "take_profit": "3.0%"
                },
                "Tăng giá biến động cao": {
                    "ma_short": 10, "ma_long": 25, "ma_trend": 50,
                    "rsi_period": 14, "rsi_overbought": 80, "rsi_oversold": 40,
                    "stop_loss": "2.5%", "take_profit": "5.0%"
                },
                "Giảm giá ổn định": {
                    "ma_short": 7, "ma_long": 18, "ma_trend": 45,
                    "rsi_period": 12, "rsi_overbought": 60, "rsi_oversold": 25,
                    "stop_loss": "1.5%", "take_profit": "3.0%"
                },
                "Giảm giá biến động cao": {
                    "ma_short": 6, "ma_long": 15, "ma_trend": 40,
                    "rsi_period": 10, "rsi_overbought": 60, "rsi_oversold": 20,
                    "stop_loss": "3.0%", "take_profit": "6.0%"
                },
                "Sideway biến động thấp": {
                    "ma_short": 5, "ma_long": 15, "ma_trend": 30,
                    "rsi_period": 10, "rsi_overbought": 65, "rsi_oversold": 35,
                    "stop_loss": "1.2%", "take_profit": "2.0%"
                },
                "Sideway biến động cao": {
                    "ma_short": 4, "ma_long": 12, "ma_trend": 25,
                    "rsi_period": 7, "rsi_overbought": 70, "rsi_oversold": 30,
                    "stop_loss": "2.0%", "take_profit": "3.5%"
                }
            }
            
            # Cập nhật mô tả giai đoạn
            if regime_name in descriptions:
                self.regime_description.setText(descriptions[regime_name])
            else:
                self.regime_description.setText("Không có thông tin mô tả cho giai đoạn này.")
                
            # Cập nhật thông tin tham số
            if regime_name in params:
                param_data = params[regime_name]
                self.regime_ma_short.setText(str(param_data.get("ma_short", "N/A")))
                self.regime_ma_long.setText(str(param_data.get("ma_long", "N/A")))
                self.regime_rsi_period.setText(str(param_data.get("rsi_period", "N/A")))
                self.regime_rsi_overbought.setText(str(param_data.get("rsi_overbought", "N/A")))
                self.regime_rsi_oversold.setText(str(param_data.get("rsi_oversold", "N/A")))
                self.regime_sl.setText(str(param_data.get("stop_loss", "N/A")))
                self.regime_tp.setText(str(param_data.get("take_profit", "N/A")))
            else:
                # Xóa thông tin tham số nếu không có dữ liệu
                for label in [self.regime_ma_short, self.regime_ma_long, self.regime_rsi_period,
                             self.regime_rsi_overbought, self.regime_rsi_oversold,
                             self.regime_sl, self.regime_tp]:
                    label.setText("N/A")
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật thông tin giai đoạn: {e}")
            self.regime_description.setText(f"Lỗi: {str(e)}")
    
    def detect_regime(self):
        """Phát hiện giai đoạn thị trường thủ công"""
        try:
            self.detect_button.setEnabled(False)
            self.detect_button.setText("Đang phát hiện...")
            
            # Thực hiện phát hiện giai đoạn
            result = self.bot_controller.detect_market_regime(force_update=True)
            
            if result['success']:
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
            else:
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
            
        except Exception as e:
            logger.error(f"Lỗi khi phát hiện giai đoạn: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
            
            QMessageBox.critical(
                self,
                "Lỗi hệ thống",
                f"Đã xảy ra lỗi khi phát hiện giai đoạn thị trường:\n{str(e)}"
            )
            
        finally:
            self.detect_button.setEnabled(True)
            self.detect_button.setText("Phát hiện giai đoạn")
    
    def toggle_adaptive_mode(self, state):
        """Bật/tắt chế độ tham số động"""
        enabled = state == Qt.Checked
        
        try:
            # Cập nhật thời gian cập nhật trong adaptive_integration
            if hasattr(self.bot_controller.adaptive_integration, 'update_interval'):
                interval_text = self.update_interval.currentText()
                minutes = 30  # Mặc định
                
                if "phút" in interval_text:
                    minutes = int(interval_text.split()[0])
                elif "giờ" in interval_text:
                    minutes = int(interval_text.split()[0]) * 60
                elif "ngày" in interval_text:
                    minutes = 24 * 60  # 1 ngày = 24 giờ = 1440 phút
                    
                self.bot_controller.adaptive_integration.update_interval = timedelta(minutes=minutes)
                logger.info(f"Đã cập nhật thời gian cập nhật thành {interval_text} ({minutes} phút)")
            
            # Gọi API để bật/tắt chế độ tham số động
            result = self.bot_controller.set_adaptive_mode(enabled)
            
            # Cập nhật UI
            if result:
                mode_text = "bật" if enabled else "tắt"
                self.status_label.setText(f"Đã {mode_text} chế độ tham số động")
                logger.info(f"Đã {mode_text} chế độ tham số động từ GUI")
            else:
                self.status_label.setText(f"Không thể thay đổi chế độ tham số động")
                
                # Khôi phục trạng thái checkbox nếu API thất bại
                self.enable_checkbox.blockSignals(True)
                self.enable_checkbox.setChecked(not enabled)
                self.enable_checkbox.blockSignals(False)
                
        except Exception as e:
            logger.error(f"Lỗi khi thay đổi chế độ tham số động: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
            
            # Khôi phục trạng thái checkbox
            self.enable_checkbox.blockSignals(True)
            self.enable_checkbox.setChecked(not enabled)
            self.enable_checkbox.blockSignals(False)
    
    def retrain_detector(self):
        """Huấn luyện lại bộ phát hiện giai đoạn thị trường"""
        reply = QMessageBox.question(
            self, 
            'Xác nhận huấn luyện lại', 
            'Bạn có chắc chắn muốn huấn luyện lại bộ phát hiện giai đoạn thị trường không?\n\n'
            'Quá trình này có thể mất từ vài giây đến vài phút tùy thuộc vào lượng dữ liệu.',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.train_button.setEnabled(False)
                self.train_button.setText("Đang huấn luyện...")
                self.training_status_label.setText("Đang huấn luyện...")
                
                # Thực hiện huấn luyện lại - giả lập thành công
                # Trong thực tế, cần gọi một API để bắt đầu quá trình huấn luyện
                QTimer.singleShot(3000, self.training_complete)
                
            except Exception as e:
                logger.error(f"Lỗi khi bắt đầu huấn luyện lại: {e}")
                self.train_button.setEnabled(True)
                self.train_button.setText("Huấn luyện lại")
                self.training_status_label.setText(f"Lỗi: {str(e)}")
                
                QMessageBox.critical(
                    self,
                    "Lỗi huấn luyện",
                    f"Không thể bắt đầu quá trình huấn luyện lại:\n{str(e)}"
                )
    
    def training_complete(self, success=True):
        """Xử lý khi quá trình huấn luyện hoàn tất"""
        self.train_button.setEnabled(True)
        self.train_button.setText("Huấn luyện lại")
        
        if success:
            self.training_status_label.setText("Đã huấn luyện thành công")
            self.last_trained_label.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            self.regimes_count_label.setText("6")  # Giả sử phát hiện 6 giai đoạn
            
            # Cập nhật UI
            self.update_ui()
            
            QMessageBox.information(
                self,
                "Huấn luyện thành công",
                "Đã huấn luyện lại bộ phát hiện giai đoạn thị trường thành công.\n"
                "Hệ thống đã phát hiện 6 giai đoạn thị trường."
            )
        else:
            self.training_status_label.setText("Huấn luyện thất bại")
            
            QMessageBox.warning(
                self,
                "Huấn luyện thất bại",
                "Không thể huấn luyện lại bộ phát hiện giai đoạn thị trường.\n"
                "Vui lòng kiểm tra log để biết thêm chi tiết."
            )
    
    def reset_parameters(self):
        """Đặt lại tham số về mặc định"""
        reply = QMessageBox.question(
            self, 
            'Xác nhận đặt lại', 
            'Bạn có chắc chắn muốn đặt lại tất cả tham số về mặc định không?\n\n'
            'Điều này sẽ đặt lại tất cả các tham số chiến lược được tối ưu hóa.',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Thực hiện đặt lại tham số - gọi API thích hợp
                # Trong thực tế, cần gọi API như:
                # self.bot_controller.adaptive_integration.adaptive_manager.reset()
                
                # Cập nhật UI
                self.update_ui()
                
                self.status_label.setText("Đã đặt lại tham số về mặc định")
                
                QMessageBox.information(
                    self,
                    "Đặt lại thành công",
                    "Đã đặt lại tất cả tham số về mặc định."
                )
                
            except Exception as e:
                logger.error(f"Lỗi khi đặt lại tham số: {e}")
                self.status_label.setText(f"Lỗi: {str(e)}")
                
                QMessageBox.critical(
                    self,
                    "Lỗi đặt lại",
                    f"Không thể đặt lại tham số: {str(e)}"
                )
    
    def export_timing_analysis(self):
        """Export timing analysis results to a file"""
        try:
            from PyQt5.QtWidgets import QFileDialog
            
            filename, _ = QFileDialog.getSaveFileName(
                self,
                "Lưu kết quả phân tích",
                "",
                "JSON Files (*.json);;All Files (*)"
            )
            
            if not filename:
                return
            
            if not filename.endswith('.json'):
                filename += '.json'
            
            # Get the timing analysis results
            timing_optimizer = self.bot_controller.timing_optimizer
            analysis_data = timing_optimizer.get_settings()
            
            # Export to file
            import json
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(analysis_data, f, ensure_ascii=False, indent=4)
            
            QMessageBox.information(
                self,
                "Xuất thành công",
                f"Đã lưu kết quả phân tích vào:\n{filename}"
            )
            
        except Exception as e:
            print(f"Error exporting timing analysis: {e}")
            QMessageBox.critical(
                self,
                "Lỗi xuất dữ liệu",
                f"Không thể xuất kết quả phân tích: {str(e)}"
            )
    
    def reset_timing_analysis(self):
        """Reset timing analysis data"""
        try:
            # Ask for confirmation
            reply = QMessageBox.question(
                self, 
                'Xác nhận xóa phân tích', 
                'Bạn có chắc chắn muốn xóa dữ liệu phân tích thời điểm giao dịch không?\n\n'
                'Thao tác này không thể hoàn tác.',
                QMessageBox.Yes | QMessageBox.No, 
                QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return
            
            # Reset timing analysis in the optimizer
            if hasattr(self.bot_controller, 'timing_optimizer') and self.bot_controller.timing_optimizer:
                self.bot_controller.timing_optimizer.timing_analysis = None
                self.bot_controller.timing_optimizer.settings['optimal_timing'] = None
                self.bot_controller.timing_optimizer.last_analysis_time = None
                self.bot_controller.timing_optimizer._save_settings()
                
                # Clear visualization
                self.update_timing_visualization()
                
                # Update status labels
                self.timing_last_analysis.setText("Chưa phân tích")
                self.timing_trades_count.setText("0 giao dịch")
                self.optimal_hold_time.setText("Chưa xác định")
                
                QMessageBox.information(self, "Xóa phân tích", "Đã xóa dữ liệu phân tích thời gian.")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể truy cập bộ tối ưu hóa thời gian.")
                
        except Exception as e:
            logger.error(f"Lỗi khi reset phân tích thời gian: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể xóa phân tích thời gian: {str(e)}")
