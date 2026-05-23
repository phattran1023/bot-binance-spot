import json
import os
import uuid
from datetime import datetime
from binance.client import Client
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
        self.trailing_stop_updated = False  # Flag de dong bo trailing stop len Binance

        # Binance SL/TP order IDs
        self.sl_order_id = None
        self.tp_order_id = None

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

        self.pnl = round(raw_pnl, 8)
        self.pnl_percent = round((self.pnl / self.value) * 100, 4) if self.value > 0 else 0.0

        # Trailing stop
        if self.trailing_stop and self.trailing_stop_price is not None:
            trailing_offset = getattr(Config, 'TRAILING_STOP_OFFSET', 0.003)

            if self.is_long and current_price > self.entry_price:
                new_stop = current_price * (1 - trailing_offset)
                if new_stop > self.trailing_stop_price:
                    self.trailing_stop_price = round(new_stop, 8)
                    self.trailing_stop_updated = True
                    logger.info(f"Trailing stop duoc cap nhat LONG {self.position_id}: {self.trailing_stop_price:.8f}")

            elif self.is_short and current_price < self.entry_price:
                new_stop = current_price * (1 + trailing_offset)
                if new_stop < self.trailing_stop_price:
                    self.trailing_stop_price = round(new_stop, 8)
                    self.trailing_stop_updated = True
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
            'sl_order_id': self.sl_order_id,
            'tp_order_id': self.tp_order_id,
            'entry_time': self.entry_time,
            'exit_time': self.exit_time,
            'exit_price': self.exit_price,
            'status': self.status,
            'pnl': self.pnl,
            'pnl_percent': self.pnl_percent,
            'exit_reason': self.exit_reason,
            'fee': self.fee,
        }

    def update_from_binance(self, data):
        """Cap nhat vi the tu du lieu tra ve cua Binance API (futures_position_information)"""
        amt = float(data['positionAmt'])
        self.direction = 'LONG' if amt > 0 else 'SHORT'
        self.quantity = abs(amt)
        self.entry_price = float(data['entryPrice'])
        self.current_price = float(data['markPrice'])
        self.pnl = float(data['unRealizedProfit'])
        self.value = self.entry_price * self.quantity
        self.pnl_percent = (self.pnl / self.value * 100) if self.value > 0 else 0.0

    def update_from_account_update(self, p_data):
        """Cap nhat position tu ACCOUNT_UPDATE event P[] data.
        Fields: s, pa (posAmt), ep (entryPx), up (unrealizedPnL),
                mt (marginType), ps (positionSide), iw (isolatedWallet)
        """
        amt = float(p_data.get('pa', 0))
        self.direction = 'LONG' if amt > 0 else 'SHORT'
        self.quantity = abs(amt)
        self.entry_price = float(p_data.get('ep', self.entry_price))
        self.pnl = float(p_data.get('up', self.pnl))
        self.value = self.entry_price * self.quantity
        self.pnl_percent = (self.pnl / self.value * 100) if self.value > 0 else 0.0
        # markPrice not included in ACCOUNT_UPDATE P[]
        # breakeven: p_data.get('bep')

    @staticmethod
    def from_binance(data, position_id=None):
        """Tao Position moi tu du lieu Binance API.
        Dung khi dong bo: Binance co vi the nhung local chua co."""
        amt = float(data['positionAmt'])
        direction = 'LONG' if amt > 0 else 'SHORT'
        entry_price = float(data['entryPrice'])
        quantity = abs(amt)
        mark_price = float(data['markPrice'])
        unrealized_pnl = float(data['unRealizedProfit'])

        pos = Position(
            symbol=data['symbol'],
            entry_price=entry_price,
            quantity=quantity,
            position_id=position_id or str(uuid.uuid4())[:8],
            direction=direction,
        )
        pos.current_price = mark_price
        pos.pnl = unrealized_pnl
        pos.value = entry_price * quantity
        pos.pnl_percent = (unrealized_pnl / pos.value * 100) if pos.value > 0 else 0.0
        return pos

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
        position.sl_order_id = data.get('sl_order_id')
        position.tp_order_id = data.get('tp_order_id')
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

    def _place_sl_tp_orders(self, position):
        """Dat lenh SL/TP that len Binance sau khi mo vi the."""
        if not self.trade_executor:
            return
        if not Config.USE_STOP_LOSS and not Config.USE_TAKE_PROFIT:
            return
        try:
            is_long = position.direction == 'LONG'
            close_side = Client.SIDE_SELL if is_long else Client.SIDE_BUY

            if Config.USE_TAKE_PROFIT and position.take_profit:
                tp_order = self.trade_executor.place_take_profit(
                    position.symbol, position.quantity, position.take_profit, side=close_side
                )
                position.tp_order_id = str(tp_order['orderId'])
                logger.info(f"Da dat TP len Binance: {position.symbol} {position.direction} "
                           f"@ {position.take_profit} (ID: {position.tp_order_id})")

            if Config.USE_STOP_LOSS and position.stop_loss:
                sl_order = self.trade_executor.place_stop_loss(
                    position.symbol, position.quantity, position.stop_loss, side=close_side
                )
                position.sl_order_id = str(sl_order['orderId'])
                logger.info(f"Da dat SL len Binance: {position.symbol} {position.direction} "
                           f"@ {position.stop_loss} (ID: {position.sl_order_id})")

            self.save_positions()
        except Exception as e:
            logger.error(f"Loi dat SL/TP len Binance cho {position.position_id}: {e}")

    def _cancel_sl_tp_orders(self, position):
        """Huy lenh SL/TP tren Binance truoc khi dong vi the."""
        if not self.trade_executor:
            return
        for order_id, label in [(position.sl_order_id, 'SL'), (position.tp_order_id, 'TP')]:
            if not order_id:
                continue
            try:
                self.trade_executor.cancel_order(position.symbol, order_id)
                logger.info(f"Da huy {label} order {order_id} cho {position.symbol}")
            except Exception as e:
                logger.debug(f"Khong the huy {label} order {order_id} (co the da khop): {e}")
        position.sl_order_id = None
        position.tp_order_id = None

    def _update_trailing_sl_order(self, position):
        """Cap nhat lenh SL tren Binance khi trailing stop thay doi.
        Huy SL cu, dat SL moi voi gia trailing moi."""
        if not self.trade_executor:
            return
        if not position.sl_order_id:
            return
        if not position.trailing_stop_updated:
            return
        try:
            is_long = position.direction == 'LONG'
            close_side = Client.SIDE_SELL if is_long else Client.SIDE_BUY

            # Huy lenh SL cu
            try:
                self.trade_executor.cancel_order(position.symbol, position.sl_order_id)
            except Exception as e:
                logger.debug(f"Khong the huy SL cu {position.sl_order_id}: {e}")

            # Dat lenh SL moi voi gia trailing
            sl_order = self.trade_executor.place_stop_loss(
                position.symbol, position.quantity,
                position.trailing_stop_price, side=close_side
            )
            position.sl_order_id = str(sl_order['orderId'])
            position.trailing_stop_updated = False
            logger.info(f"Trailing SL da cap nhat len Binance: {position.symbol} {position.direction} "
                       f"@ {position.trailing_stop_price:.8f} (ID: {position.sl_order_id})")
            self.save_positions()
        except Exception as e:
            logger.error(f"Loi cap nhat trailing SL len Binance: {e}")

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

                # Huy SL/TP orders tren Binance truoc khi dong vi the
                self._cancel_sl_tp_orders(position)

                # Thuc thi lenh dong tren Binance TRUOC khi dong vi the
                if self.trade_executor:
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
        with self.lock:
            closed_count = 0
            open_positions = self.get_open_positions(symbol)

            for position in open_positions:
                result = self.close_position(
                    position.position_id, exit_price,
                    reason=reason, close_type="Signal"
                )
                if result:
                    closed_count += 1

            if closed_count > 0:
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

    def close_profitable_positions(self, min_profit_percent=0.3):
        """Dong cac vi the co loi >= min_profit_percent %"""
        with self.lock:
            open_positions = self.get_open_positions()
            if not open_positions:
                return 0

            positions_to_close = []
            for position in open_positions:
                if position.pnl_percent >= min_profit_percent:
                    positions_to_close.append(position)

            closed_count = 0
            for position in positions_to_close:
                result = self.close_position(
                    position.position_id, position.current_price,
                    reason=f"CLOSE_PROFITABLE (>{min_profit_percent}%)",
                    close_type="Signal"
                )
                if result:
                    closed_count += 1

            if closed_count > 0:
                logger.important(f"Dong vi the co loi: {closed_count} vi the (threshold={min_profit_percent}%)")
            return closed_count

    def emergency_close_all_positions(self):
        """Dong TAT CA vi the dang mo — khan cap.
        Tra ve dict voi ket qua chi tiet."""
        with self.lock:
            open_positions = self.get_open_positions()
            total = len(open_positions)
            if total == 0:
                return {
                    'success': True,
                    'total_positions': 0,
                    'closed_count': 0,
                    'failed_count': 0,
                    'positions_failed': [],
                }

            closed_count = 0
            failed = []
            for position in open_positions:
                try:
                    result = self.close_position(
                        position.position_id, position.current_price,
                        reason="EMERGENCY_CLOSE",
                        close_type="Signal"
                    )
                    if result:
                        closed_count += 1
                    else:
                        failed.append(position.position_id)
                except Exception as e:
                    logger.error(f"Loi dong khan cap {position.position_id}: {e}")
                    failed.append(position.position_id)

            return {
                'success': len(failed) == 0,
                'total_positions': total,
                'closed_count': closed_count,
                'failed_count': len(failed),
                'positions_failed': failed,
            }

    def update_positions(self, symbol, current_price):
        """Cap nhat trang thai cac vi the cua mot symbol.
        Goi tu WebSocket thread — can lock de tranh race condition."""
        with self.lock:
            positions_to_close = []
            positions_trailing_updated = []

            for position in self.positions:
                if position.symbol == symbol and position.status == "OPEN":
                    should_close = position.update(current_price)
                    if should_close:
                        positions_to_close.append(position)
                    elif position.trailing_stop_updated:
                        positions_trailing_updated.append(position)

            closed_count = 0
            for position in positions_to_close:
                exit_reason = position.exit_reason or "AUTO"
                result = self.close_position(
                    position.position_id, position.current_price,
                    reason=exit_reason, close_type="Signal"
                )
                if result:
                    closed_count += 1

            # Cap nhat trailing stop len Binance cho vi the khong can dong
            for position in positions_trailing_updated:
                self._update_trailing_sl_order(position)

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
    
    def sync_with_binance(self, binance_positions):
        """Dong bo vi the local voi Binance.

        - Vi the co tren Binance nhung thieu o local -> tao moi.
        - Vi the co o local nhung khong con tren Binance -> dong lai (da bi dong ben ngoai).
        - Vi the co o ca 2 -> cap nhat entry, quantity, PnL tu Binance.

        Args:
            binance_positions: list[dict] tu Binance API futures_position_information
        Returns:
            dict: {'created': int, 'closed': int, 'updated': int}
        """
        with self.lock:
            created = 0
            updated = 0
            closed = 0

            # Build map: (symbol, direction) -> binance position data
            binance_map = {}
            for bp in binance_positions:
                amt = float(bp.get('positionAmt', 0))
                if amt == 0:
                    continue
                direction = 'LONG' if amt > 0 else 'SHORT'
                key = (bp['symbol'], direction)
                binance_map[key] = bp

            binance_keys = set(binance_map.keys())

            # Step 1: Update/create from Binance
            for key, bp in binance_map.items():
                symbol, direction = key
                # Find matching local OPEN position
                match = None
                for p in self.positions:
                    if p.status == 'OPEN' and p.symbol == symbol and p.direction == direction:
                        match = p
                        break

                if match:
                    match.update_from_binance(bp)
                    updated += 1
                    logger.info(f"Sync: cap nhat vi the {match.position_id} ({symbol} {direction}) tu Binance")
                else:
                    new_pos = Position.from_binance(bp)
                    self.positions.append(new_pos)
                    created += 1
                    logger.important(f"Sync: tao vi the moi {new_pos.position_id} ({symbol} {direction}) tu Binance")

            # Step 2: Close local positions no longer on Binance
            for p in self.positions[:]:
                if p.status != 'OPEN':
                    continue
                key = (p.symbol, p.direction)
                if key not in binance_keys:
                    # Huy SL/TP orders con sot (vi the da bi dong boi Binance SL/TP)
                    self._cancel_sl_tp_orders(p)

                    # Try to get mark price from any binance position of same symbol
                    fallback_price = p.current_price
                    for bp in binance_positions:
                        if bp['symbol'] == p.symbol:
                            fallback_price = float(bp.get('markPrice', fallback_price))
                            break

                    p.exit_price = fallback_price
                    p.exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    p.exit_reason = 'BINANCE_SYNC_CLOSED'
                    p.status = 'CLOSED'

                    if p.direction == 'SHORT':
                        p.pnl = (p.entry_price - fallback_price) * p.quantity - (p.fee or 0)
                    else:
                        p.pnl = (fallback_price - p.entry_price) * p.quantity - (p.fee or 0)
                    p.pnl_percent = (p.pnl / p.value * 100) if p.value > 0 else 0

                    self.closed_positions[p.position_id] = p.to_dict()
                    self.trade_count += 1
                    self.total_pnl += p.pnl
                    if p.pnl > 0:
                        self.win_count += 1
                    else:
                        self.loss_count += 1

                    closed += 1
                    logger.important(f"Sync: dong vi the {p.position_id} ({p.symbol} {p.direction}) — khong con tren Binance (gia {fallback_price})")

            if created or closed or updated:
                self.save_positions()

            if created or closed or updated:
                logger.important(
                    f"Sync Binance hoan tat: tao={created}, cap nhat={updated}, dong={closed}"
                )
            return {'created': created, 'closed': closed, 'updated': updated}

    def update_from_account_update(self, positions_data):
        """Cap nhat vi the local tu ACCOUNT_UPDATE P[] array.

        Chi cap nhat position da ton tai (match theo symbol + direction).
        KHONG tao position moi — viec tao position do ORDER_TRADE_UPDATE dam nhiem.
        P[] chi chua nhung position CO THAY DOI (khong phai toan bo).

        Args:
            positions_data: list[dict] tu ACCOUNT_UPDATE a.P[]
        Returns:
            int: so position da cap nhat
        """
        updated = 0
        with self.lock:
            for p_data in positions_data:
                symbol = p_data.get('s', '')
                amt = float(p_data.get('pa', 0))
                if amt == 0:
                    continue  # Closed position — handled by ORDER_TRADE_UPDATE
                direction = 'LONG' if amt > 0 else 'SHORT'

                match = None
                for pos in self.positions:
                    if (pos.status == 'OPEN' and pos.symbol == symbol
                            and pos.direction == direction):
                        match = pos
                        break

                if match:
                    match.update_from_account_update(p_data)
                    updated += 1
                    logger.debug(
                        f"ACCOUNT_UPDATE: updated {match.position_id} "
                        f"({symbol} {direction}) entry={match.entry_price} "
                        f"qty={match.quantity}"
                    )

            if updated:
                self.save_positions()
        return updated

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
