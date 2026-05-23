from PyQt5.QtWidgets import QLabel, QHBoxLayout, QPushButton, QWidget, QMessageBox
from PyQt5.QtWidgets import QGroupBox, QVBoxLayout, QFrame
from PyQt5.QtGui import QIcon
import os
import logging
import time
from binance.exceptions import BinanceAPIException

logger = logging.getLogger(__name__)

def create_label(text, bold=False, size=None, color=None):
    """Create a QLabel with specified styling"""
    label = QLabel(text)
    
    style = []
    if bold:
        style.append("font-weight: bold")
    if size:
        style.append(f"font-size: {size}px")
    if color:
        style.append(f"color: {color}")
        
    if style:
        label.setStyleSheet("; ".join(style))
        
    return label

def create_button(text, icon_path=None, callback=None):
    """Tiện ích tạo nút có icon và callback"""
    button = QPushButton(text)
    if icon_path:
        button.setIcon(QIcon(icon_path))
    if callback:
        button.clicked.connect(callback)
    return button

def create_separator(horizontal=True):
    """
    Tạo một đường phân cách trong giao diện
    
    Parameters:
    -----------
    horizontal : bool, default=True
        True để tạo đường phân cách ngang, False để tạo đường phân cách dọc
        
    Returns:
    --------
    QFrame
        Widget đường phân cách
    """
    separator = QFrame()
    if horizontal:
        separator.setFrameShape(QFrame.HLine)
    else:
        separator.setFrameShape(QFrame.VLine)
    separator.setFrameShadow(QFrame.Sunken)
    separator.setLineWidth(1)
    return separator

def create_group(title, layout=None):
    """
    Tạo một group box với tiêu đề
    
    Parameters:
    -----------
    title : str
        Tiêu đề của group box
    layout : QLayout, optional
        Layout đã tạo sẵn để đặt vào group box
        
    Returns:
    --------
    QGroupBox
        Group box đã tạo
    """
    group = QGroupBox(title)
    if layout is None:
        layout = QVBoxLayout()
    group.setLayout(layout)
    return group

def sync_binance_time(client):
    """
    Đồng bộ hóa thời gian hệ thống với thời gian máy chủ Binance.
    Giải quyết lỗi 'Timestamp for this request was ahead of the server's time'
    
    Parameters:
    -----------
    client : binance.client.Client
        Đối tượng client của Binance API
        
    Returns:
    --------
    bool
        True nếu đồng bộ hóa thành công, False nếu có lỗi
    """
    try:
        # Lấy thời gian của máy chủ Binance
        server_time = client.get_server_time()
        if not server_time or 'serverTime' not in server_time:
            logger.error("Không thể lấy thời gian máy chủ từ Binance API")
            return False
            
        # Tính toán độ lệch giữa thời gian máy chủ và thời gian máy tính
        server_time_ms = server_time['serverTime']
        local_time_ms = int(time.time() * 1000)
        time_offset = server_time_ms - local_time_ms
        
        # Lưu độ lệch thời gian vào client để sử dụng trong các request
        client.timestamp_offset = time_offset
        
        logger.info(f"Đã đồng bộ hóa thời gian với Binance: offset = {time_offset}ms")
        
        # Nếu độ lệch lớn hơn 1 giây, cảnh báo người dùng
        if abs(time_offset) > 1000:
            logger.warning(f"Thời gian hệ thống lệch {time_offset}ms so với máy chủ Binance. Đã điều chỉnh tự động.")
        
        return True
    except BinanceAPIException as e:
        logger.error(f"Lỗi khi đồng bộ hóa thời gian: {e}")
        return False
    except Exception as e:
        logger.error(f"Lỗi không xác định khi đồng bộ hóa thời gian: {e}")
        return False

def add_help_button(parent, layout, help_id):
    """
    Thêm nút trợ giúp vào layout
    
    Parameters:
    -----------
    parent : QWidget
        Widget cha
    layout : QLayout
        Layout để thêm nút trợ giúp
    help_id : str
        ID của mục trợ giúp cần hiển thị
    """
    help_btn = QPushButton()
    help_btn.setFixedSize(22, 22)
    help_btn.setToolTip("Trợ giúp")
    help_btn.setStyleSheet("""
        QPushButton {
            background-color: transparent;
            border: none;
        }
        QPushButton:hover {
            background-color: #f0f0f0;
        }
    """)
    
    # Tìm icon trợ giúp
    icon_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'resources', 'help_icon.png')
    if os.path.exists(icon_path):
        help_btn.setIcon(QIcon(icon_path))
    else:
        help_btn.setText("?")
    
    # Khi nhấn nút trợ giúp, hiển thị dialog help
    help_btn.clicked.connect(lambda: show_help_dialog(parent, help_id))
    
    layout.addWidget(help_btn)
    layout.addStretch()

def show_help_dialog(parent, help_id):
    """
    Hiển thị dialog trợ giúp
    
    Parameters:
    -----------
    parent : QWidget
        Widget cha
    help_id : str
        ID của mục trợ giúp cần hiển thị
    """
    try:
        from gui.dialogs.help_dialog import HelpDialog
        dialog = HelpDialog(help_id, parent)
        dialog.exec_()
    except Exception as e:
        logger.error(f"Lỗi khi hiển thị dialog trợ giúp: {e}")
        QMessageBox.warning(parent, "Lỗi", f"Không thể hiển thị nội dung trợ giúp: {str(e)}")

def format_number(value, decimals=8):
    """
    Định dạng số để hiển thị trong GUI với số lượng chữ số thập phân phù hợp
    
    Parameters:
    -----------
    value : float
        Giá trị cần định dạng
    decimals : int, default=8
        Số chữ số thập phân tối đa
        
    Returns:
    --------
    str
        Chuỗi đã được định dạng
    """
    if value is None:
        return ""
        
    try:
        value = float(value)
        
        # Giảm số lượng chữ số thập phân cho các số lớn
        if abs(value) >= 1000:
            decimals = min(2, decimals)
        elif abs(value) >= 100:
            decimals = min(3, decimals)
        elif abs(value) >= 10:
            decimals = min(4, decimals)
        elif abs(value) >= 1:
            decimals = min(5, decimals)
            
        # Xử lý giá trị rất nhỏ - sử dụng đủ chữ số thập phân
        format_string = f"{{:.{decimals}f}}"
        formatted = format_string.format(value)
        
        # Loại bỏ các số 0 không cần thiết ở cuối
        if '.' in formatted:
            formatted = formatted.rstrip('0').rstrip('.')
            
        return formatted
    except (ValueError, TypeError):
        # Trả về chuỗi gốc nếu không thể chuyển đổi
        return str(value)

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
