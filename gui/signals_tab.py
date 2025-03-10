from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                           QTableWidget, QTableWidgetItem, QPushButton, 
                           QGroupBox, QHeaderView, QDoubleSpinBox, QFileDialog, QMessageBox)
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
            
            # Thêm thời gian
            time_item = QTableWidgetItem(signal.get('timestamp', ''))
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
            # Sửa: Định dạng giá với 8 chữ số thập phân
            price_item = QTableWidgetItem(f"{price:.8f}" if price else "")
            self.table.setItem(row, 3, price_item)
            
            # Thêm thông tin MA
            short_ma = signal.get('short_ma', 0)
            long_ma = signal.get('long_ma', 0)
            
            # Sửa: Định dạng thập phân cho các giá trị MA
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
    
    # Adding the missing method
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
                # Cập nhật bảng tín hiệu sau khi xóa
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
            # Mở hộp thoại chọn file
            file_dialog = QFileDialog()
            file_dialog.setNameFilter("JSON files (*.json)")
            file_dialog.setFileMode(QFileDialog.ExistingFile)
            
            if file_dialog.exec_():
                files = file_dialog.selectedFiles()
                if files:
                    filepath = files[0]
                    from analysis.signal_analyzer import SignalAnalyzer
                    
                    # Phân tích tín hiệu
                    analyzer = SignalAnalyzer()
                    if analyzer.load_from_file(filepath):
                        # Tạo báo cáo và đồ thị
                        report_path = analyzer.generate_report()
                        plots = analyzer.plot_signals()
                        
                        # Hiển thị thông báo thành công và mở báo cáo
                        reply = QMessageBox.information(
                            self,
                            "Phân tích tín hiệu thành công",
                            f"Đã tạo báo cáo phân tích tại:\n{report_path}\n\nBạn có muốn mở báo cáo ngay không?",
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.Yes
                        )
                        
                        if reply == QMessageBox.Yes:
                            # Mở báo cáo bằng trình duyệt mặc định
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
        # Lấy dữ liệu từ bot controller và cập nhật UI
        signals = self.bot_controller.get_signal_history()
        self.signal_history.update_signals(signals)
        
        market_data = self.bot_controller.get_market_data()
        self.manual_trading.update_info(market_data)

    def update_signals_table(self):
        """Cập nhật bảng tín hiệu giao dịch"""
        try:
            signals = self.bot_controller.get_signal_history()
            
            # Xóa dữ liệu cũ
            self.signals_table.setRowCount(0)
            
            # Đổ dữ liệu mới
            for row, signal in enumerate(reversed(signals)):  # Hiển thị tín hiệu mới nhất ở trên cùng
                self.signals_table.insertRow(row)
                
                # Thời gian
                time_item = QTableWidgetItem(signal.get('timestamp', ''))
                self.signals_table.setItem(row, 0, time_item)
                
                # Symbol
                symbol_item = QTableWidgetItem(signal.get('symbol', ''))
                self.signals_table.setItem(row, 1, symbol_item)
                
                # Tín hiệu
                signal_text = signal.get('signal', '')
                signal_item = QTableWidgetItem(signal_text)
                
                # Đổi màu tùy theo loại tín hiệu
                if signal_text == 'BUY':
                    signal_item.setForeground(QBrush(QColor("green")))
                elif signal_text == 'SELL':
                    signal_item.setForeground(QBrush(QColor("red")))
                    
                self.signals_table.setItem(row, 2, signal_item)
                
                # Giá - Sửa để hiển thị đúng định dạng số thập phân
                price = signal.get('price', 0)
                # Định dạng giá theo số thập phân với 8 chữ số sau dấu phẩy
                price_text = f"{price:.8f}"
                price_item = QTableWidgetItem(price_text)
                self.signals_table.setItem(row, 3, price_item)
                
        except Exception as e:
            print(f"Lỗi khi cập nhật bảng tín hiệu: {e}")

    def update_trades_table(self):
        """Cập nhật bảng giao dịch"""
        try:
            trades = self.bot_controller.get_recent_trades()
            
            # Xóa dữ liệu cũ
            self.trades_table.setRowCount(0)
            
            # Đổ dữ liệu mới
            for row, trade in enumerate(reversed(trades)):
                self.trades_table.insertRow(row)
                
                # Thời gian
                time_item = QTableWidgetItem(trade.get('timestamp', ''))
                self.trades_table.setItem(row, 0, time_item)
                
                # Symbol
                symbol_item = QTableWidgetItem(trade.get('symbol', ''))
                self.trades_table.setItem(row, 1, symbol_item)
                
                # Loại giao dịch
                side = trade.get('side', '')
                side_item = QTableWidgetItem(side)
                
                if side == 'BUY':
                    side_item.setForeground(QBrush(QColor("green")))
                else:
                    side_item.setForeground(QBrush(QColor("red")))
                    
                self.trades_table.setItem(row, 2, side_item)
                
                # Giá - Sửa để hiển thị đúng định dạng số thập phân
                price = trade.get('price', 0)
                price_text = f"{price:.8f}"
                self.trades_table.setItem(row, 3, QTableWidgetItem(price_text))
                
                # Số lượng - Cũng cần định dạng số thập phân nếu là số nhỏ
                quantity = trade.get('quantity', 0)
                quantity_text = f"{quantity:.8f}" if quantity < 0.1 else f"{quantity:.4f}"
                self.trades_table.setItem(row, 4, QTableWidgetItem(quantity_text))
                
        except Exception as e:
            print(f"Lỗi khi cập nhật bảng giao dịch: {e}")

    def update_pnl(self):
        """Cập nhật thông tin lãi/lỗ"""
        try:
            pnl_data = self.bot_controller.get_pnl_data()
            
            if pnl_data:
                total_buy = pnl_data.get('total_buy_value', 0)
                total_sell = pnl_data.get('total_sell_value', 0)
                pnl = pnl_data.get('pnl', 0)
                pnl_percent = pnl_data.get('pnl_percent', 0)
                
                # Cập nhật labels với định dạng số thập phân
                self.total_buy_value.setText(f"${total_buy:.2f}")
                self.total_sell_value.setText(f"${total_sell:.2f}")
                
                # Định dạng PNL với số thập phân và màu sắc
                pnl_text = f"${pnl:.2f} ({pnl_percent:.2f}%)"
                self.total_pnl_value.setText(pnl_text)
                
                if pnl > 0:
                    self.total_pnl_value.setStyleSheet("color: green; font-weight: bold;")
                elif pnl < 0:
                    self.total_pnl_value.setStyleSheet("color: red; font-weight: bold;")
                else:
                    self.total_pnl_value.setStyleSheet("font-weight: bold;")
                    
        except Exception as e:
            print(f"Lỗi khi cập nhật thông tin PnL: {e}")