import json
import threading
import websocket
import time
from utils.logger import logger

class BinanceWebsocket:
    def __init__(self, client):
        self.client = client
        self.ws = None
        self.thread = None
        self.running = False
        self.callback = None
        
    def _on_message(self, ws, message):
        if self.callback:
            data = json.loads(message)
            self.callback(data)
            
    def _on_error(self, ws, error):
        logger.error(f"Websocket error: {error}")
        
    def _on_close(self, ws, close_status_code, close_msg):
        logger.info("Websocket connection closed")
        
    def _on_open(self, ws):
        logger.info("Websocket connection opened")
        
    def _run_forever(self):
        retry_count = 0
        max_retries = 5
        
        while self.running and retry_count < max_retries:
            try:
                self.ws.run_forever()
                # Nếu kết nối đóng bình thường, thoát vòng lặp
                break
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                retry_count += 1
                logger.info(f"Retrying connection... ({retry_count}/{max_retries})")
                time.sleep(5)  # Delay trước khi thử lại
        
        if retry_count >= max_retries:
            logger.critical("Maximum WebSocket reconnection attempts reached")
            
    def start_kline_socket(self, symbol, interval, callback):
        """Start a kline/candlestick websocket for a symbol"""
        self.callback = callback
        stream_name = f"{symbol.lower()}@kline_{interval}"
        socket_url = f"wss://stream.binance.com:9443/ws/{stream_name}"
        
        self.ws = websocket.WebSocketApp(
            socket_url,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
            on_open=self._on_open
        )
        
        self.thread = threading.Thread(target=self._run_forever)
        self.thread.daemon = True
        self.thread.start()
        self.running = True
        
        logger.info(f"Started kline websocket for {symbol}")
        
    def start_trade_socket(self, symbol, callback):
        """Start a trade websocket for a symbol"""
        self.callback = callback
        stream_name = f"{symbol.lower()}@trade"
        socket_url = f"wss://stream.binance.com:9443/ws/{stream_name}"
        
        self.ws = websocket.WebSocketApp(
            socket_url,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
            on_open=self._on_open
        )
        
        self.thread = threading.Thread(target=self._run_forever)
        self.thread.daemon = True
        self.thread.start()
        self.running = True
        
        logger.info(f"Started trade websocket for {symbol}")

    def stop_socket(self):
        """Stop the websocket connection"""
        if self.ws and self.running:
            self.ws.close()
            self.running = False
            logger.info("Stopped websocket connection")
