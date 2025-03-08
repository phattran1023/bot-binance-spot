import pandas as pd
from datetime import datetime, timedelta
import os
from utils.logger import logger
import json
import matplotlib.pyplot as plt

class BotDiagnostics:
    """Lớp công cụ chẩn đoán vấn đề bot"""
    
    def __init__(self, bot_controller):
        self.bot_controller = bot_controller
        self.results = {}
    
    def run_diagnostics(self):
        """Chạy toàn bộ kiểm tra chẩn đoán"""
        self.results = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'check_results': [],
            'summary': "",
            'issues_found': 0,
            'warnings': 0
        }
        
        # Kiểm tra kết nối
        self.check_api_connection()
        
        # Kiểm tra WebSocket
        self.check_websocket_status()
        
        # Kiểm tra dữ liệu thị trường
        self.check_market_data()
        
        # Kiểm tra lịch sử tín hiệu
        self.check_signal_history()
        
        # Kiểm tra tối ưu hóa thời gian
        self.check_timing_optimizer()
        
        # Kiểm tra chiến lược
        self.check_strategy()
        
        # Tạo tóm tắt
        if self.results['issues_found'] > 0:
            self.results['summary'] = f"Phát hiện {self.results['issues_found']} vấn đề và {self.results['warnings']} cảnh báo."
        else:
            self.results['summary'] = f"Không phát hiện vấn đề nghiêm trọng. Có {self.results['warnings']} cảnh báo."
        
        return self.results
    
    def add_result(self, test_name, status, message, is_warning=False):
        """Thêm kết quả kiểm tra vào danh sách"""
        self.results['check_results'].append({
            'test': test_name,
            'status': status,
            'message': message
        })
        
        if not status and not is_warning:
            self.results['issues_found'] += 1
        elif not status and is_warning:
            self.results['warnings'] += 1
    
    def check_api_connection(self):
        """Kiểm tra kết nối API Binance"""
        try:
            if not self.bot_controller.client:
                self.add_result("API Connection", False, "Client Binance chưa được khởi tạo")
                return
                
            # Thử lấy thời gian máy chủ
            server_time = self.bot_controller.client.get_server_time()
            if server_time and 'serverTime' in server_time:
                self.add_result("API Connection", True, "Kết nối API hoạt động tốt")
            else:
                self.add_result("API Connection", False, "Không thể lấy thời gian từ máy chủ Binance")
        except Exception as e:
            self.add_result("API Connection", False, f"Lỗi kết nối API: {str(e)}")
    
    def check_websocket_status(self):
        """Kiểm tra trạng thái WebSocket"""
        try:
            ws_client = self.bot_controller.ws_client
            
            if not ws_client:
                self.add_result("WebSocket", False, "WebSocket client chưa được khởi tạo")
                return
                
            if hasattr(ws_client, 'is_connected') and ws_client.is_connected:
                self.add_result("WebSocket", True, "WebSocket được kết nối")
            else:
                self.add_result("WebSocket", False, "WebSocket không được kết nối")
        except Exception as e:
            self.add_result("WebSocket", False, f"Lỗi kiểm tra WebSocket: {str(e)}")
    
    def check_market_data(self):
        """Kiểm tra dữ liệu thị trường"""
        try:
            market_data = self.bot_controller.get_market_data()
            
            if not market_data:
                self.add_result("Market Data", False, "Không có dữ liệu thị trường")
                return
                
            # Kiểm tra giá hiện tại
            if 'price' in market_data and market_data['price'] > 0:
                self.add_result("Market Data", True, f"Giá hiện tại: {market_data['price']}")
            else:
                self.add_result("Market Data", False, "Giá hiện tại không hợp lệ hoặc bằng 0")
        except Exception as e:
            self.add_result("Market Data", False, f"Lỗi kiểm tra dữ liệu thị trường: {str(e)}")
    
    def check_signal_history(self):
        """Kiểm tra lịch sử tín hiệu"""
        try:
            signals = self.bot_controller.get_signal_history()
            
            if not signals:
                self.add_result("Signal History", False, "Không có tín hiệu nào trong lịch sử", is_warning=True)
                return
                
            recent_signals = [s for s in signals if datetime.strptime(s['timestamp'], '%Y-%m-%d %H:%M:%S') > datetime.now() - timedelta(hours=1)]
            
            if recent_signals:
                self.add_result("Signal History", True, f"Có {len(recent_signals)} tín hiệu trong 1 giờ qua")
            else:
                self.add_result("Signal History", False, "Không có tín hiệu nào trong 1 giờ qua", is_warning=True)
        except Exception as e:
            self.add_result("Signal History", False, f"Lỗi kiểm tra lịch sử tín hiệu: {str(e)}")
    
    def check_timing_optimizer(self):
        """Kiểm tra tối ưu hóa thời gian"""
        try:
            # Lấy trạng thái should_trade
            should_trade, reason = self.bot_controller.timing_optimizer.should_trade_now()
            
            if should_trade:
                self.add_result("Timing Optimizer", True, f"Cho phép giao dịch vào thời điểm hiện tại. Lý do: {reason}")
            else:
                self.add_result("Timing Optimizer", False, f"Không cho phép giao dịch vào thời điểm hiện tại. Lý do: {reason}", is_warning=True)
            
            # Kiểm tra last_error của timing_optimizer
            if hasattr(self.bot_controller.timing_optimizer, 'last_error') and self.bot_controller.timing_optimizer.last_error:
                self.add_result("Timing Optimizer Error", False, f"Lỗi timing optimizer: {self.bot_controller.timing_optimizer.last_error}")
        except Exception as e:
            self.add_result("Timing Optimizer", False, f"Lỗi kiểm tra timing optimizer: {str(e)}")
    
    def check_strategy(self):
        """Kiểm tra chiến lược"""
        try:
            if not hasattr(self.bot_controller, 'strategy') or not self.bot_controller.strategy:
                self.add_result("Strategy", False, "Chiến lược chưa được khởi tạo")
                return
            
            # Thử phân tích thủ công
            symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            analysis = self.bot_controller.strategy.analyze(symbol, '1m')
            
            if analysis:
                signal = analysis.get('signal', 'UNKNOWN')
                self.add_result("Strategy", True, f"Chiến lược hoạt động tốt. Tín hiệu hiện tại: {signal}")
            else:
                self.add_result("Strategy", False, "Không nhận được phân tích từ chiến lược", is_warning=True)
        except Exception as e:
            self.add_result("Strategy", False, f"Lỗi kiểm tra chiến lược: {str(e)}")
    
    def save_report(self, filename=None):
        """Lưu báo cáo chẩn đoán vào file"""
        if not filename:
            filename = f"diagnostics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            # Đảm bảo thư mục tồn tại
            os.makedirs('reports', exist_ok=True)
            filepath = os.path.join('reports', filename)
            
            with open(filepath, 'w') as f:
                json.dump(self.results, f, indent=4)
                
            return filepath
        except Exception as e:
            logger.error(f"Lỗi khi lưu báo cáo chẩn đoán: {e}")
            return None
