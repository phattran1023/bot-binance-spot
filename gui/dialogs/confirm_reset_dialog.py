from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QCheckBox, QDialogButtonBox, 
                            QLabel, QGroupBox)
from PyQt5.QtCore import Qt

class ConfirmResetDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Xác nhận reset dữ liệu")
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Thêm thông báo cảnh báo
        warning_label = QLabel("Cảnh báo: Hành động này sẽ xóa vĩnh viễn dữ liệu được chọn!")
        warning_label.setStyleSheet("color: red; font-weight: bold;")
        layout.addWidget(warning_label)
        
        # Thêm mô tả
        description_label = QLabel("Vui lòng chọn dữ liệu bạn muốn reset:")
        layout.addWidget(description_label)
        
        # Tạo group box chứa các tùy chọn
        selection_group = QGroupBox("Dữ liệu cần reset")
        selection_layout = QVBoxLayout(selection_group)
        
        # Các tùy chọn reset
        self.trades_checkbox = QCheckBox("Lịch sử giao dịch")
        self.trades_checkbox.setChecked(True)
        selection_layout.addWidget(self.trades_checkbox)
        
        self.positions_checkbox = QCheckBox("Vị thế và trạng thái")
        self.positions_checkbox.setChecked(True)
        selection_layout.addWidget(self.positions_checkbox)
        
        self.signals_checkbox = QCheckBox("Tín hiệu đã ghi nhận")
        self.signals_checkbox.setChecked(True)
        selection_layout.addWidget(self.signals_checkbox)
        
        layout.addWidget(selection_group)
        
        # Thêm mô tả về hậu quả
        consequence_label = QLabel("Lưu ý: Dữ liệu đã xóa không thể khôi phục. Bot sẽ bắt đầu ghi nhận dữ liệu mới.")
        consequence_label.setWordWrap(True)
        layout.addWidget(consequence_label)
        
        # Thêm các nút OK và Cancel
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
    def get_selections(self):
        """Trả về dict chứa các lựa chọn của người dùng"""
        return {
            'trades': self.trades_checkbox.isChecked(),
            'positions': self.positions_checkbox.isChecked(),
            'signals': self.signals_checkbox.isChecked()
        }
