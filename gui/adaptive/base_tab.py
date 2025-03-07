from PyQt5.QtWidgets import QWidget
from utils.logger import logger

class BaseTab(QWidget):
    """Lớp cơ sở cho các tab con của AdaptiveTab"""
    
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.setupUI()
        
    def setupUI(self):
        """Phương thức ảo để thiết lập giao diện người dùng"""
        raise NotImplementedError("setupUI phải được ghi đè trong lớp con")
        
    def update_tab(self, data=None):
        """Phương thức ảo để cập nhật trạng thái tab"""
        raise NotImplementedError("update_tab phải được ghi đè trong lớp con")
