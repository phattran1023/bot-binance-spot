from config.settings import Config
from trading.executor import TradeExecutor
from trading.trade_tracker import TradeTracker
from utils.logger import logger
from datetime import datetime, timedelta
class TradeController:
    def __init__(self, client, market_controller=None):
        self.client = client
        self.trade_executor = TradeExecutor(client)
        self.trade_tracker = TradeTracker(Config)
        self.market_controller = market_controller  # Lưu tham chiếu đến market_controller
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
    
    def get_current_price(self):
        """Lấy giá hiện tại thông qua market_controller"""
        if hasattr(self, 'market_controller') and self.market_controller:
            return self.market_controller.get_current_price()
        else:
            logger.error("Không thể lấy giá hiện tại: market_controller chưa được khởi tạo")
            return None
    
    def execute_buy(self, quantity):
        """Thực hiện lệnh mua với số lượng chỉ định"""
        try:
            if quantity is None or quantity <= 0:
                logger.error("Số lượng mua không hợp lệ")
                return {'success': False, 'error': 'Số lượng mua không hợp lệ'}
                
            symbol = Config.TRADING_SYMBOL
            price = self.get_current_price()
            
            if price is None or price == 0:
                logger.error("Không thể lấy giá hiện tại")
                return {'success': False, 'error': 'Không thể lấy giá hiện tại'}
            
            # Thực hiện đặt lệnh
            if Config.DEMO_MODE:
                # Chế độ demo - giả lập giao dịch
                logger.info(f"[DEMO] Mua {quantity} {symbol} với giá {price}")
                order = {
                    'symbol': symbol,
                    'side': 'BUY',
                    'quantity': quantity,
                    'price': price,
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                
                # Thêm giao dịch vào lịch sử
                self.trade_tracker.add_trade(symbol, 'BUY', quantity, price)
                return order
            else:
                # Chế độ thực - đặt lệnh thực
                try:
                    # Làm tròn số lượng để phù hợp với quy tắc của sàn
                    quantity = self._round_quantity(quantity, symbol)
                    
                    # Kiểm tra xem số lượng đã làm tròn có hợp lệ không
                    if quantity <= 0:
                        logger.error(f"Số lượng sau khi làm tròn không hợp lệ: {quantity}")
                        return {'success': False, 'error': 'Số lượng sau khi làm tròn không hợp lệ'}
                    
                    # Thực hiện đặt lệnh thị trường
                    order = self.trade_executor.place_market_buy(symbol, quantity)
                    
                    if order:
                        # Thêm giao dịch vào lịch sử
                        self.trade_tracker.add_trade(symbol, 'BUY', quantity, price, order.get('orderId'))
                        
                        logger.info(f"Đã đặt lệnh mua {quantity} {symbol} với giá {price}")
                        return order
                    else:
                        logger.error("Không thể đặt lệnh mua")
                        return {'success': False, 'error': 'Không thể đặt lệnh mua'}
                        
                except Exception as e:
                    logger.error(f"Lỗi thực hiện lệnh mua: {e}")
                    return {'success': False, 'error': f'Lỗi: {str(e)}'}
                    
        except Exception as e:
            logger.error(f"Lỗi thực hiện lệnh mua: {e}")
            return {'success': False, 'error': f'Lỗi: {str(e)}'}
    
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

    def get_signals(self):
        """
        Lấy danh sách tín hiệu giao dịch
        
        Returns:
        --------
        list
            Danh sách tín hiệu giao dịch
        """
        try:
            # Trả về danh sách tín hiệu đã lưu trữ
            return self.signals.copy()
        except Exception as e:
            logger.error(f"Lỗi khi lấy tín hiệu: {e}")
            return []
