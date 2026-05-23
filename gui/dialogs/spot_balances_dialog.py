from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTableWidget, 
                            QTableWidgetItem, QPushButton, QLabel, QHeaderView,
                            QMessageBox, QApplication, QProgressBar)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QColor, QBrush
from utils.logger import logger

class DataLoadThread(QThread):
    """Thread để tải dữ liệu số dư spot không làm đơ giao diện"""
    data_loaded = pyqtSignal(list, str)
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
    def run(self):
        try:
            pairs = self.bot_controller.get_available_trading_pairs()
            self.data_loaded.emit(pairs, "")
        except Exception as e:
            logger.error(f"Lỗi khi tải dữ liệu số dư spot: {e}")
            self.data_loaded.emit([], str(e))

class SpotBalancesDialog(QDialog):
    """Dialog hiển thị số dư spot và chọn cặp giao dịch để chạy demo"""
    
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.selected_pair = None
        self.initUI()
        
    def initUI(self):
        self.setWindowTitle("Chọn cặp tiền từ số dư spot")
        self.setMinimumWidth(800)
        self.setMinimumHeight(500)
        
        layout = QVBoxLayout(self)
        
        # Tiêu đề
        title_label = QLabel("Số dư spot và các cặp có thể giao dịch")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title_label)
        
        # Mô tả
        description = QLabel("Chọn cặp tiền từ số dư spot của bạn để chạy demo")
        description.setWordWrap(True)
        layout.addWidget(description)
        
        # Bảng số dư spot
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Symbol", "Asset", "Balance", "USDT Value", "Current Price", "Volume 24h"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        layout.addWidget(self.table)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("Đang tải dữ liệu từ Binance...")
        layout.addWidget(self.status_label)
        
        # Buttons
        buttons_layout = QHBoxLayout()
        
        self.select_btn = QPushButton("Chọn cặp giao dịch")
        self.select_btn.clicked.connect(self.select_trading_pair)
        self.select_btn.setEnabled(False)  # Disable until data is loaded
        buttons_layout.addWidget(self.select_btn)
        
        self.refresh_btn = QPushButton("Làm mới")
        self.refresh_btn.clicked.connect(self.load_data)
        self.refresh_btn.setEnabled(False)  # Disable until data is loaded
        buttons_layout.addWidget(self.refresh_btn)
        
        self.cancel_btn = QPushButton("Hủy")
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)
        
        buttons_layout.addStretch(1)
        layout.addLayout(buttons_layout)
        
        # Load dữ liệu khi khởi tạo dialog
        self.load_data()
    
    def load_data(self):
        """Tải dữ liệu vào bảng"""
        # Disable buttons during loading
        self.select_btn.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        
        # Clear table
        self.table.setRowCount(0)
        
        # Show loading indicator
        self.progress_bar.setVisible(True)
        self.status_label.setText("Đang tải dữ liệu từ Binance...")
        
        # Start loading thread
        self.load_thread = DataLoadThread(self.bot_controller)
        self.load_thread.data_loaded.connect(self.on_data_loaded)
        self.load_thread.start()
    
    def on_data_loaded(self, pairs, error_message):
        """Xử lý khi dữ liệu đã được tải"""
        # Hide loading indicator
        self.progress_bar.setVisible(False)
        
        # Enable buttons
        self.refresh_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        
        if error_message:
            self.status_label.setText(f"Lỗi: {error_message}")
            return
        
        try:
            # Update table with data
            self.table.setRowCount(len(pairs))
            
            if pairs:
                self.select_btn.setEnabled(True)
                self.status_label.setText(f"Đã tìm thấy {len(pairs)} cặp giao dịch khả dụng")
                
                # Fill table with data
                for row, pair in enumerate(pairs):
                    # Symbol
                    self.table.setItem(row, 0, QTableWidgetItem(pair['symbol']))
                    # Asset
                    self.table.setItem(row, 1, QTableWidgetItem(pair['asset']))
                    # Balance
                    balance_item = QTableWidgetItem(f"{pair['balance']:.8f}")
                    balance_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    self.table.setItem(row, 2, balance_item)
                    # USDT Value
                    value_item = QTableWidgetItem(f"${pair['usd_value']:.2f}")
                    value_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    self.table.setItem(row, 3, value_item)
                    # Current Price
                    price_item = QTableWidgetItem(f"${pair['price']:.8f}")
                    price_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    self.table.setItem(row, 4, price_item)
                    # Volume 24h
                    volume_item = QTableWidgetItem(f"${pair['volume_24h']:,.2f}")
                    volume_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    self.table.setItem(row, 5, volume_item)
            else:
                self.status_label.setText("Không tìm thấy cặp giao dịch nào từ số dư spot của bạn")
        except Exception as e:
            logger.error(f"Lỗi khi hiển thị dữ liệu số dư spot: {e}")
            self.status_label.setText(f"Lỗi khi hiển thị dữ liệu: {str(e)}")
    
    def select_trading_pair(self):
        """Chọn cặp giao dịch để chạy demo"""
        selected_rows = self.table.selectionModel().selectedRows()
        
        if not selected_rows:
            QMessageBox.warning(self, "Chưa chọn cặp giao dịch", 
                                "Vui lòng chọn một cặp giao dịch từ danh sách.")
            return
            
        selected_row = selected_rows[0].row()
        
        # Lấy thông tin cặp giao dịch đã chọn
        symbol = self.table.item(selected_row, 0).text()
        asset = self.table.item(selected_row, 1).text()
        
        # Hiển thị xác nhận
        reply = QMessageBox.question(self, 
                                    "Xác nhận cặp giao dịch", 
                                    f"Bạn có chắc chắn muốn sử dụng cặp {symbol} ({asset}) cho bot không?",
                                    QMessageBox.Yes | QMessageBox.No, 
                                    QMessageBox.No)
                                    
        if reply == QMessageBox.Yes:
            # Cập nhật cặp giao dịch trong bot
            success = self.bot_controller.save_trading_params(symbol, None)
            
            if success:
                QMessageBox.information(self, "Thành công", 
                                        f"Đã cập nhật cặp giao dịch thành {symbol}.\nBot sẽ tự động tính toán số lượng giao dịch dựa trên cài đặt quản lý rủi ro.")
                self.selected_pair = symbol
                self.accept()  # Đóng dialog với kết quả thành công
            else:
                QMessageBox.warning(self, "Lỗi",
                                f"Không thể cập nhật cặp giao dịch. Vui lòng thử lại.")
