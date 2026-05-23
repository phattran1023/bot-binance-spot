from binance.client import Client
from binance.exceptions import BinanceAPIException
from utils.logger import logger
from config.settings import Config
import time
import threading
import websocket
import json

# Danh sach endpoint WebSocket de thu lan luot.
# Binance futures WS yeu cau routed path (/market, /public, /private):
#   - /market: kline, markPrice, bookTicker, ...
#   - /public: aggTrade, ...
#   - /private: user data streams
# Neu ket noi khong co routed path, chi nhan duoc Public streams (kline KHONG duoc gui).
# Chi tiet: https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams
_FUTURES_ENDPOINTS = [
    'wss://fstream.binance.com/market/ws',         # Market: single-stream
    'wss://fstream.binance.com/market/stream',      # Market: combined stream
]
_SPOT_ENDPOINTS = [
    'wss://stream.binance.com:9443/ws',         # Single-stream
    'wss://stream.binance.com:9443/stream',      # Combined stream
]
_TESTNET_FUTURES_ENDPOINTS = [
    'wss://stream.binancefuture.com/ws',
    'wss://stream.binancefuture.com/stream',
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
        """Tra ve danh sach endpoint phu hop voi che do.
        - Futures mode: thu fstream truoc, fallback sang spot WS neu fstream khong gui data.
        - Spot mode: chi dung spot WS.
        - Testnet: chi dung testnet futures WS.
        """
        if Config.DEMO_MODE:
            return _TESTNET_FUTURES_ENDPOINTS if self._is_futures() else _SPOT_ENDPOINTS
        if self._is_futures():
            # Thu fstream truoc, neu bi chan thi fallback sang spot WS
            return _FUTURES_ENDPOINTS + _SPOT_ENDPOINTS
        return _SPOT_ENDPOINTS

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


class UserDataStreamClient:
    """WebSocket client for Binance User Data Stream (/private/ws/<listenKey>).

    Manages listenKey lifecycle: create -> connect -> keepalive (45min) -> delete.
    Dispatches 10 event types (ACCOUNT_UPDATE, ORDER_TRADE_UPDATE, ...) to
    registered callbacks. Runs 2 threads: WS + keepalive timer.

    Doc: docs/binance_user_data_streams.md
    """

    def __init__(self, client):
        self.client = client
        self.listen_key = None
        self.ws = None
        self.ws_thread = None
        self.is_connected = False
        self.running = False
        self.callbacks = {}
        self._msg_count = 0
        self._keepalive_thread = None
        self._keepalive_stop = None
        self._keepalive_minutes = getattr(
            Config, 'LISTENKEY_KEEPALIVE_MINUTES', 45
        )
        self._ws_url = None

    @staticmethod
    def _is_futures():
        return getattr(Config, 'TRADING_MODE', 'spot') == 'futures'

    @staticmethod
    def _is_demo():
        return Config.DEMO_MODE

    def register_callbacks(self, callbacks_dict):
        """Dang ky cac event handler.

        callbacks_dict keys:
            ACCOUNT_UPDATE, ORDER_TRADE_UPDATE, TRADE_LITE, MARGIN_CALL,
            ACCOUNT_CONFIG_UPDATE, ALGO_UPDATE, CONDITIONAL_ORDER_TRIGGER_REJECT,
            STRATEGY_UPDATE, GRID_UPDATE, on_listen_key_expired
        """
        self.callbacks.update(callbacks_dict)

    # ============================================================
    # URL CONSTRUCTION
    # ============================================================

    def _get_ws_url(self):
        """Tao URL WebSocket cho User Data Stream.
        Futures: wss://fstream.binance.com/private/ws/<listenKey>
        Testnet: wss://stream.binancefuture.com/ws/<listenKey>
        Spot:    wss://stream.binance.com:9443/ws/<listenKey>
        """
        if self._is_demo():
            base = getattr(
                Config, 'TESTNET_WS_FUTURES_URL', 'wss://stream.binancefuture.com'
            )
        elif self._is_futures():
            base = getattr(
                Config, 'FUTURES_PRIVATE_WS_BASE',
                'wss://fstream.binance.com/private'
            )
        else:
            base = 'wss://stream.binance.com:9443'
        return f"{base}/ws/{self.listen_key}"

    # ============================================================
    # LISTENKEY LIFECYCLE (REST)
    # ============================================================

    def _create_listen_key(self):
        """POST /fapi/v1/listenKey (futures) hoac /api/v3/userDataStream (spot)."""
        try:
            from utils.api_retry import _request_with_time_sync

            method = (
                'futures_stream_get_listen_key'
                if self._is_futures() else 'stream_get_listen_key'
            )
            result = _request_with_time_sync(self.client, method)

            # python-binance may return dict or bare string
            if isinstance(result, dict) and 'listenKey' in result:
                self.listen_key = result['listenKey']
            elif isinstance(result, str) and len(result) > 10:
                self.listen_key = result
            else:
                logger.error(f"Khong lay duoc listenKey: {result}")
                return False

            logger.info(f"ListenKey da duoc tao: {self.listen_key[:8]}...")
            return True
        except Exception as e:
            logger.error(f"Loi tao listenKey: {e}")
            return False

    def _keepalive_listen_key(self):
        """PUT /fapi/v1/listenKey — gia han listenKey them 60 phut.

        Returns:
            True: keepalive thanh cong (hoac network error — key co the van con)
            False: key da het han (-1125), can tao moi
        """
        try:
            from utils.api_retry import _request_with_time_sync

            method = (
                'futures_stream_keepalive'
                if self._is_futures() else 'stream_keepalive'
            )
            _request_with_time_sync(
                self.client, method, listenKey=self.listen_key
            )
            logger.debug(
                f"ListenKey keepalive OK: {self.listen_key[:8]}..."
            )
            return True
        except Exception as e:
            error_str = str(e)
            if '-1125' in error_str or 'does not exist' in error_str:
                logger.warning("ListenKey het han (-1125), can tao moi")
                return False
            logger.error(f"Loi keepalive listenKey: {e}")
            return True  # Network error — key co the van con hieu luc

    def _delete_listen_key(self):
        """DELETE /fapi/v1/listenKey — huy listenKey khi dung bot."""
        if not self.listen_key:
            return
        try:
            from utils.api_retry import _request_with_time_sync

            method = (
                'futures_stream_close'
                if self._is_futures() else 'stream_close'
            )
            _request_with_time_sync(
                self.client, method, listenKey=self.listen_key
            )
            logger.info(f"ListenKey da duoc dong: {self.listen_key[:8]}...")
        except Exception as e:
            logger.debug(f"Loi dong listenKey (co the da het han): {e}")

    # ============================================================
    # WEBSOCKET CALLBACKS
    # ============================================================

    def _on_open(self, ws):
        self.is_connected = True
        self._msg_count = 0
        logger.info(
            f"User Data Stream da ket noi (key: {self.listen_key[:8]}...)"
        )

    def _on_message(self, ws, message):
        """Parse JSON, detect raw vs combined format, dispatch by e field."""
        try:
            self._msg_count += 1
            data = json.loads(message)

            # Raw format: {"e":"ACCOUNT_UPDATE", ...}
            # Combined format: {"stream":"<listenKey>","data":{...}}
            event_data = None
            if 'e' in data:
                event_data = data
            elif 'data' in data and 'stream' in data:
                event_data = data['data']

            if not event_data:
                logger.debug(f"UserData WS msg khong ro format: {str(message)[:100]}")
                return

            event_type = event_data.get('e', '')

            if self._msg_count <= 5:
                logger.info(f"UserData WS msg #{self._msg_count}: e={event_type}")

            # Auto-handle listenKeyExpired
            if event_type == 'listenKeyExpired':
                logger.warning("Nhan duoc listenKeyExpired — se reconnect")
                if 'on_listen_key_expired' in self.callbacks:
                    self.callbacks['on_listen_key_expired'](event_data)
                else:
                    self._handle_expired_reconnect()
                return

            # Dispatch to registered callback
            if event_type in self.callbacks:
                self.callbacks[event_type](event_data)
            else:
                logger.debug(f"UserData WS event khong handler: {event_type}")

        except Exception as e:
            logger.error(f"Loi xu ly User Data Stream message: {e}")

    def _on_error(self, ws, error):
        logger.error(f"User Data Stream WS error: {error}")
        self.is_connected = False

    def _on_close(self, ws, close_status_code, close_msg):
        logger.info(
            f"User Data Stream da dong (msg nhan: {self._msg_count})"
        )
        self.is_connected = False

    # ============================================================
    # KEEPALIVE THREAD
    # ============================================================

    def _keepalive_worker(self):
        """Background thread: renew listenKey every N minutes.

        Sleeps in 1-second increments so the thread can respond to
        the stop signal within 1 second.
        """
        logger.info(
            f"User Data keepalive thread bat dau (interval={self._keepalive_minutes}ph)"
        )
        while self._keepalive_stop and not self._keepalive_stop.is_set():
            for _ in range(self._keepalive_minutes * 60):
                if self._keepalive_stop.is_set():
                    return
                time.sleep(1)

            if self._keepalive_stop.is_set():
                return

            if not self._keepalive_listen_key():
                logger.warning("Keepalive that bai, reconnect...")
                self._handle_expired_reconnect()
                return

    def _start_keepalive(self):
        self._keepalive_stop = threading.Event()
        self._keepalive_thread = threading.Thread(
            target=self._keepalive_worker, daemon=True
        )
        self._keepalive_thread.start()

    def _stop_keepalive(self):
        if self._keepalive_stop:
            self._keepalive_stop.set()
        if self._keepalive_thread and self._keepalive_thread.is_alive():
            self._keepalive_thread.join(timeout=2.0)
        self._keepalive_thread = None
        self._keepalive_stop = None

    # ============================================================
    # CONNECTION
    # ============================================================

    def _connect_ws(self):
        """Create WebSocketApp and connect in daemon thread."""
        url = self._get_ws_url()
        self._ws_url = url
        logger.info(
            f"Ket noi User Data Stream: .../ws/{self.listen_key[:8]}..."
        )

        self.ws = websocket.WebSocketApp(
            url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )

        self.ws_thread = threading.Thread(
            target=self._ws_thread_func, daemon=True
        )
        self.ws_thread.start()

        for _ in range(25):  # 5s timeout
            if self.is_connected:
                return True
            time.sleep(0.2)

        logger.warning("User Data Stream khong ket noi duoc sau 5s")
        return False

    def _ws_thread_func(self):
        try:
            self.ws.run_forever(ping_interval=20, ping_timeout=10)
        except Exception as e:
            logger.error(f"User Data Stream thread exception: {e}")
            self.is_connected = False

    def _close_ws(self):
        if self.ws:
            try:
                self.ws.close()
            except Exception:
                pass
        if self.ws_thread and self.ws_thread.is_alive():
            self.ws_thread.join(timeout=1.0)
        self.ws = None
        self.ws_thread = None
        self.is_connected = False

    # ============================================================
    # PUBLIC API
    # ============================================================

    def start(self):
        """Bat dau User Data Stream: tao listenKey -> connect WS -> keepalive."""
        try:
            if not self._create_listen_key():
                return False

            if not self._connect_ws():
                self._delete_listen_key()
                return False

            self._start_keepalive()
            self.running = True
            return True
        except Exception as e:
            logger.error(f"Loi khoi dong User Data Stream: {e}")
            self._close_ws()
            self._delete_listen_key()
            return False

    def stop(self):
        """Dung User Data Stream: keepalive -> close WS -> delete key."""
        self.running = False
        self._stop_keepalive()
        self._close_ws()
        self._delete_listen_key()
        self.listen_key = None
        logger.info("User Data Stream da dung")

    def restart(self):
        """Restart sau khi listenKey het han hoac WS mat ket noi."""
        logger.info("Dang restart User Data Stream...")
        self._stop_keepalive()
        self._close_ws()
        self.listen_key = None
        time.sleep(1)
        return self.start()

    def _handle_expired_reconnect(self):
        """Internal: xu ly listenKey het han bang cach restart."""
        try:
            if self.restart():
                logger.info("User Data Stream da duoc reconnect thanh cong")
            else:
                logger.error("User Data Stream reconnect that bai")
        except Exception as e:
            logger.error(f"Loi reconnect User Data Stream: {e}")

    def get_stats(self):
        """Tra ve diagnostics dict."""
        return {
            'connected': self.is_connected,
            'running': self.running,
            'listen_key': (
                (self.listen_key[:8] + '...')
                if self.listen_key else None
            ),
            'msg_count': self._msg_count,
            'ws_url': (self._ws_url[:60] if self._ws_url else None),
        }
