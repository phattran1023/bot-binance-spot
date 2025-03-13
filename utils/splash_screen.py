from PyQt5.QtWidgets import QSplashScreen, QLabel, QVBoxLayout, QWidget, QApplication
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QTimer

def show_splash_screen(app, image_path, version_text=""):
    """Hiển thị splash screen với hình ảnh và thông tin phiên bản"""
    try:
        # Tạo QPixmap từ file ảnh
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            # Nếu không tìm thấy file ảnh, tạo pixmap trống
            pixmap = QPixmap(500, 300)
            pixmap.fill(Qt.white)
        
        # Tạo splash screen với pixmap
        splash = QSplashScreen(pixmap)
        
        # Thêm text version vào splash screen
        splash.showMessage(f"Đang khởi động {version_text}...", 
                          Qt.AlignBottom | Qt.AlignCenter, Qt.white)
        
        # Hiển thị splash screen
        splash.show()
        
        # Đảm bảo splash screen được vẽ ngay lập tức
        app.processEvents()
        
        return splash
        
    except Exception as e:
        print(f"Lỗi khi tạo splash screen: {e}")
        # Trả về splash screen đơn giản nếu có lỗi
        splash = QSplashScreen(QPixmap(400, 200))
        splash.show()
        app.processEvents()
        return splash
