from PyQt5.QtWidgets import (QWidget, QFormLayout, QComboBox, QDoubleSpinBox,
                            QPushButton, QHBoxLayout, QLabel, QMessageBox)
from utils.logger import logger

class TradingParamsWidget(QWidget):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.initUI()
        self.load_settings()
        
    def initUI(self):
        layout = QFormLayout(self)
        
        # Cặp tiền - điều chỉnh thành HBoxLayout để thêm nút bên cạnh
        symbol_layout = QHBoxLayout()
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTCUSDT", "ETHUSDT", "BNBUSDT", "DOGEUSDT", "XRPUSDT", "FLOKIUSDT"])
        symbol_layout.addWidget(self.symbol_combo)
        
        # Thêm nút chọn từ số dư spot
        self.select_from_spot_btn = QPushButton("Chọn từ số dư spot")
        self.select_from_spot_btn.setToolTip("Hiển thị các cặp giao dịch từ số dư spot của bạn")
        self.select_from_spot_btn.clicked.connect(self.show_spot_balances_dialog)
        symbol_layout.addWidget(self.select_from_spot_btn)
        
        layout.addRow("Cặp tiền:", symbol_layout)
        
        # Số lượng
        self.quantity_input = QDoubleSpinBox()
        self.quantity_input.setRange(0.0001, 1000000)
        self.quantity_input.setDecimals(4)
        layout.addRow("Số lượng mặc định:", self.quantity_input)
        
        # Nút Lưu
        self.save_btn = QPushButton("Lưu thiết lập")
        self.save_btn.clicked.connect(self.save_settings)
        layout.addRow("", self.save_btn)
        
        # Thêm label trạng thái
        self.status_label = QLabel("")
        layout.addRow("", self.status_label)
        
    def load_settings(self):
        trading_params = self.bot_controller.get_trading_params()
        if trading_params:
            # Tìm index của symbol trong combo box
            index = self.symbol_combo.findText(trading_params.get('symbol', 'BTCUSDT'))
            if index >= 0:
                self.symbol_combo.setCurrentIndex(index)
            
            # Kiểm tra và xử lý khi quantity là None
            quantity = trading_params.get('quantity', 1)
            if quantity is not None:
                self.quantity_input.setValue(quantity)
            else:
                # Sử dụng giá trị mặc định nếu quantity là None
                self.quantity_input.setValue(0.001)
                logger.debug("Quantity được trả về là None, sử dụng giá trị mặc định 0.001")
            
    def save_settings(self):
        symbol = self.symbol_combo.currentText()
        quantity = self.quantity_input.value()
        
        result = self.bot_controller.save_trading_params(symbol, quantity)
        
        if result:
            QMessageBox.information(self, "Thành công", "Thiết lập giao dịch đã được lưu.")
        else:
            QMessageBox.warning(self, "Lỗi", "Không thể lưu thiết lập giao dịch.")
            
    def show_spot_balances_dialog(self):
        """Hiển thị dialog chọn cặp giao dịch từ số dư spot"""
        try:
            from gui.dialogs.spot_balances_dialog import SpotBalancesDialog
            dialog = SpotBalancesDialog(self.bot_controller, self)
            if dialog.exec_():
                # Nếu đã chọn cặp giao dịch, cập nhật UI
                if dialog.selected_pair:
                    # Tìm index hoặc thêm vào combo box nếu không tìm thấy
                    index = self.symbol_combo.findText(dialog.selected_pair)
                    if index >= 0:
                        self.symbol_combo.setCurrentIndex(index)
                    else:
                        self.symbol_combo.addItem(dialog.selected_pair)
                        self.symbol_combo.setCurrentText(dialog.selected_pair)
                    
                    # Hiển thị thông báo đã chọn
                    self.status_label.setText(f"Đã chọn cặp giao dịch {dialog.selected_pair} từ số dư spot")
                    self.status_label.setStyleSheet("color: green")
        except Exception as e:
            logger.error(f"Lỗi khi mở dialog số dư spot: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể mở dialog số dư spot: {str(e)}")
