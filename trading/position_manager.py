import json
import os
import uuid
from datetime import datetime
from utils.logger import logger
from config.settings import Config

class Position:
    def __init__(self, symbol, entry_price, quantity, position_id=None,
                stop_loss=None, take_profit=None, trailing_stop=False, fee=0,
                direction='LONG'):
        # Thong tin co ban ve vi the
        self.position_id = position_id or str(uuid.uuid4())[:8]
        self.symbol = symbol
        self.entry_price = entry_price
        self.quantity = quantity
        self.value = entry_price * quantity
        self.fee = fee
        self.direction = direction  # LONG hoac SHORT

        # Thong tin quan ly rui ro
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.trailing_stop = trailing_stop
        self.trailing_stop_price = stop_loss if trailing_stop else None

        # Thong tin theo doi
        self.entry_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.exit_time = None
        self.exit_price = None
        self.status = "OPEN"

        # Thong tin hieu suat
        self.current_price = entry_price
        self.pnl = 0.0
        self.pnl_percent = 0.0
        self.exit_reason = None

    @property
    def is_long(self):
        return self.direction == 'LONG'

    @property
    def is_short(self):
        return self.direction == 'SHORT'

    def update(self, current_price):
        """Cap nhat trang thai vi the voi gia hien tai"""
        self.current_price = current_price

        if self.is_long:
            raw_pnl = (current_price - self.entry_price) * self.quantity
        else:
            raw_pnl = (self.entry_price - current_price) * self.quantity

        self.pnl = round(raw_pnl - self.fee, 8)
        self.pnl_percent = round((self.pnl / self.value) * 100, 4) if self.value > 0 else 0.0

        # Trailing stop
        if self.trailing_stop and self.trailing_stop_price is not None:
            trailing_offset = getattr(Config, 'TRAILING_STOP_OFFSET', 0.003)

            if self.is_long and current_price > self.entry_price:
                new_stop = current_price * (1 - trailing_offset)
                if new_stop > self.trailing_stop_price:
                    self.trailing_stop_price = round(new_stop, 8)
                    logger.info(f"Trailing stop duoc cap nhat LONG {self.position_id}: {self.trailing_stop_price:.8f}")

            elif self.is_short and current_price < self.entry_price:
                new_stop = current_price * (1 + trailing_offset)
                if new_stop < self.trailing_stop_price:
                    self.trailing_stop_price = round(new_stop, 8)
                    logger.info(f"Trailing stop duoc cap nhat SHORT {self.position_id}: {self.trailing_stop_price:.8f}")

        return self._check_close_conditions()

    def _check_close_conditions(self):
        """Kiem tra cac dieu kien de dong vi the"""
        if self.is_long:
            if self.stop_loss and self.current_price <= self.stop_loss:
                self.exit_reason = "SL"
                logger.important(f"Kich hoat Stop Loss LONG {self.position_id} tai {self.current_price}")
                return True
            if self.trailing_stop and self.trailing_stop_price and self.current_price <= self.trailing_stop_price:
                self.exit_reason = "TRAILING_STOP"
                logger.important(f"Kich hoat Trailing Stop LONG {self.position_id} tai {self.current_price}")
                return True
            if self.take_profit and self.current_price >= self.take_profit:
                self.exit_reason = "TP"
                logger.important(f"Kich hoat Take Profit LONG {self.position_id} tai {self.current_price}")
                return True
        else:  # SHORT — dao nguoc SL/TP
            if self.stop_loss and self.current_price >= self.stop_loss:
                self.exit_reason = "SL"
                logger.important(f"Kich hoat Stop Loss SHORT {self.position_id} tai {self.current_price}")
                return True
            if self.trailing_stop and self.trailing_stop_price and self.current_price >= self.trailing_stop_price:
                self.exit_reason = "TRAILING_STOP"
                logger.important(f"Kich hoat Trailing Stop SHORT {self.position_id} tai {self.current_price}")
                return True
            if self.take_profit and self.current_price <= self.take_profit:
                self.exit_reason = "TP"
                logger.important(f"Kich hoat Take Profit SHORT {self.position_id} tai {self.current_price}")
                return True

        return False

    def close(self, exit_price, reason="MANUAL"):
        """Dong vi the voi gia thoat"""
        self.exit_price = exit_price
        self.exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.status = "CLOSED"

        if self.is_long:
            self.pnl = (exit_price - self.entry_price) * self.quantity - self.fee
        else:
            self.pnl = (self.entry_price - exit_price) * self.quantity - self.fee
        self.pnl_percent = (self.pnl / self.value) * 100 if self.value > 0 else 0

        if not self.exit_reason:
            self.exit_reason = reason

        logger.important(f"Dong vi the {self.position_id} ({self.direction}): {self.symbol} P&L {self.pnl:.2f} ({self.pnl_percent:.2f}%)")

    def to_dict(self):
        """Chuyen doi position thanh dictionary de luu tru"""
        return {
            'position_id': self.position_id,
            'symbol': self.symbol,
            'entry_price': self.entry_price,
            'quantity': self.quantity,
            'value': self.value,
            'direction': self.direction,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'trailing_stop': self.trailing_stop,
            'trailing_stop_price': self.trailing_stop_price,
            'entry_time': self.entry_time,
            'exit_time': self.exit_time,
            'exit_price': self.exit_price,
            'status': self.status,
            'pnl': self.pnl,
            'pnl_percent': self.pnl_percent,
            'exit_reason': self.exit_reason,
            'fee': self.fee,
        }

    @staticmethod
    def from_dict(data):
        """Tao position tu dictionary"""
        position = Position(
            symbol=data['symbol'],
            entry_price=data['entry_price'],
            quantity=data['quantity'],
            position_id=data['position_id'],
            stop_loss=data.get('stop_loss'),
            take_profit=data.get('take_profit'),
            trailing_stop=data.get('trailing_stop', False),
            fee=data.get('fee', 0),
            direction=data.get('direction', 'LONG'),
        )
        position.trailing_stop_price = data.get('trailing_stop_price')
        position.entry_time = data.get('entry_time')
        position.exit_time = data.get('exit_time')
        position.exit_price = data.get('exit_price')
        position.status = data.get('status', 'OPEN')
        position.pnl = data.get('pnl', 0.0)
        position.pnl_percent = data.get('pnl_percent', 0.0)
        position.exit_reason = data.get('exit_reason')
        return position


