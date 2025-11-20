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
        self.lock = threading.RLock()  # Lock cho các thao tác file
        self.load_trades()
    
    def add_trade(self, symbol, side, quantity, price, order_id=None, fee=0):
        """Thêm một giao dịch mới"""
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
        """Trả về tất cả các giao dịch đã thực hiện"""
        with self.lock:
            return list(self.trades)  # Trả về bản sao để tránh lỗi concurrency
    
    def calculate_pnl(self, symbol=None):
        """Tính toán lãi/lỗ từ các giao dịch"""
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
        """Lưu giao dịch vào file"""
        # Đảm bảo thư mục tồn tại
        os.makedirs(os.path.dirname(self.trades_file), exist_ok=True)
        
        try:
            # Lock đã được acquire ở hàm gọi (add_trade) hoặc cần acquire ở đây
            # Tuy nhiên, vì save_trades thường được gọi từ các hàm đã có lock, 
            # ta sử dụng RLock để an toàn khi re-acquire
            with self.lock:
                with open(self.trades_file, 'w') as f:
                    json.dump(self.trades, f, indent=2)
        except Exception as e:
            logger.error(f"Lỗi khi lưu giao dịch: {e}")
    
    def load_trades(self):
        """Tải giao dịch từ file"""
        if not os.path.exists(self.trades_file):
            self.trades = []
            return
        
        try:
            with self.lock:
                with open(self.trades_file, 'r') as f:
                    self.trades = json.load(f)
        except Exception as e:
            logger.error(f"Lỗi khi tải giao dịch: {e}")
            self.trades = []
    
    def reset_trades(self):
        """Xóa tất cả giao dịch"""
        with self.lock:
            self.trades = []
            
            # Xóa file nếu tồn tại
            if os.path.exists(self.trades_file):
                try:
                    os.remove(self.trades_file)
                except Exception as e:
                    logger.error(f"Lỗi khi xóa file giao dịch: {e}")
                    return False
            
            logger.important("Tất cả giao dịch đã được reset")
            return True

    def reset_performance_stats(self):
        """Đặt lại tất cả các thống kê hiệu suất về 0"""
        with self.lock:
            # Giữ lại các giao dịch đang mở, reset các giao dịch đã đóng
            # Lưu ý: TradeTracker hiện tại chỉ lưu log trade, không có trạng thái OPEN/CLOSE rõ ràng như Position
            # Nên ở đây ta sẽ xóa hết hoặc cần logic phức tạp hơn để map với Position
            # Tạm thời giữ nguyên logic cũ nhưng thêm lock
            self.trades = [trade for trade in self.trades if trade.get('status') == 'OPEN']
            
            # Lưu lại trạng thái mới
            self.save_trades()
            
            logger.info("Đã reset tất cả thống kê giao dịch")
        
    def simulate_account_balance(self, initial_balance=None):
        """Mô phỏng số dư tài khoản dựa trên các giao dịch đã thực hiện"""
        if initial_balance is None:
            initial_balance = getattr(self.config, 'INITIAL_BALANCE', 1000)
            
        # Sắp xếp giao dịch theo thời gian
        sorted_trades = sorted(self.trades, key=lambda x: x['timestamp'])
        
        balance_history = []
        current_balance = initial_balance
        
        for trade in sorted_trades:
            if trade['side'] == 'BUY':
                # Khi mua, tiền bị trừ đi
                current_balance -= trade['value']
            elif trade['side'] == 'SELL':
                # Khi bán, tiền được cộng vào
                current_balance += trade['value']
            
            balance_history.append({
                'timestamp': trade['timestamp'],
                'balance': current_balance
            })
        
        return {
            'initial_balance': initial_balance,
            'current_balance': current_balance,
            'profit_loss': current_balance - initial_balance,
            'profit_loss_percent': ((current_balance - initial_balance) / initial_balance) * 100,
            'balance_history': balance_history
        }
