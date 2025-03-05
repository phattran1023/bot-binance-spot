from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox, QPushButton, QMessageBox, QDialog)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from gui.utils import create_label, StyleSheet
import time
from gui.dialogs.help_dialog import HelpDialog
from gui.utils import add_help_button, HelpableWidget

class MarketInfoWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        info_layout = QHBoxLayout()
        
        # Cột thông tin bên trái
        left_layout = QVBoxLayout()
        self.symbol_label = create_label("Cặp tiền: --", bold=True)
        self.price_label = create_label("Giá hiện tại: --")
        self.high_label = create_label("Giá cao 24h: --")
        self.low_label = create_label("Giá thấp 24h: --")
        
        left_layout.addWidget(self.symbol_label)
        left_layout.addWidget(self.price_label)
        left_layout.addWidget(self.high_label)
        left_layout.addWidget(self.low_label)
        
        # Cột thông tin bên phải
        right_layout = QVBoxLayout()
        self.volume_label = create_label("Khối lượng 24h: --")
        self.change_label = create_label("Thay đổi 24h: --")
        self.trend_label = create_label("Xu hướng: --")
        
        right_layout.addWidget(self.volume_label)
        right_layout.addWidget(self.change_label)
        right_layout.addWidget(self.trend_label)
        
        info_layout.addLayout(left_layout)
        info_layout.addLayout(right_layout)
        
        layout.addLayout(info_layout)
        
    def update_info(self, market_data):
        if not market_data:
            return
            
        self.symbol_label.setText(f"Cặp tiền: {market_data.get('symbol', '--')}")
        self.price_label.setText(f"Giá hiện tại: {market_data.get('price', '--')}")
        self.high_label.setText(f"Giá cao 24h: {market_data.get('high', '--')}")
        self.low_label.setText(f"Giá thấp 24h: {market_data.get('low', '--')}")
        self.volume_label.setText(f"Khối lượng 24h: {market_data.get('volume', '--')}")
        
        change = market_data.get('price_change_percent', 0)
        if change > 0:
            self.change_label.setText(f"Thay đổi 24h: +{change}%")
            self.change_label.setStyleSheet("color: green;")
        else:
            self.change_label.setText(f"Thay đổi 24h: {change}%")
            self.change_label.setStyleSheet("color: red;")
            
        trend = market_data.get('trend', '--')
        if trend == 'BULLISH':
            self.trend_label.setText("Xu hướng: TĂNG")
            self.trend_label.setStyleSheet("color: green;")
        elif trend == 'BEARISH':
            self.trend_label.setText("Xu hướng: GIẢM")
            self.trend_label.setStyleSheet("color: red;")
        else:
            self.trend_label.setText("Xu hướng: TRUNG LẬP")
            self.trend_label.setStyleSheet("")


class AnalysisWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        self.signal_label = create_label("Tín hiệu hiện tại: --", bold=True, size=12)
        self.short_ma_label = create_label("MA ngắn: --")
        self.long_ma_label = create_label("MA dài: --")
        self.rsi_label = create_label("RSI: --")
        
        layout.addWidget(self.signal_label)
        layout.addWidget(self.short_ma_label)
        layout.addWidget(self.long_ma_label)
        layout.addWidget(self.rsi_label)
        
    def update_analysis(self, analysis_data):
        if not analysis_data:
            return
            
        signal = analysis_data.get('signal', '--')
        self.signal_label.setText(f"Tín hiệu hiện tại: {signal}")
        
        if signal == 'BUY':
            self.signal_label.setStyleSheet("color: green; font-weight: bold;")
        elif signal == 'SELL':
            self.signal_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.signal_label.setStyleSheet("font-weight: bold;")
            
        self.short_ma_label.setText(f"MA ngắn: {analysis_data.get('short_ma', '--'):.2f}")
        self.long_ma_label.setText(f"MA dài: {analysis_data.get('long_ma', '--'):.2f}")
        self.rsi_label.setText(f"RSI: {analysis_data.get('rsi', '--')}")


class TradeHistoryWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Bảng lịch sử giao dịch
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Thời gian", "Lệnh", "Số lượng", "Giá", "Giá trị"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
    def update_trades(self, trades):
        self.table.setRowCount(0)
        
        if not trades:
            return
            
        for row, trade in enumerate(trades):
            self.table.insertRow(row)
            
            # Thêm các thông tin vào bảng
            self.table.setItem(row, 0, QTableWidgetItem(trade.get('timestamp', '--')))
            
            side_item = QTableWidgetItem(trade.get('side', '--'))
            if trade.get('side') == 'BUY':
                side_item.setForeground(Qt.green)
            elif trade.get('side') == 'SELL':
                side_item.setForeground(Qt.red)
            self.table.setItem(row, 1, side_item)
            
            self.table.setItem(row, 2, QTableWidgetItem(str(trade.get('quantity', '--'))))
            self.table.setItem(row, 3, QTableWidgetItem(str(trade.get('price', '--'))))
            self.table.setItem(row, 4, QTableWidgetItem(str(trade.get('value', '--'))))


class PnLWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        self.buy_value_label = create_label("Tổng giá trị mua: $0.00")
        self.sell_value_label = create_label("Tổng giá trị bán: $0.00")
        self.pnl_label = create_label("Tổng lãi/lỗ: $0.00 (0.00%)", bold=True, size=12)
        
        layout.addWidget(self.buy_value_label)
        layout.addWidget(self.sell_value_label)
        layout.addWidget(self.pnl_label)
        
    def update_pnl(self, pnl_data):
        if not pnl_data:
            return
            
        self.buy_value_label.setText(f"Tổng giá trị mua: ${pnl_data.get('total_buy_value', 0):.2f}")
        self.sell_value_label.setText(f"Tổng giá trị bán: ${pnl_data.get('total_sell_value', 0):.2f}")
        
        pnl = pnl_data.get('pnl', 0)
        pnl_percent = pnl_data.get('pnl_percent', 0)
        
        if pnl >= 0:
            self.pnl_label.setText(f"Tổng lãi/lỗ: ${pnl:.2f} (+{pnl_percent:.2f}%)")
            self.pnl_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.pnl_label.setText(f"Tổng lãi/lỗ: ${pnl:.2f} ({pnl_percent:.2f}%)")
            self.pnl_label.setStyleSheet("color: red; font-weight: bold;")


class MarketTab(QWidget):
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
        title_label = QLabel("Thị trường & Phân tích")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.market")
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Phần thông tin thị trường
        self.market_info = MarketInfoWidget("Thông tin thị trường")
        layout.addWidget(self.market_info)
        
        mid_layout = QHBoxLayout()
        
        # Phần phân tích
        self.analysis = AnalysisWidget("Phân tích")
        mid_layout.addWidget(self.analysis)
        
        # Phần PnL
        self.pnl = PnLWidget("Hiệu suất giao dịch")
        mid_layout.addWidget(self.pnl)
        
        layout.addLayout(mid_layout)
        
        # Phần lịch sử giao dịch
        self.trade_history = TradeHistoryWidget("Lịch sử giao dịch gần đây")
        layout.addWidget(self.trade_history)
        
        # Thêm nút Reset
        reset_layout = QHBoxLayout()
        reset_layout.addStretch(1)
        
        self.reset_btn = QPushButton("Reset Lịch Sử Giao Dịch")
        self.reset_btn.setToolTip("Xóa lịch sử giao dịch, vị thế và tín hiệu")
        self.reset_btn.clicked.connect(self.show_reset_dialog)
        reset_layout.addWidget(self.reset_btn)
        
        layout.addLayout(reset_layout)
        
    def update_data(self):
        # Lấy dữ liệu từ bot controller và cập nhật UI
        market_data = self.bot_controller.get_market_data()
        self.market_info.update_info(market_data)
        
        analysis_data = self.bot_controller.get_analysis_data()
        self.analysis.update_analysis(analysis_data)
        
        trades = self.bot_controller.get_recent_trades()
        self.trade_history.update_trades(trades)
        
        pnl_data = self.bot_controller.get_pnl_data()
        self.pnl.update_pnl(pnl_data)
        
    def show_reset_dialog(self):
        from gui.dialogs.confirm_reset_dialog import ConfirmResetDialog
        
        dialog = ConfirmResetDialog(self)
        result = dialog.exec_()
        
        if result == QDialog.Accepted:
            selections = dialog.get_selections()
            
            # Perform reset based on selections
            if selections['trades']:
                self.bot_controller.reset_trade_history()
            
            if selections['positions']:
                self.bot_controller.reset_positions()
            
            if selections['signals']:
                self.bot_controller.reset_signals()
            
            # Update UI immediately
            self.update_data()
            
            QMessageBox.information(self, "Reset hoàn tất", 
                                "Dữ liệu giao dịch đã được reset thành công!")
