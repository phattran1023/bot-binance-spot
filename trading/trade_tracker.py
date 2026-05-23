import json
import os
import uuid
import threading
from datetime import datetime
from utils.logger import logger

class TradeTracker:
    def __init__(self, config):
        self.config = config
        self.trades = []
        self.trades_file = "data/trades.json"
        self.lock = threading.RLock()  # Lock cho cac thao tac file
        self.load_trades()

    def add_trade(self, symbol, side, quantity, price, order_id=None, fee=0):
        """Them mot giao dich moi"""
        trade = {
            'id': str(uuid.uuid4())[:8],
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': price,
            'value': quantity * price,
            'order_id': order_id,
            'fee': fee
        }

        with self.lock:
            self.trades.append(trade)
            self.save_trades()

        return trade

    def get_all_trades(self):
        """Tra ve tat ca cac giao dich da thuc hien"""
        with self.lock:
            return list(self.trades)  # Tra ve ban sao de tranh loi concurrency

    def calculate_pnl(self, symbol=None):
        """Tinh toan lai/lo tu cac giao dich"""
        with self.lock:
            filtered_trades = list(self.trades)

        if symbol:
            filtered_trades = [t for t in filtered_trades if t['symbol'] == symbol]

        buy_value = 0
        sell_value = 0

        for trade in filtered_trades:
            if trade['side'] == 'BUY':
                buy_value += trade['value']
            elif trade['side'] == 'SELL':
                sell_value += trade['value']

        pnl = sell_value - buy_value
        pnl_percent = (pnl / buy_value * 100) if buy_value > 0 else 0

        return {
            'total_buy_value': buy_value,
            'total_sell_value': sell_value,
            'pnl': pnl,
            'pnl_percent': pnl_percent
        }

    def save_trades(self):
        """Luu giao dich vao file"""
        # Dam bao thu muc ton tai
        os.makedirs(os.path.dirname(self.trades_file), exist_ok=True)

        try:
            # Lock da duoc acquire o ham goi (add_trade) hoac can acquire o day
            # Tuy nhien, vi save_trades thuong duoc goi tu cac ham da co lock,
            # ta su dung RLock de an toan khi re-acquire
            with self.lock:
                with open(self.trades_file, 'w') as f:
                    json.dump(self.trades, f, indent=2)
        except Exception as e:
            logger.error(f"Loi khi luu giao dich: {e}")

    def load_trades(self):
        """Tai giao dich tu file"""
        if not os.path.exists(self.trades_file):
            self.trades = []
            return

        try:
            with self.lock:
                with open(self.trades_file, 'r') as f:
                    self.trades = json.load(f)
        except Exception as e:
            logger.error(f"Loi khi tai giao dich: {e}")
            self.trades = []

    def reset_trades(self):
        """Xoa tat ca giao dich"""
        with self.lock:
            self.trades = []

            # Xoa file neu ton tai
            if os.path.exists(self.trades_file):
                try:
                    os.remove(self.trades_file)
                except Exception as e:
                    logger.error(f"Loi khi xoa file giao dich: {e}")
                    return False

            logger.important("Tat ca giao dich da duoc reset")
            return True

    def reset_performance_stats(self):
        """Dat lai tat ca cac thong ke hieu suat ve 0"""
        with self.lock:
            # Xoa toan bo giao dich, giu lai file trong
            self.trades = []
            self.save_trades()
            logger.info("Da reset tat ca thong ke giao dich")
