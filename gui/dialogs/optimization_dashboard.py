from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
                            QLabel, QTableWidget, QTableWidgetItem, QHeaderView,
                            QComboBox, QMessageBox, QCheckBox)
from PyQt5.QtCore import Qt
import os
import json
from utils.logger import logger
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from backtest.optimization_recommender import OptimizationRecommender

class OptimizationDashboard(QDialog):
    """Dashboard để xem và so sánh kết quả backtests và đề xuất tối ưu hóa"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.recommender = OptimizationRecommender()
        self.results = []
        self.setupUI()
        self.load_backtest_results()
        
    def setupUI(self):
        self.setWindowTitle("Dashboard tối ưu hóa chiến lược")
        self.setMinimumSize(900, 600)
        
        layout = QVBoxLayout(self)
        
        # Tiêu đề
        title_label = QLabel("Dashboard phân tích và tối ưu hóa chiến lược")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        # Filter by strategy
        controls_layout.addWidget(QLabel("Chiến lược:"))
        self.strategy_filter = QComboBox()
        self.strategy_filter.addItems(["Tất cả", "Moving Average Crossover", "RSI"])
        self.strategy_filter.currentIndexChanged.connect(self.filter_results)
        controls_layout.addWidget(self.strategy_filter)
        
        # Filter by symbol
        controls_layout.addWidget(QLabel("Symbol:"))
        self.symbol_filter = QComboBox()
        self.symbol_filter.addItem("Tất cả")
        self.symbol_filter.currentIndexChanged.connect(self.filter_results)
        controls_layout.addWidget(self.symbol_filter)
        
        # Options
        self.show_only_best = QCheckBox("Chỉ hiển thị kết quả tốt nhất mỗi symbol")
        self.show_only_best.setChecked(True)
        self.show_only_best.stateChanged.connect(self.filter_results)
        controls_layout.addWidget(self.show_only_best)
        
        controls_layout.addStretch()
        
        # Refresh button
        refresh_button = QPushButton("Làm mới")
        refresh_button.clicked.connect(self.load_backtest_results)
        controls_layout.addWidget(refresh_button)
        
        layout.addLayout(controls_layout)
        
        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(10)
        self.results_table.setHorizontalHeaderLabels([
            "Chiến lược", "Symbol", "Timeframe", 
            "Win Rate", "Profit Factor", "Drawdown", 
            "# Trades", "PnL", "Điểm", "Tham số"
        ])
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.results_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.results_table.setSelectionMode(QTableWidget.SingleSelection)
        self.results_table.itemSelectionChanged.connect(self.on_result_selected)
        
        layout.addWidget(self.results_table)
        
        # Equity curve chart for selected result
        chart_layout = QHBoxLayout()
        
        # Left side