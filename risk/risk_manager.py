from utils.logger import logger

class RiskManager:
    def __init__(self, client, config):
        self.client = client
        self.config = config
        
    def calculate_position_size(self, symbol, risk_percent):
        """Calculate position size based on risk percentage of account"""
        try:
            # Nếu đang ở chế độ demo hoặc không có API key hợp lệ thì sử dụng giá trị mặc định
            if self.config.DEMO_MODE or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                logger.info(f"Sử dụng kích thước vị thế mặc định trong chế độ demo: {self.config.QUANTITY}")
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
            
            logger.info(f"Kích thước vị thế: {position_size} cho rủi ro {risk_percent}%")
            return position_size
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            # Trả về kích thước mặc định trong trường hợp lỗi
            return self.config.QUANTITY
            
    def set_stop_loss(self, symbol, entry_price, stop_loss_percent):
        """Calculate stop loss price"""
        try:
            stop_loss_price = entry_price * (1 - stop_loss_percent)
            
            # Xác định số chữ số thập phân phù hợp dựa trên symbol và giá
            decimal_places = 8
            if entry_price >= 1000:  # BTC và các coin đắt tiền
                decimal_places = 2
            elif entry_price >= 100:  # ETH và các coin trung bình
                decimal_places = 3
            elif entry_price >= 1:  # Các coin giá thấp hơn
                decimal_places = 4
            elif entry_price >= 0.1:  # Các coin giá rất thấp như DOGE
                decimal_places = 5
            elif entry_price >= 0.01:
                decimal_places = 6
            elif entry_price >= 0.001:
                decimal_places = 7
            
            # Thêm log để debug
            logger.debug(f"Stop loss price for {symbol}: {stop_loss_price} (rounded to {decimal_places} decimal places)")
            
            return round(stop_loss_price, decimal_places)
        except Exception as e:
            logger.error(f"Error calculating stop loss: {e}")
            return None
        
    def set_take_profit(self, symbol, entry_price, take_profit_percent):
        """Calculate take profit price"""
        try:
            take_profit_price = entry_price * (1 + take_profit_percent)
            
            # Xác định số chữ số thập phân phù hợp dựa trên symbol và giá
            decimal_places = 8
            if entry_price >= 1000:  # BTC và các coin đắt tiền
                decimal_places = 2
            elif entry_price >= 100:  # ETH và các coin trung bình
                decimal_places = 3
            elif entry_price >= 1:  # Các coin giá thấp hơn
                decimal_places = 4
            elif entry_price >= 0.1:  # Các coin giá rất thấp như DOGE
                decimal_places = 5
            elif entry_price >= 0.01:
                decimal_places = 6
            elif entry_price >= 0.001:
                decimal_places = 7
            
            # Thêm log để debug
            logger.debug(f"Take profit price for {symbol}: {take_profit_price} (rounded to {decimal_places} decimal places)")
            
            return round(take_profit_price, decimal_places)
        except Exception as e:
            logger.error(f"Error calculating take profit: {e}")
            return None

    def calculate_atr(self, symbol, period=14, timeframe='1h'):
        """Tính toán chỉ số ATR (Average True Range)"""
        try:
            klines = self.client.get_klines(
                symbol=symbol,
                interval=timeframe,
                limit=period+1
            )
            
            tr_values = []
            for i in range(1, len(klines)):
                high = float(klines[i][2])
                low = float(klines[i][3])
                prev_close = float(klines[i-1][4])
                
                # True Range là max của 3 giá trị
                tr = max(
                    high - low,  # High - Low
                    abs(high - prev_close),  # |High - PrevClose|
                    abs(low - prev_close)  # |Low - PrevClose|
                )
                tr_values.append(tr)
            
            # ATR là trung bình của True Range
            atr = sum(tr_values) / len(tr_values)
            return atr
        except Exception as e:
            logger.error(f"Error calculating ATR: {e}")
            return None
