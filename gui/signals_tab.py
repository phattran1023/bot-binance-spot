from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QPushButton, QGroupBox, QComboBox)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
from gui.utils import create_label, StyleSheet

class SignalHistoryWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo bảng lịch sử tín hiệu
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Thời gian", "Cặp tiền", "Tín hiệu", "Giá", "MA ngắn", "MA dài"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
    
    def update_signals(self, signals):
        if not signals:
            return
            
        self.table.setRowCount(0)
        for row, signal in enumerate(signals):
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(signal.get('timestamp', '')))
            self.table.setItem(row, 1, QTableWidgetItem(signal.get('symbol', '')))
            
            signal_item = QTableWidgetItem(signal.get('signal', ''))
            if signal.get('signal') == 'BUY':
                signal_item.setForeground(QBrush(QColor('green')))
            elif signal.get('signal') == 'SELL':
                signal_item.setForeground(QBrush(QColor('red')))
            self.table.setItem(row, 2, signal_item)
            
            self.table.setItem(row, 3, QTableWidgetItem(str(signal.get('price', ''))))
            self.table.setItem(row, 4, QTableWidgetItem(f"{signal.get('short_ma', 0):.2f}"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{signal.get('long_ma', 0):.2f}"))
            

class TradeExecutionWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Chọn hành động
        action_layout = QHBoxLayout()
        action_layout.addWidget(QLabel("Hành động:"))
        self.action_combo = QComboBox()
        self.action_combo.addItems(["MUA", "BÁN"])
        action_layout.addWidget(self.action_combo)
        
        # Chọn số lượng
        action_layout.addWidget(QLabel("Số lượng:"))
        self.quantity_combo = QComboBox()
        self.quantity_combo.setEditable(True)
        self.quantity_combo.addItems(["0.001", "0.01", "0.1", "1.0"])
        action_layout.addWidget(self.quantity_combo)
        
        # Nút thực hiện
        self.execute_btn = QPushButton("Thực hiện giao dịch")
        self.execute_btn.clicked.connect(self.execute_trade)
        action_layout.addWidget(self.execute_btn)
        
        layout.addLayout(action_layout)
        
        # Thông tin thực thi
        info_layout = QHBoxLayout()
        
        self.status_label = QLabel("Trạng thái: Sẵn sàng")
        self.last_trade_label = QLabel("Giao dịch cuối: Chưa có")
        
        info_layout.addWidget(self.status_label)
        info_layout.addWidget(self.last_trade_label)
        
        layout.addLayout(info_layout)
    
    def execute_trade(self):
        action = self.action_combo.currentText()
        try:
            quantity = float(self.quantity_combo.currentText())
        except ValueError:
            self.status_label.setText("Trạng thái: Lỗi định dạng số lượng")
            return
        
        # Gọi controller để thực hiện giao dịch
        if action == "MUA":
            result = self.bot_controller.execute_buy(quantity)
        else:
            result = self.bot_controller.execute_sell(quantity)
        
        if result:
            self.status_label.setText("Trạng thái: Giao dịch thành công")
            self.last_trade_label.setText(f"Giao dịch cuối: {action} {quantity} @ {result.get('price', '')}")
        else:
            self.status_label.setText("Trạng thái: Giao dịch thất bại")
            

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
        
        # Timer để cập nhật dữ liệu
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(2000)  # Cập nhật mỗi 2 giây
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Widget lịch sử tín hiệu
        self.signal_history = SignalHistoryWidget("Lịch sử tín hiệu gần đây")
        layout.addWidget(self.signal_history, 1)
        
        # Widget giao dịch thủ công
        self.trade_execution = TradeExecutionWidget("Giao dịch thủ công", self.bot_controller)
        layout.addWidget(self.trade_execution)
        
        # Widget lệnh đang mở
        self.open_orders = OpenOrdersWidget("Lệnh đang mở")
        layout.addWidget(self.open_orders, 1)
    
    def update_data(self):
        # Cập nhật dữ liệu từ bot controller
        signals = self.bot_controller.get_signal_history()
        self.signal_history.update_signals(signals)
        
        open_orders = self.bot_controller.get_open_orders()
        self.open_orders.update_orders(open_orders)