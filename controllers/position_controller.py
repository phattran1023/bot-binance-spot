from config.settings import Config
from trading.position_manager import PositionManager
from risk.risk_manager import RiskManager
from utils.logger import logger

class PositionController:
    def __init__(self, client):
        self.client = client
        self.position_manager = PositionManager()
        self.risk_manager = RiskManager(client, Config)
    
    def create_position(self, symbol, entry_price, quantity, stop_loss=None, take_profit=None, trailing_stop=None):
        """Tạo vị thế mới"""
        # Nếu không cung cấp stop_loss và take_profit, tính dựa trên Config
        if stop_loss is None and Config.USE_STOP_LOSS:
            stop_loss = self.risk_manager.set_stop_loss(symbol, entry_price, Config.STOP_LOSS_PERCENT)
            
        if take_profit is None and Config.USE_TAKE_PROFIT:
            take_profit = self.risk_manager.set_take_profit(symbol, entry_price, Config.TAKE_PROFIT_PERCENT)
            
        # Nếu không chỉ định trailing_stop, lấy từ Config
        if trailing_stop is None:
            trailing_stop = Config.USE_TRAILING_STOP
            
        return self.position_manager.create_position(
            symbol,
            entry_price,
            quantity,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop=trailing_stop
        )
    
    def close_position(self, position_id, exit_price):
        """Đóng vị thế"""
        return self.position_manager.close_position(position_id, exit_price)
    
    def close_all_positions(self, symbol, exit_price):
        """Đóng tất cả vị thế của một symbol"""
        return self.position_manager.close_all_positions(symbol, exit_price)
    
    def update_positions(self, symbol, current_price):
        """Cập nhật trạng thái các vị thế khi có thay đổi giá"""
        return self.position_manager.update_positions(symbol, current_price)
    
    def get_open_positions(self, symbol=None):
        """Lấy danh sách vị thế đang mở"""
        return self.position_manager.get_open_positions(symbol)
    
    def get_closed_positions(self, symbol=None):
        """Lấy danh sách vị thế đã đóng"""
        return self.position_manager.get_closed_positions(symbol)
    
    def get_position_by_id(self, position_id):
        """Lấy vị thế theo ID"""
        return self.position_manager.get_position_by_id(position_id)
    
    def get_position_data(self):
        """Lấy dữ liệu vị thế tổng hợp"""
        open_positions = self.position_manager.get_open_positions()
        total_value = self.position_manager.get_total_value()
        total_pnl = self.position_manager.get_total_pnl()
        
        return {
            'open_positions': [p.to_dict() for p in open_positions],
            'open_count': len(open_positions),
            'total_value': total_value,
            'total_pnl': total_pnl,
            'total_pnl_percent': (total_pnl / total_value * 100) if total_value else 0
        }
    
    def calculate_position_size(self, symbol, risk_percent):
        """Tính toán kích thước vị thế dựa trên quản lý rủi ro"""
        try:
            # Lấy số dư tài khoản (giả lập nếu là demo)
            balance = 10000  # Giá trị mặc định
            
            if not self.demo_mode and self.client:
                try:
                    account = self.client.get_account()
                    balances = account['balances']
                    for bal in balances:
                        if bal['asset'] == 'USDT':
                            balance = float(bal['free'])
                            break
                except Exception as e:
                    logger.error(f"Lỗi khi lấy số dư tài khoản: {e}")
            
            # Tính số tiền rủi ro
            risk_amount = balance * (risk_percent / 100)
            
            # Lấy giá hiện tại
            current_price = self.get_current_price(symbol)
            if current_price is None or current_price == 0:
                logger.warning(f"Không thể lấy giá hiện tại của {symbol}, sử dụng giá mặc định 40000")
                current_price = 40000  # Giá mặc định nếu không lấy được giá thực
            
            # Tính kích thước vị thế (số lượng)
            position_size = risk_amount / current_price
            
            # Làm tròn kích thước vị thế xuống để đảm bảo không vượt quá số dư
            if 'BTC' in symbol:
                position_size = round(position_size, 4)  # Làm tròn xuống 4 chữ số thập phân cho BTC
            else:
                position_size = round(position_size, 2)  # Làm tròn xuống 2 chữ số thập phân cho các coin khác
                
            logger.debug(f"Kích thước vị thế được tính: {position_size} (Số dư: {balance}, Rủi ro: {risk_percent}%, Giá: {current_price})")
            
            return position_size if position_size > 0 else 0.001  # Trả về tối thiểu 0.001 nếu kết quả là 0
        except Exception as e:
            logger.error(f"Lỗi khi tính toán kích thước vị thế: {e}")
            return 0.001  # Giá trị mặc định an toàn
    
    def reset_positions(self):
        """Reset tất cả vị thế"""
        return self.position_manager.reset_positions()
