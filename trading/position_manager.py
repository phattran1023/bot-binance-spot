from datetime import datetime
from utils.logger import logger
import json
import os

class Position:
    def __init__(self, symbol, entry_price, quantity, entry_time, position_id=None, 
                 stop_loss=None, take_profit=None, trailing_stop=False):
        self.position_id = position_id or datetime.now().strftime('%Y%m%d%H%M%S')
        self.symbol = symbol
        self.entry_price = entry_price
        self.quantity = quantity
        self.entry_time = entry_time
        self.exit_price = None
        self.exit_time = None
        self.status = "OPEN"  # OPEN, CLOSED
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        self.trailing_stop = trailing_stop
        self.trailing_stop_price = stop_loss if trailing_stop else None
        self.pnl = 0
        self.pnl_percent = 0
        self.value = entry_price * quantity
        
    def update_price(self, current_price):
        """Cập nhật giá hiện tại và tính toán lãi/lỗ"""
        if self.status == "CLOSED":
            return False
            
        self.pnl = (current_price - self.entry_price) * self.quantity
        self.pnl_percent = (current_price / self.entry_price - 1) * 100
        
        # Cập nhật trailing stop nếu được bật và giá tăng
        if self.trailing_stop and current_price > self.entry_price:
            # Tính toán stop loss mới
            potential_stop = current_price * (1 - 0.02)  # 2% dưới giá hiện tại
            
            # Chỉ cập nhật trailing stop nếu nó cao hơn stop loss hiện tại
            if self.trailing_stop_price is None or potential_stop > self.trailing_stop_price:
                self.trailing_stop_price = potential_stop
                logger.info(f"Trailing stop updated: {self.trailing_stop_price} for position {self.position_id}")
        
        return True
        
    def should_close(self, current_price):
        """Kiểm tra xem vị thế có nên được đóng không"""
        if self.status == "CLOSED":
            return False
            
        # Kiểm tra take profit
        if self.take_profit and current_price >= self.take_profit:
            return "TAKE_PROFIT"
            
        # Kiểm tra stop loss hoặc trailing stop
        if self.trailing_stop and self.trailing_stop_price and current_price <= self.trailing_stop_price:
            return "TRAILING_STOP"
        elif self.stop_loss and current_price <= self.stop_loss:
            return "STOP_LOSS"
            
        return False
        
    def close_position(self, exit_price, exit_time):
        """Đóng vị thế"""
        if self.status == "CLOSED":
            return False
            
        self.exit_price = exit_price
        self.exit_time = exit_time
        self.status = "CLOSED"
        self.pnl = (exit_price - self.entry_price) * self.quantity
        self.pnl_percent = (exit_price / self.entry_price - 1) * 100
        
        return True
        
    def to_dict(self):
        """Chuyển đổi vị thế sang định dạng dict để lưu trữ"""
        return {
            'position_id': self.position_id,
            'symbol': self.symbol,
            'entry_price': self.entry_price,
            'quantity': self.quantity,
            'entry_time': self.entry_time,
            'exit_price': self.exit_price,
            'exit_time': self.exit_time,
            'status': self.status,
            'stop_loss': self.stop_loss,
            'take_profit': self.take_profit,
            'trailing_stop': self.trailing_stop,
            'trailing_stop_price': self.trailing_stop_price,
            'pnl': self.pnl,
            'pnl_percent': self.pnl_percent,
            'value': self.value
        }
        
    @staticmethod
    def from_dict(data):
        """Tạo vị thế từ định dạng dict"""
        position = Position(
            data['symbol'],
            data['entry_price'],
            data['quantity'],
            data['entry_time'],
            position_id=data['position_id'],
            stop_loss=data['stop_loss'],
            take_profit=data['take_profit'],
            trailing_stop=data['trailing_stop']
        )
        
        position.exit_price = data['exit_price']
        position.exit_time = data['exit_time']
        position.status = data['status']
        position.trailing_stop_price = data['trailing_stop_price']
        position.pnl = data['pnl']
        position.pnl_percent = data['pnl_percent']
        position.value = data['value']
        
        return position


