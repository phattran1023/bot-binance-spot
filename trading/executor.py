from binance.enums import *
from utils.logger import logger

class TradeExecutor:
    def __init__(self, client):
        self.client = client
    
    def place_market_buy(self, symbol, quantity):
        try:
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
