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
        """Cap nhat so du tai khoan va tinh toan drawdown (spot + futures)"""
        try:
            now = datetime.now()
            if (self.last_balance_update is not None and
                (now - self.last_balance_update) < timedelta(minutes=5)):
                return self.current_balance, self.drawdown_pct

            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                self.current_balance = 1000.0
                self.drawdown_pct = 0.0
                return self.current_balance, self.drawdown_pct

            if Config.DEMO_MODE:
                balance_info = self.trade_tracker.simulate_account_balance()
                total_balance = balance_info['current_balance']
            elif self.is_futures():
                # Futures: lay so du USDT + unrealized PnL
                total_balance = 0.0
                balances = self.trade_executor.get_futures_balance()
                for b in balances:
                    if b['asset'] == 'USDT':
                        total_balance = float(b.get('balance', 0))
                        break
                # Them unrealized profit
                try:
                    account = self.client.futures_account()
                    total_balance += float(account.get('totalUnrealizedProfit', 0))
                except Exception:
                    pass
            else:
                account_info = self.client.get_account()
                total_balance = 0.0
                for balance in account_info['balances']:
                    if balance['asset'] == 'USDT':
                        total_balance += float(balance['free']) + float(balance['locked'])
                for balance in account_info['balances']:
                    if balance['asset'] != 'USDT' and (float(balance['free']) > 0 or float(balance['locked']) > 0):
                        asset_amount = float(balance['free']) + float(balance['locked'])
                        try:
                            symbol = f"{balance['asset']}USDT"
                            price = float(self.client.get_symbol_ticker(symbol=symbol)['price'])
                            total_balance += asset_amount * price
                        except Exception:
                            try:
                                symbol = f"{balance['asset']}BTC"
                                price = float(self.client.get_symbol_ticker(symbol=symbol)['price'])
                                btc_price = float(self.client.get_symbol_ticker(symbol='BTCUSDT')['price'])
                                total_balance += asset_amount * price * btc_price
                            except Exception:
                                pass

            self.balance_history.append({'timestamp': now, 'balance': total_balance})
            cutoff_date = now - timedelta(days=Config.DRAWDOWN_CALCULATION_DAYS)
            self.balance_history = [entry for entry in self.balance_history if entry['timestamp'] >= cutoff_date]
            max_balance_entry = max(self.balance_history, key=lambda x: x['balance']) if self.balance_history else {'balance': total_balance}
            self.max_balance = max_balance_entry['balance']
            self.drawdown_pct = ((self.max_balance - total_balance) / self.max_balance) * 100 if self.max_balance > 0 else 0
            self.current_balance = total_balance
            self.last_balance_update = now
            return total_balance, self.drawdown_pct

        except Exception as e:
            logger.error(f"Loi khi cap nhat so du tai khoan: {e}")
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
        """Cap nhat danh sach lenh dang mo"""
        try:
            if not self.client or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY or Config.DEMO_MODE:
                return

            from utils.api_retry import _request_with_time_sync
            method = 'futures_get_open_orders' if self.is_futures() else 'get_open_orders'
            orders = _request_with_time_sync(self.client, method, symbol=Config.TRADING_SYMBOL)
            self.open_orders = orders
            if orders:
                logger.info(f"Co {len(orders)} lenh dang mo cho {Config.TRADING_SYMBOL}")
        except Exception as e:
            logger.error(f"Loi cap nhat lenh dang mo: {e}")
            if isinstance(e, Exception) and "Timestamp for this request" in str(e):
                from gui.utils import sync_binance_time
                if sync_binance_time(self.client):
                    logger.info("Da dong bo hoa thoi gian voi Binance sau loi timestamp")

    def get_futures_positions(self, symbol=None):
        """Lay vi the futures dang mo"""
        symbol = symbol or Config.TRADING_SYMBOL
        try:
            if Config.DEMO_MODE or not self.is_futures():
                return []
            positions = self.trade_executor.get_futures_positions(symbol)
            return [p for p in positions if float(p.get('positionAmt', 0)) != 0]
        except Exception as e:
            logger.error(f"Loi lay vi the futures: {e}")
            return []
    
    def get_current_price(self):
        """Lấy giá hiện tại thông qua market_controller"""
        if hasattr(self, 'market_controller') and self.market_controller:
            return self.market_controller.get_current_price()
        else:
            logger.error("Không thể lấy giá hiện tại: market_controller chưa được khởi tạo")
            return None
    
    def __init_exchange_cache(self):
        """Khoi tao cache exchange info"""
        if not hasattr(self, '_exchange_cache'):
            self._exchange_cache = {}
            self._exchange_cache_time = {}

    def _get_symbol_filters(self, symbol):
        """Lay va cache symbol filters tu Binance exchange info (spot hoac futures)"""
        self.__init_exchange_cache()
        now = datetime.now()
        cache_ttl = 300

        if symbol in self._exchange_cache and symbol in self._exchange_cache_time:
            if (now - self._exchange_cache_time[symbol]).seconds < cache_ttl:
                return self._exchange_cache[symbol]

        try:
            if self.is_futures():
                info = self.trade_executor.get_futures_exchange_info()
                for s in info.get('symbols', []):
                    if s['symbol'] == symbol and 'filters' in s:
                        filters = {}
                        for f in s['filters']:
                            filters[f['filterType']] = f
                        self._exchange_cache[symbol] = filters
                        self._exchange_cache_time[symbol] = now
                        return filters
            else:
                info = self.client.get_symbol_info(symbol)
                if info and 'filters' in info:
                    filters = {}
                    for f in info['filters']:
                        filters[f['filterType']] = f
                    self._exchange_cache[symbol] = filters
                    self._exchange_cache_time[symbol] = now
                    return filters
        except Exception as e:
            logger.warning(f"Khong the lay symbol info cho {symbol}: {e}")
        return self._exchange_cache.get(symbol, {})

    def _validate_order(self, quantity, symbol, price=None):
        """Kiem tra va lam tron order theo filters cua Binance.

        Args:
            quantity: So luong base asset
            symbol: Cap giao dich
            price: Gia (neu la limit order)

        Returns:
            tuple: (is_valid, adjusted_quantity, error_message)
        """
        filters = self._get_symbol_filters(symbol)
        if not filters:
            return True, quantity, None  # Khong co filters, cho phep di qua

        adjusted_qty = quantity

        # 1. Kiem tra LOT_SIZE
        if 'LOT_SIZE' in filters:
            f = filters['LOT_SIZE']
            step_size = float(f['stepSize'])
            min_qty = float(f['minQty'])
            if adjusted_qty < min_qty:
                return False, 0, f"So luong toi thieu la {min_qty} {symbol}"
            adjusted_qty = round(adjusted_qty / step_size) * step_size
            precision = len(str(step_size).rstrip('0').split('.')[-1]) if '.' in str(step_size) else 0
            adjusted_qty = round(adjusted_qty, precision)

        # 2. Kiem tra MIN_NOTIONAL
        if 'MIN_NOTIONAL' in filters and price and price > 0:
            min_notional = float(filters['MIN_NOTIONAL'].get('minNotional', 10.0))
            order_value = adjusted_qty * price
            if order_value < min_notional:
                return False, 0, f"Gia tri lenh ({order_value:.2f} USDT) < toi thieu ({min_notional} USDT)"

        # 3. Kiem tra MARKET_LOT_SIZE (cho market order)
        if 'MARKET_LOT_SIZE' in filters and price is None:
            f = filters['MARKET_LOT_SIZE']
            min_qty_market = float(f.get('minQty', min_qty if 'LOT_SIZE' in filters else 0))
            if adjusted_qty < min_qty_market:
                return False, 0, f"So luong market order toi thieu la {min_qty_market}"

        # 4. Kiem tra PRICE_FILTER (cho limit order)
        if price and 'PRICE_FILTER' in filters:
            f = filters['PRICE_FILTER']
            tick_size = float(f.get('tickSize', 0.00001))
            min_price = float(f.get('minPrice', 0))
            max_price = float(f.get('maxPrice', float('inf')))
            if price < min_price or price > max_price:
                return False, 0, f"Gia {price} nam ngoai pham vi [{min_price}, {max_price}]"

        return True, adjusted_qty, None

    def _round_quantity(self, quantity, symbol):
        """Lam tron so luong — goi _validate_order khong co price"""
        is_valid, adjusted, _ = self._validate_order(quantity, symbol)
        return adjusted if is_valid and adjusted > 0 else quantity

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
                    # Lam tron so luong theo filters cua san
                    quantity = self._round_quantity(quantity, symbol)

                    # Kiem tra so luong da lam tron hop le
                    if quantity <= 0:
                        logger.error(f"So luong sau lam tron khong hop le: {quantity}")
                        return {'success': False, 'error': 'So luong sau lam tron khong hop le'}

                    # Kiem tra MIN_NOTIONAL
                    is_valid, _, err = self._validate_order(quantity, symbol, price)
                    if not is_valid and err:
                        logger.error(f"Lenh mua khong hop le: {err}")
                        return {'success': False, 'error': err}

                    # Thuc hien dat lenh (smart limit hoac market)
                    if getattr(Config, 'USE_LIMIT_ORDERS', False):
                        order = self.trade_executor.place_smart_buy(symbol, quantity,
                            getattr(Config, 'LIMIT_ORDER_TIMEOUT_SECONDS', 3))
                    else:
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
                # Thuc hien giao dich that
                quantity = self._round_quantity(quantity, symbol)
                if quantity <= 0:
                    logger.error(f"So luong sau lam tron khong hop le: {quantity}")
                    return {'success': False, 'error': 'So luong sau lam tron khong hop le'}

                # Kiem tra MIN_NOTIONAL truoc khi ban
                is_valid, _, err = self._validate_order(quantity, symbol, price)
                if not is_valid and err:
                    logger.warning(f"Canh bao validate order ban: {err}")

                # Thuc hien dat lenh (smart limit hoac market)
                if getattr(Config, 'USE_LIMIT_ORDERS', False):
                    order = self.trade_executor.place_smart_sell(symbol, quantity,
                        getattr(Config, 'LIMIT_ORDER_TIMEOUT_SECONDS', 3))
                else:
                    order = self.trade_executor.place_market_sell(symbol, quantity)

                if order:
                    executed_price = float(order['fills'][0]['price']) if 'fills' in order and len(order['fills']) > 0 else price
                    trade = self.trade_tracker.add_trade(symbol, 'SELL', quantity, executed_price, order['orderId'])
                    logger.info(f"[LIVE] Thuc hien BAN {quantity} {symbol} tai gia {executed_price}")
                    return {'price': executed_price, 'quantity': quantity, 'order_id': order['orderId'], 'success': True}
                return {'success': False, 'error': 'Khong the thuc hien lenh ban'}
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

    def is_futures(self):
        """Kiem tra dang o che do futures"""
        return getattr(Config, 'TRADING_MODE', 'spot') == 'futures'

    def get_usdt_balance(self):
        """Lay so du USDT tu tai khoan Binance (spot hoac futures)"""
        try:
            if Config.DEMO_MODE:
                balance_info = self.trade_tracker.simulate_account_balance()
                return balance_info['current_balance']

            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                logger.warning("Khong the lay so du USDT: API key khong hop le")
                return 0.0

            if self.is_futures():
                balances = self.trade_executor.get_futures_balance()
                for b in balances:
                    if b['asset'] == 'USDT':
                        return float(b.get('balance', b.get('availableBalance', 0)))
                return 0.0
            else:
                account_info = self.client.get_account()
                for balance in account_info['balances']:
                    if balance['asset'] == 'USDT':
                        return float(balance['free'])
                return 0.0

        except Exception as e:
            logger.error(f"Loi khi lay so du USDT: {e}")
            return 0.0

    def setup_futures(self, symbol=None):
        """Thiet lap futures: don bay + margin type"""
        if not self.is_futures():
            return True

        symbol = symbol or Config.TRADING_SYMBOL
        try:
            leverage = getattr(Config, 'LEVERAGE', 5)
            margin_type = getattr(Config, 'MARGIN_TYPE', 'ISOLATED')

            self.trade_executor.set_margin_type(symbol, margin_type)
            self.trade_executor.set_leverage(symbol, leverage)
            logger.info(f"Futures setup: {symbol} leverage={leverage}x margin={margin_type}")
            return True
        except Exception as e:
            logger.error(f"Loi thiet lap futures: {e}")
            return False
            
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
