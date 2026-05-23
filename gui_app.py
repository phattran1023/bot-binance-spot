import sys
import os
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QSplashScreen
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPixmap, QIcon

from gui.main_window import MainWindow
from bot_controller import BotController
from utils.logger import logger

class TradingBotApp(QApplication):
    def __init__(self, args):
        super().__init__(args)
        self.setApplicationName("Trading Bot")
        
        # Check if data directory exists
        self._check_directory_structure()
        
        # Show splash screen
        splash_path = os.path.join('gui', 'resources', 'splash.png')
        splash_img = QPixmap(splash_path)
        if not splash_img.isNull():
            self.splash = QSplashScreen(splash_img)
            self.splash.show()
        else:
            logger.warning(f"Không thể tải splash image từ {splash_path}")
            self.splash = None
            
        # Initialize bot controller
        self.bot_controller = BotController()
        
        # Create main window with delay to show splash screen
        QTimer.singleShot(2000, self._show_main_window)
        
    def _check_directory_structure(self):
        """Ensure required directories exist"""
        required_dirs = [
            'data',
            'logs',
            'resources'
        ]
        
        for d in required_dirs:
            os.makedirs(d, exist_ok=True)
    
    def _show_main_window(self):
        """Create and show main window"""
        self.main_window = MainWindow(self.bot_controller)
        self.main_window.show()
        
        if self.splash:
            self.splash.finish(self.main_window)
        
    def exit_app(self):
        """Clean exit of the application"""
        # Stop the bot before exiting
        if hasattr(self, 'bot_controller'):
            self.bot_controller.stop()
            
        # Exit the application
        self.quit()

if __name__ == '__main__':
    # Enable high DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    # Create and run the app
    app = TradingBotApp(sys.argv)
    
    try:
        sys.exit(app.exec_())
    except Exception as e:
        logger.critical(f"Unexpected error: {e}")
        QMessageBox.critical(None, "Critical Error", f"An unexpected error occurred: {e}")
