import json
import time
from datetime import datetime
from binance.client import Client
from binance.exceptions import BinanceAPIException
from utils.logger import logger
from utils.api_retry import api_retry, _request_with_time_sync
from config.settings import Config
import logging

class TradeExecutor:
    """Lop thuc thi cac lenh giao dich thong qua Binance API.
    Ho tro ca Spot va Futures.
    """

    def __init__(self, client=None):
        self.client = client or Client("", "")
        self.last_order_time = datetime.now()

    # ============================================================
    # HELPERS — Dispatch spot/futures
    # ============================================================

    @staticmethod
    def is_futures():
        return getattr(Config, 'TRADING_MODE', 'spot') == 'futures'

    @staticmethod
    def _method(spot_name):
        """Tra ve ten method phu hop: futures_create_order hoac create_order"""
        if TradeExecutor.is_futures():
            return f'futures_{spot_name}'
        return spot_name

    @staticmethod
    def _is_hedge():
        """True neu futures dang o hedge mode (can positionSide)."""
        return (
            TradeExecutor.is_futures()
            and getattr(Config, 'POSITION_MODE', 'ONEWAY') == 'HEDGE'
        )
        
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
            result = _request_with_time_sync(self.client, method_name, *args, **kwargs)
            # Binance error codes luon am (vi du: -2015, -1021). Code 200 = success.
            if isinstance(result, dict) and isinstance(result.get('code'), int) and result['code'] < 0:
                logger.error(f"Binance API error in {method_name}: {result['code']} - {result.get('msg', '')}")
                raise Exception(f"Binance API error {result['code']}: {result.get('msg', '')}")
            # Kiem tra response rong bat thuong
            if result is None or (isinstance(result, dict) and len(result) == 0):
                logger.warning(f"Binance API empty response in {method_name}")
            return result
        except BinanceAPIException as e:
            logger.error(f"Binance API error in {method_name}: {e.code} - {e.message}")
            raise
        
    @api_retry(retries=2)
    def place_market_buy(self, symbol, quantity, position_side=None):
        """Dat lenh mua thi truong (spot hoac futures LONG).
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_MARKET,
                quantity=quantity,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)
            if not order or 'orderId' not in order:
                logger.error(f"Lenh mua khong co orderId: {order}")
                return None
            logger.info(f"Da dat lenh mua thi truong: {quantity} {symbol} voi ID: {order['orderId']}")
            self.last_order_time = datetime.now()
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh mua thi truong: {e}")
            raise
    
    @api_retry(retries=2)
    def place_market_sell(self, symbol, quantity, position_side=None):
        """Dat lenh ban thi truong (spot hoac futures LONG close / SHORT open).
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_MARKET,
                quantity=quantity,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)
            if not order or 'orderId' not in order:
                logger.error(f"Lenh ban khong co orderId: {order}")
                return None
            logger.info(f"Da dat lenh ban thi truong: {quantity} {symbol} voi ID: {order['orderId']}")
            self.last_order_time = datetime.now()
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh ban thi truong: {e}")
            raise
            
    @api_retry
    def place_limit_buy(self, symbol, quantity, price, position_side=None):
        """Dat lenh mua limit (spot hoac futures).
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=price,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)
            logger.info(f"Da dat lenh mua limit: {quantity} {symbol} tai gia {price} voi ID: {order['orderId']}")
            self.last_order_time = datetime.now()
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh mua limit: {e}")
            raise

    @api_retry
    def place_limit_sell(self, symbol, quantity, price, position_side=None):
        """Dat lenh ban limit (spot hoac futures).
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=price,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)
            logger.info(f"Da dat lenh ban limit: {quantity} {symbol} tai gia {price} voi ID: {order['orderId']}")
            self.last_order_time = datetime.now()
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh ban limit: {e}")
            raise
    
    @api_retry
    def place_stop_loss(self, symbol, quantity, stop_price, side=None, position_side=None):
        """Dat lenh stop loss.
        - Spot: STOP_LOSS_LIMIT
        - Futures: STOP_MARKET (don gian va tin cay hon)
        side mac dinh la SELL (close LONG). Dung BUY de close SHORT.
        position_side: LONG/SHORT trong hedge mode.
        """
        close_side = side or Client.SIDE_SELL

        try:
            kwargs = dict(
                symbol=symbol,
                side=close_side,
                quantity=quantity,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side

            if self.is_futures():
                kwargs['type'] = 'STOP_MARKET'
                kwargs['stopPrice'] = stop_price
                order = self._execute_binance_request(self._method('create_order'), **kwargs)
            else:
                kwargs['type'] = Client.ORDER_TYPE_STOP_LOSS_LIMIT
                kwargs['timeInForce'] = Client.TIME_IN_FORCE_GTC
                kwargs['stopPrice'] = stop_price
                kwargs['price'] = stop_price * 0.99
                order = self._execute_binance_request(self._method('create_order'), **kwargs)

            if not order or 'orderId' not in order:
                logger.error(f"Lenh stop loss khong co orderId: {order}")
                return None
            logger.info(f"Da dat lenh stop loss: {quantity} {symbol} tai stop {stop_price} voi ID: {order['orderId']}")
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh stop loss: {e}")
            raise
    
    @api_retry
    def place_take_profit(self, symbol, quantity, take_profit_price, side=None, position_side=None):
        """Dat lenh take profit.
        side mac dinh la SELL (close LONG). Dung BUY de close SHORT.
        position_side: LONG/SHORT trong hedge mode.
        """
        close_side = side or Client.SIDE_SELL

        try:
            kwargs = dict(
                symbol=symbol,
                side=close_side,
                quantity=quantity,
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side

            if self.is_futures():
                kwargs['type'] = 'TAKE_PROFIT_MARKET'
                kwargs['stopPrice'] = take_profit_price
                order = self._execute_binance_request(self._method('create_order'), **kwargs)
            else:
                kwargs['type'] = Client.ORDER_TYPE_LIMIT
                kwargs['timeInForce'] = Client.TIME_IN_FORCE_GTC
                kwargs['price'] = take_profit_price
                order = self._execute_binance_request(self._method('create_order'), **kwargs)

            if not order or 'orderId' not in order:
                logger.error(f"Lenh take profit khong co orderId: {order}")
                return None
            logger.info(f"Da dat lenh take profit: {quantity} {symbol} tai gia {take_profit_price} voi ID: {order['orderId']}")
            return order
        except Exception as e:
            logger.error(f"Loi dat lenh take profit: {e}")
            raise
    
    @api_retry
    def check_order_status(self, symbol, order_id):
        """Kiem tra trang thai cua lenh"""
        try:
            return self._execute_binance_request(self._method('get_order'),
                symbol=symbol,
                orderId=order_id
            )
        except BinanceAPIException as e:
            if e.code == -2013:
                logger.warning(f"Lenh khong ton tai: {order_id} cho {symbol}")
                return {'status': 'NOT_FOUND'}
            raise
        except Exception as e:
            logger.error(f"Loi kiem tra trang thai lenh: {e}")
            raise

    @api_retry
    def cancel_order(self, symbol, order_id):
        """Huy lenh dang mo"""
        try:
            result = self._execute_binance_request(self._method('cancel_order'),
                symbol=symbol,
                orderId=order_id
            )
            logger.info(f"Da huy lenh: {order_id} cho {symbol}")
            return result
        except BinanceAPIException as e:
            if e.code == -2011:
                logger.warning(f"Khong the huy lenh khong ton tai: {order_id} cho {symbol}")
                return {'status': 'UNKNOWN_ORDER'}
            raise
        except Exception as e:
            logger.error(f"Loi huy lenh: {e}")
            raise

    @api_retry
    def get_open_orders(self, symbol=None):
        """Lay danh sach cac lenh dang mo"""
        try:
            if symbol:
                return self._execute_binance_request(self._method('get_open_orders'), symbol=symbol)
            return self._execute_binance_request(self._method('get_open_orders'))
        except Exception as e:
            logger.error(f"Loi lay danh sach lenh dang mo: {e}")
            return []

    @api_retry
    def get_all_orders(self, symbol, limit=50):
        """Lay lich su tat ca cac lenh cua mot cap"""
        try:
            return self._execute_binance_request(self._method('get_all_orders'),
                symbol=symbol,
                limit=limit
            )
        except Exception as e:
            logger.error(f"Loi lay lich su lenh: {e}")
            return []

    @api_retry
    def get_account_info(self):
        """Lay thong tin tai khoan (spot hoac futures)"""
        try:
            return self._execute_binance_request(self._method('get_account'))
        except Exception as e:
            logger.error(f"Loi lay thong tin tai khoan: {e}")
            raise

    def get_current_price(self, symbol=None):
        """Lay gia hien tai cua mot cap tien"""
        try:
            symbol = symbol or Config.TRADING_SYMBOL
            if self.is_futures():
                ticker = self._execute_binance_request('futures_symbol_ticker', symbol=symbol)
            else:
                ticker = self._execute_binance_request('get_symbol_ticker', symbol=symbol)
            return float(ticker['price'])
        except Exception as e:
            logger.error(f"Loi lay gia hien tai cua {symbol}: {e}")
            return 0

    # ============================================================
    # SMART ORDER EXECUTOR — Scalping toi uu phi
    # ============================================================

    @api_retry(retries=1)
    def place_smart_buy(self, symbol, quantity, timeout_seconds=3, position_side=None):
        """Dat lenh mua thong minh: thu limit truoc, fallback market.
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            current_price = self.get_current_price(symbol)
            if current_price <= 0:
                logger.error(f"Khong lay duoc gia cho {symbol}, dung market buy")
                return self.place_market_buy(symbol, quantity, position_side=position_side)

            limit_price = round(current_price * 0.999, 8)
            logger.info(f"Smart buy: limit {quantity} {symbol} @ {limit_price} (market: {current_price})")

            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_BUY,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(limit_price),
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)

            time.sleep(timeout_seconds)
            status = self.check_order_status(symbol, order['orderId'])
            if status.get('status') == 'FILLED':
                logger.info(f"Smart buy FILLED: {quantity} {symbol} @ {limit_price}")
                self.last_order_time = datetime.now()
                return order

            logger.info(f"Smart buy khong khop sau {timeout_seconds}s, chuyen sang market")
            self.cancel_order(symbol, order['orderId'])
            return self.place_market_buy(symbol, quantity, position_side=position_side)

        except Exception as e:
            logger.error(f"Loi smart buy: {e}, fallback market")
            try:
                return self.place_market_buy(symbol, quantity, position_side=position_side)
            except Exception:
                raise

    @api_retry(retries=1)
    def place_smart_sell(self, symbol, quantity, timeout_seconds=3, position_side=None):
        """Dat lenh ban thong minh: thu limit truoc, fallback market.
        position_side: LONG/SHORT trong hedge mode.
        """
        try:
            current_price = self.get_current_price(symbol)
            if current_price <= 0:
                logger.error(f"Khong lay duoc gia cho {symbol}, dung market sell")
                return self.place_market_sell(symbol, quantity, position_side=position_side)

            limit_price = round(current_price * 1.001, 8)
            logger.info(f"Smart sell: limit {quantity} {symbol} @ {limit_price} (market: {current_price})")

            kwargs = dict(
                symbol=symbol,
                side=Client.SIDE_SELL,
                type=Client.ORDER_TYPE_LIMIT,
                timeInForce=Client.TIME_IN_FORCE_GTC,
                quantity=quantity,
                price=str(limit_price),
            )
            if position_side and self._is_hedge():
                kwargs['positionSide'] = position_side
            order = self._execute_binance_request(self._method('create_order'), **kwargs)

            time.sleep(timeout_seconds)
            status = self.check_order_status(symbol, order['orderId'])
            if status.get('status') == 'FILLED':
                logger.info(f"Smart sell FILLED: {quantity} {symbol} @ {limit_price}")
                self.last_order_time = datetime.now()
                return order

            logger.info(f"Smart sell khong khop sau {timeout_seconds}s, chuyen sang market")
            self.cancel_order(symbol, order['orderId'])
            return self.place_market_sell(symbol, quantity, position_side=position_side)

        except Exception as e:
            logger.error(f"Loi smart sell: {e}, fallback market")
            try:
                return self.place_market_sell(symbol, quantity, position_side=position_side)
            except Exception:
                raise

    # ============================================================
    # FUTURES-SPECIFIC METHODS
    # ============================================================

    @api_retry
    def set_leverage(self, symbol, leverage):
        """Dat don bay cho futures"""
        try:
            result = self._execute_binance_request('futures_change_leverage',
                symbol=symbol,
                leverage=leverage
            )
            logger.info(f"Da dat don bay {leverage}x cho {symbol}")
            return result
        except Exception as e:
            if '-4046' in str(e):
                logger.info(f"Don bay {leverage}x da duoc dat cho {symbol} (khong can thay doi)")
                return {'code': -4046, 'msg': 'No need to change leverage.'}
            logger.error(f"Loi dat don bay: {e}")
            raise

    @api_retry
    def set_margin_type(self, symbol, margin_type='ISOLATED'):
        """Dat loai margin (ISOLATED hoac CROSSED) cho futures"""
        try:
            result = self._execute_binance_request('futures_change_margin_type',
                symbol=symbol,
                marginType=margin_type
            )
            logger.info(f"Da dat margin type {margin_type} cho {symbol}")
            return result
        except Exception as e:
            # -4046 = "No need to change margin type" — da dung roi, OK
            if '-4046' in str(e):
                logger.info(f"Margin type {margin_type} da duoc dat cho {symbol} (khong can thay doi)")
                return {'code': -4046, 'msg': 'No need to change margin type.'}
            # -4067 = co open orders/positions — margin type da dung, khong the thay doi
            if '-4067' in str(e):
                logger.info(f"Margin type {margin_type} da duoc dat cho {symbol} (khong the thay doi do co vi the dang mo)")
                return {'code': -4067, 'msg': 'Position side cannot be changed if there exists open orders.'}
            logger.error(f"Loi dat margin type: {e}")
            raise

    @api_retry
    def get_futures_balance(self):
        """Lay so du futures"""
        try:
            return self._execute_binance_request('futures_account_balance')
        except Exception as e:
            logger.error(f"Loi lay so du futures: {e}")
            return []

    @api_retry
    def get_futures_positions(self, symbol=None):
        """Lay vi the futures dang mo"""
        try:
            kwargs = {}
            if symbol:
                kwargs['symbol'] = symbol
            return self._execute_binance_request('futures_position_information', **kwargs)
        except Exception as e:
            logger.error(f"Loi lay vi the futures: {e}")
            return []

    @api_retry
    def get_futures_exchange_info(self):
        """Lay exchange info cho futures"""
        try:
            return self._execute_binance_request('futures_exchange_info')
        except Exception as e:
            logger.error(f"Loi lay futures exchange info: {e}")
            return {'symbols': []}
