from binance.enums import *
from utils.logger import logger
from config.settings import Config

class TradeExecutor:
    def __init__(self, client):
        self.client = client
        self.min_notional = {}  # Cache cho min_notional của các symbol
    
    def place_market_buy(self, symbol, quantity):
        try:
            # Kiểm tra giá trị lệnh tối thiểu (MIN_NOTIONAL)
            current_price = self._get_current_price(symbol)
            if current_price is None:
                logger.error(f"Không thể lấy giá hiện tại cho {symbol}, không thể đặt lệnh mua")
                return None
                
            order_value = float(quantity) * current_price
            min_notional = self._get_min_notional(symbol)
            
            if order_value < min_notional:
                # Nếu giá trị lệnh nhỏ hơn min_notional, điều chỉnh số lượng
                adjusted_quantity = min_notional / current_price * 1.05  # Thêm 5% để đảm bảo
                
                # Làm tròn số lượng theo quy tắc của symbol
                precision = self._get_quantity_precision(symbol)
                adjusted_quantity = round(adjusted_quantity, precision)
                
                logger.warning(f"Giá trị lệnh ({order_value:.2f} USDT) nhỏ hơn giá trị tối thiểu ({min_notional:.2f} USDT). Điều chỉnh số lượng từ {quantity} thành {adjusted_quantity}")
                quantity = adjusted_quantity
            
            # Đặt lệnh với số lượng đã điều chỉnh
            order = self.client.create_order(
                symbol=symbol,
                side=SIDE_BUY,
                type=ORDER_TYPE_MARKET,
                quantity=quantity
            )
            logger.info(f"Market Buy Order: {order}")
            return order
        except Exception as e:
            logger.error(f"Error placing market buy: {e}")
            return None
    
    def place_market_sell(self, symbol, quantity):
        try:
            order = self.client.create_order(
                symbol=symbol,
                side=SIDE_SELL,
                type=ORDER_TYPE_MARKET,
                quantity=quantity
            )
            logger.info(f"Market Sell Order: {order}")
            return order
        except Exception as e:
            logger.error(f"Error placing market sell: {e}")
            return None

    def _get_current_price(self, symbol):
        """Lấy giá hiện tại của symbol"""
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Lỗi khi lấy giá hiện tại cho {symbol}: {e}")
            return None
            
    def _get_min_notional(self, symbol):
        """Lấy giá trị lệnh tối thiểu (MIN_NOTIONAL) cho symbol"""
        # Nếu đã có trong cache, sử dụng giá trị đó
        if symbol in self.min_notional:
            return self.min_notional[symbol]
            
        # Nếu chưa có, lấy thông tin từ API
        try:
            symbol_info = self.client.get_symbol_info(symbol)
            for filter_item in symbol_info['filters']:
                if filter_item['filterType'] == 'MIN_NOTIONAL':
                    min_notional_value = float(filter_item['minNotional'])
                    self.min_notional[symbol] = min_notional_value
                    return min_notional_value
            
            # Nếu không tìm thấy, sử dụng giá trị mặc định
            self.min_notional[symbol] = 5.0
            return 5.0
        except Exception as e:
            logger.error(f"Lỗi khi lấy min_notional cho {symbol}: {e}")
            return 5.0  # Giá trị mặc định
            
    def _get_quantity_precision(self, symbol):
        """Lấy độ chính xác của số lượng cho symbol"""
        try:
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
            
            return 5  # Giá trị mặc định
        except Exception as e:
            logger.error(f"Lỗi khi lấy độ chính xác số lượng cho {symbol}: {e}")
            return 5

    def place_limit_sell(self, symbol, quantity, price):
        """Place a limit sell order"""
        try:
            order = self.client.create_order(
                symbol=symbol,
                side=SIDE_SELL,
                type=ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(price)
            )
            logger.info(f"Limit Sell Order: {order}")
            return order
        except Exception as e:
            logger.error(f"Error placing limit sell: {e}")
            return None
            
    def place_stop_loss(self, symbol, quantity, stop_price):
        """Place a stop loss order"""
        try:
            order = self.client.create_order(
                symbol=symbol,
                side=SIDE_SELL,
                type=ORDER_TYPE_STOP_LOSS_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(stop_price * 0.99),  # Set limit price slightly below stop price
                stopPrice=str(stop_price)
            )
            logger.info(f"Stop Loss Order: {order}")
            return order
        except Exception as e:
            logger.error(f"Error placing stop loss: {e}")
            return None
            
    def place_take_profit(self, symbol, quantity, take_profit_price):
        """Place a take profit order"""
        try:
            order = self.client.create_order(
                symbol=symbol,
                side=SIDE_SELL,
                type=ORDER_TYPE_LIMIT,
                timeInForce=TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(take_profit_price)
            )
            logger.info(f"Take Profit Order: {order}")
            return order
        except Exception as e:
            logger.error(f"Error placing take profit: {e}")
            return None
            
    def cancel_order(self, symbol, order_id):
        """Cancel an existing order"""
        try:
            result = self.client.cancel_order(
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Order Cancelled: {result}")
            return result
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return None