class PositionManager:
    def __init__(self, trade_executor=None):
        self.positions = []
        self.positions_file = "data/positions.json"
        self.trade_executor = trade_executor  # Thêm TradeExecutor để thực hiện lệnh bán thực tế
        self.load_positions()
        # Thêm lock để đồng bộ hóa các thao tác với position
        import threading
        self.lock = threading.RLock()
        # Khởi tạo thêm các biến tracking
        self.closed_positions = {}
        self.last_position_time = {}
        self.trade_count = 0
        self.win_count = 0
        self.loss_count = 0
        self.total_pnl = 0.0
        self.daily_tracker = None  # Se duoc set tu BotController

    def _close_order(self, symbol, quantity, direction='LONG'):
        """Dat lenh dong vi the — sell (LONG) hoac buy (SHORT)"""
        if direction == 'SHORT':
            # Close SHORT = BUY
            if getattr(Config, 'USE_LIMIT_ORDERS', False) and hasattr(self.trade_executor, 'place_smart_buy'):
                return self.trade_executor.place_smart_buy(symbol, quantity,
                    getattr(Config, 'LIMIT_ORDER_TIMEOUT_SECONDS', 3))
            return self.trade_executor.place_market_buy(symbol, quantity)
        else:
            # Close LONG = SELL
            if getattr(Config, 'USE_LIMIT_ORDERS', False) and hasattr(self.trade_executor, 'place_smart_sell'):
                return self.trade_executor.place_smart_sell(symbol, quantity,
                    getattr(Config, 'LIMIT_ORDER_TIMEOUT_SECONDS', 3))
            return self.trade_executor.place_market_sell(symbol, quantity)

    def _sell_order(self, symbol, quantity):
        """Dat lenh ban — giu backward compatibility (close LONG). Dung _close_order cho code moi."""
        return self._close_order(symbol, quantity, 'LONG')

    def create_position(self, symbol, entry_price, quantity, stop_loss=None, take_profit=None, trailing_stop=False, fee=0, direction='LONG'):
        """Tao vi the moi"""
        position = Position(symbol, entry_price, quantity, stop_loss=stop_loss,
                            take_profit=take_profit, trailing_stop=trailing_stop, fee=fee,
                            direction=direction)
        self.positions.append(position)
        self.save_positions()
        logger.info(f"Vi the {direction} moi duoc tao cho {symbol}: {position.position_id}")
        return position
    
    def close_position(self, position_id, current_price, reason="", close_type="Normal"):
        """Close a position by ID and calculate profit/loss"""
        try:
            if not position_id or not isinstance(position_id, str):
                logger.error(f"Invalid position_id: {position_id}")
                return None

            if not current_price or not isinstance(current_price, (int, float)) or current_price <= 0:
                logger.error(f"Invalid current_price: {current_price}")
                return None

            with self.lock:
                position = self.get_position_by_id(position_id)

                if not position:
                    logger.warning(f"Position {position_id} not found - cannot close")
                    return None

                direction = getattr(position, 'direction', 'LONG')

                # Thuc thi lenh dong tren Binance TRUOC khi dong vi the
                if not Config.DEMO_MODE and self.trade_executor:
                    logger.info(
                        f"[LIVE] Dong {direction} {position.quantity} {position.symbol} "
                        f"(position {position_id}, reason={reason or close_type})"
                    )
                    close_order = self._close_order(position.symbol, position.quantity, direction)
                    if not close_order:
                        logger.error(f"[LIVE] Khong the dong {position.symbol} position {position_id}")
                        return None
                    if 'fills' in close_order and len(close_order['fills']) > 0:
                        actual_price = float(close_order['fills'][0]['price'])
                        current_price = actual_price
                        logger.info(f"[LIVE] Da dong thuc te tai gia {actual_price}")

                # Set closed price and time
                position.exit_price = current_price
                position.exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                position.exit_reason = reason or position.exit_reason or close_type
                position.status = "CLOSED"

                # Calculate profit/loss
                if direction == 'SHORT':
                    profit_loss = (position.entry_price - current_price) * position.quantity - (position.fee or 0)
                else:
                    profit_loss = (current_price - position.entry_price) * position.quantity - (position.fee or 0)

                position.pnl = profit_loss
                entry_cost = position.entry_price * position.quantity
                profit_percent = (profit_loss / entry_cost) * 100 if entry_cost > 0 else 0
                position.pnl_percent = profit_percent

                position_dict = position.to_dict()
                self.closed_positions[position_id] = position_dict
                symbol = position.symbol

                self.last_position_time[symbol] = datetime.now()
                self.positions = [p for p in self.positions if p.position_id != position_id]

                self.trade_count += 1
                self.total_pnl += profit_loss

                if profit_loss > 0:
                    self.win_count += 1
                else:
                    self.loss_count += 1

                if profit_loss > 0:
                    logger.important(f"Loi nhuan: {profit_loss:.5f} USDT ({profit_percent:.2f}%) [{direction}]")
                else:
                    logger.important(f"Thua lo: {profit_loss:.5f} USDT ({profit_percent:.2f}%) [{direction}]")

                if self.daily_tracker:
                    self.daily_tracker.record_trade(profit_loss)

                self.save_positions()
                return position_dict
        except Exception as e:
            logger.error(f"Error closing position {position_id}: {str(e)}")
            return None
    
    def close_all_positions(self, symbol, exit_price, reason="SIGNAL"):
        """Dong tat ca vi the mo cua mot symbol"""
        closed_count = 0
        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                direction = getattr(position, 'direction', 'LONG')
                if not Config.DEMO_MODE and self.trade_executor:
                    logger.info(f"[LIVE] Dong {direction} {position.quantity} {symbol} (vi the {position.position_id})")
                    close_order = self._close_order(symbol, position.quantity, direction)
                    if not close_order:
                        logger.error(f"[LIVE] Khong the dong vi the {position.position_id}")
                        continue
                    if 'fills' in close_order and len(close_order['fills']) > 0:
                        exit_price = float(close_order['fills'][0]['price'])
                        logger.info(f"[LIVE] Da dong thuc te voi gia {exit_price}")

                position.close(exit_price, reason)
                closed_count += 1

        if closed_count > 0:
            self.save_positions()
            logger.info(f"Da dong {closed_count} vi the cho {symbol}")

        return closed_count

    def smart_close_positions(self, symbol, current_price, sell_strength=5.0, sell_confidence=0.5):
        """Dong vi the thong minh dua tren do manh tin hieu ban

        Args:
            symbol: Cap giao dich
            current_price: Gia hien tai
            sell_strength: Do manh tin hieu (0-10), cang cao cang dong nhieu
            sell_confidence: Do tin cay (0-1)

        Returns:
            int: So vi the da dong
        """
        with self.lock:
            open_positions = self.get_open_positions(symbol)
            if not open_positions:
                return 0

            positions_to_close = []

            for position in open_positions:
                direction = getattr(position, 'direction', 'LONG')
                if direction == 'SHORT':
                    pnl_pct = (position.entry_price / current_price - 1) * 100
                else:
                    pnl_pct = (current_price / position.entry_price - 1) * 100

                if sell_strength >= 8.0:
                    positions_to_close.append(position)
                elif sell_strength >= 6.0:
                    if pnl_pct >= -0.3:
                        positions_to_close.append(position)
                elif sell_strength >= 4.0:
                    if pnl_pct >= 0.5:
                        positions_to_close.append(position)
                else:
                    if pnl_pct >= 1.0:
                        positions_to_close.append(position)

            closed_count = 0
            for position in positions_to_close:
                result = self.close_position(
                    position.position_id, current_price,
                    reason=f"SMART_CLOSE (strength={sell_strength:.1f})",
                    close_type="Signal"
                )
                if result:
                    closed_count += 1

            if closed_count > 0:
                logger.info(f"Smart close: da dong {closed_count}/{len(open_positions)} vi the {symbol} (strength={sell_strength:.1f})")

            return closed_count

    def update_positions(self, symbol, current_price):
        """Cap nhat trang thai cac vi the cua mot symbol"""
        positions_to_close = []

        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                should_close = position.update(current_price)
                if should_close:
                    positions_to_close.append(position)

        closed_count = 0
        for position in positions_to_close:
            direction = getattr(position, 'direction', 'LONG')
            if not Config.DEMO_MODE and self.trade_executor:
                logger.info(f"[LIVE] Dong tu dong {direction} ({position.exit_reason}) vi the {position.position_id}: {position.symbol}, sl={position.quantity}")
                close_order = self._close_order(position.symbol, position.quantity, direction)
                if not close_order:
                    logger.error(f"[LIVE] Khong the dong tu dong vi the {position.position_id}")
                    continue
                if 'fills' in close_order and len(close_order['fills']) > 0:
                    current_price = float(close_order['fills'][0]['price'])
                    logger.info(f"[LIVE] Da dong tu dong voi gia {current_price}")

            position.close(current_price, position.exit_reason)
            closed_count += 1

        if closed_count > 0:
            self.save_positions()

        return closed_count
    
    def get_open_positions(self, symbol=None):
        """Lấy danh sách các vị thế đang mở"""
        if symbol:
            return [p for p in self.positions if p.status == "OPEN" and p.symbol == symbol]
        return [p for p in self.positions if p.status == "OPEN"]
    
    def get_closed_positions(self, symbol=None):
        """Lấy danh sách các vị thế đã đóng"""
        if symbol:
            return [p for p in self.positions if p.status == "CLOSED" and p.symbol == symbol]
        return [p for p in self.positions if p.status == "CLOSED"]
    
    def get_position_by_id(self, position_id):
        """Lấy vị thế theo ID"""
        for position in self.positions:
            if position.position_id == position_id:
                return position
        return None
    
    def get_total_value(self, symbol=None):
        """Lấy tổng giá trị các vị thế đang mở"""
        open_positions = self.get_open_positions(symbol)
        return sum(p.value for p in open_positions)
    
    def get_total_pnl(self, symbol=None):
        """Lấy tổng lãi/lỗ các vị thế đang mở"""
        open_positions = self.get_open_positions(symbol)
        return sum(p.pnl for p in open_positions)
    
    def calculate_position_size(self, symbol, risk_percent, account_balance=None, current_price=None):
        """Tinh kich thuoc vi the cho scalping — toi uu cho tai khoan nho.

        Args:
            symbol: Cap giao dich (vi du: BTCUSDT)
            risk_percent: Phan tram rui ro cho giao dich nay
            account_balance: So du tai khoan USDT (neu None, dung 1000)
            current_price: Gia hien tai

        Returns:
            float: So luong base asset can mua
        """
        if account_balance is None or account_balance <= 0:
            account_balance = 1000.0

        # Voi tai khoan nho: dung toi da 90% balance, khong vuot qua risk
        max_trade_value = account_balance * 0.9

        stop_loss_pct = getattr(Config, 'STOP_LOSS_PERCENT', 0.005)
        if stop_loss_pct <= 0:
            stop_loss_pct = 0.005

        risk_amount = account_balance * risk_percent / 100.0
        position_value_usdt = risk_amount / stop_loss_pct

        # Gioi han vi the khong vuot qua 90% balance
        position_value_usdt = min(position_value_usdt, max_trade_value)

        if current_price and current_price > 0:
            position_size = position_value_usdt / current_price
        else:
            position_size = position_value_usdt / 100.0

        position_size = round(position_size, 6)

        logger.debug(f"Position size: {position_size} (value={position_value_usdt:.2f} USDT, "
                     f"risk={risk_percent}%, balance={account_balance:.2f}, sl={stop_loss_pct:.2%})")
        return position_size
    
    def save_positions(self):
        """Lưu danh sách vị thế vào file"""
        positions_data = [p.to_dict() for p in self.positions]
        
        # Đảm bảo thư mục tồn tại
        os.makedirs(os.path.dirname(self.positions_file), exist_ok=True)
        
        try:
            with open(self.positions_file, 'w') as f:
                json.dump(positions_data, f, indent=2)
        except Exception as e:
            logger.error(f"Lỗi khi lưu vị thế: {e}")
    
    def load_positions(self):
        """Tải danh sách vị thế từ file"""
        if not os.path.exists(self.positions_file):
            self.positions = []
            return
        
        try:
            with open(self.positions_file, 'r') as f:
                positions_data = json.load(f)
                self.positions = [Position.from_dict(data) for data in positions_data]
        except Exception as e:
            logger.error(f"Lỗi khi tải vị thế: {e}")
            self.positions = []
    
    def clear_closed_positions(self):
        """Xóa tất cả vị thế đã đóng khỏi danh sách"""
        with self.lock:
            before = len(self.positions)
            self.positions = [p for p in self.positions if p.status != "CLOSED"]
            removed = before - len(self.positions)
            self.save_positions()
            logger.important(f"Đã xóa {removed} vị thế đã đóng khỏi lịch sử")
            return removed

    def reset_positions(self):
        """Xóa tất cả vị thế"""
        self.positions = []

        # Xóa file nếu tồn tại
        if os.path.exists(self.positions_file):
            try:
                os.remove(self.positions_file)
            except Exception as e:
                logger.error(f"Lỗi khi xóa file vị thế: {e}")
                return False

        logger.important("Tất cả vị thế đã được reset")
        return True
