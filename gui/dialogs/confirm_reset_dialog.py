from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QDialogButtonBox, QCheckBox)
from PyQt5.QtCore import Qt

class ConfirmResetDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Xác nhận Reset")
        self.setMinimumWidth(400)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Warning message
        warning_label = QLabel("⚠️ CẢNH BÁO: Bạn sắp xóa dữ liệu giao dịch!")
        warning_label.setStyleSheet("font-weight: bold; color: red;")
        layout.addWidget(warning_label)
        
        # Explanation
        explanation = QLabel(
            "Hành động này sẽ xóa lịch sử giao dịch, vị thế và tín hiệu. "
            "Dữ liệu cũ sẽ được sao lưu nhưng không thể được khôi phục trong phiên này.\n\n"
            "Vui lòng chọn những gì bạn muốn xóa:"
        )
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
        
        # Checkboxes
        self.trades_checkbox = QCheckBox("Lịch sử giao dịch")
        self.trades_checkbox.setChecked(True)
        layout.addWidget(self.trades_checkbox)
        
        self.positions_checkbox = QCheckBox("Vị thế và P&L")
        self.positions_checkbox.setChecked(True)
        layout.addWidget(self.positions_checkbox)
        
        self.signals_checkbox = QCheckBox("Tín hiệu gần đây")
        self.signals_checkbox.setChecked(True)
        layout.addWidget(self.signals_checkbox)
        
        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
    
    def get_selections(self):
        """Return what should be reset"""
        return {
            'trades': self.trades_checkbox.isChecked(),
            'positions': self.positions_checkbox.isChecked(),
            'signals': self.signals_checkbox.isChecked()
        }
