from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, 
                            QTableWidgetItem, QPushButton, QGroupBox, QHeaderView,
                            QDialog, QFormLayout, QDoubleSpinBox, QDialogButtonBox,
                            QTabWidget, QCheckBox, QMessageBox, QInputDialog)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
from gui.utils import create_label, StyleSheet, add_help_button

class ModifyPositionDialog(QDialog):
    def __init__(self, position, parent=None):
        super().__init__(parent)
        self.position = position
        self.initUI()

    def initUI(self):
        is_short = self.position.direction == 'SHORT'
        direction_text = "SHORT" if is_short else "LONG"
        self.setWindowTitle(f"Điều chỉnh vị thế - {self.position.symbol} ({direction_text})")
        self.setMinimumWidth(400)

        layout = QFormLayout(self)

        ep = self.position.entry_price

        # Stop Loss — SHORT: SL nam tren entry, LONG: SL nam duoi entry
        self.sl_spinbox = QDoubleSpinBox()
        self.sl_spinbox.setDecimals(8)
        if is_short:
            self.sl_spinbox.setRange(ep * 1.001, ep * 2)
            self.sl_spinbox.setSingleStep(ep * 0.001)
        else:
            self.sl_spinbox.setRange(0, ep * 0.999)
            self.sl_spinbox.setSingleStep(ep * 0.001)
        if self.position.stop_loss:
            self.sl_spinbox.setValue(self.position.stop_loss)
        elif is_short:
            self.sl_spinbox.setValue(ep * 1.02)  # Default 2% tren entry
        else:
            self.sl_spinbox.setValue(ep * 0.98)  # Default 2% duoi entry
        layout.addRow("Stop Loss:", self.sl_spinbox)

        # Take Profit — SHORT: TP nam duoi entry, LONG: TP nam tren entry
        self.tp_spinbox = QDoubleSpinBox()
        self.tp_spinbox.setDecimals(8)
        if is_short:
            self.tp_spinbox.setRange(0, ep * 0.999)
            self.tp_spinbox.setSingleStep(ep * 0.001)
        else:
            self.tp_spinbox.setRange(ep * 1.001, ep * 2)
            self.tp_spinbox.setSingleStep(ep * 0.001)
        if self.position.take_profit:
            self.tp_spinbox.setValue(self.position.take_profit)
        elif is_short:
            self.tp_spinbox.setValue(ep * 0.96)  # Default 4% duoi entry
        else:
            self.tp_spinbox.setValue(ep * 1.04)  # Default 4% tren entry
        layout.addRow("Take Profit:", self.tp_spinbox)

        # Trailing Stop
        self.ts_checkbox = QCheckBox("Sử dụng Trailing Stop")
        self.ts_checkbox.setChecked(self.position.trailing_stop)
        layout.addRow("", self.ts_checkbox)

        # Buttons
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addRow(self.button_box)

    def get_values(self):
        """Trả về giá trị đã cập nhật"""
        return {
            'stop_loss': self.sl_spinbox.value(),
            'take_profit': self.tp_spinbox.value(),
            'trailing_stop': self.ts_checkbox.isChecked()
        }

class PositionsWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo bảng vị thế
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["ID", "Symbol", "Hướng", "Entry Price", "Quantity", "Value", "Current P&L", "Status"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.table)
        
        # Các nút chức năng
        button_layout = QHBoxLayout()
        
        self.close_btn = QPushButton("Đóng vị thế đã chọn")
        self.close_btn.clicked.connect(self.close_selected_position)
        button_layout.addWidget(self.close_btn)
        
        self.modify_btn = QPushButton("Điều chỉnh SL/TP")
        self.modify_btn.clicked.connect(self.modify_selected_position)
        button_layout.addWidget(self.modify_btn)
        
        # Thêm nút đóng vị thế có lời
        self.close_profitable_btn = QPushButton("Đóng vị thế có lời")
        self.close_profitable_btn.clicked.connect(self.close_profitable_positions)
        self.close_profitable_btn.setStyleSheet("background-color: #4CAF50; color: white;")
        button_layout.addWidget(self.close_profitable_btn)
        
        layout.addLayout(button_layout)
        
        # Thêm nút đóng khẩn cấp tất cả vị thế riêng biệt
        emergency_layout = QHBoxLayout()
        
        self.emergency_btn = QPushButton("⚠️ ĐÓNG TẤT CẢ KHẨN CẤP ⚠️")
        self.emergency_btn.setStyleSheet("background-color: #f44336; color: white; font-weight: bold; padding: 5px;")
        self.emergency_btn.clicked.connect(self.emergency_close_all)
        emergency_layout.addWidget(self.emergency_btn)
        
        layout.addLayout(emergency_layout)
        
    def update_positions(self):
        """Cập nhật thông tin vị thế"""
        open_positions = self.bot_controller.get_open_positions()
        
        # Lưu vị thế đang được chọn (nếu có)
        selected_position_id = None
        selected_row = self.table.currentRow()
        if selected_row >= 0:
            selected_position_id = self.table.item(selected_row, 0).text()
            
        # Xóa dữ liệu cũ
        self.table.setRowCount(0)
        
        # Đổ dữ liệu mới
        for row, position in enumerate(open_positions):
            self.table.insertRow(row)

            self.table.setItem(row, 0, QTableWidgetItem(position.position_id))
            self.table.setItem(row, 1, QTableWidgetItem(position.symbol))

            # Huong (LONG/SHORT) voi mau sac
            direction = getattr(position, 'direction', 'LONG')
            dir_item = QTableWidgetItem(direction)
            if direction == 'LONG':
                dir_item.setForeground(QBrush(QColor("#27ae60")))
            else:
                dir_item.setForeground(QBrush(QColor("#e74c3c")))
            font = dir_item.font()
            font.setBold(True)
            dir_item.setFont(font)
            self.table.setItem(row, 2, dir_item)

            self.table.setItem(row, 3, QTableWidgetItem(str(position.entry_price)))
            self.table.setItem(row, 4, QTableWidgetItem(str(position.quantity)))
            self.table.setItem(row, 5, QTableWidgetItem(f"${position.value:.2f}"))

            # P&L với màu sắc
            pnl_item = QTableWidgetItem(f"${position.pnl:.2f} ({position.pnl_percent:.2f}%)")

            if position.pnl > 0:
                pnl_item.setForeground(QBrush(QColor("green")))
            elif position.pnl < 0:
                pnl_item.setForeground(QBrush(QColor("red")))
            else:
                pnl_item.setForeground(QBrush(QColor("black")))

            self.table.setItem(row, 6, pnl_item)

            status_text = f"OPEN ({direction})"

            # Mặc định là 8 chữ số thập phân
            decimals = 8

            if position.entry_price >= 1000:
                decimals = 2
            elif position.entry_price >= 100:
                decimals = 3
            elif position.entry_price >= 1:
                decimals = 4

            price_format = f"{{:.{decimals}f}}"

            if position.trailing_stop and position.trailing_stop_price:
                status_text += f" (TS: {price_format.format(position.trailing_stop_price)})"
            if position.stop_loss:
                status_text += f" (SL: {price_format.format(position.stop_loss)})"
            if position.take_profit:
                status_text += f" (TP: {price_format.format(position.take_profit)})"

            self.table.setItem(row, 7, QTableWidgetItem(status_text))
        
        # Khôi phục lại vị thế được chọn
        if selected_position_id:
            # Tìm lại hàng có position_id tương ứng
            for row in range(self.table.rowCount()):
                if self.table.item(row, 0).text() == selected_position_id:
                    self.table.selectRow(row)
                    break
    
    def close_selected_position(self):
        """Đóng vị thế đã chọn"""
        selected_row = self.table.currentRow()
        if selected_row >= 0:
            position_id = self.table.item(selected_row, 0).text()
            current_price = self.bot_controller.current_price
            
            if current_price > 0:
                self.bot_controller.position_manager.close_position(position_id, current_price)
                self.update_positions()
    
    def close_profitable_positions(self):
        """Đóng các vị thế có lời"""
        # Hiển thị dialog để chọn phần trăm lợi nhuận tối thiểu
        min_profit, ok = QInputDialog.getDouble(
            self, "Đóng vị thế có lời", 
            "Lợi nhuận % tối thiểu:", 
            value=0.5, min=0.1, max=100, decimals=1
        )
        
        if not ok:
            return
            
        # Xác nhận hành động
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Question)
        msg_box.setText(f"Bạn có chắc muốn đóng tất cả vị thế có lời từ {min_profit}% trở lên?")
        msg_box.setWindowTitle("Xác nhận")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setDefaultButton(QMessageBox.No)
        
        if msg_box.exec() == QMessageBox.Yes:
            # Gọi đến phương thức trong position_controller
            result = self.bot_controller.position_controller.close_profitable_positions(min_profit_percent=min_profit)
            
            # Hiển thị kết quả
            if result > 0:
                QMessageBox.information(self, "Thành công", f"Đã đóng {result} vị thế có lời từ {min_profit}%.")
            else:
                QMessageBox.information(self, "Thông báo", f"Không có vị thế nào có lời từ {min_profit}%.")
                
            # Cập nhật bảng vị thế
            self.update_positions()
    
    def emergency_close_all(self):
        """Đóng tất cả vị thế khẩn cấp"""
        # Xác nhận hành động bằng MessageBox đặc biệt
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setText("⚠️ CẢNH BÁO KHẨN CẤP ⚠️")
        msg_box.setInformativeText("Hành động này sẽ đóng TẤT CẢ VỊ THẾ ngay lập tức!\nBạn có chắc chắn muốn tiếp tục?")
        msg_box.setWindowTitle("Xác nhận đóng tất cả vị thế")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setDefaultButton(QMessageBox.No)
        msg_box.setStyleSheet("QLabel{color: red; font-weight: bold;}")
        
        # Nếu người dùng xác nhận
        if msg_box.exec() == QMessageBox.Yes:
            # Thực hiện đóng tất cả vị thế
            result = self.bot_controller.position_controller.emergency_close_all_positions()
            
            # Xử lý kết quả
            if result['success']:
                QMessageBox.information(
                    self, 
                    "Đóng vị thế thành công", 
                    f"Đã đóng {result['closed_count']}/{result['total_positions']} vị thế."
                )
            else:
                # Hiển thị thông báo chi tiết nếu có lỗi
                failed_message = ""
                if result['failed_count'] > 0:
                    failed_message = f"\n\nKhông thể đóng {result['failed_count']} vị thế:"
                    for pos in result['positions_failed'][:5]:  # Chỉ hiển thị tối đa 5 lỗi
                        failed_message += f"\n- {pos}"
                    if len(result['positions_failed']) > 5:
                        failed_message += f"\n... và {len(result['positions_failed']) - 5} vị thế khác"
                
                QMessageBox.warning(
                    self, 
                    "Đóng vị thế không hoàn tất", 
                    f"Đã đóng {result['closed_count']}/{result['total_positions']} vị thế.{failed_message}"
                )
            
            # Cập nhật bảng vị thế
            self.update_positions()
            
    def modify_selected_position(self):
        """Hiển thị dialog để điều chỉnh SL/TP"""
        selected_row = self.table.currentRow()
        if selected_row >= 0:
            position_id = self.table.item(selected_row, 0).text()
            position = self.bot_controller.position_manager.get_position_by_id(position_id)

            if position and position.status == "OPEN":
                dialog = ModifyPositionDialog(position, self)
                result = dialog.exec_()

                if result == QDialog.Accepted:
                    values = dialog.get_values()
                    mgr = self.bot_controller.position_manager

                    # Huy SL/TP cu tren Binance
                    mgr._cancel_sl_tp_orders(position)

                    # Cap nhat gia tri moi
                    position.stop_loss = values['stop_loss']
                    position.take_profit = values['take_profit']
                    position.trailing_stop = values['trailing_stop']
                    position.trailing_stop_price = position.stop_loss if position.trailing_stop else None

                    # Dat SL/TP moi len Binance
                    mgr._place_sl_tp_orders(position)

                    mgr.save_positions()
                    self.update_positions()
                    QMessageBox.information(self, "Thành công", "Đã cập nhật SL/TP lên Binance")


class PositionHistoryWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo bảng vị thế đã đóng
        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels([
            "ID", "Symbol", "Hướng", "Entry Price", "Exit Price", "Quantity",
            "Entry Time", "Exit Time", "P&L"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)

        layout.addWidget(self.table)

        # Nút xóa lịch sử
        button_layout = QHBoxLayout()
        self.clear_history_btn = QPushButton("Xóa lịch sử vị thế")
        self.clear_history_btn.setStyleSheet("background-color: #e67e22; color: white;")
        self.clear_history_btn.clicked.connect(self.clear_history)
        button_layout.addStretch()
        button_layout.addWidget(self.clear_history_btn)
        layout.addLayout(button_layout)
        
    def clear_history(self):
        """Xóa toàn bộ lịch sử vị thế đã đóng"""
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Warning)
        msg_box.setText("Bạn có chắc muốn xóa TOÀN BỘ lịch sử vị thế đã đóng?")
        msg_box.setInformativeText("Hành động này không thể hoàn tác.")
        msg_box.setWindowTitle("Xác nhận xóa lịch sử")
        msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        msg_box.setDefaultButton(QMessageBox.No)

        if msg_box.exec() == QMessageBox.Yes:
            removed = self.bot_controller.clear_closed_positions()
            QMessageBox.information(self, "Thành công", f"Đã xóa {removed} vị thế khỏi lịch sử.")
            self.update_history()

    def update_history(self):
        """Cập nhật lịch sử vị thế đã đóng"""
        closed_positions = self.bot_controller.get_closed_positions()
        
        # Xóa dữ liệu cũ
        self.table.setRowCount(0)
        
        # Đổ dữ liệu mới
        for row, position in enumerate(closed_positions):
            self.table.insertRow(row)
            
            self.table.setItem(row, 0, QTableWidgetItem(position.position_id))
            self.table.setItem(row, 1, QTableWidgetItem(position.symbol))

            # Huong (LONG/SHORT) voi mau sac
            direction = getattr(position, 'direction', 'LONG')
            dir_item = QTableWidgetItem(direction)
            if direction == 'LONG':
                dir_item.setForeground(QBrush(QColor("#27ae60")))
            else:
                dir_item.setForeground(QBrush(QColor("#e74c3c")))
            font = dir_item.font()
            font.setBold(True)
            dir_item.setFont(font)
            self.table.setItem(row, 2, dir_item)

            self.table.setItem(row, 3, QTableWidgetItem(str(position.entry_price)))
            self.table.setItem(row, 4, QTableWidgetItem(str(position.exit_price)))
            self.table.setItem(row, 5, QTableWidgetItem(str(position.quantity)))
            self.table.setItem(row, 6, QTableWidgetItem(position.entry_time))
            self.table.setItem(row, 7, QTableWidgetItem(position.exit_time))

            # P&L với màu sắc
            pnl_text = f"${position.pnl:.2f} ({position.pnl_percent:.2f}%)"
            pnl_item = QTableWidgetItem(pnl_text)
            if position.pnl > 0:
                pnl_item.setForeground(QBrush(QColor("green")))
            elif position.pnl < 0:
                pnl_item.setForeground(QBrush(QColor("red")))
            self.table.setItem(row, 8, pnl_item)


