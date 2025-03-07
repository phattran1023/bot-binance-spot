import sys
import json
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget
from gui.adaptive_tab import AdaptiveTab
from adaptive.timing_optimizer import TimingOptimizer

class MockBotController:
    def __init__(self, trade_data_file='data/sample_trades.json'):
        # Load dữ liệu giao dịch từ file
        try:
            with open(trade_data_file, 'r') as f:
                self.trades = json.load(f)
        except Exception as e:
            print(f"Lỗi khi đọc file dữ liệu: {e}")
            self.trades = []
            
        # Khởi tạo TimingOptimizer với controller giả này
        self.timing_optimizer = TimingOptimizer(self)
        self.adaptive_integration = MockAdaptiveIntegration()
    
    def get_trade_history(self):
        """Trả về lịch sử giao dịch"""
        return self.trades
        
    def get_adaptive_status(self):
        """Trả về trạng thái của chức năng thích ứng"""
        return {
            'enabled': True,
            'current_regime': {
                'regime_name': 'Tăng giá ổn định',
                'parameters': {
                    'ma_short': 8,
                    'ma_long': 21,
                    'ma_trend': 50,
                    'rsi_period': 14,
                    'min_confirmation': 3
                }
            },
            'market_conditions': []
        }
        
    def get_regime_history(self):
        """Trả về lịch sử phát hiện giai đoạn"""
        return []
        
    def detect_market_regime(self, force_update=False):
        """Giả lập phát hiện giai đoạn"""
        return {
            'success': True,
            'regime_name': 'Tăng giá ổn định',
            'confidence': 0.85,
            'message': 'Đã phát hiện giai đoạn thành công'
        }
        
    def set_adaptive_mode(self, enabled=True):
        """Bật/tắt chế độ thích ứng"""
        return True

class MockAdaptiveIntegration:
    def __init__(self):
        self.initialized = True
        self.enabled = True
        
    def initialize(self):
        return True
        
    def set_enabled(self, enabled):
        self.enabled = enabled
        return True

class TestWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Test Timing Optimization Tab")
        self.setGeometry(100, 100, 1200, 800)
        
        # Khởi tạo bot controller giả
        self.bot_controller = MockBotController('d:/BotTrading/data/sample_trades.json')
        
        # Tạo widget chính
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        
        # Tạo tab tối ưu hóa thời điểm
        self.adaptive_tab = AdaptiveTab(self.bot_controller)
        layout.addWidget(self.adaptive_tab)
        
        # Chuyển đến tab tối ưu hóa thời điểm (chỉ số 4 là tab "Tối ưu hóa thời điểm")
        self.adaptive_tab.tab_widget.setCurrentIndex(4)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TestWindow()
    window.show()
    sys.exit(app.exec_())
