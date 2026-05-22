from config.settings import Config
from trading.executor import TradeExecutor
from trading.trade_tracker import TradeTracker
from utils.logger import logger
from datetime import datetime, timedelta
from utils.api_retry import api_retry

class TradeController:
    def __init__(self, client, market_controller=None):
        self.client = client
        self.trade_executor = TradeExecutor(client)
        self.trade_tracker = TradeTracker(Config)
        self.market_controller = market_controller  # Lưu tham chiếu đến market_controller
        self.open_orders = []
        
        # Thêm thuộc tính cho theo dõi drawdown
        self.balance_history = []  # Lịch sử số dư tài khoản
        self.max_balance = 0  # Số dư tài khoản cao nhất trong thời gian theo dõi
        self.current_balance = 0  # Số dư tài khoản hiện tại
        self.last_balance_update = None  # Thời điểm cập nhật số dư gần nhất
        self.drawdown_pct = 0  # Phần trăm drawdown hiện tại
        
        # Khởi tạo giá trị ban đầu
        self._update_account_balance()
    
    @api_retry(retries=3)
    def _update_account_balance(self):
        """Cập nhật số dư tài khoản và tính toán drawdown"""
        try:
            # Kiểm tra xem đã update trong vòng 5 phút chưa
            now = datetime.now()
            if (self.last_balance_update is not None and 
                (now - self.last_balance_update) < timedelta(minutes=5)):
                return self.current_balance, self.drawdown_pct
            
            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                # Nếu không có API, sử dụng giá trị giả lập
                self.current_balance = 1000.0
                self.drawdown_pct = 0.0
                return self.current_balance, self.drawdown_pct
                
            # Lấy thông tin tài khoản
            if not Config.DEMO_MODE:
                account_info = self.client.get_account()
                
                # Tính toán tổng giá trị tài khoản (quy đổi ra USDT)
                total_balance = 0.0
                
                # Ưu tiên lấy USDT
                for balance in account_info['balances']:
                    if balance['asset'] == 'USDT':
                        total_balance += float(balance['free']) + float(balance['locked'])
                
                # Thêm các tài sản khác (có số dư > 0)
                for balance in account_info['balances']:
                    if balance['asset'] != 'USDT' and (float(balance['free']) > 0 or float(balance['locked']) > 0):
                        asset_amount = float(balance['free']) + float(balance['locked'])
                        
                        # Tính giá trị quy đổi sang USDT
                        try:
                            symbol = f"{balance['asset']}USDT"
                            price = float(self.client.get_symbol_ticker(symbol=symbol)['price'])
                            asset_value = asset_amount * price
                            total_balance += asset_value
                        except:
                            # Nếu không tìm thấy cặp với USDT, thử với BTC
                            try:
                                symbol = f"{balance['asset']}BTC"
                                price = float(self.client.get_symbol_ticker(symbol=symbol)['price'])
                                btc_price = float(self.client.get_symbol_ticker(symbol='BTCUSDT')['price'])
                                asset_value = asset_amount * price * btc_price
                                total_balance += asset_value
                            except:
                                # Bỏ qua nếu không thể quy đổi
                                pass
            else:
                # Trong chế độ DEMO, sử dụng giá trị mô phỏng
                balance_info = self.trade_tracker.simulate_account_balance()
                total_balance = balance_info['current_balance']
            
            # Cập nhật balance history
            self.balance_history.append({
                'timestamp': now,
                'balance': total_balance
            })
            
            # Giới hạn lịch sử số dư trong khoảng thời gian cấu hình
            cutoff_date = now - timedelta(days=Config.DRAWDOWN_CALCULATION_DAYS)
            self.balance_history = [entry for entry in self.balance_history if entry['timestamp'] >= cutoff_date]
            
            # Tìm giá trị cao nhất trong lịch sử
            max_balance_entry = max(self.balance_history, key=lambda x: x['balance']) if self.balance_history else {'balance': total_balance}
            self.max_balance = max_balance_entry['balance']
            
            # Tính drawdown
            if self.max_balance > 0:
                self.drawdown_pct = ((self.max_balance - total_balance) / self.max_balance) * 100
            else:
                self.drawdown_pct = 0
                
            # Cập nhật giá trị hiện tại
            self.current_balance = total_balance
            self.last_balance_update = now
            
            return total_balance, self.drawdown_pct
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật số dư tài khoản: {e}")
            return self.current_balance, self.drawdown_pct
    
    def get_account_drawdown(self):
        """Trả về drawdown hiện tại của tài khoản"""
        self._update_account_balance()
        return {
            'current_balance': self.current_balance,
            'max_balance': self.max_balance,
            'drawdown_pct': self.drawdown_pct,
            'drawdown_protection_enabled': Config.ENABLE_DRAWDOWN_PROTECTION,
            'max_drawdown': Config.MAX_ACCOUNT_DRAWDOWN
        }
    
    def is_drawdown_limit_exceeded(self):
        """Kiểm tra xem drawdown có vượt quá giới hạn cấu hình không"""
        # Tính lại drawdown hiện tại
        self._update_account_balance()
        
        # Kiểm tra với cấu hình
        if not Config.ENABLE_DRAWDOWN_PROTECTION:
            return False
            
        return self.drawdown_pct >= Config.MAX_ACCOUNT_DRAWDOWN
    
    def reset_drawdown_tracking(self):
        """Reset theo dõi drawdown (khi nạp thêm tiền)"""
        self.balance_history = []
        self._update_account_balance()
        self.max_balance = self.current_balance  # Đặt lại giá trị max thành giá trị hiện tại
        self.drawdown_pct = 0
        logger.important(f"Đã reset theo dõi drawdown. Giá trị cơ sở mới: {self.current_balance:.2f} USDT")
        return True
    
    def update_open_orders(self):
        """Cập nhật danh sách lệnh đang mở"""
        try:
            if not self.client or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY or Config.DEMO_MODE:
                # Bỏ qua nếu không có API key hoặc đang trong chế độ demo
                return
            
            # Sử dụng _request_with_time_sync để tự động xử lý lỗi timestamp
            from utils.api_retry import _request_with_time_sync
            orders = _request_with_time_sync(self.client, 'get_open_orders', symbol=Config.TRADING_SYMBOL)
            self.open_orders = orders
            
            # Log nếu có lệnh đang mở
            if orders:
                logger.info(f"Có {len(orders)} lệnh đang mở cho {Config.TRADING_SYMBOL}")
        except Exception as e:
            logger.error(f"Lỗi cập nhật lệnh đang mở: {e}")
            # Thử đồng bộ hóa thời gian nếu gặp lỗi
            if isinstance(e, Exception) and "Timestamp for this request" in str(e):
                from gui.utils import sync_binance_time
                if sync_binance_time(self.client):
                    logger.info("Đã đồng bộ hóa thời gian với Binance sau lỗi timestamp")
    
    def get_current_price(self):
        """Lấy giá hiện tại thông qua market_controller"""
        if hasattr(self, 'market_controller') and self.market_controller:
            return self.market_controller.get_current_price()
        else:
            logger.error("Không thể lấy giá hiện tại: market_controller chưa được khởi tạo")
            return None
    
    def _round_quantity(self, quantity, symbol):
        """Lam tron so luong theo quy tac cua san Binance."""
        try:
            info = self.client.get_symbol_info(symbol)
            if info and 'filters' in info:
                for f in info['filters']:
                    if f['filterType'] == 'LOT_SIZE':
                        step_size = float(f['stepSize'])
                        min_qty = float(f['minQty'])
                        quantity = max(min_qty, quantity)
                        quantity = round(quantity / step_size) * step_size
                        # Gioi han so chu so thap phan
                        precision = len(str(step_size).rstrip('0').split('.')[-1]) if '.' in str(step_size) else 0
                        return round(quantity, precision)
            return quantity
        except Exception:
            return quantity

    @api_retry
    def execute_buy(self, quantity):
        """Thực hiện lệnh mua với số lượng chỉ định"""
        try:
            if quantity is None or quantity <= 0:
                logger.error("Số lượng mua không hợp lệ")
                return {'success': False, 'error': 'Số lượng mua không hợp lệ'}
                
            symbol = Config.TRADING_SYMBOL
            price = self.get_current_price()
            
            if price is None or price == 0:
                logger.error("Không thể lấy giá hiện tại để thực hiện giao dịch")
                return {'success': False, 'error': 'Không thể lấy giá hiện tại để thực hiện giao dịch'}
            
            # Thực hiện đặt lệnh
            if Config.DEMO_MODE:
                # Chế độ demo - giả lập giao dịch
                logger.info(f"[DEMO] Mua {quantity} {symbol} với giá {price}")
                order = {
                    'symbol': symbol,
                    'side': 'BUY',
                    'quantity': quantity,
                    'price': price,
                    'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'success': True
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
    
    @api_retry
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
            
            # Nếu price không được cung cấp, lấy giá hiện tại
            if price is None:
                price = self.get_current_price()
                if price is None or price == 0:
                    logger.error("Không thể lấy giá hiện tại để thực hiện giao dịch bán")
                    return {'success': False, 'error': 'Không thể lấy giá hiện tại để thực hiện giao dịch bán'}
            
            if Config.DEMO_MODE:
                # Giả lập bán trong chế độ demo
                trade = self.trade_tracker.add_trade(symbol, 'SELL', quantity, price)
                logger.info(f"[DEMO] Thực hiện BÁN {quantity} {symbol} tại giá {price}")
                return {'price': price, 'quantity': quantity, 'trade_id': trade['id'], 'success': True}
            else:
                # Thực hiện giao dịch thật
                order = self.trade_executor.place_market_sell(symbol, quantity)
                if order:
                    executed_price = float(order['fills'][0]['price']) if 'fills' in order and len(order['fills']) > 0 else price
                    trade = self.trade_tracker.add_trade(symbol, 'SELL', quantity, executed_price, order['orderId'])
                    logger.info(f"[LIVE] Thực hiện BÁN {quantity} {symbol} tại giá {executed_price}")
                    return {'price': executed_price, 'quantity': quantity, 'order_id': order['orderId'], 'success': True}
                return {'success': False, 'error': 'Không thể thực hiện lệnh bán'}
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Lỗi thực hiện lệnh bán: {error_msg}")
            
            if "insufficient balance" in error_msg.lower():
                return {'success': False, 'error': 'Số dư không đủ để thực hiện giao dịch này'}
            else:
                return {'success': False, 'error': f'Lỗi: {error_msg}'}
    
    def get_recent_trades(self, limit=5):
        """
        Lấy danh sách các giao dịch gần đây nhất
        
        Parameters:
        -----------
        limit : int, optional
            Số lượng giao dịch gần đây cần lấy, mặc định là 5
            
        Returns:
        --------
        list
            Danh sách các giao dịch gần đây nhất, sắp xếp theo thời gian gần nhất
        """
        try:
            # Lấy tất cả các giao dịch từ trade tracker
            all_trades = self.trade_tracker.get_all_trades()
            
            # Sắp xếp theo thời gian gần nhất (entry_time hoặc exit_time nếu có)
            def get_trade_time(trade):
                if hasattr(trade, 'exit_time') and trade.exit_time:
                    return trade.exit_time
                return trade.entry_time if hasattr(trade, 'entry_time') else datetime.now()
                
            sorted_trades = sorted(all_trades, key=get_trade_time, reverse=True)
            
            # Trả về số lượng giao dịch theo limit
            return sorted_trades[:limit]
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy lịch sử giao dịch gần đây: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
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

    def get_usdt_balance(self):
        """Lấy số dư USDT từ tài khoản Binance
        
        Returns:
        --------
        float
            Số dư USDT có sẵn
        """
        try:
            # Nếu là chế độ demo, trả về giá trị mô phỏng
            if Config.DEMO_MODE:
                balance_info = self.trade_tracker.simulate_account_balance()
                return balance_info['current_balance']
                
            # Nếu không có API hoặc không hợp lệ, trả về 0
            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                logger.warning("Không thể lấy số dư USDT: API key không hợp lệ")
                return 0.0
                
            # Lấy thông tin tài khoản từ Binance
            account_info = self.client.get_account()
            
            # Tìm USDT trong danh sách tài sản
            usdt_balance = 0.0
            for balance in account_info['balances']:
                if balance['asset'] == 'USDT':
                    usdt_balance = float(balance['free'])
                    break
                    
            return usdt_balance
            
        except Exception as e:
            logger.error(f"Lỗi khi lấy số dư USDT: {e}")
            return 0.0
            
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
            # Lưu ý: TradeController hiện tại không lưu signals trực tiếp, 
            # mà BotController quản lý signals. Hàm này có thể dư thừa hoặc cần lấy từ source khác.
            # Tạm thời trả về list rỗng để tránh lỗi
            return []
        except Exception as e:
            logger.error(f"Lỗi khi lấy tín hiệu: {e}")
            return []