class PositionSummaryWidget(QGroupBox):
    def __init__(self, title, bot_controller, parent=None):
        super().__init__(title, parent)
        self.bot_controller = bot_controller
        self.initUI()
        
    def initUI(self):
        layout = QFormLayout(self)

        # Số lượng vị thế mở
        self.open_count_label = create_label("0", bold=True)
        layout.addRow("Vị thế đang mở:", self.open_count_label)

        # LONG / SHORT count
        self.direction_count_label = create_label("LONG: 0 | SHORT: 0")
        layout.addRow("Theo hướng:", self.direction_count_label)

        # Tổng giá trị danh nghĩa
        self.total_value_label = create_label("$0.00", bold=True)
        layout.addRow("Tổng giá trị (notional):", self.total_value_label)

        # Margin su dung
        self.total_margin_label = create_label("$0.00")
        layout.addRow("Margin sử dụng:", self.total_margin_label)

        # Tổng lãi/lỗ
        self.total_pnl_label = create_label("$0.00 (0.00%)", bold=True)
        layout.addRow("Tổng lãi/lỗ (theo margin):", self.total_pnl_label)

    def update_summary(self):
        """Cập nhật thông tin tóm tắt về vị thế"""
        position_data = self.bot_controller.get_position_data()

        open_positions = self.bot_controller.get_open_positions()
        long_count = sum(1 for p in open_positions if getattr(p, 'direction', 'LONG') == 'LONG')
        short_count = sum(1 for p in open_positions if getattr(p, 'direction', 'LONG') == 'SHORT')

        self.open_count_label.setText(str(position_data['open_count']))
        self.direction_count_label.setText(f"LONG: {long_count} | SHORT: {short_count}")
        self.total_value_label.setText(f"${position_data['total_value']:.2f}")
        self.total_margin_label.setText(f"${position_data.get('total_margin', 0):.2f}")

        pnl = position_data['total_pnl']
        pnl_percent = position_data['total_pnl_percent']

        pnl_text = f"${pnl:.2f} ({pnl_percent:.2f}%)"
        self.total_pnl_label.setText(pnl_text)

        if pnl > 0:
            self.total_pnl_label.setStyleSheet("color: green; font-weight: bold;")
        elif pnl < 0:
            self.total_pnl_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.total_pnl_label.setStyleSheet("font-weight: bold;")


class PositionsTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
        # Cập nhật dữ liệu định kỳ
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(2000)  # Cập nhật mỗi 2 giây
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Header with help button
        header_layout = QHBoxLayout()
        title_label = QLabel("Quản lý vị thế")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.positions")
        
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Widget tóm tắt
        self.summary = PositionSummaryWidget("Tóm tắt vị thế", self.bot_controller)
        layout.addWidget(self.summary)
        
        # Tabs cho vị thế đang mở và lịch sử
        position_tabs = QTabWidget()
        
        # Tab vị thế đang mở
        self.open_positions = PositionsWidget("Vị thế đang mở", self.bot_controller)
        position_tabs.addTab(self.open_positions, "Vị thế đang mở")
        
        # Tab lịch sử vị thế
        self.position_history = PositionHistoryWidget("Lịch sử vị thế", self.bot_controller)
        position_tabs.addTab(self.position_history, "Lịch sử vị thế")
        
        layout.addWidget(position_tabs, stretch=1)
        
        # Cập nhật dữ liệu ban đầu
        self.update_data()
        
    def update_data(self):
        """Cập nhật tất cả dữ liệu"""
        self.summary.update_summary()
        self.open_positions.update_positions()
        self.position_history.update_history()