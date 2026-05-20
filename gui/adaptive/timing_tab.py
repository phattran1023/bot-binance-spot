from PyQt5.QtWidgets import (QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QCheckBox,
                            QPushButton, QSpinBox, QFormLayout, QTableWidget, 
                            QTableWidgetItem, QHeaderView, QMessageBox, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QBrush
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from datetime import datetime
import numpy as np
from utils.logger import logger
from gui.adaptive.base_tab import BaseTab

class TimingTab(BaseTab):
    """Tab tối ưu hóa thời điểm giao dịch"""
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Khu vực trạng thái hiện tại
        self.create_current_status(layout)
        
        # Bật/tắt chức năng tối ưu hóa
        self.create_enable_options(layout)
        
        # Biểu đồ phân tích
        self.create_analysis_chart(layout)
        
        # Bảng kết quả phân tích
        self.create_analysis_results(layout)
        
        # Thêm spacer
        layout.addStretch()
    
    def create_current_status(self, layout):
        """Tạo khu vực hiển thị trạng thái hiện tại"""
        status_frame = QFrame()
        status_frame.setFrameShape(QFrame.StyledPanel)
        status_layout = QHBoxLayout(status_frame)
        
        # Thời điểm hiện tại
        current_time_layout = QVBoxLayout()
        self.current_time_label = QLabel("Thời điểm hiện tại:")
        current_time_layout.addWidget(self.current_time_label)
        
        self.current_time_value = QLabel("--:--")
        self.current_time_value.setStyleSheet("font-size: 16px; font-weight: bold;")
        current_time_layout.addWidget(self.current_time_value)
        status_layout.addLayout(current_time_layout)
        
        # Hệ số điều chỉnh
        factor_layout = QVBoxLayout()
        self.factor_label = QLabel("Hệ số điều chỉnh vị thế:")
        factor_layout.addWidget(self.factor_label)
        
        self.factor_value = QLabel("1.00x")
        self.factor_value.setStyleSheet("font-size: 16px; font-weight: bold;")
        factor_layout.addWidget(self.factor_value)
        status_layout.addLayout(factor_layout)
        
        # Trạng thái giao dịch
        trade_status_layout = QVBoxLayout()
        self.trade_status_label = QLabel("Trạng thái giao dịch:")
        trade_status_layout.addWidget(self.trade_status_label)
        
        self.trade_status_value = QLabel("Cho phép")
        self.trade_status_value.setStyleSheet("font-size: 16px; font-weight: bold; color: green;")
        trade_status_layout.addWidget(self.trade_status_value)
        status_layout.addLayout(trade_status_layout)
        
        # Thông tin chi tiết hệ số
        self.factor_detail_label = QLabel("")
        self.factor_detail_label.setStyleSheet("font-style: italic; color: #666;")
        status_layout.addWidget(self.factor_detail_label, stretch=1)
        
        # Nút làm mới
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.clicked.connect(self.update_current_status)
        status_layout.addWidget(self.refresh_button)
        
        layout.addWidget(status_frame)

    def create_enable_options(self, layout):
        """Tạo các tùy chọn bật/tắt"""
        timing_group = QGroupBox("Tối ưu hóa thời điểm giao dịch")
        timing_layout = QVBoxLayout(timing_group)
        
        # Enable checkbox
        self.enable_timing_cb = QCheckBox("Bật tối ưu hóa thời điểm giao dịch")
        self.enable_timing_cb.setChecked(True)
        self.enable_timing_cb.toggled.connect(self.update_timing_settings)
        timing_layout.addWidget(self.enable_timing_cb)
        
        # Options
        self.create_timing_options(timing_layout)
        
        # Position size adjustment
        self.create_position_size_settings(timing_layout)
        
        # Analysis controls
        self.create_analysis_controls(timing_layout)
        
        layout.addWidget(timing_group)
    
    def create_timing_options(self, layout):
        """Tạo các tùy chọn tối ưu hóa thời gian"""
        options_layout = QHBoxLayout()
        
        self.restrict_bad_periods_cb = QCheckBox("Hạn chế giao dịch vào thời điểm kém hiệu quả")
        self.restrict_bad_periods_cb.setChecked(True)
        self.restrict_bad_periods_cb.toggled.connect(self.update_timing_settings)
        options_layout.addWidget(self.restrict_bad_periods_cb)
        
        self.adjust_position_cb = QCheckBox("Điều chỉnh kích thước vị thế theo thời điểm")
        self.adjust_position_cb.setChecked(True)
        self.adjust_position_cb.toggled.connect(self.update_timing_settings)
        options_layout.addWidget(self.adjust_position_cb)
        
        layout.addLayout(options_layout)
    
    def create_position_size_settings(self, layout):
        """Tạo cài đặt điều chỉnh kích thước vị thế"""
        adjustment_layout = QHBoxLayout()
        
        adjustment_layout.addWidget(QLabel("Tăng tối đa:"))
        self.max_increase_spin = QSpinBox()
        self.max_increase_spin.setRange(0, 100)
        self.max_increase_spin.setValue(50)
        self.max_increase_spin.setSuffix("%")
        self.max_increase_spin.valueChanged.connect(self.update_timing_settings)
        adjustment_layout.addWidget(self.max_increase_spin)
        
        adjustment_layout.addWidget(QLabel("Giảm tối đa:"))
        self.max_decrease_spin = QSpinBox()
        self.max_decrease_spin.setRange(0, 90)
        self.max_decrease_spin.setValue(50)
        self.max_decrease_spin.setSuffix("%")
        self.max_decrease_spin.valueChanged.connect(self.update_timing_settings)
        adjustment_layout.addWidget(self.max_decrease_spin)
        
        adjustment_layout.addStretch()
        layout.addLayout(adjustment_layout)
    
    def create_analysis_controls(self, layout):
        """Tạo các điều khiển phân tích"""
        analysis_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("Phân tích dữ liệu giao dịch")
        self.analyze_btn.clicked.connect(self.run_timing_analysis)
        analysis_layout.addWidget(self.analyze_btn)
        
        self.reset_analysis_btn = QPushButton("Xóa phân tích")
        self.reset_analysis_btn.clicked.connect(self.reset_timing_analysis)
        analysis_layout.addWidget(self.reset_analysis_btn)
        
        analysis_layout.addStretch()
        layout.addLayout(analysis_layout)
    
    def create_analysis_chart(self, layout):
        """Tạo biểu đồ phân tích"""
        results_group = QGroupBox("Kết quả phân tích thời gian")
        results_layout = QVBoxLayout(results_group)
        
        # Add graph for visualizing hourly performance
        self.figure = plt.figure(figsize=(5, 4))
        self.canvas = FigureCanvas(self.figure)
        results_layout.addWidget(self.canvas)
        
        layout.addWidget(results_group)
    
    def create_analysis_results(self, layout):
        """Tạo bảng kết quả phân tích"""
        results_group = QGroupBox("Kết quả phân tích thời gian")
        results_layout = QVBoxLayout(results_group)
        
        # Add table for showing best/worst times
        self.timing_table = QTableWidget(0, 3)
        self.timing_table.setHorizontalHeaderLabels(["Thời điểm", "Lợi nhuận TB", "Tỷ lệ thắng"])
        self.timing_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        results_layout.addWidget(self.timing_table)
        
        layout.addWidget(results_group)
    
    def update_tab(self, data=None):
        """Cập nhật toàn bộ tab"""
        self.update_current_status()
        self.update_settings()
        self.update_chart()
        self.update_results()

    def update_current_status(self):
        """Cập nhật thông tin trạng thái hiện tại"""
        try:
            # Lấy thời gian hiện tại
            current_time = datetime.now()
            self.current_time_value.setText(current_time.strftime("%H:%M"))
            
            # Các ngày trong tuần (Tiếng Việt)
            days = ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"]
            day = days[current_time.weekday()]
            
            # Lấy thông tin có nên giao dịch không
            should_trade, reason = self.bot_controller.timing_optimizer.should_trade_now()
            
            if should_trade:
                self.trade_status_value.setText("Cho phép")
                self.trade_status_value.setStyleSheet("font-size: 16px; font-weight: bold; color: green;")
            else:
                self.trade_status_value.setText("Hạn chế")
                self.trade_status_value.setStyleSheet("font-size: 16px; font-weight: bold; color: red;")
                
            # Lấy hệ số điều chỉnh vị thế
            factor = self.bot_controller.timing_optimizer.get_position_size_factor()
            self.factor_value.setText(f"{factor:.2f}x")
            
            # Thêm mã hiển thị chi tiết về hệ số giờ và ngày
            now = datetime.now()
            current_hour = now.hour
            current_day_of_week = now.weekday()
            
            # Các ngày trong tuần (Tiếng Việt)
            days = ["Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Chủ nhật"]
            day_name = days[current_day_of_week]
            
            # Thêm chi tiết giờ và ngày vào factor_detail_label
            optimal_timing = self.bot_controller.timing_optimizer.settings.get('optimal_timing')
            
            if optimal_timing:
                hour_info = "Không tìm thấy thông tin giờ"
                day_info = "Không tìm thấy thông tin ngày"
                
                for h in optimal_timing.get('best_hours', []):
                    if h['hour'] == current_hour:
                        hour_info = f"Giờ {current_hour}:00 (tốt nhất): {h['avg_return']:.2f}%, Win rate: {h['win_rate']*100:.1f}%"
                        break
                        
                for h in optimal_timing.get('worst_hours', []):
                    if h['hour'] == current_hour:
                        hour_info = f"Giờ {current_hour}:00 (kém nhất): {h['avg_return']:.2f}%, Win rate: {h['win_rate']*100:.1f}%"
                        break
                        
                for d in optimal_timing.get('best_days', []):
                    if d['day_num'] == current_day_of_week:
                        day_info = f"{day_name} (tốt nhất): {d['avg_return']:.2f}%, Win rate: {d['win_rate']*100:.1f}%"
                        break
                        
                for d in optimal_timing.get('worst_days', []):
                    if d['day_num'] == current_day_of_week:
                        day_info = f"{day_name} (kém nhất): {d['avg_return']:.2f}%, Win rate: {d['win_rate']*100:.1f}%"
                        break
                
                detail_text = f"{day_info} | {hour_info} | Hệ số: {factor:.2f}x"
                self.factor_detail_label.setText(detail_text)
            
            # Thêm màu sắc dựa trên hệ số
            if factor > 1.1:
                self.factor_value.setStyleSheet("font-size: 16px; font-weight: bold; color: green;")
            elif factor < 0.9:
                self.factor_value.setStyleSheet("font-size: 16px; font-weight: bold; color: red;")
            else:
                self.factor_value.setStyleSheet("font-size: 16px; font-weight: bold; color: black;")
                
            # Thông tin chi tiết
            self.factor_detail_label.setText(f"Thời điểm: {current_time.strftime('%H:%M')} {day}")
            
            # Ví dụ hiển thị kích thước vị thế
            base_size = self.bot_controller.position_controller.calculate_position_size(
                self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT'),
                self.bot_controller.settings_controller.get_risk_settings().get('risk_percent', 1.0)
            )
            
            adjusted_size = base_size * factor
            
            if base_size > 0:
                self.factor_detail_label.setText(
                    f"{day}, {current_time.strftime('%H:%M')} - Điều chỉnh vị thế: {base_size:.6f} → {adjusted_size:.6f}"
                )
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật trạng thái hiện tại: {e}")
            self.factor_detail_label.setText(f"Lỗi: {str(e)}")
    
    def update_settings(self):
        """Cập nhật trạng thái các tùy chọn cài đặt"""
        self.load_timing_settings()
        self.update_timing_visualization()
    
    def update_chart(self):
        """Cập nhật biểu đồ phân tích"""
        try:
            # Clear the current figure
            self.figure.clear()
            
            # Get the timing analysis results
            timing_optimizer = self.bot_controller.timing_optimizer
            optimal_timing = timing_optimizer.settings.get('optimal_timing')
            
            if not optimal_timing or not optimal_timing.get('best_hours'):
                # No data available
                self.show_no_data_visualization()
                return
            
            # Plot hourly performance
            self.plot_hourly_performance(optimal_timing)
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật hiển thị phân tích thời gian: {e}")
    
    def update_results(self):
        """Cập nhật bảng kết quả phân tích"""
        try:
            # Get the timing analysis results
            timing_optimizer = self.bot_controller.timing_optimizer
            optimal_timing = timing_optimizer.settings.get('optimal_timing')
            
            if not optimal_timing or not optimal_timing.get('best_hours'):
                # No data available
                self.show_no_data_visualization()
                return
            
            # Update the table
            self.update_timing_table(optimal_timing)
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật hiển thị phân tích thời gian: {e}")

    def analyze_data(self):
        """Phân tích dữ liệu từ bot_controller"""
        try:
            result = self.bot_controller.timing_optimizer.update_timing_analysis(force=True)
            
            if result:
                self.update_timing_visualization()
                QMessageBox.information(self, "Phân tích thành công", 
                                        "Đã phân tích và tối ưu hóa thời gian giao dịch thành công.")
            else:
                QMessageBox.warning(self, "Phân tích thất bại", 
                                "Không thể phân tích thời gian. Hãy đảm bảo có ít nhất 20 giao dịch.")
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích thời gian: {e}")
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi phân tích thời gian: {str(e)}")
    
    def update_enable_status(self):
        """Cập nhật trạng thái bật/tắt từ settings"""
        try:
            settings = self.bot_controller.timing_optimizer.get_settings()
            
            self.enable_timing_cb.setChecked(settings.get('enabled', True))
            self.restrict_bad_periods_cb.setChecked(settings.get('restrict_bad_periods', True))
            self.adjust_position_cb.setChecked(settings.get('adjust_position_size', True))
            self.max_increase_spin.setValue(settings.get('max_position_increase', 50))
            self.max_decrease_spin.setValue(settings.get('min_position_decrease', 50))
            
        except Exception as e:
            logger.error(f"Lỗi khi tải cài đặt tối ưu hóa thời gian: {e}")
    
    def update_timing_settings(self):
        """Cập nhật cài đặt tối ưu hóa thời gian"""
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
            logger.error(f"Lỗi khi cập nhật cài đặt tối ưu hóa thời gian: {e}")
    
    def run_timing_analysis(self):
        """Chạy phân tích thời gian trên dữ liệu giao dịch"""
        try:
            result = self.bot_controller.timing_optimizer.update_timing_analysis(force=True)
            
            if result:
                self.update_timing_visualization()
                QMessageBox.information(self, "Phân tích thành công", 
                                        "Đã phân tích và tối ưu hóa thời gian giao dịch thành công.")
            else:
                QMessageBox.warning(self, "Phân tích thất bại", 
                                "Không thể phân tích thời gian. Hãy đảm bảo có ít nhất 20 giao dịch.")
                
        except Exception as e:
            logger.error(f"Lỗi khi phân tích thời gian: {e}")
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi phân tích thời gian: {str(e)}")
    
    def reset_timing_analysis(self):
        """Xóa dữ liệu phân tích thời gian"""
        try:
            # Reset timing analysis in the optimizer
            self.bot_controller.timing_optimizer.timing_analysis = None
            self.bot_controller.timing_optimizer.settings['optimal_timing'] = None
            self.bot_controller.timing_optimizer.last_analysis_time = None
            self.bot_controller.timing_optimizer._save_settings()
            
            # Clear visualization
            self.update_timing_visualization()
            
            QMessageBox.information(self, "Xóa phân tích", "Đã xóa dữ liệu phân tích thời gian.")
            
        except Exception as e:
            logger.error(f"Lỗi khi xóa phân tích thời gian: {e}")
    
    def update_timing_visualization(self):
        """Cập nhật hiển thị kết quả phân tích"""
        try:
            # Clear the current figure
            self.figure.clear()
            
            # Get the timing analysis results
            timing_optimizer = self.bot_controller.timing_optimizer
            optimal_timing = timing_optimizer.settings.get('optimal_timing')
            
            if not optimal_timing or not optimal_timing.get('best_hours'):
                # No data available
                self.show_no_data_visualization()
                return
            
            # Plot hourly performance
            self.plot_hourly_performance(optimal_timing)
            
            # Update the table
            self.update_timing_table(optimal_timing)
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật hiển thị phân tích thời gian: {e}")
    
    def show_no_data_visualization(self):
        """Hiển thị thông báo không có dữ liệu"""
        ax = self.figure.add_subplot(111)
        ax.text(0.5, 0.5, "Chưa có dữ liệu phân tích thời gian", 
                horizontalalignment='center', verticalalignment='center')
        ax.axis('off')
        self.canvas.draw()
        
        # Clear table
        self.timing_table.setRowCount(0)
    
    def plot_hourly_performance(self, optimal_timing):
        """Vẽ biểu đồ hiệu suất theo giờ"""
        ax = self.figure.add_subplot(111)
        
        # Get hourly performance data
        hours = range(24)
        returns = []
        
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
        
        # Create bar colors based on returns
        colors = ['green' if r > 0 else 'red' for r in returns]
        
        # Plot the bars
        bars = ax.bar(hours, returns, color=colors, alpha=0.7)
        
        # Customize the plot
        ax.set_xlabel('Giờ trong ngày')
        ax.set_ylabel('Lợi nhuận trung bình (%)')
        ax.set_title('Hiệu suất theo giờ trong ngày')
        ax.set_xticks(hours)
        ax.grid(True, linestyle='--', alpha=0.7)
        
        # Draw the figure
        self.canvas.draw()
    
    def update_timing_table(self, optimal_timing):
        """Cập nhật bảng hiển thị thời điểm tốt/xấu nhất"""
        self.timing_table.setRowCount(0)
        
        # Hiển thị giờ tốt nhất
        self.add_timing_rows(
            optimal_timing.get('best_hours', [])[:3],
            "tốt nhất",
            QColor(200, 255, 200),  # light green
            QColor(0, 0, 0)  # black text
        )
        
        # Hiển thị giờ xấu nhất
        self.add_timing_rows(
            optimal_timing.get('worst_hours', [])[:3],
            "kém nhất",
            QColor(255, 200, 200),  # light red
            QColor(0, 0, 0)  # black text
        )
        
        # Hiển thị ngày tốt nhất
        self.add_day_rows(
            optimal_timing.get('best_days', [])[:2],
            "tốt nhất",
            QColor(200, 255, 255),  # light cyan
            QColor(0, 0, 0)  # black text
        )
        
        # Hiển thị ngày xấu nhất
        self.add_day_rows(
            optimal_timing.get('worst_days', [])[:2],
            "kém nhất",
            QColor(255, 255, 200),  # light yellow
            QColor(0, 0, 0)  # black text
        )
    
    def add_timing_rows(self, items, label_suffix, bg_color, text_color):
        """Thêm dòng vào bảng thời gian"""
        for item in items:
            row = self.timing_table.rowCount()
            self.timing_table.insertRow(row)
            
            hour_text = f"{item['hour']}:00 ({label_suffix})"
            self.timing_table.setItem(row, 0, QTableWidgetItem(hour_text))
            self.timing_table.setItem(row, 1, QTableWidgetItem(f"{item['avg_return']:.2f}%"))
            self.timing_table.setItem(row, 2, QTableWidgetItem(f"{item['win_rate']*100:.1f}%"))
            
            # Set background color
            for col in range(3):
                cell = self.timing_table.item(row, col)
                cell.setBackground(bg_color)
                cell.setForeground(text_color)
    
    def add_day_rows(self, items, label_suffix, bg_color, text_color):
        """Thêm dòng ngày vào bảng thời gian"""
        for item in items:
            row = self.timing_table.rowCount()
            self.timing_table.insertRow(row)
            
            day_text = f"{item['day']} ({label_suffix})"
            self.timing_table.setItem(row, 0, QTableWidgetItem(day_text))
            self.timing_table.setItem(row, 1, QTableWidgetItem(f"{item['avg_return']:.2f}%"))
            self.timing_table.setItem(row, 2, QTableWidgetItem(f"{item['win_rate']*100:.1f}%"))
            
            # Set background color
            for col in range(3):
                cell = self.timing_table.item(row, col)
                cell.setBackground(bg_color)
                cell.setForeground(text_color)