class PositionManager:
    def __init__(self):
        self.positions = []
        self.positions_file = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            'data', 
            'positions.json'
        )
        self.load_positions()
        
    def load_positions(self):
        """Tải dữ liệu vị thế từ file"""
        try:
            if os.path.exists(self.positions_file):
                with open(self.positions_file, 'r') as f:
                    data = json.load(f)
                    self.positions = [Position.from_dict(pos) for pos in data]
                    logger.info(f"Loaded {len(self.positions)} positions from file")
            else:
                self.positions = []
        except Exception as e:
            logger.error(f"Error loading positions: {e}")
            self.positions = []
            
    def save_positions(self):
        """Lưu dữ liệu vị thế vào file"""
        try:
            data = [pos.to_dict() for pos in self.positions]
            with open(self.positions_file, 'w') as f:
                json.dump(data, f, indent=4)
                
            logger.info(f"Saved {len(self.positions)} positions to file")
        except Exception as e:
            logger.error(f"Error saving positions: {e}")
            
    def create_position(self, symbol, entry_price, quantity, stop_loss=None, 
                        take_profit=None, trailing_stop=False):
        """Tạo vị thế mới"""
        entry_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        position = Position(
            symbol, 
            entry_price, 
            quantity, 
            entry_time, 
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop=trailing_stop
        )
        
        self.positions.append(position)
        self.save_positions()
        
        logger.important(f"New position created: {symbol} at {entry_price} (ID: {position.position_id})")
        return position
        
    def close_position(self, position_id, exit_price):
        """Đóng vị thế"""
        for position in self.positions:
            if position.position_id == position_id and position.status == "OPEN":
                exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                position.close_position(exit_price, exit_time)
                self.save_positions()
                
                logger.important(f"Closed position: {position.symbol} at {exit_price} (ID: {position_id})")
                logger.important(f"P&L: {position.pnl:.2f} ({position.pnl_percent:.2f}%)")
                return True
                
        return False
        
    def close_all_positions(self, symbol, exit_price):
        """Đóng tất cả vị thế của một symbol"""
        closed = 0
        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                position.close_position(exit_price, exit_time)
                closed += 1
                
        if closed > 0:
            self.save_positions()
            logger.important(f"Closed {closed} positions for {symbol}")
            
        return closed
        
    def update_positions(self, symbol, current_price):
        """Cập nhật trạng thái các vị thế khi có thay đổi giá"""
        updated = 0
        for position in self.positions:
            if position.symbol == symbol and position.status == "OPEN":
                position.update_price(current_price)
                updated += 1
                
                # Kiểm tra điều kiện đóng vị thế
                close_reason = position.should_close(current_price)
                if close_reason:
                    exit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    position.close_position(current_price, exit_time)
                    
                    logger.important(f"Position closed ({close_reason}): {position.symbol} at {current_price}")
                    logger.important(f"P&L: {position.pnl:.2f} ({position.pnl_percent:.2f}%)")
        
        if updated > 0:
            self.save_positions()
            
        return updated
        
    def get_open_positions(self, symbol=None):
        """Lấy tất cả vị thế đang mở"""
        if symbol:
            return [p for p in self.positions if p.symbol == symbol and p.status == "OPEN"]
        else:
            return [p for p in self.positions if p.status == "OPEN"]
            
    def get_closed_positions(self, symbol=None):
        """Lấy tất cả vị thế đã đóng"""
        if symbol:
            return [p for p in self.positions if p.symbol == symbol and p.status == "CLOSED"]
        else:
            return [p for p in self.positions if p.status == "CLOSED"]
            
    def get_position_by_id(self, position_id):
        """Lấy vị thế theo ID"""
        for position in self.positions:
            if position.position_id == position_id:
                return position
        return None
        
    def get_total_value(self, symbol=None):
        """Tính tổng giá trị vốn của các vị thế đang mở"""
        open_positions = self.get_open_positions(symbol)
        return sum(p.value for p in open_positions)
        
    def get_total_pnl(self, symbol=None):
        """Tính tổng lãi/lỗ của các vị thế đang mở"""
        open_positions = self.get_open_positions(symbol)
        return sum(p.pnl for p in open_positions)

    def reset_positions(self):
        """Reset all positions data"""
        # Backup existing positions
        if os.path.exists(self.positions_file):
            backup_file = self.positions_file.replace('.json', f'_backup_{datetime.now().strftime("%Y%m%d%H%M%S")}.json')
            try:
                # Copy current file to backup
                with open(self.positions_file, 'r') as src, open(backup_file, 'w') as dst:
                    dst.write(src.read())
                logger.info(f"Backed up positions to {backup_file}")
            except Exception as e:
                logger.error(f"Failed to backup positions: {e}")
        
        # Clear positions and save
        self.positions = []
        self.save_positions()
        logger.important("All positions have been reset")
        return True
