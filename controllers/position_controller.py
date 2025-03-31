import pandas as pd
from config.settings import Config
from trading.position_manager import PositionManager
from risk.risk_manager import RiskManager
from utils.logger import logger
from trading.fee_calculator import FeeCalculator

class PositionController:
    def __init__(self, client):
        self.client = client
        self.position_manager = PositionManager()
        self.risk_manager = RiskManager(client, Config)
        self.market_controller = None
    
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
        """Tính toán kích thước vị thế dựa theo mức độ rủi ro và số dư khả dụng"""
        try:
            # Lấy số dư khả dụng
            available_balance = self.get_available_balance()
            
            if available_balance <= 0:
                logger.warning("Không đủ số dư khả dụng để tính toán kích thước vị thế")
                return 0.001
                
            # Tính số tiền rủi ro dựa trên phần trăm
            risk_amount = available_balance * (risk_percent / 100)
            
            # Lấy giá hiện tại
            current_price = self.market_controller.get_current_price() if self.market_controller else 0
            if current_price is None or current_price <= 0:
                logger.warning(f"Không thể lấy giá hiện tại cho {symbol}, sử dụng giá mặc định")
                return 0.001
                
            # Tính kích thước vị thế cơ bản
            base_size = risk_amount / current_price
            
            # Điều chỉnh kích thước vị thế để tính đến phí
            adjusted_size = FeeCalculator.adjust_quantity_for_fees(base_size, current_price, risk_percent)
            
            # Làm tròn số lượng theo quy tắc của Binance
            precision = self._get_quantity_precision(symbol)
            position_size = round(adjusted_size, precision)
            
            logger.debug(f"Kích thước vị thế đã tính: {position_size} (đã tính phí)")
            return position_size if position_size > 0 else 0.001  # Ensure we return a positive value
        except Exception as e:
            logger.error(f"Lỗi khi tính kích thước vị thế: {e}")
            return 0.001
    
    def get_available_balance(self):
        """Lấy số dư khả dụng cho giao dịch"""
        try:
            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                # Nếu không có kết nối API, sử dụng số dư mặc định
                logger.warning("Không có kết nối API, sử dụng số dư mặc định")
                return 1000.0  # Giá trị mặc định

            if Config.DEMO_MODE:
                # In demo mode, use a fixed balance
                return 1000.0
            
            # Lấy thông tin tài khoản
            account_info = self.client.get_account()
            
            # Lấy số dư USDT khả dụng
            quote_currency = Config.TRADING_SYMBOL.replace(Config.TRADING_SYMBOL.rstrip('USDT'), '')
            if quote_currency == '':
                quote_currency = 'USDT'  # Mặc định là USDT
                
            for balance in account_info['balances']:
                if balance['asset'] == quote_currency:
                    free_balance = float(balance['free'])
                    logger.debug(f"Số dư {quote_currency} khả dụng: {free_balance}")
                    return free_balance
            
            # Nếu không tìm thấy quote_currency
            logger.warning(f"Không tìm thấy số dư cho {quote_currency}, sử dụng số dư mặc định")
            return 1000.0
        except Exception as e:
            logger.error(f"Lỗi khi lấy số dư khả dụng: {e}")
            return 1000.0  # Giá trị mặc định an toàn
    
    def _get_quantity_precision(self, symbol):
        """Lấy độ chính xác của số lượng cho symbol"""
        try:
            if self.client is None:
                return 5
                
            # Get exchange info for the symbol
            info = self.client.get_symbol_info(symbol)
            if info is None:
                return 5
                
            # Find the LOT_SIZE filter
            for filter_item in info['filters']:
                if filter_item['filterType'] == 'LOT_SIZE':
                    step_size = float(filter_item['stepSize'])
                    precision = 0
                    while step_size < 1:
                        step_size *= 10
                        precision += 1
                    return precision
            
            return 5
        except Exception as e:
            logger.error(f"Error getting quantity precision: {e}")
            return 5
    
    def reset_positions(self):
        """Reset tất cả vị thế"""
        return self.position_manager.reset_positions()
    
    def update_risk_settings(self, stop_loss_percent=None, take_profit_percent=None, 
                             use_stop_loss=None, use_take_profit=None, use_trailing_stop=None):
        """Cập nhật cài đặt quản lý rủi ro cho các vị thế mới"""
        from config.settings import Config
        
        if stop_loss_percent is not None:
            Config.STOP_LOSS_PERCENT = stop_loss_percent
        
        if take_profit_percent is not None:
            Config.TAKE_PROFIT_PERCENT = take_profit_percent
        
        if use_stop_loss is not None:
            Config.USE_STOP_LOSS = use_stop_loss
        
        if use_take_profit is not None:
            Config.USE_TAKE_PROFIT = use_take_profit
        
        if use_trailing_stop is not None:
            Config.USE_TRAILING_STOP = use_trailing_stop
        
        logger.info("Đã cập nhật cài đặt quản lý rủi ro")
        return True
