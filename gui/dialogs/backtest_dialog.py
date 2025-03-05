from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                          QLabel, QComboBox, QPushButton, QDateEdit, QMessageBox,
                          QLineEdit, QGroupBox, QSpinBox, QDoubleSpinBox, QTableWidget,
                          QTableWidgetItem, QHeaderView)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import pandas as pd
from datetime import datetime, timedelta

class BacktestPlot(FigureCanvas):
    def __init__(self, width=10, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super(BacktestPlot, self).__init__(self.fig)
        self.fig.tight_layout()
        
    def plot_equity_curve(self, equity_curve):
        self.axes.clear()
        self.axes.plot(equity_curve)
        self.axes.set_title("Equity Curve")
        self.axes.set_ylabel("Balance")
        self.axes.grid(True)
        self.draw()

class BacktestDialog(QDialog):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.setupUI()
        
    def setupUI(self):
        self.setWindowTitle("Backtesting")
        self.setMinimumSize(800, 600)
        
        layout = QVBoxLayout(self)
        
        # Tạo form nhập cấu hình backtest
        form_group = QGroupBox("Cấu hình Backtest")
        form_layout = QFormLayout(form_group)
        
        # Chiến lược
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["Moving Average Crossover", "RSI"])
        form_layout.addRow("Chiến lược:", self.strategy_combo)
        
        # Symbol
        self.symbol_edit = QLineEdit("BTCUSDT")
        form_layout.addRow("Symbol:", self.symbol_edit)
        
        # Timeframe
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(["1m", "5m", "15m", "1h", "4h", "1d"])
        form_layout.addRow("Khung thời gian:", self.timeframe_combo)
        
        # Thời gian bắt đầu
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addMonths(-1))
        form_layout.addRow("Ngày bắt đầu:", self.start_date)
        
        # Thời gian kết thúc
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        form_layout.addRow("Ngày kết thúc:", self.end_date)
        
        # Moving Average params
        self.ma_group = QGroupBox("Tham số Moving Average")
        ma_layout = QFormLayout(self.ma_group)
        
        self.short_ma_input = QSpinBox()
        self.short_ma_input.setRange(2, 50)
        self.short_ma_input.setValue(9)
        ma_layout.addRow("MA ngắn:", self.short_ma_input)
        
        self.long_ma_input = QSpinBox()
        self.long_ma_input.setRange(5, 200)
        self.long_ma_input.setValue(20)
        ma_layout.addRow("MA dài:", self.long_ma_input)
        
        form_layout.addRow(self.ma_group)
        
        # RSI params
        self.rsi_group = QGroupBox("Tham số RSI")
        rsi_layout = QFormLayout(self.rsi_group)
        
        self.rsi_period_input = QSpinBox()
        self.rsi_period_input.setRange(2, 30)
        self.rsi_period_input.setValue(14)
        rsi_layout.addRow("Chu kỳ RSI:", self.rsi_period_input)
        
        self.rsi_overbought_input = QSpinBox()
        self.rsi_overbought_input.setRange(50, 90)
        self.rsi_overbought_input.setValue(70)
        rsi_layout.addRow("RSI quá mua:", self.rsi_overbought_input)
        
        self.rsi_oversold_input = QSpinBox()
        self.rsi_oversold_input.setRange(10, 50)
        self.rsi_oversold_input.setValue(30)
        rsi_layout.addRow("RSI quá bán:", self.rsi_oversold_input)
        
        form_layout.addRow(self.rsi_group)
        
        # Chuyển đổi khi chiến lược thay đổi
        self.strategy_combo.currentIndexChanged.connect(self.on_strategy_changed)
        self.on_strategy_changed(0)  # Mặc định là MA
        
        layout.addWidget(form_group)
        
        # Nút điều khiển
        controls_layout = QHBoxLayout()
        self.run_btn = QPushButton("Chạy Backtest")
        self.run_btn.clicked.connect(self.run_backtest)
        
        self.close_btn = QPushButton("Đóng")
        self.close_btn.clicked.connect(self.accept)
        
        controls_layout.addWidget(self.run_btn)
        controls_layout.addWidget(self.close_btn)
        
        layout.addLayout(controls_layout)
        
        # Khu vực hiển thị kết quả
        results_group = QGroupBox("Kết quả Backtest")
        results_layout = QVBoxLayout(results_group)
        
        # Bảng kết quả
        self.results_table = QTableWidget(5, 2)
        self.results_table.setHorizontalHeaderLabels(["Chỉ số", "Giá trị"])
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        
        # Thiết lập các hàng cho bảng kết quả
        metrics = ["Tổng lãi/lỗ", "Tỷ lệ thắng", "Profit factor", "Drawdown tối đa", "Tổng số giao dịch"]
        for i, metric in enumerate(metrics):
            self.results_table.setItem(i, 0, QTableWidgetItem(metric))
            self.results_table.setItem(i, 1, QTableWidgetItem("--"))
        
        # Đồ thị kết quả
        self.plot_canvas = BacktestPlot(width=8, height=4)
        
        results_layout.addWidget(self.results_table)
        results_layout.addWidget(self.plot_canvas)
        
        layout.addWidget(results_group)
    
    def on_strategy_changed(self, index):
        """Xử lý khi chiến lược thay đổi"""
        if index == 0:  # Moving Average
            self.ma_group.setVisible(True)
            self.rsi_group.setVisible(False)
        else:  # RSI
            self.ma_group.setVisible(False)
            self.rsi_group.setVisible(True)
    
    def run_backtest(self):
        """Chạy backtest với cấu hình đã chọn"""
        try:
            self.run_btn.setEnabled(False)
            self.run_btn.setText("Đang chạy...")
            
            # Lấy thông số từ giao diện
            strategy = self.strategy_combo.currentText()
            symbol = self.symbol_edit.text()
            timeframe = self.timeframe_combo.currentText()
            start_date = self.start_date.date().toString("yyyy-MM-dd")
            end_date = self.end_date.date().toString("yyyy-MM-dd")
            
            # Khởi tạo tham số chiến lược
            params = {}
            if strategy == "Moving Average Crossover":
                strategy_name = "moving_average"
                params = {
                    'short_window': self.short_ma_input.value(),
                    'long_window': self.long_ma_input.value()
                }
            else:  # RSI
                strategy_name = "rsi"
                params = {
                    'period': self.rsi_period_input.value(),
                    'overbought': self.rsi_overbought_input.value(),
                    