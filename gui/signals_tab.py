from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                           QTableWidget, QTableWidgetItem, QPushButton, 
                           QGroupBox, QHeaderView, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
from gui.utils import create_label, StyleSheet, add_help_button  # Đảm bảo add_help_button có trong import
import time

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
        
        layout.addWidget(self.table)
        
    def update_signals(self, signals):
        self.table.setRowCount(0)
        
        if not signals:
            return
            
        for row, signal in enumerate(signals):
            self.table.insertRow(row)
            
            # Thêm các thông tin vào bảng
            self.table.setItem(row, 0, QTableWidgetItem(signal.get('timestamp', '--')))
            self.table.setItem(row, 1, QTableWidgetItem(signal.get('symbol', '--')))
            
            # Tín hiệu với màu sắc
            signal_item = QTableWidgetItem(signal.get('signal', '--'))
            if signal.get('signal') == 'BUY':
                signal_item.setForeground(QBrush(QColor("green")))
            elif signal.get('signal') == 'SELL':
                signal_item.setForeground(QBrush(QColor("red")))
            self.table.setItem(row, 2, signal_item)
            
            self.table.setItem(row, 3, QTableWidgetItem(str(signal.get('price', '--'))))
            
            # MA ngắn/dài
            short_ma = signal.get('short_ma', 0)
            long_ma = signal.get('long_ma', 0)
            ma_text = f"{short_ma:.2f}/{long_ma:.2f}"
            self.table.setItem(row, 4, QTableWidgetItem(ma_text))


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
        
        from PyQt5.QtWidgets import QMessageBox
        
        if result is None:
            QMessageBox.warning(self, "Lỗi giao dịch", "Không thể thực hiện lệnh mua")
        elif isinstance(result, dict):
            if 'success' in result and result['success'] == False:
                # This is an explicit error response
                QMessageBox.warning(self, "Lỗi giao dịch", result.get('error', 'Không thể thực hiện lệnh mua'))
            elif 'price' in result:
                # This is a success response
                QMessageBox.information(self, "Giao dịch thành công", 
                                      f"Đã thực hiện MUA {quantity} tại giá {result.get('price', 'N/A')}")
            else:
                # This is an unknown response format
                QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
        else:
            # This is an unexpected response type
            QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
    
    def execute_sell(self):
        quantity = self.quantity_input.value()
        result = self.bot_controller.execute_sell(quantity)
        
        from PyQt5.QtWidgets import QMessageBox
        
        # Improved error detection - handle both formats of error response
        if result is None:
            QMessageBox.warning(self, "Lỗi giao dịch", "Không thể thực hiện lệnh bán")
        elif isinstance(result, dict):
            if 'success' in result and result['success'] == False:
                # This is an explicit error response
                QMessageBox.warning(self, "Lỗi giao dịch", result.get('error', 'Không thể thực hiện lệnh bán'))
            elif 'price' in result:
                # This is a success response
                QMessageBox.information(self, "Giao dịch thành công", 
                                      f"Đã thực hiện BÁN {quantity} tại giá {result.get('price', 'N/A')}")
            else:
                # This is an unknown response format
                QMessageBox.warning(self, "Lỗi giao dịch", "Phản hồi không xác định từ hệ thống")
        else:
            # This is an unexpected response type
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
        
        # Gọi controller để hủy lệnh
        # self.bot_controller.cancel_order(symbol, order_id)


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
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Phần hiển thị tín hiệu
        self.signal_history = SignalHistoryWidget("Lịch sử tín hiệu gần đây")
        layout.addWidget(self.signal_history, stretch=2)
        
        # Phần giao dịch thủ công
        self.manual_trading = ManualTradingWidget("Giao dịch thủ công", self.bot_controller)
        layout.addWidget(self.manual_trading, stretch=1)
        
    def update_data(self):
        # Lấy dữ liệu từ bot controller và cập nhật UI
        signals = self.bot_controller.get_signal_history()
        self.signal_history.update_signals(signals)
        
        market_data = self.bot_controller.get_market_data()
        self.manual_trading.update_info(market_data)