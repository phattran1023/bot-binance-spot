from utils.logger import logger

class RiskManager:
    def __init__(self, client, config):
        self.client = client
        self.config = config
        
    def calculate_position_size(self, symbol, risk_percent):
        """Calculate position size based on risk percentage of account"""
        try:
            # Nếu đang ở chế độ demo hoặc không có API key
            if self.config.DEMO_MODE or not self.client.API_KEY:
                # Trả về kích thước mặc định trong trường hợp demo
                logger.info(f"Using default position size in demo mode: {self.config.QUANTITY}")
                return self.config.QUANTITY
                
            # Lấy số dư tài khoản
            account = self.client.get_account()
            usdt_balance = 0
            
            for balance in account['balances']:
                if balance['asset'] == 'USDT':
                    usdt_balance = float(balance['free'])
            
            # Lấy giá hiện tại
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            current_price = float(ticker['price'])
            
            # Tính toán số tiền rủi ro 
            risk_amount = usdt_balance * (risk_percent / 100)
            
            # Tính toán kích thước vị thế
            position_size = risk_amount / current_price
            
            # Làm tròn đến số thập phân phù hợp
            position_size = round(position_size, 6)
            
            logger.info(f"Position size calculated: {position_size} for risk {risk_percent}%")
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            # Trả về kích thước mặc định trong trường hợp lỗi
            return self.config.QUANTITY
            
    def set_stop_loss(self, symbol, entry_price, stop_loss_percent):
        """Calculate stop loss price"""
        stop_loss_price = entry_price * (1 - stop_loss_percent)
        return round(stop_loss_price, 2)
        
    def set_take_profit(self, symbol, entry_price, take_profit_percent):
        """Calculate take profit price"""
        take_profit_price = entry_price * (1 + take_profit_percent)
        return round(take_profit_price, 2)
