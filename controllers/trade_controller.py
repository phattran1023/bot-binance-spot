from config.settings import Config
from trading.executor import TradeExecutor
from trading.trade_tracker import TradeTracker
from utils.logger import logger

class TradeController:
    def __init__(self, client):
        self.client = client
        self.trade_executor = TradeExecutor(client)
        self.trade_tracker = TradeTracker(Config)
        self.open_orders = []
    
    def update_open_orders(self):
        """Cập nhật danh sách lệnh đang mở"""
        try:
            if not self.client or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY or Config.DEMO_MODE:
                # Bỏ qua nếu không có API key hoặc đang trong chế độ demo
                return
            
            orders = self.client.get_open_orders(symbol=Config.TRADING_SYMBOL)
            self.open_orders = orders
            
            # Log nếu có lệnh đang mở
            if orders:
                logger.info(f"Có {len(orders)} lệnh đang mở cho {Config.TRADING_SYMBOL}")
        except Exception as e:
            logger.error(f"Lỗi cập nhật lệnh đang mở: {e}")
    
    def execute_buy(self, quantity=None, symbol=None, price=None):
        """Thực hiện lệnh mua"""
        try:
            if symbol is None and quantity is not None:
                symbol = Config.TRADING_SYMBOL
                
            elif symbol is not None and quantity is None:
                quantity = symbol
                symbol = Config.TRADING_SYMBOL
            
            if Config.DEMO_MODE:
                # Giả lập mua trong chế độ demo
                trade = self.trade_tracker.add_trade(symbol, 'BUY', quantity, price)
                logger.info(f"[DEMO] Thực hiện MUA {quantity} {symbol} tại giá {price}")
                return {'price': price, 'quantity': quantity, 'trade_id': trade['id']}
            else:
                # Thực hiện giao dịch thật
                order = self.trade_executor.place_market_buy(symbol, quantity)
                if order:
                    price = float(order['fills'][0]['price'])
                    trade = self.trade_tracker.add_trade(symbol, 'BUY', quantity, price, order['orderId'])
                    logger.info(f"[LIVE] Thực hiện MUA {quantity} {symbol} tại giá {price}")
                    return {'price': price, 'quantity': quantity, 'order_id': order['orderId']}
                return None
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Lỗi thực hiện lệnh mua: {error_msg}")
            
            # Return the error information instead of None
            if "insufficient balance" in error_msg.lower():
                return {'success': False, 'error': 'Số dư không đủ để thực hiện giao dịch này'}
            else:
                return {'success': False, 'error': f'Lỗi: {error_msg}'}
    
    def execute_sell(self, quantity=None, symbol=None, price=None):
        """Thực hiện lệnh bán"""
        try:
            # If only quantity is provided (based on how bot_controller.py calls it)
            if symbol is None and quantity is not None:
                symbol = Config.TRADING_SYMBOL
                
            # If called with symbol as first arg and quantity as second (original signature)
            elif symbol is not None and quantity is None:
                quantity = symbol
                symbol = Config.TRADING_SYMBOL
            
            if Config.DEMO_MODE:
                # Giả lập bán trong chế độ demo
                trade = self.trade_tracker.add_trade(symbol, 'SELL', quantity, price)
                logger.info(f"[DEMO] Thực hiện BÁN {quantity} {symbol} tại giá {price}")
                return {'price': price, 'quantity': quantity, 'trade_id': trade['id']}
            else:
                # Thực hiện giao dịch thật
                order = self.trade_executor.place_market_sell(symbol, quantity)
                if order:
                    price = float(order['fills'][0]['price'])
                    trade = self.trade_tracker.add_trade(symbol, 'SELL', quantity, price, order['orderId'])
                    logger.info(f"[LIVE] Thực hiện BÁN {quantity} {symbol} tại giá {price}")
                    return {'price': price, 'quantity': quantity, 'order_id': order['orderId']}
                return None
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Lỗi thực hiện lệnh bán: {error_msg}")
            
            if "insufficient balance" in error_msg.lower():
                return {'success': False, 'error': 'Số dư không đủ để thực hiện giao dịch này'}
            else:
                return {'success': False, 'error': f'Lỗi: {error_msg}'}
    
    def get_recent_trades(self, symbol=None, limit=10):
        """Lấy danh sách giao dịch gần đây"""
        return self.trade_tracker.get_trades(symbol, limit)
    
    def get_pnl_data(self, symbol=None):
        """Lấy dữ liệu lãi/lỗ"""
        return self.trade_tracker.calculate_pnl(symbol)
    
    def get_open_orders(self):
        """Lấy danh sách lệnh đang mở"""
        return self.open_orders
    
    def reset_trades(self):
        """Reset lịch sử giao dịch"""
        return self.trade_tracker.reset_trades()

    def reset_trade_history(self):
        """Alias cho reset_trades để giữ tính nhất quán API"""
        return self.reset_trades()
