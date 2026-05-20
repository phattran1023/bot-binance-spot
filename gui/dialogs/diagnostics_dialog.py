from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QTableWidget, QTableWidgetItem, QPushButton,
                            QHeaderView, QTextEdit, QGroupBox, QGridLayout)
from PyQt5.QtGui import QColor, QBrush
from PyQt5.QtCore import Qt
import os

class DiagnosticsDialog(QDialog):
    """Dialog hiển thị kết quả chẩn đoán hệ thống"""
    
    def __init__(self, results, report_file=None, parent=None):
        super().__init__(parent)
        self.results = results
        self.report_file = report_file
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle("Kết quả chẩn đoán hệ thống")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        
        layout = QVBoxLayout(self)
        
        # Tiêu đề
        title_label = QLabel("Kết quả chẩn đoán hệ thống")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Thời gian chạy
        time_label = QLabel(f"Thời gian chạy: {self.results.get('timestamp', 'N/A')}")
        layout.addWidget(time_label)
        
        # Tóm tắt
        summary_label = QLabel(f"Tóm tắt: {self.results.get('summary', 'N/A')}")
        summary_label.setStyleSheet("font-weight: bold; margin: 10px 0;")
        layout.addWidget(summary_label)
        
        # Bảng kết quả chi tiết
        results_group = QGroupBox("Kết quả kiểm tra chi tiết")
        results_layout = QVBoxLayout(results_group)
        
        self.results_table = QTableWidget(0, 3)
        self.results_table.setHorizontalHeaderLabels(["Kiểm tra", "Kết quả", "Thông tin"])
        self.results_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        
        self.populate_results_table()
        results_layout.addWidget(self.results_table)
        
        layout.addWidget(results_group)
        
        # Thông tin báo cáo
        if self.report_file:
            report_label = QLabel(f"Báo cáo đã được lưu tại: {self.report_file}")
            report_label.setWordWrap(True)
            layout.addWidget(report_label)
        
        # Nút đóng
        button_layout = QHBoxLayout()
        close_button = QPushButton("Đóng")
        close_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        
        layout.addLayout(button_layout)
    
    def populate_results_table(self):
        """Điền dữ liệu vào bảng kết quả"""
        check_results = self.results.get('check_results', [])
        self.results_table.setRowCount(len(check_results))
        
        for i, check in enumerate(check_results):
            # Tên kiểm tra
            self.results_table.setItem(i, 0, QTableWidgetItem(check.get('test', 'Unknown')))
            
            # Kết quả (Pass/Fail)
            status_item = QTableWidgetItem("Đạt" if check.get('status', False) else "Lỗi")
            status_item.setForeground(QBrush(QColor("green" if check.get('status', False) else "red")))
            self.results_table.setItem(i, 1, status_item)
            
            # Thông tin
            self.results_table.setItem(i, 2, QTableWidgetItem(check.get('message', '')))
