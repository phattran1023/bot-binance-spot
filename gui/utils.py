from PyQt5.QtWidgets import QLabel, QPushButton
from PyQt5.QtGui import QFont, QIcon, QPixmap
from PyQt5.QtCore import Qt

def create_label(text, bold=False, size=None):
    """Tạo label với kiểu định dạng"""
    label = QLabel(text)
    
    font = label.font()
    if bold:
        font.setBold(True)
    if size:
        font.setPointSize(size)
    
    label.setFont(font)
    return label

def create_button(text, icon_path=None, callback=None):
    """Tiện ích tạo nút có icon và callback"""
    button = QPushButton(text)
    if icon_path:
        button.setIcon(QIcon(icon_path))
    if callback:
        button.clicked.connect(callback)
    return button

class StyleSheet:
    """Các stylesheet cho ứng dụng"""
    
    # Main window style
    MAIN_STYLE = """
        QMainWindow {
            background-color: #f0f0f0;
        }
        
        QTabWidget::pane {
            border: 1px solid #cccccc;
            background-color: white;
            border-radius: 3px;
        }
        
        QTabBar::tab {
            background-color: #e5e5e5;
            padding: 8px 15px;
            min-width: 100px;
        }
        
        QTabBar::tab:selected {
            background-color: white;
            border-bottom: 2px solid #3584e4;
        }
        
        QPushButton {
            background-color: #4a86e8;
            color: white;
            padding: 5px 10px;
            border: none;
            border-radius: 3px;
        }
        
        QPushButton:hover {
            background-color: #3a76d8;
        }
        
        QPushButton:pressed {
            background-color: #2a66c8;
        }
        
        QPushButton:disabled {
            background-color: #cccccc;
        }
        
        QGroupBox {
            font-weight: bold;
            border: 1px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            background-color: white;
        }
        
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top center;
            padding: 0 3px;
            color: #3584e4;
            font-weight: bold;
            left: 10px;
            padding: 0 5px 0 5px;
        }
        
        QTableWidget {
            gridline-color: #e5e5e5;
            selection-background-color: #e5e5e5;
            alternate-background-color: #f5f5f5;
        }
        
        QTableWidget::item:selected {
            color: black;
        }
        
        QHeaderView::section {
            background-color: #e0e0e0;
            padding: 5px;
            border: 1px solid #d0d0d0;
            font-weight: bold;
        }
    """
