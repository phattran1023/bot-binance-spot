from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                           QTableWidget, QTableWidgetItem, QPushButton, 
                           QGroupBox, QHeaderView, QDoubleSpinBox, QFileDialog, QMessageBox, QComboBox, QCheckBox)
from PyQt5.QtCore import Qt, QTimer, QDateTime
from PyQt5.QtGui import QColor, QBrush
from gui.utils import create_label, StyleSheet, add_help_button, format_number
from utils.logger import logger
import time
import datetime

class SignalHistoryWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Bảng lịch sử tín hiệu
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Thời gian", "Symbol", "Tín hiệu", "Giá", "MA ngắn/dài"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setSortingEnabled(False)  # Bỏ cho phép sắp xếp các cột
        
        layout.addWidget(self.table)
        
    def update_signals(self, signals):
        self.table.setRowCount(0)
        
        if not signals:
            return
            
        for row, signal in enumerate(signals):
            self.table.insertRow(row)
            
            # Thêm thời gian
            time_item = QTableWidgetItem()
            
            # Xử lý timestamp có thể là chuỗi hoặc số
            timestamp = signal.get('timestamp', '')
            try:
                # Nếu timestamp là chuỗi định dạng thời gian ISO
                if isinstance(timestamp, str):
                    # Chuyển từ chuỗi thời gian sang hiển thị trực tiếp
                    display_time = timestamp
                    time_item.setText(display_time)
                elif isinstance(timestamp, (int, float)):
                    # Nếu đã là timestamp số, chuyển sang hiển thị dạng chuỗi
                    dt = QDateTime.fromSecsSinceEpoch(int(timestamp))
                    display_time = dt.toString("yyyy-MM-dd HH:mm:ss")
                    time_item.setText(display_time)
                else:
                    # Trường hợp không xác định
                    time_item.setText(str(timestamp))
            except Exception as e:
                logger.error(f"Lỗi xử lý timestamp: {e}")
                time_item.setText(str(timestamp))
                
            self.table.setItem(row, 0, time_item)
            
            # Thêm symbol
            symbol_item = QTableWidgetItem(signal.get('symbol', ''))
            self.table.setItem(row, 1, symbol_item)
            
            # Thêm loại tín hiệu với màu sắc
            signal_type = signal.get('signal', '')
            signal_item = QTableWidgetItem(signal_type)
            
            if signal_type == "BUY":
                signal_item.setForeground(QBrush(QColor(0, 128, 0)))  # Green
            elif signal_type == "SELL":
                signal_item.setForeground(QBrush(QColor(255, 0, 0)))  # Red
                
            self.table.setItem(row, 2, signal_item)
            
            # Thêm giá với định dạng thập phân
            price = signal.get('price', 0)
            price_item = QTableWidgetItem(f"{price:.8f}" if price else "")
            self.table.setItem(row, 3, price_item)
            
            # Thêm thông tin MA
            short_ma = signal.get('short_ma', 0)
            long_ma = signal.get('long_ma', 0)
            ma_info = f"{short_ma:.8f} / {long_ma:.8f}" if short_ma and long_ma else ""
            ma_item = QTableWidgetItem(ma_info)
            self.table.setItem(row, 4, ma_item)


class ManualTradingWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Hiển thị giá hiện tại
        self.price_label = create_label("Giá hiện tại: --")
        layout.addWidget(self.price_label)
        
        # Hiển thị chế độ giao dịch
        self.mode_label = create_label("Chế độ: DEMO", bold=True)
        layout.addWidget(self.mode_label)
        
        # Nhập số lượng
        quantity_layout = QHBoxLayout()
        quantity_layout.addWidget(QLabel("Số lượng:"))
        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setRange(1, 100000)
        self.quantity_input.setValue(100)
        self.quantity_input.valueChanged.connect(self.calculate_total_cost)
        quantity_layout.addWidget(self.quantity_input)
        layout.addLayout(quantity_layout)
        
        # Hiển thị tổng tiền
        self.total_cost_label = QLabel("Tổng tiền: 0.00 USDT")
        layout.addWidget(self.total_cost_label)
        
        # Nút mua/bán
        button_layout = QHBoxLayout()
        
        self.buy_btn = QPushButton("MUA")
        self.buy_btn.setStyleSheet("background-color: green; color: white;")
        self.buy_btn.clicked.connect(self.execute_buy)
        button_layout.addWidget(self.buy_btn)
        
        self.sell_btn = QPushButton("BÁN")
        self.sell_btn.setStyleSheet("background-color: red; color: white;")
        self.sell_btn.clicked.connect(self.execute_sell)
        button_layout.addWidget(self.sell_btn)
        
        layout.addLayout(button_layout)
        
    def update_info(self, market_data):
        if market_data and 'price' in market_data:
            self.price_label.setText(f"Giá hiện tại: {market_data['price']}")
        
        is_demo = self.bot_controller.get_mode()
        if is_demo:
            self.mode_label.setText("Chế độ: DEMO")
            self.mode_label.setStyleSheet("color: blue; font-weight: bold;")
        else:
            self.mode_label.setText("Chế độ: LIVE (Giao dịch thật)")
            self.mode_label.setStyleSheet("color: red; font-weight: bold;")
        
    def calculate_total_cost(self):
        try:
            quantity = self.quantity_input.value()
            current_price = self.bot_controller.get_current_price()
            total_cost = quantity * current_price
            self.total_cost_label.setText(f"Tổng tiền: {total_cost:.2f} USDT")
        except Exception as e:
            self.total_cost_label.setText(f"Lỗi tính toán: {str(e)}")
        
    def execute_buy(self):
        quantity = self.quantity_input.value()
        result = self.bot_controller.execute_buy(quantity)
        
        if result is None:
            QMessageBox.warning(self, "Lỗi giao dịch", "Không thể thực hiện lệnh mua")
        elif isinstance(result, dict):
            if 'success' in result and result['success'] == False:
                QMessageBox.warning(self, "Lỗi giao dịch", result.get('error', 'Không thể thực hiện lệnh mua'))
            elif 'price' in result:
                QMessageBox.information(self, "Giao dịch thành công", 
                                      f"Đã thực hiện MUA {quantity} tại giá {result.get('price', 'N/A')}")
            else:
                QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
        else:
            QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
    
    def execute_sell(self):
        quantity = self.quantity_input.value()
        result = self.bot_controller.execute_sell(quantity)
        
        if result is None:
            QMessageBox.warning(self, "Lỗi giao dịch", "Không thể thực hiện lệnh bán")
        elif isinstance(result, dict):
            if 'success' in result and result['success'] == False:
                QMessageBox.warning(self, "Lỗi giao dịch", result.get('error', 'Không thể thực hiện lệnh bán'))
            elif 'price' in result:
                QMessageBox.information(self, "Giao dịch thành công", 
                                      f"Đã thực hiện BÁN {quantity} tại giá {result.get('price', 'N/A')}")
            else:
                QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
        else:
            QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")


class OpenOrdersWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo bảng lệnh đang mở
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Cặp tiền", "Loại", "Giá", "Số lượng", "Thời gian"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
        # Nút hủy lệnh
        button_layout = QHBoxLayout()
        button_layout.addStretch(1)
        
        self.cancel_btn = QPushButton("Hủy lệnh đã chọn")
        self.cancel_btn.clicked.connect(self.cancel_selected_order)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
    
    def update_orders(self, orders):
        if not orders:
            return
            
        self.table.setRowCount(0)
        for row, order in enumerate(orders):
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(str(order.get('orderId', ''))))
            self.table.setItem(row, 1, QTableWidgetItem(order.get('symbol', '')))
            
            side_item = QTableWidgetItem(order.get('side', ''))
            if order.get('side') == 'BUY':
                side_item.setForeground(QBrush(QColor('green')))
            else:
                side_item.setForeground(QBrush(QColor('red')))
            self.table.setItem(row, 2, side_item)
            
            self.table.setItem(row, 3, QTableWidgetItem(str(order.get('price', ''))))
            self.table.setItem(row, 4, QTableWidgetItem(str(order.get('origQty', ''))))
            self.table.setItem(row, 5, QTableWidgetItem(order.get('time', '')))
    
    def cancel_selected_order(self):
        selected_items = self.table.selectedItems()
        if not selected_items:
            return
            
        row = selected_items[0].row()
        order_id = self.table.item(row, 0).text()
        symbol = self.table.item(row, 1).text()


class SignalsTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
        # Thiết lập bộ đếm thời gian để cập nhật dữ liệu
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(1000)  # Cập nhật mỗi giây
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Header with help button
        header_layout = QHBoxLayout()
        title_label = QLabel("Tín hiệu và Giao dịch thủ công")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.signals")
        
        # Thêm combo box cho số lượng tín hiệu hiển thị
        self.signal_limit_label = QLabel("Số lượng tín hiệu:")
        header_layout.addWidget(self.signal_limit_label)
        
        self.signal_limit_combo = QComboBox()
        self.signal_limit_combo.addItems(["20", "50", "100", "200", "500", "Tất cả"])
        self.signal_limit_combo.setCurrentIndex(0)  # Mặc định là 20
        self.signal_limit_combo.currentIndexChanged.connect(self.update_signals_table)
        header_layout.addWidget(self.signal_limit_combo)
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Phần hiển thị tín hiệu
        self.signal_history = SignalHistoryWidget("Lịch sử tín hiệu gần đây")
        layout.addWidget(self.signal_history, stretch=2)
        
        # Phần giao dịch thủ công
        self.manual_trading = ManualTradingWidget("Giao dịch thủ công", self.bot_controller)
        layout.addWidget(self.manual_trading, stretch=1)
        
        self.create_control_buttons(layout)
        
    def create_control_buttons(self, layout):
        buttons_layout = QHBoxLayout()
        
        # Thêm nút xuất tín hiệu 
        self.export_signals_btn = QPushButton("Xuất tín hiệu (JSON)")
        self.export_signals_btn.setToolTip("Lưu lịch sử tín hiệu vào file JSON để phân tích sau")
        self.export_signals_btn.clicked.connect(self.export_signals_to_json)
        buttons_layout.addWidget(self.export_signals_btn)
        
        # Thêm nút phân tích tín hiệu
        self.analyze_signals_btn = QPushButton("Phân tích tín hiệu")
        self.analyze_signals_btn.setToolTip("Phân tích các tín hiệu giao dịch đã lưu")
        self.analyze_signals_btn.clicked.connect(self.analyze_signals)
        buttons_layout.addWidget(self.analyze_signals_btn)
        
        # Nút xóa tín hiệu
        self.clear_signals_btn = QPushButton("Xóa tín hiệu")
        self.clear_signals_btn.clicked.connect(self.clear_signals)
        buttons_layout.addWidget(self.clear_signals_btn)
        
        layout.addLayout(buttons_layout)
    
    def clear_signals(self):
        """Xóa lịch sử tín hiệu"""
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa tín hiệu",
            "Bạn có chắc chắn muốn xóa tất cả lịch sử tín hiệu không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.bot_controller.reset_signals():
                QMessageBox.information(self, "Thành công", "Đã xóa lịch sử tín hiệu.")
                self.update_signals_table()
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể xóa lịch sử tín hiệu.")

    def export_signals_to_json(self):
        """Xuất lịch sử tín hiệu vào file JSON"""
        try:
            result = self.bot_controller.save_signals_to_json()
            
            if result['success']:
                QMessageBox.information(
                    self,
                    "Xuất tín hiệu thành công",
                    f"Đã lưu {result['count']} tín hiệu vào:\n{result['filepath']}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "Xuất tín hiệu thất bại",
                    f"Không thể lưu tín hiệu: {result.get('error', 'Lỗi không xác định')}"
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Đã xảy ra lỗi khi xuất tín hiệu: {str(e)}"
            )

    def analyze_signals(self):
        """Mở hộp thoại để chọn tệp JSON và phân tích tín hiệu"""
        try:
            file_dialog = QFileDialog()
            file_dialog.setNameFilter("JSON files (*.json)")
            file_dialog.setFileMode(QFileDialog.ExistingFile)
            
            if file_dialog.exec_():
                files = file_dialog.selectedFiles()
                if files:
                    filepath = files[0]
                    from analysis.signal_analyzer import SignalAnalyzer
                    
                    analyzer = SignalAnalyzer()
                    if analyzer.load_from_file(filepath):
                        report_path = analyzer.generate_report()
                        plots = analyzer.plot_signals()
                        
                        reply = QMessageBox.information(
                            self,
                            "Phân tích tín hiệu thành công",
                            f"Đã tạo báo cáo phân tích tại:\n{report_path}\n\nBạn có muốn mở báo cáo ngay không?",
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.Yes
                        )
                        
                        if reply == QMessageBox.Yes:
                            import webbrowser
                            webbrowser.open(report_path)
                    else:
                        QMessageBox.warning(
                            self,
                            "Phân tích tín hiệu thất bại",
                            "Không thể tải và phân tích dữ liệu từ tệp đã chọn."
                        )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Đã xảy ra lỗi khi phân tích tín hiệu: {str(e)}"
            )

    def update_data(self):
        signals = self.bot_controller.get_signal_history()
        self.signal_history.update_signals(signals)
        
        market_data = self.bot_controller.get_market_data()
        self.manual_trading.update_info(market_data)

    def update_signals_table(self):
        """Cập nhật bảng tín hiệu giao dịch"""
        try:
            limit_text = self.signal_limit_combo.currentText()
            if limit_text == "Tất cả":
                limit = None
            else:
                limit = int(limit_text)
            
            signals = self.bot_controller.get_signal_history(limit=limit)
            
            self.signal_history.update_signals(signals)
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật bảng tín hiệu: {e}")