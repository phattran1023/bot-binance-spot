from PyQt5.QtCore import QThread, pyqtSignal

class ConnectionTestThread(QThread):
    finished = pyqtSignal(bool)
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
    def run(self):
        result = self.bot_controller.test_connection()
        self.finished.emit(result)
