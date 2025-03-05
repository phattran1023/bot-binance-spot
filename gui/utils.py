from PyQt5.QtWidgets import QLabel, QHBoxLayout, QPushButton, QWidget, QSizePolicy
from PyQt5.QtGui import QFont, QIcon, QPixmap
from PyQt5.QtCore import Qt
import os

from gui.dialogs.help_dialog import HelpDialog

class StyleSheet:
    HEADER = """
        QGroupBox { 
            font-weight: bold;
            border: 1px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 5px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
    """

def create_label(text, bold=False, size=None):
    """Create a label with optional formatting"""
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

def add_help_button(widget, layout, help_section):
    """Add a help button to a layout"""
    help_btn = QPushButton()
    help_btn.setFixedSize(22, 22)
    help_btn.setToolTip("Trợ giúp")
    
    # Thiết lập stylesheet riêng cho nút help để loại bỏ nền màu xanh
    help_btn.setStyleSheet("""
        QPushButton {
            background-color: transparent;
            border: none;
        }
        QPushButton:hover {
            background-color: #f0f0f0;
        }
    """)
    
    # Kiểm tra và tải biểu tượng trợ giúp
    icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'help_icon.png')
    if os.path.exists(icon_path):
        help_btn.setIcon(QIcon(icon_path))
    else:
        help_btn.setText("?")
    
    def show_help():
        dialog = HelpDialog(help_section, widget)
        dialog.exec_()
    
    help_btn.clicked.connect(show_help)
    layout.addWidget(help_btn)
    return help_btn

class HelpableWidget:
    """Mixin class to add help functionality to widgets"""
    def add_help_to_title(self, title, help_section):
        """Add a help button to a widget title"""
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        
        label = QLabel(title)
        font = label.font()
        font.setBold(True)
        label.setFont(font)
        
        layout.addWidget(label)
        add_help_button(self, layout, help_section)
        layout.addStretch()
        
        return container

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
    
    HEADER = """
        QGroupBox { 
            font-weight: bold;
            border: 1px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 5px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px;
        }
    """
