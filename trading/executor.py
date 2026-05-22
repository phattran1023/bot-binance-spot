from binance.client import Client
from binance.exceptions import BinanceAPIException
import time
from datetime import datetime
from utils.logger import logger
from utils.api_retry import api_retry, _request_with_time_sync
from config.settings import Config
import logging

class TradeExecutor:
    """Lớp thực thi các lệnh giao dịch thông qua Binance API"""
    
    def __init__(self, client=None):
        """Khởi tạo Trade Executor
        
        Args:
            client (Client, optional): Binance API client. Defaults to None.
        """
        self.client = client or Client("", "")  # Client rỗng nếu không được cung cấp
        self.last_order_time = datetime.now()
        
    def _execute_binance_request(self, method_name, *args, **kwargs):
        """
        Thực thi request đến Binance API với xử lý lỗi timestamp
        
        Args:
            method_name (str): Tên phương thức cần gọi
            *args, **kwargs: Các tham số cho phương thức
            
        Returns:
            Any: Kết quả từ API call
        """
        try:
            return _request_with_time_sync(self.client, method_name, *args, **kwargs)
        except BinanceAPIException as e:
            logger.error(f"Binance API error in {method_name}: {e.code} - {e.message}")
            raise
        
    @api_retry(retries=2)
    def place_market_buy(self, symbol, quantity):
        """Đặt lệnh mua thị trường
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng mua
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh mua thị trường: {quantity} {symbol}")
            return {'orderId': int(time.time()), 'status': 'FILLED', 'symbol': symbol, 'side': 'BUY',
                    'fills': [{'price': self.get_current_price(symbol), 'qty': quantity}]}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_MARKET,
                quantity=quantity
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh mua thị trường: {quantity} {symbol} với ID: {order['orderId']}")
            
            # Update thời gian đặt lệnh cuối cùng
            self.last_order_time = datetime.now()
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh mua thị trường: {e}")
            raise
    
    @api_retry(retries=2)
    def place_market_sell(self, symbol, quantity):
        """Đặt lệnh bán thị trường
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng bán
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh bán thị trường: {quantity} {symbol}")
            return {'orderId': int(time.time()), 'status': 'FILLED', 'symbol': symbol, 'side': 'SELL',
                    'fills': [{'price': self.get_current_price(symbol), 'qty': quantity}]}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_MARKET,
                quantity=quantity
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh bán thị trường: {quantity} {symbol} với ID: {order['orderId']}")
            
            # Update thời gian đặt lệnh cuối cùng
            self.last_order_time = datetime.now()
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh bán thị trường: {e}")
            raise
            
    @api_retry
    def place_limit_buy(self, symbol, quantity, price):
        """Đặt lệnh mua limit
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng mua
            price (float): Giá đặt mua
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh mua limit: {quantity} {symbol} tại giá {price}")
            return {'orderId': int(time.time()), 'status': 'NEW', 'symbol': symbol, 'side': 'BUY', 'price': price, 'origQty': quantity}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=price
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh mua limit: {quantity} {symbol} tại giá {price} với ID: {order['orderId']}")
            
            # Update thời gian đặt lệnh cuối cùng
            self.last_order_time = datetime.now()
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh mua limit: {e}")
            raise
    
    @api_retry
    def place_limit_sell(self, symbol, quantity, price):
        """Đặt lệnh bán limit
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng bán
            price (float): Giá đặt bán
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh bán limit: {quantity} {symbol} tại giá {price}")
            return {'orderId': int(time.time()), 'status': 'NEW', 'symbol': symbol, 'side': 'SELL', 'price': price, 'origQty': quantity}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=price
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh bán limit: {quantity} {symbol} tại giá {price} với ID: {order['orderId']}")
            
            # Update thời gian đặt lệnh cuối cùng
            self.last_order_time = datetime.now()
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh bán limit: {e}")
            raise
    
    @api_retry
    def place_stop_loss(self, symbol, quantity, stop_price):
        """Đặt lệnh stop loss
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng bán
            stop_price (float): Giá kích hoạt stop loss
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh stop loss: {quantity} {symbol} tại giá kích hoạt {stop_price}")
            return {'orderId': int(time.time()), 'status': 'NEW', 'symbol': symbol, 'side': 'SELL', 'stopPrice': stop_price, 'origQty': quantity}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_STOP_LOSS_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                stopPrice=stop_price,
                price=stop_price * 0.99  # Limit price thấp hơn stop price một chút
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh stop loss: {quantity} {symbol} tại giá kích hoạt {stop_price} với ID: {order['orderId']}")
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh stop loss: {e}")
            raise
    
    @api_retry
    def place_take_profit(self, symbol, quantity, take_profit_price):
        """Đặt lệnh take profit
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            quantity (float): Số lượng bán
            take_profit_price (float): Giá đặt take profit
            
        Returns:
            dict: Kết quả đặt lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Đặt lệnh take profit: {quantity} {symbol} tại giá {take_profit_price}")
            return {'orderId': int(time.time()), 'status': 'NEW', 'symbol': symbol, 'side': 'SELL', 'price': take_profit_price, 'origQty': quantity}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            order = self._execute_binance_request('create_order', 
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=take_profit_price
            )
            
            # Ghi log thông tin chi tiết về lệnh
            logger.info(f"Đã đặt lệnh take profit: {quantity} {symbol} tại giá {take_profit_price} với ID: {order['orderId']}")
            
            return order
        except Exception as e:
            logger.error(f"Lỗi đặt lệnh take profit: {e}")
            raise
    
    @api_retry
    def check_order_status(self, symbol, order_id):
        """Kiểm tra trạng thái của lệnh
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            order_id (int): ID của lệnh
            
        Returns:
            dict: Thông tin về trạng thái lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.debug(f"[DEMO] Kiểm tra trạng thái lệnh: {order_id} {symbol}")
            # Trả về trạng thái lệnh giả
            return {'orderId': order_id, 'status': 'FILLED', 'symbol': symbol}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            return self._execute_binance_request('get_order', 
                symbol=symbol, 
                orderId=order_id
            )
        except BinanceAPIException as e:
            if e.code == -2013:  # Order does not exist
                logger.warning(f"Lệnh không tồn tại: {order_id} cho {symbol}")
                return {'status': 'NOT_FOUND'}
            raise
        except Exception as e:
            logger.error(f"Lỗi kiểm tra trạng thái lệnh: {e}")
            raise
    
    @api_retry
    def cancel_order(self, symbol, order_id):
        """Hủy lệnh đang mở
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            order_id (int): ID của lệnh cần hủy
            
        Returns:
            dict: Kết quả hủy lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Hủy lệnh: {order_id} {symbol}")
            return {'orderId': order_id, 'status': 'CANCELED', 'symbol': symbol}
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            result = self._execute_binance_request('cancel_order', 
                symbol=symbol, 
                orderId=order_id
            )
            
            logger.info(f"Đã hủy lệnh: {order_id} cho {symbol}")
            return result
        except BinanceAPIException as e:
            if e.code == -2011:  # Unknown order sent
                logger.warning(f"Không thể hủy lệnh không tồn tại: {order_id} cho {symbol}")
                return {'status': 'UNKNOWN_ORDER'}
            raise
        except Exception as e:
            logger.error(f"Lỗi hủy lệnh: {e}")
            raise
    
    @api_retry
    def get_open_orders(self, symbol=None):
        """Lấy danh sách các lệnh đang mở
        
        Args:
            symbol (str, optional): Cặp giao dịch cụ thể, mặc định là None (tất cả các cặp)
            
        Returns:
            list: Danh sách các lệnh đang mở từ Binance
        """
        if Config.DEMO_MODE:
            logger.debug(f"[DEMO] Lấy danh sách lệnh đang mở cho {symbol or 'tất cả các cặp'}")
            return []
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            if symbol:
                return self._execute_binance_request('get_open_orders', symbol=symbol)
            return self._execute_binance_request('get_open_orders')
        except Exception as e:
            logger.error(f"Lỗi lấy danh sách lệnh đang mở: {e}")
            return []
            
    @api_retry
    def get_all_orders(self, symbol, limit=50):
        """Lấy lịch sử tất cả các lệnh của một cặp
        
        Args:
            symbol (str): Cặp giao dịch (ví dụ: BTCUSDT)
            limit (int, optional): Số lượng lệnh tối đa cần lấy. Mặc định là 50.
            
        Returns:
            list: Danh sách các lệnh từ Binance
        """
        if Config.DEMO_MODE:
            logger.debug(f"[DEMO] Lấy lịch sử lệnh cho {symbol}")
            return []
                    
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            return self._execute_binance_request('get_all_orders', 
                symbol=symbol, 
                limit=limit
            )
        except Exception as e:
            logger.error(f"Lỗi lấy lịch sử lệnh: {e}")
            return []
    
    @api_retry
    def get_account_info(self):
        """Lấy thông tin tài khoản
        
        Returns:
            dict: Thông tin tài khoản từ Binance
        """
        if Config.DEMO_MODE:
            # Trả về thông tin tài khoản giả
            logger.debug("[DEMO] Lấy thông tin tài khoản demo")
            return {'balances': [{'asset': 'USDT', 'free': '1000.0', 'locked': '0.0'}]}
        
        try:
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            return self._execute_binance_request('get_account')
        except Exception as e:
            logger.error(f"Lỗi lấy thông tin tài khoản: {e}")
            raise
            
    def get_current_price(self, symbol=None):
        """Lấy giá hiện tại của một cặp tiền
        
        Args:
            symbol (str, optional): Cặp giao dịch (ví dụ: BTCUSDT). Mặc định là None (sử dụng Config.TRADING_SYMBOL)
            
        Returns:
            float: Giá hiện tại
        """
        try:
            symbol = symbol or Config.TRADING_SYMBOL
            # Sử dụng hàm _execute_binance_request thay vì gọi trực tiếp API
            ticker = self._execute_binance_request('get_symbol_ticker', symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Loi lay gia hien tai cua {symbol}: {e}")
            return 0

    # ============================================================
    # SMART ORDER EXECUTOR — Scalping toi uu phi
    # ============================================================

    @api_retry(retries=1)
    def place_smart_buy(self, symbol, quantity, timeout_seconds=3):
        """Dat lenh mua thong minh: thu limit truoc, fallback market.

        - Dat limit buy o gia bid (0.1% duoi gia hien tai)
        - Cho toi da timeout_seconds giay
        - Neu khong khop → huy lenh limit, dat market buy
        - Tiet kiem phi maker (0.02-0.05% vs 0.1% taker)
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Smart buy: {quantity} {symbol}")
            return {'orderId': int(time.time()), 'status': 'FILLED', 'symbol': symbol,
                    'side': 'BUY', 'fills': [{'price': self.get_current_price(symbol), 'qty': quantity}]}

        try:
            current_price = self.get_current_price(symbol)
            if current_price <= 0:
                logger.error(f"Khong lay duoc gia cho {symbol}, dung market buy")
                return self.place_market_buy(symbol, quantity)

            # Dat limit buy o gia thap hon 0.1%
            limit_price = round(current_price * 0.999, 8)
            logger.info(f"Smart buy: limit {quantity} {symbol} @ {limit_price} (market: {current_price})")

            order = self._execute_binance_request('create_order',
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(limit_price)
            )

            # Cho khop lenh
            time.sleep(timeout_seconds)

            # Kiem tra trang thai
            status = self.check_order_status(symbol, order['orderId'])
            if status.get('status') == 'FILLED':
                logger.info(f"Smart buy FILLED: {quantity} {symbol} @ {limit_price}")
                self.last_order_time = datetime.now()
                return order

            # Khong khop → huy va dat market
            logger.info(f"Smart buy khong khop sau {timeout_seconds}s, chuyen sang market")
            self.cancel_order(symbol, order['orderId'])
            return self.place_market_buy(symbol, quantity)

        except Exception as e:
            logger.error(f"Loi smart buy: {e}, fallback market")
            try:
                return self.place_market_buy(symbol, quantity)
            except Exception:
                raise

    @api_retry(retries=1)
    def place_smart_sell(self, symbol, quantity, timeout_seconds=3):
        """Dat lenh ban thong minh: thu limit truoc, fallback market.

        - Dat limit sell o gia ask (0.1% tren gia hien tai)
        - Cho toi da timeout_seconds giay
        - Neu khong khop → huy lenh limit, dat market sell
        """
        if Config.DEMO_MODE:
            logger.info(f"[DEMO] Smart sell: {quantity} {symbol}")
            return {'orderId': int(time.time()), 'status': 'FILLED', 'symbol': symbol,
                    'side': 'SELL', 'fills': [{'price': self.get_current_price(symbol), 'qty': quantity}]}

        try:
            current_price = self.get_current_price(symbol)
            if current_price <= 0:
                logger.error(f"Khong lay duoc gia cho {symbol}, dung market sell")
                return self.place_market_sell(symbol, quantity)

            # Dat limit sell o gia cao hon 0.1%
            limit_price = round(current_price * 1.001, 8)
            logger.info(f"Smart sell: limit {quantity} {symbol} @ {limit_price} (market: {current_price})")

            order = self._execute_binance_request('create_order',
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(limit_price)
            )

            # Cho khop lenh
            time.sleep(timeout_seconds)

            # Kiem tra trang thai
            status = self.check_order_status(symbol, order['orderId'])
            if status.get('status') == 'FILLED':
                logger.info(f"Smart sell FILLED: {quantity} {symbol} @ {limit_price}")
                self.last_order_time = datetime.now()
                return order

            # Khong khop → huy va dat market
            logger.info(f"Smart sell khong khop sau {timeout_seconds}s, chuyen sang market")
            self.cancel_order(symbol, order['orderId'])
            return self.place_market_sell(symbol, quantity)

        except Exception as e:
            logger.error(f"Loi smart sell: {e}, fallback market")
            try:
                return self.place_market_sell(symbol, quantity)
            except Exception:
                raise
