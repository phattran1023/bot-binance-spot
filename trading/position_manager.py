import json
import os
import uuid
from datetime import datetime
from utils.logger import logger
from config.settings import Config

class Position:
    def __init__(self, symbol, entry_price, quantity, position_id=None, 
                stop_loss=None, take_profit=None, trailing_stop=False, fee=0):
        # Thông tin cơ bản về vị thế
        self.position_id = position_id or str(uuid.uuid4())[:8]
        self.symbol = symbol
        self.entry_price = entry_price
        self.quantity = quantity
        self.value = entry_price * quantity
        self.fee = fee  # Thêm phí giao dịch
        
        # Thông tin quản lý rủi ro
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.trailing_stop = trailing_stop
        self.trailing_stop_price = stop_loss if trailing_stop else None
        
        # Thông tin theo dõi
        self.entry_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.exit_time = None
        self.exit_price = None
        self.status = "OPEN"  # OPEN, CLOSED
        
        # Thông tin hiệu suất
        self.current_price = entry_price
        self.pnl = 0.0
        self.pnl_percent = 0.0
        self.exit_reason = None  # SL, TP, TRAILING_STOP, MANUAL, SIGNAL
    
    def update(self, current_price):
        """Cập nhật trạng thái vị thế với giá hiện tại"""
        self.current_price = current_price
        
        # Tính P&L với độ chính xác cao hơn
        raw_pnl = (current_price - self.entry_price) * self.quantity
        self.pnl = round(raw_pnl - self.fee, 8)  # Làm tròn 8 chữ số thập phân
        
        # Tính P&L Percent chính xác hơn
        self.pnl_percent = round((current_price / self.entry_price - 1) * 100, 4)  # Làm tròn 4 chữ số thập phân
        
        # Kiểm tra nếu trailing stop đang bật và cần cập nhật
        if self.trailing_stop and self.trailing_stop_price is not None:
            if current_price > self.entry_price:  # Trong vị thế lãi
                # Tính giá stop loss mới dựa trên giá hiện tại
                trailing_offset = 0.02  # Mặc định 2%
                if hasattr(Config, 'TRAILING_STOP_OFFSET'):
                    trailing_offset = Config.TRAILING_STOP_OFFSET
                    
                new_stop = current_price * (1 - trailing_offset)
                
                # Chỉ cập nhật nếu stop mới cao hơn stop cũ (đối với vị thế mua)
                if new_stop > self.trailing_stop_price:
                    self.trailing_stop_price = round(new_stop, 8)  # Làm tròn 8 chữ số thập phân
                    logger.info(f"Trailing stop được cập nhật cho {self.position_id}: {self.trailing_stop_price:.8f}")
        
        # Kiểm tra các điều kiện đóng vị thế
        return self._check_close_conditions()
    
    def _check_close_conditions(self):
        """Kiểm tra các điều kiện để đóng vị thế, trả về True nếu nên đóng"""
        # Kiểm tra stop loss
        if self.stop_loss and self.current_price <= self.stop_loss:
            self.exit_reason = "SL"
            logger.important(f"Kích hoạt Stop Loss cho vị thế {self.position_id} tại {self.current_price}")
            return True
            
        # Kiểm tra trailing stop
        if self.trailing_stop and self.trailing_stop_price and self.current_price <= self.trailing_stop_price:
            self.exit_reason = "TRAILING_STOP"
            logger.important(f"Kích hoạt Trailing Stop cho vị thế {self.position_id} tại {self.current_price}")
            return True
            
        # Kiểm tra take profit
        if self.take_profit and self.current_price >= self.take_profit:
            self.exit_reason = "TP"
            logger.important(f"Kích hoạt Take Profit cho vị thế {self.position_id} tại {self.current_price}")
            return True
            
        return False
    
    def close(self, exit_price, reason="MANUAL"):
        """Đóng vị thế với giá thoát"""
        self.exit_price = exit_price
        self.exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        self.status = "CLOSED"
        
        # Cập nhật P&L cuối cùng
        self.pnl = (exit_price - self.entry_price) * self.quantity - self.fee
        self.pnl_percent = (exit_price / self.entry_price - 1) * 100
        
        # Ghi nhận lý do đóng nếu chưa có
        if not self.exit_reason:
            self.exit_reason = reason
        
        logger.important(f"Đóng vị thế {self.position_id}: {self.symbol} với P&L {self.pnl:.2f} ({self.pnl_percent:.2f}%)")
    
    def to_dict(self):
        """Chuyển đổi position thành dictionary để lưu trữ"""
        return {
            'position_id': self.position_id,
            'symbol': self.symbol,
            'entry_price': self.entry_price,
            'quantity': self.quantity,
            'value': self.value,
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
            'fee': self.fee
        }
    
    @staticmethod
    def from_dict(data):
        """Tạo position từ dictionary"""
        position = Position(
            symbol=data['symbol'],
            entry_price=data['entry_price'],
            quantity=data['quantity'],
            position_id=data['position_id'],
            stop_loss=data.get('stop_loss'),
            take_profit=data.get('take_profit'),
            trailing_stop=data.get('trailing_stop', False),
            fee=data.get('fee', 0)
        )
        
        # Cập nhật các trường bổ sung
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

    def _sell_order(self, symbol, quantity):
        """Dat lenh ban — smart limit hoac market tuy theo config"""
        if getattr(Config, 'USE_LIMIT_ORDERS', False) and hasattr(self.trade_executor, 'place_smart_sell'):
            return self.trade_executor.place_smart_sell(symbol, quantity,
                getattr(Config, 'LIMIT_ORDER_TIMEOUT_SECONDS', 3))
        return self.trade_executor.place_market_sell(symbol, quantity)

    def create_position(self, symbol, entry_price, quantity, stop_loss=None, take_profit=None, trailing_stop=False, fee=0):
        """Tạo vị thế mới"""
        position = Position(symbol, entry_price, quantity, stop_loss=stop_loss, 
                            take_profit=take_profit, trailing_stop=trailing_stop, fee=fee)
        self.positions.append(position)
        self.save_positions()
        
        logger.info(f"Vị thế mới được tạo cho {symbol}: {position.position_id}")
        
        return position
    
    def close_position(self, position_id, current_price, reason="", close_type="Normal"):
        """Close a position by ID and calculate profit/loss

        Parameters:
        -----------
        position_id : str
            The ID of the position to close
        current_price : float
            The current market price to close at
        reason : str, optional
            The reason for closing the position
        close_type : str, optional
            Type of closure: "Normal", "Stop Loss", "Take Profit", etc.

        Returns:
        --------
        dict
            Position information with profit/loss data
        """
        try:
            # Validate inputs
            if not position_id or not isinstance(position_id, str):
                logger.error(f"Invalid position_id: {position_id}")
                return None

            if not current_price or not isinstance(current_price, (int, float)) or current_price <= 0:
                logger.error(f"Invalid current_price: {current_price}")
                return None

            with self.lock:
                # Tìm vị thế theo position_id
                position = self.get_position_by_id(position_id)

                if not position:
                    logger.warning(f"Position {position_id} not found - cannot close")
                    return None

                # Thuc thi lenh ban that tren Binance TRUOC khi dong vi the
                if not Config.DEMO_MODE and self.trade_executor:
                    logger.info(
                        f"[LIVE] Ban {position.quantity} {position.symbol} "
                        f"(position {position_id}, reason={reason or close_type})"
                    )
                    sell_order = self._sell_order(
                        position.symbol, position.quantity
                    )
                    if not sell_order:
                        logger.error(f"[LIVE] Khong the ban {position.symbol} cho position {position_id}")
                        return None
                    if 'fills' in sell_order and len(sell_order['fills']) > 0:
                        actual_price = float(sell_order['fills'][0]['price'])
                        current_price = actual_price
                        logger.info(f"[LIVE] Da ban thuc te tai gia {actual_price}")

                # Set closed price and time
                position.exit_price = current_price
                position.exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                position.exit_reason = reason or position.exit_reason or close_type
                position.status = "CLOSED"

                # Calculate profit/loss
                profit_loss = (current_price - position.entry_price) * position.quantity - (position.fee or 0)
                
                # Lưu vị thế đã đóng
                position_dict = position.to_dict()
                self.closed_positions[position_id] = position_dict
                symbol = position.symbol
                
                # Update last trade time for the symbol
                self.last_position_time[symbol] = datetime.now()
                
                # Remove from open positions
                self.positions = [p for p in self.positions if p.position_id != position_id]
                
                # Update trade count and total P/L
                self.trade_count += 1
                self.total_pnl += profit_loss
                
                # Update win/loss stats
                if profit_loss > 0:
                    self.win_count += 1
                else:
                    self.loss_count += 1
                
                # Calculate net profit percentage
                entry_cost = position.entry_price * position.quantity
                if entry_cost > 0:
                    profit_percent = (profit_loss / entry_cost) * 100
                else:
                    profit_percent = 0
                    
                # Format log message
                if profit_loss > 0:
                    emoji = "🟢"
                    logger.important(f"{emoji} Closed position with PROFIT: {profit_loss:.5f} USDT ({profit_percent:.2f}%)")
                else:
                    emoji = "🔴"
                    logger.important(f"{emoji} Closed position with LOSS: {profit_loss:.5f} USDT ({profit_percent:.2f}%)")
                    
                # Ghi nhan vao daily loss tracker
                if self.daily_tracker:
                    self.daily_tracker.record_trade(profit_loss)

                # Luu thay doi
                self.save_positions()

                # Return position details
                return position_dict
        except Exception as e:
            logger.error(f"Error closing position {position_id}: {str(e)}")
            return None
    
    def close_all_positions(self, symbol, exit_price, reason="SIGNAL"):
        """Đóng tất cả vị thế mở của một symbol"""
        closed_count = 0
        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                # Kiểm tra nếu đang ở chế độ LIVE và có trade_executor
                if not Config.DEMO_MODE and self.trade_executor:
                    # Thực hiện lệnh bán trên Binance trước khi đóng vị thế trong hệ thống
                    logger.info(f"[LIVE] Đang thực hiện lệnh bán trên Binance cho vị thế {position.position_id}: {symbol}, số lượng {position.quantity}")
                    sell_order = self._sell_order(symbol, position.quantity)
                    
                    if not sell_order:
                        logger.error(f"[LIVE] Không thể thực hiện lệnh bán trên Binance cho vị thế {position.position_id}")
                        continue
                    
                    # Lấy giá thực tế từ kết quả lệnh bán nếu có
                    if 'fills' in sell_order and len(sell_order['fills']) > 0:
                        actual_price = float(sell_order['fills'][0]['price'])
                        exit_price = actual_price
                        logger.info(f"[LIVE] Đã bán thực tế với giá {actual_price} trên Binance")
                
                # Đóng vị thế trong hệ thống
                position.close(exit_price, reason)
                closed_count += 1
        
        if closed_count > 0:
            self.save_positions()
            logger.info(f"Đã đóng {closed_count} vị thế cho {symbol}")

        return closed_count

    def smart_close_positions(self, symbol, current_price, sell_strength=5.0, sell_confidence=0.5):
        """Đóng vị thế thông minh dựa trên độ mạnh tín hiệu bán

        Args:
            symbol: Cặp giao dịch
            current_price: Giá hiện tại
            sell_strength: Độ mạnh tín hiệu (0-10), càng cao càng đóng nhiều
            sell_confidence: Độ tin cậy (0-1)

        Returns:
            int: Số vị thế đã đóng
        """
        with self.lock:
            open_positions = self.get_open_positions(symbol)
            if not open_positions:
                return 0

            positions_to_close = []

            for position in open_positions:
                pnl_pct = (current_price / position.entry_price - 1) * 100

                if sell_strength >= 8.0:
                    # Tín hiệu rất mạnh: đóng tất cả
                    positions_to_close.append(position)
                elif sell_strength >= 6.0:
                    # Tín hiệu trung bình: đóng nếu không lỗ quá 0.3%
                    if pnl_pct >= -0.3:
                        positions_to_close.append(position)
                elif sell_strength >= 4.0:
                    # Tín hiệu yếu: chỉ đóng vị thế có lời > 0.5%
                    if pnl_pct >= 0.5:
                        positions_to_close.append(position)
                else:
                    # Tín hiệu rất yếu: chỉ đóng vị thế lời cao > 1%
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
                logger.info(f"Smart close: đã đóng {closed_count}/{len(open_positions)} vị thế {symbol} (strength={sell_strength:.1f})")

            return closed_count

    def update_positions(self, symbol, current_price):
        """Cập nhật trạng thái các vị thế của một symbol"""
        positions_to_close = []
        
        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                should_close = position.update(current_price)
                
                if should_close:
                    positions_to_close.append(position)
        
        closed_count = 0
        # Đóng các vị thế cần đóng
        for position in positions_to_close:
            # Kiểm tra nếu đang ở chế độ LIVE và có trade_executor
            if not Config.DEMO_MODE and self.trade_executor:
                # Thực hiện lệnh bán trên Binance trước khi đóng vị thế trong hệ thống
                logger.info(f"[LIVE] Đang thực hiện lệnh bán tự động ({position.exit_reason}) trên Binance cho vị thế {position.position_id}: {position.symbol}, số lượng {position.quantity}")
                sell_order = self._sell_order(position.symbol, position.quantity)
                
                if not sell_order:
                    logger.error(f"[LIVE] Không thể thực hiện lệnh bán tự động trên Binance cho vị thế {position.position_id}")
                    continue
                
                # Lấy giá thực tế từ kết quả lệnh bán nếu có
                if 'fills' in sell_order and len(sell_order['fills']) > 0:
                    actual_price = float(sell_order['fills'][0]['price'])
                    current_price = actual_price
                    logger.info(f"[LIVE] Đã bán tự động với giá {actual_price} trên Binance")
            
            # Đóng vị thế trong hệ thống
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
