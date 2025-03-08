from binance.client import Client
from binance.exceptions import BinanceAPIException
from utils.logger import logger
import time
import threading
import websocket
import json

class BinanceWebsocket:
    def __init__(self, client):
        self.client = client
        self.conn_key = None
        self.is_connected = False
        self.callbacks = {}
        self.ws = None
        self.ws_thread = None
        self.running = False
        
    def _on_message(self, ws, message):
        """Xử lý message nhận từ WebSocket"""
        try:
            data = json.loads(message)
            
            # Nếu là kline data và có callback
            if 'e' in data and data['e'] == 'kline' and 'kline' in self.callbacks:
                self.callbacks['kline'](data)
                
        except Exception as e:
            logger.error(f"Lỗi xử lý message WebSocket: {e}")
    
    def _on_error(self, ws, error):
        """Xử lý lỗi WebSocket"""
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False
        
    def _on_close(self, ws, close_status_code, close_msg):
        """Xử lý sự kiện đóng kết nối"""
        logger.info(f"WebSocket đóng kết nối: {close_msg if close_msg else 'Không có thông tin'}")
        self.is_connected = False
        
    def _on_open(self, ws):
        """Xử lý sự kiện mở kết nối"""
        logger.info("WebSocket đã kết nối")
        self.is_connected = True
        
        # Gửi yêu cầu subscribe kline
        if 'symbol' in self.params and 'interval' in self.params:
            subscribe_msg = {
                "method": "SUBSCRIBE",
                "params": [f"{self.params['symbol'].lower()}@kline_{self.params['interval']}"],
                "id": 1
            }
            ws.send(json.dumps(subscribe_msg))
    
    def _websocket_thread(self):
        """Luồng chạy WebSocket"""
        self.ws.run_forever()
        
    def start_kline_socket(self, symbol, interval, callback):
        """Bắt đầu socket kline cho biểu đồ giá"""
        try:
            # Đóng socket cũ nếu có
            if self.ws:
                self.stop_socket()
                
            # Lưu tham số
            self.params = {
                'symbol': symbol,
                'interval': interval
            }
            
            # Lưu callback
            self.callbacks['kline'] = callback
            
            # Tạo URL websocket
            stream_name = f"{symbol.lower()}@kline_{interval}"
            socket_url = f"wss://stream.binance.com:9443/ws/{stream_name}"
            
            # Khởi tạo websocket
            self.ws = websocket.WebSocketApp(
                socket_url,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
                on_open=self._on_open
            )
            
            # Bắt đầu websocket trong thread riêng
            self.running = True
            self.ws_thread = threading.Thread(target=self._websocket_thread)
            self.ws_thread.daemon = True
            self.ws_thread.start()
            
            # Đợi kết nối thiết lập
            time.sleep(2)
            
            if self.is_connected:
                logger.info(f"WebSocket kết nối thành công cho {symbol}")
                self.conn_key = stream_name  # Sử dụng stream_name làm conn_key
                return True
            else:
                logger.error("Không thể thiết lập kết nối WebSocket")
                return False
                
        except Exception as e:
            logger.error(f"Lỗi khi bắt đầu WebSocket: {e}")
            return False
    
    def stop_socket(self):
        """Dừng tất cả các kết nối socket"""
        try:
            if self.ws:
                self.running = False
                self.ws.close()
                if self.ws_thread and self.ws_thread.is_alive():
                    self.ws_thread.join(timeout=1.0)
                
                logger.info("Đã đóng WebSocket")
                self.ws = None
                self.ws_thread = None
                self.conn_key = None
                self.is_connected = False
                return True
            return False
        except Exception as e:
            logger.error(f"Lỗi khi dừng WebSocket: {e}")
            return False
