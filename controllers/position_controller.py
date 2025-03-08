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
        """Tính toán kích thước vị thế dựa trên % rủi ro"""
        try:
            if Config.DEMO_MODE:
                # Trong chế độ demo, sử dụng số lượng có sẵn
                trading_params = self.settings_controller.get_trading_params() if hasattr(self, 'settings_controller') else None
                default_quantity = trading_params.get('quantity', 0.001) if trading_params else 0.001
                
                # Đảm bảo không trả về None
                if default_quantity is None or default_quantity == 0:
                    logger.info(f"Sử dụng kích thước vị thế mặc định trong chế độ demo: 0.001 (ban đầu là {default_quantity})")
                    default_quantity = 0.001
                    
                return default_quantity
                
            # ...existing code...
                
        except Exception as e:
            logger.error(f"Lỗi khi tính toán kích thước vị thế: {e}")
            return 0.001  # Trả về giá trị mặc định an toàn thay vì None
    
    def reset_positions(self):
        """Reset tất cả vị thế"""
        return self.position_manager.reset_positions()
