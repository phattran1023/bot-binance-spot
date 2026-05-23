from binance.client import Client
from binance.exceptions import BinanceAPIException
from utils.logger import logger
from config.settings import Config
import time
import threading
import websocket
import json

# Danh sach endpoint WebSocket de thu lan luot.
# fstream2/3/4 khong hoat dong (redirect HTTPS) → chi dung fstream chinh.
# O VN co the bi chan silent (TCP connect duoc nhung data khong chay),
# REST polling se lam fallback.
_FUTURES_ENDPOINTS = [
    'wss://fstream.binance.com/ws',            # Single-stream: /ws/<stream>
    'wss://fstream.binance.com/stream',         # Combined: /stream?streams=<stream>
]
_SPOT_ENDPOINTS = [
    'wss://stream.binance.com:9443/ws',
]


class BinanceWebsocket:
    def __init__(self, client):
        self.client = client
        self.conn_key = None
        self.is_connected = False
        self.callbacks = {}
        self.ws = None
        self.ws_thread = None
        self.running = False
        self._msg_count = 0           # Dem so message da nhan
        self._current_endpoint_idx = 0  # Endpoint dang dung
        self._stream_name = ""

    @staticmethod
    def _is_futures():
        return getattr(Config, 'TRADING_MODE', 'spot') == 'futures'

    def _get_endpoints(self):
        """Tra ve danh sach endpoint phu hop voi che do"""
        return _FUTURES_ENDPOINTS if self._is_futures() else _SPOT_ENDPOINTS

    def _build_socket_url(self, endpoint):
        """Tao URL ket noi WebSocket.
        - /ws/<stream>  → single-stream (data tu chay)
        - /stream?streams=<stream> → combined stream format (data tu chay)
        """
        if '/stream' in endpoint and '?streams=' not in endpoint:
            # Combined stream format
            return f"{endpoint}?streams={self._stream_name}"
        return f"{endpoint}/{self._stream_name}"

    def _on_message(self, ws, message):
        """Xu ly message nhan tu WebSocket"""
        try:
            self._msg_count += 1
            data = json.loads(message)

            # Log 5 message dau tien de debug xem co nhan duoc gi khong
            if self._msg_count <= 5:
                logger.info(f"WS msg #{self._msg_count}: type={data.get('e', data.get('stream', '?'))}")

            if 'e' in data:
                if data['e'] == 'kline' and 'kline' in self.callbacks:
                    self.callbacks['kline'](data)
            elif 'data' in data and 'stream' in data:
                # Combined stream format: {"stream":"...", "data":{...}}
                inner = data['data']
                if inner.get('e') == 'kline' and 'kline' in self.callbacks:
                    self.callbacks['kline'](inner)
            elif 'result' in data or 'id' in data:
                logger.debug(f"WS response: {data}")
            else:
                logger.debug(f"WS message khong xac dinh: {data}")
        except Exception as e:
            logger.error(f"Loi xu ly message WebSocket: {e}")

    def _on_error(self, ws, error):
        """Xu ly loi WebSocket"""
        logger.error(f"WebSocket error: {error}")
        self.is_connected = False

    def _on_close(self, ws, close_status_code, close_msg):
        """Xu ly su kien dong ket noi"""
        logger.info(f"WebSocket dong ket noi: {close_msg if close_msg else 'Khong co thong tin'} (msg nhan: {self._msg_count})")
        self.is_connected = False

    def _on_open(self, ws):
        """Xu ly su kien mo ket noi"""
        logger.info(f"WebSocket da ket noi (endpoint #{self._current_endpoint_idx + 1})")
        self.is_connected = True
        self._msg_count = 0  # Reset message counter

    def _websocket_thread(self):
        """Luong chay WebSocket"""
        try:
            self.ws.run_forever(ping_interval=20, ping_timeout=10)
        except Exception as e:
            logger.error(f"WebSocket thread exception: {e}")
            self.is_connected = False

    def start_kline_socket(self, symbol, interval, callback):
        """Bat dau socket kline cho bieu do gia.
        Thu tung endpoint trong danh sach cho den khi co ket noi va nhan duoc data.
        """
        try:
            if self.ws:
                self.stop_socket()

            self.params = {'symbol': symbol, 'interval': interval}
            self.callbacks['kline'] = callback
            self._stream_name = f"{symbol.lower()}@kline_{interval}"
            endpoints = self._get_endpoints()

            for idx, endpoint in enumerate(endpoints):
                self._current_endpoint_idx = idx
                socket_url = self._build_socket_url(endpoint)

                logger.info(f"Dang thu endpoint #{idx + 1}: {socket_url}")

                self.ws = websocket.WebSocketApp(
                    socket_url,
                    on_message=self._on_message,
                    on_error=self._on_error,
                    on_close=self._on_close,
                    on_open=self._on_open
                )

                self.running = True
                self.ws_thread = threading.Thread(target=self._websocket_thread)
                self.ws_thread.daemon = True
                self.ws_thread.start()

                # Doi ket noi + data dau tien (toi da 5 giay)
                wait_start = time.time()
                while time.time() - wait_start < 5:
                    if self.is_connected and self._msg_count > 0:
                        logger.info(
                            f"WebSocket ket noi thanh cong cho {symbol} "
                            f"({'futures' if self._is_futures() else 'spot'}) "
                            f"qua endpoint #{idx + 1}, nhan {self._msg_count} msg"
                        )
                        self.conn_key = self._stream_name
                        return True
                    if not self.is_connected and time.time() - wait_start > 1.5:
                        # Ket noi that bai → thu endpoint tiep theo
                        break
                    time.sleep(0.3)

                # Endpoint nay khong nhan duoc data → dong va thu cai khac
                logger.warning(f"Endpoint #{idx + 1} ket noi nhung khong nhan duoc data, thu endpoint khac...")
                self.stop_socket()
                time.sleep(0.5)

            logger.error("Tat ca endpoint WebSocket deu khong nhan duoc data")
            return False

        except Exception as e:
            logger.error(f"Loi khi bat dau WebSocket: {e}")
            return False

    def stop_socket(self):
        """Dung tat ca cac ket noi socket"""
        try:
            if self.ws:
                self.running = False
                self.ws.close()
                if self.ws_thread and self.ws_thread.is_alive():
                    self.ws_thread.join(timeout=1.0)
                logger.info("Da dong WebSocket")
                self.ws = None
                self.ws_thread = None
                self.conn_key = None
                self.is_connected = False
                return True
            return False
        except Exception as e:
            logger.error(f"Loi khi dung WebSocket: {e}")
            return False
