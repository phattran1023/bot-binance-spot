"""BotState — Quan ly trang thai hoat dong cua bot"""

import time
from datetime import datetime
from collections import deque
from threading import Lock
from utils.logger import logger


class BotStatus:
    """Enum trang thai bot"""
    STOPPED = 'stopped'
    RUNNING = 'running'
    ERROR = 'error'
    RECONNECTING = 'reconnecting'


class BotState:
    """Quan ly trang thai va du lieu phi giao dich cua bot.

    Chua:
      - Trang thai running/stopped
      - recent_signals deque
      - last_ws_message_time
      - start_time
      - lock de dong bo
    """

    def __init__(self):
        self.running = False
        self.status = BotStatus.STOPPED
        self.lock = Lock()
        self.recent_signals = deque(maxlen=20)

        # WebSocket
        self.last_ws_message_time = 0
        self.ws_reconnect_count = 0

        # User Data Stream
        self.last_user_data_time = 0

        # Thoi gian khoi tao
        self.start_time = datetime.now()

    # --- Running state ---

    def start(self):
        """Chuyen bot sang trang thai running"""
        with self.lock:
            self.running = True
            self.status = BotStatus.RUNNING
            self.start_time = datetime.now()
            return True

    def stop(self):
        """Chuyen bot sang trang thai stopped"""
        with self.lock:
            self.running = False
            self.status = BotStatus.STOPPED
            return True

    def is_running(self):
        """Kiem tra bot dang chay"""
        return self.running

    def set_error(self):
        """Chuyen sang trang thai error"""
        with self.lock:
            self.running = False
            self.status = BotStatus.ERROR

    # --- WebSocket state ---

    def update_ws_message_time(self):
        """Cap nhat thoi gian nhan message WS gan nhat"""
        self.last_ws_message_time = time.time()

    def is_ws_stale(self, timeout=180):
        """Kiem tra WS co bi tre qua timeout (giay) khong"""
        if self.last_ws_message_time == 0:
            return False
        return time.time() - self.last_ws_message_time > timeout

    def increment_ws_reconnect(self):
        """Tang bo dem reconnect"""
        self.ws_reconnect_count += 1

    # --- User Data Stream state ---

    def update_user_data_time(self):
        """Cap nhat thoi gian nhan User Data Stream event gan nhat"""
        self.last_user_data_time = time.time()

    def is_user_data_stale(self, timeout=300):
        """Kiem tra User Data Stream co bi tre khong (mac dinh 5ph).
        Khac voi is_ws_stale: user data WS nen nhan event lien tuc,
        neu chua tung nhan event nao thi coi nhu stale.
        """
        if self.last_user_data_time == 0:
            return True
        return time.time() - self.last_user_data_time > timeout

    # --- Signals ---

    def add_signal(self, signal_info):
        """Them tin hieu giao dich vao deque (thread-safe)"""
        with self.lock:
            self.recent_signals.append(signal_info)

    def get_signals(self, limit=None):
        """Lay danh sach tin hieu (thread-safe)"""
        with self.lock:
            signals = list(self.recent_signals)
            if limit is not None and limit > 0:
                return signals[:limit]
            return signals

    def clear_signals(self):
        """Xoa tat ca tin hieu"""
        with self.lock:
            self.recent_signals.clear()
            logger.info('Signal history has been reset')
            return True

    def get_signal_count(self):
        """Dem so tin hieu hien co"""
        with self.lock:
            return len(self.recent_signals)

    # --- Uptime ---

    def get_uptime(self):
        """Lay thoi gian bot da chay (seconds)"""
        if not self.running:
            return 0
        return (datetime.now() - self.start_time).total_seconds()

    def get_uptime_str(self):
        """Lay thoi gian bot da chay (string)"""
        seconds = self.get_uptime()
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f'{hours:02d}:{minutes:02d}:{secs:02d}'
