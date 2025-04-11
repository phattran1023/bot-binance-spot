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
        
        # Thêm hiển thị số dư USDT
        self.balance_label = QLabel("0.00 USDT")
        self.balance_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        layout.addRow("Số dư USDT:", self.balance_label)
        
        # Thêm nút làm mới số dư
        self.refresh_balance_btn = QPushButton("Làm mới")
        self.refresh_balance_btn.setToolTip("Làm mới số dư USDT")
        self.refresh_balance_btn.clicked.connect(self.update_balance_display)
        layout.addRow("", self.refresh_balance_btn)
        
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
        
    def update_balance_display(self):
        """Cập nhật hiển thị số dư USDT"""
        try:
            # Lấy số dư USDT từ bot controller
            usdt_balance = self.bot_controller.get_usdt_balance()
            
            # Kiểm tra xem bot có đang ở chế độ DEMO không
            mode_info = self.bot_controller.get_mode()
            # Nếu mode_info là dictionary, lấy giá trị is_demo
            if isinstance(mode_info, dict):
                is_demo = mode_info.get('is_demo', True)
            else:
                # Nếu mode_info là boolean, sử dụng trực tiếp
                is_demo = mode_info
            
            if is_demo:
                # Nếu ở chế độ DEMO, hiển thị thông báo
                self.balance_label.setText("Chế độ DEMO")
                self.balance_label.setStyleSheet("font-weight: bold; color: orange;")
            else:
                # Định dạng số dư với 2 số thập phân
                balance_text = f"{usdt_balance:.2f} USDT"
                self.balance_label.setText(balance_text)
                self.balance_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
                
            return True
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật hiển thị số dư USDT: {e}")
            self.balance_label.setText("Lỗi kết nối")
            self.balance_label.setStyleSheet("font-weight: bold; color: red;")
            return False
            
    def showEvent(self, event):
        """Được gọi khi widget hiển thị, cập nhật số dư USDT"""
        super().showEvent(event)
        self.update_balance_display()
        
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
