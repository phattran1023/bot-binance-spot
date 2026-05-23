import time
from datetime import datetime
from threading import Thread
from config import Config
from data.websocket_client import BinanceWebsocket, UserDataStreamClient
from utils.logger import logger

# Import cac controller con
from controllers.market_controller import MarketController
from controllers.trade_controller import TradeController
from controllers.position_controller import PositionController
from controllers.settings_controller import SettingsController
from strategies.strategy_factory import StrategyFactory

# Import core_controller modules
from core_controller import BotState, TradingEngine, ConfigManager


class BotController:
    """
    Orchestrator chinh cua bot — Scalping.

    Da duoc tinh gon cho scalping:
      - BotState: quan ly trang thai
      - TradingEngine: phan tich & thuc thi giao dich
      - ConfigManager: tham so cau hinh
    """

    def __init__(self):
        # State management
        self.state = BotState()

        # Client & Thread
        self.client = None
        self.thread = None
        self.ws_client = None
        self.user_data_ws = None
        self.strategy = None

        # Ket noi va khoi tao cac controller con
        self.connect()

        # Khoi tao DailyLossTracker
        from core_controller.daily_tracker import DailyLossTracker
        self.daily_tracker = DailyLossTracker()

        # Khoi tao TradingEngine (delegate cho logic giao dich)
        self.trading_engine = TradingEngine(self)

        # Khoi tao ConfigManager
        self.config_manager = ConfigManager()

    # ===========================
    # KET NOI
    # ===========================

    def connect(self):
        """Ket noi toi Binance API (mainnet hoac testnet)"""
        from binance.client import Client as BinanceClient
        try:
            trading_mode = getattr(Config, 'TRADING_MODE', 'spot')
            is_demo = Config.DEMO_MODE

            # --- Chon API keys va URL ---
            if is_demo:
                api_key = Config.TESTNET_API_KEY
                api_secret = Config.TESTNET_API_SECRET
                if not api_key or len(api_key) < 10 or not api_secret:
                    logger.warning('DEMO/Testnet: thieu TESTNET API key. Kiem tra BINANCE_TESTNET_API_KEY trong .env')
                    logger.warning('Bot se chay voi client rong — du lieu thi truong nhung KHONG giao dich.')
                    self.client = BinanceClient('', '')
                else:
                    self.client = BinanceClient(api_key, api_secret)
                    if trading_mode == 'futures':
                        self.client.FUTURES_URL = Config.TESTNET_FUTURES_URL
                    logger.info(f'Ket noi Testnet Futures: {Config.TESTNET_FUTURES_URL}')
            else:
                api_key = Config.API_KEY
                api_secret = Config.API_SECRET
                if not api_key or len(api_key) < 10 or not api_secret:
                    logger.warning('API key hoac secret khong hop le. Chuyen sang che do TESTNET.')
                    self.client = BinanceClient('', '')
                    Config.DEMO_MODE = True
                else:
                    self.client = BinanceClient(api_key, api_secret)

            # Dong bo thoi gian
            from gui.utils import sync_binance_time
            if self.client.API_KEY:
                if not sync_binance_time(self.client):
                    logger.warning('Khong the dong bo thoi gian voi may chu Binance.')
                else:
                    logger.info('Da dong bo thoi gian voi may chu Binance.')

            # Khoi tao cac controller con
            self.market_controller = MarketController(self.client)
            self.trade_controller = TradeController(self.client, self.market_controller)
            self.position_controller = PositionController(self.client)
            self.settings_controller = SettingsController()

            self.position_controller.set_trade_executor(self.trade_controller.trade_executor)
            self.position_controller.market_controller = self.market_controller

            # Thiet lap daily_tracker cho PositionManager
            if hasattr(self, 'daily_tracker'):
                self.position_controller._manager.daily_tracker = self.daily_tracker

            # Khoi tao chien luoc
            self.strategy = StrategyFactory.create_strategy(
                'enhanced',
                self.market_controller.market_data_obj,
                self.trade_controller.trade_executor,
                **ConfigManager.get_strategy_params_dict()
            )

            # Thiet lap futures (ca DEMO/testnet lan LIVE)
            if trading_mode == 'futures' and self.client.API_KEY:
                self.trade_controller.setup_futures()
                logger.info(f'Futures mode: leverage={getattr(Config, "LEVERAGE", 5)}x, margin={getattr(Config, "MARGIN_TYPE", "ISOLATED")}')
                self._detect_position_mode()

            # Dong bo vi the voi Binance (ca DEMO/testnet lan LIVE)
            self.sync_binance_positions()

            mode_label = 'TESTNET' if is_demo else 'LIVE'
            logger.info(f'Bot san sang — {trading_mode.upper()} | {mode_label}')
            return True
        except Exception as e:
            logger.error(f'Loi ket noi den Binance: {e}')
            self.client = BinanceClient('', '')
            Config.DEMO_MODE = True
            return False

    def _detect_position_mode(self):
        """Tu dong phat hien che do vi the (ONEWAY/HEDGE) tu Binance Futures."""
        try:
            result = self.client.futures_get_position_mode()
            dual = result.get('dualSidePosition', False)
            Config.POSITION_MODE = 'HEDGE' if dual else 'ONEWAY'
            logger.info(f"Position mode: {Config.POSITION_MODE}")
        except Exception as e:
            logger.warning(f"Khong the detect position mode: {e} — mac dinh ONEWAY")
            Config.POSITION_MODE = 'ONEWAY'

    # ===========================
    # BAT DAU / DUNG
    # ===========================

    def start(self):
        """Bat dau bot"""
        if self.state.is_running():
            return False

        # Stop WS cu neu co
        self.state.stop()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self._stop_all_streams()

        self.state.start()
        self.thread = Thread(target=self._run_bot, daemon=True)
        self.thread.start()

        trading_mode = getattr(Config, 'TRADING_MODE', 'spot')
        logger.info(f"Bot da khoi dong o che do {'TESTNET' if Config.DEMO_MODE else 'LIVE'} ({trading_mode})")
        return True

    def stop(self):
        """Dung bot"""
        if not self.state.is_running():
            return False

        self.state.stop()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self._stop_all_streams()

        logger.info('Bot da dung lai')
        return True

    def _stop_websocket(self):
        """Dong Market WebSocket neu dang mo"""
        if self.ws_client:
            try:
                self.ws_client.stop_socket()
            except Exception:
                pass
            self.ws_client = None

    def _stop_all_streams(self):
        """Dong tat ca WebSocket connection (market + user data)."""
        self._stop_websocket()
        self._stop_user_data_stream()

    def _start_user_data_stream(self):
        """Khoi dong User Data Stream WebSocket.

        Dang ky callback cho 6 event types quan trong.
        Tra ve True neu ket noi thanh cong.
        """
        try:
            if not self.client or not self.client.API_KEY:
                return False

            self.user_data_ws = UserDataStreamClient(self.client)
            self.user_data_ws.register_callbacks({
                'ACCOUNT_UPDATE': self.trading_engine.process_userdata_message,
                'ORDER_TRADE_UPDATE': self.trading_engine.process_userdata_message,
                'TRADE_LITE': self.trading_engine.process_userdata_message,
                'MARGIN_CALL': self.trading_engine.process_userdata_message,
                'ACCOUNT_CONFIG_UPDATE': self.trading_engine.process_userdata_message,
                'on_listen_key_expired': self._on_listen_key_expired,
            })

            if self.user_data_ws.start():
                self.state.update_user_data_time()
                logger.info("User Data Stream da ket noi thanh cong")
                return True

            logger.warning("User Data Stream ket noi that bai — dung REST fallback")
            self.user_data_ws = None
            return False
        except Exception as e:
            logger.error(f"Loi khoi dong User Data Stream: {e}")
            self.user_data_ws = None
            return False

    def _stop_user_data_stream(self):
        """Dung User Data Stream WebSocket."""
        if self.user_data_ws:
            try:
                self.user_data_ws.stop()
            except Exception as e:
                logger.debug(f"Loi dung User Data Stream: {e}")
            self.user_data_ws = None

    def _on_listen_key_expired(self, data):
        """Callback khi listenKey het han — user_data_ws tu dong restart."""
        logger.warning("listenKey het han — User Data Stream se tu reconnect")
        self.state.update_user_data_time()

    # ===========================
    # VONG LAP CHINH
    # ===========================

    def _poll_klines_rest(self):
        """Fallback: goi REST API de lay kline moi nhat thay vi WebSocket.
        Chi xu ly nen dong 1 lan, tranh trung lap signal.
        Tra ve True neu co data, False neu khong."""
        try:
            trading_mode = getattr(Config, 'TRADING_MODE', 'spot')
            if trading_mode == 'futures':
                klines = self.client.futures_klines(
                    symbol=Config.TRADING_SYMBOL, interval='1m', limit=2
                )
            else:
                klines = self.client.get_klines(
                    symbol=Config.TRADING_SYMBOL, interval='1m', limit=2
                )

            if not klines or len(klines) < 2:
                return False

            # Kline hien tai (dang mo) va kline truoc do (da dong)
            cur_open_time = klines[-1][0]
            prev_open_time = klines[-2][0]

            # Gui kline dang mo de cap nhat gia
            self.trading_engine.process_kline_message({
                'e': 'kline',
                'k': {
                    't': cur_open_time, 'T': klines[-1][6],
                    's': Config.TRADING_SYMBOL,
                    'o': klines[-1][1], 'h': klines[-1][2],
                    'l': klines[-1][3], 'c': klines[-1][4],
                    'v': klines[-1][5], 'x': klines[-1][8],
                }
            })
            self.state.update_ws_message_time()

            # Chi xu ly nen da dong neu chua tung xu ly (tranh trung lap)
            if hasattr(self, '_last_rest_candle_time') and self._last_rest_candle_time == prev_open_time:
                return True

            self._last_rest_candle_time = prev_open_time
            self.trading_engine.process_kline_message({
                'e': 'kline',
                'k': {
                    't': prev_open_time, 'T': klines[-2][6],
                    's': Config.TRADING_SYMBOL,
                    'o': klines[-2][1], 'h': klines[-2][2],
                    'l': klines[-2][3], 'c': klines[-2][4],
                    'v': klines[-2][5], 'x': True,
                }
            })

            return True
        except Exception as e:
            logger.warning(f'REST polling fallback error: {e}')
            return False

    def _run_bot(self):
        """Ham chinh cua bot, chay trong thread rieng"""
        try:
            self._stop_websocket()
            self._stop_user_data_stream()

            # Khoi tao websocket
            self.ws_client = BinanceWebsocket(self.client)
            socket_started = self.ws_client.start_kline_socket(
                Config.TRADING_SYMBOL, '1m',
                self.trading_engine.process_kline_message
            )

            ws_failed = not socket_started
            if ws_failed:
                logger.warning('WebSocket khong the ket noi, chuyen sang REST polling...')
            else:
                logger.info(f'WebSocket da duoc khoi dong cho {Config.TRADING_SYMBOL}')

            # Khoi dong User Data Stream (private WS)
            has_user_data = self._start_user_data_stream()
            if not has_user_data:
                logger.warning('User Data Stream khong kich hoat, dung REST polling cho user data')

            # Phan tich lan dau
            self.trading_engine.analyze_and_trade(Config.TRADING_SYMBOL)
            self.state.update_ws_message_time()

            last_rest_poll = time.time()
            last_open_orders_poll = time.time()
            last_position_sync = time.time()
            ws_reconnect_attempts = 0
            MAX_WS_RECONNECT = 5  # Sau 5 lan reconnect that bai, chi dung REST

            # Loop chinh
            while self.state.is_running():
                # Kiem tra Market WS stale > 3 phut
                if self.state.is_ws_stale(180):
                    logger.warning('WebSocket mat du lieu > 3 phut, dang reconnect...')
                    self._stop_websocket()
                    self.state.increment_ws_reconnect()
                    ws_reconnect_attempts += 1

                    if ws_reconnect_attempts <= MAX_WS_RECONNECT:
                        self.ws_client = BinanceWebsocket(self.client)
                        if self.ws_client.start_kline_socket(
                            Config.TRADING_SYMBOL, '1m',
                            self.trading_engine.process_kline_message
                        ):
                            logger.info('Da reconnect WebSocket thanh cong.')
                            self.state.update_ws_message_time()
                            ws_failed = False
                            ws_reconnect_attempts = 0
                        else:
                            logger.error('Khong the reconnect WebSocket.')
                            ws_failed = True
                    else:
                        logger.warning(
                            f'Da thu reconnect {MAX_WS_RECONNECT} lan khong thanh cong, '
                            'chuyen sang REST polling vinh vien'
                        )
                        ws_failed = True

                # Kiem tra User Data Stream stale > 5 phut
                if has_user_data and self.state.is_user_data_stale(300):
                    logger.warning('User Data Stream mat du lieu > 5 phut, dang reconnect...')
                    self._stop_user_data_stream()
                    has_user_data = self._start_user_data_stream()
                    if has_user_data:
                        logger.info('User Data Stream da reconnect thanh cong')
                    else:
                        logger.warning('User Data Stream reconnect that bai, dung REST fallback')

                # REST polling fallback: cu 30s goi 1 lan khi WS khong hoat dong
                if ws_failed and time.time() - last_rest_poll > 30:
                    self._poll_klines_rest()
                    last_rest_poll = time.time()

                # Cap nhat thi truong
                self.market_controller.update_market_data()

                # Poll open orders: 60s khi co user data WS, 10s khi khong
                orders_interval = 60 if has_user_data else 10
                if time.time() - last_open_orders_poll > orders_interval:
                    self.trade_controller.update_open_orders()
                    last_open_orders_poll = time.time()

                pos_sync_interval = 30 if has_user_data else 10
                if time.time() - last_position_sync > pos_sync_interval:
                    self.sync_binance_positions()
                    last_position_sync = time.time()

                # Nghi 1s x 10 (de co the stop nhanh)
                for _ in range(10):
                    if not self.state.is_running():
                        break
                    time.sleep(1)

        except Exception as e:
            logger.error(f'Loi trong vong lap chinh: {e}')
            import traceback
            traceback.print_exc()
            self.state.set_error()

    # ===========================
    # PHUONG THUC GUI
    # ===========================

    def get_market_data(self):
        return self.market_controller.get_market_data()

    def get_analysis_data(self):
        return self.market_controller.get_analysis_data()

    def get_recent_trades(self, limit=10):
        return self.trade_controller.get_recent_trades(limit)

    def get_pnl_data(self):
        return self.trade_controller.get_pnl_data()

    def get_signal_history(self, limit=None):
        """Lay lich su tin hieu cho UI"""
        return self.state.get_signals(limit)

    def get_open_orders(self):
        return self.trade_controller.get_open_orders()

    def get_chart_data(self, timeframe='1m', candle_count=100, include_ohlc=False):
        return self.market_controller.get_chart_data(timeframe, candle_count, include_ohlc)

    def get_signal_data(self, timeframe='1m', candle_count=100):
        return self.market_controller.get_signal_data(timeframe, candle_count)

    def get_signals(self, limit=20):
        """Lay danh sach tin hieu tu TradeController"""
        try:
            all_signals = self.trade_controller.get_signals()
            all_signals.sort(key=lambda x: x.get('timestamp', 0), reverse=True)
            return all_signals[:limit] if limit else all_signals
        except Exception as e:
            logger.error(f'Loi lay tin hieu: {e}')
            return []

    # ===========================
    # CAU HINH
    # ===========================

    def get_api_config(self):
        return self.settings_controller.get_api_config()

    def save_api_config(self, api_key, api_secret):
        return self.settings_controller.save_api_config(api_key, api_secret)

    def test_connection(self):
        return self.settings_controller.test_connection()

    def get_trading_params(self):
        return self.settings_controller.get_trading_params()

    def save_trading_params(self, symbol, quantity):
        return self.settings_controller.save_trading_params(symbol, quantity)

    def get_strategy_settings(self):
        return self.settings_controller.get_strategy_settings()

    def save_strategy_settings(self, strategy, short_ma, long_ma, rsi_period):
        return self.settings_controller.save_strategy_settings(strategy, short_ma, long_ma, rsi_period)

    def get_risk_settings(self):
        return self.settings_controller.get_risk_settings()

    def save_risk_settings(self, risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop=False):
        return self.settings_controller.save_risk_settings(
            risk_percent, stop_loss, take_profit, use_sl_tp, trailing_stop
        )

    def get_mode(self):
        return self.settings_controller.get_mode()

    def set_mode(self, is_demo):
        return self.settings_controller.set_mode(is_demo)

    def get_trading_mode(self):
        """Lay che do giao dich (spot/futures)"""
        return getattr(Config, 'TRADING_MODE', 'spot')

    def set_trading_mode(self, mode):
        """Dat che do giao dich (spot/futures)"""
        Config.TRADING_MODE = mode
        Config.update_config('TRADING_MODE', mode)
        return True

    def get_futures_config(self):
        """Lay cau hinh futures"""
        return {
            'trading_mode': getattr(Config, 'TRADING_MODE', 'spot'),
            'leverage': getattr(Config, 'LEVERAGE', 5),
            'margin_type': getattr(Config, 'MARGIN_TYPE', 'ISOLATED'),
        }

    def save_futures_config(self, trading_mode, leverage, margin_type):
        """Luu cau hinh futures"""
        Config.TRADING_MODE = trading_mode
        Config.LEVERAGE = int(leverage)
        Config.MARGIN_TYPE = margin_type
        Config.update_config('TRADING_MODE', trading_mode)
        Config.update_config('LEVERAGE', int(leverage))
        Config.update_config('MARGIN_TYPE', margin_type)
        logger.info(f'Futures config saved: mode={trading_mode}, leverage={leverage}x, margin={margin_type}')
        return True

    def get_futures_positions(self, symbol=None):
        """Lay vi the futures dang mo"""
        return self.trade_controller.get_futures_positions(symbol)

    def sync_binance_positions(self):
        """Dong bo vi the local voi Binance API (testnet hoac mainnet)."""
        logger.info("Bat dau dong bo vi the voi Binance...")
        result = self.position_controller.sync_binance_positions()
        logger.info(f"Sync Binance hoan tat: {result}")
        return result

    def get_current_price(self):
        """Lay gia hien tai"""
        # Thu tu uu tien: market_data -> market_controller -> API
        price = None
        md = self.market_controller.get_market_data()
        if md and md.get('price', 0) > 0:
            price = float(md['price'])
        if not price or price <= 0:
            price = self.market_controller.get_current_price()
        if price and price > 0:
            return float(price)
        try:
            if getattr(Config, 'TRADING_MODE', 'spot') == 'futures':
                ticker = self.client.futures_symbol_ticker(symbol=Config.TRADING_SYMBOL)
            else:
                ticker = self.client.get_symbol_ticker(symbol=Config.TRADING_SYMBOL)
            if ticker and ticker.get('price'):
                return float(ticker['price'])
        except Exception as e:
            logger.warning(f'Khong the lay gia tu API: {e}')
        logger.warning('Khong the lay gia hien tai')
        return None

    # ===========================
    # GIAO DICH THU CONG
    # ===========================

    def execute_buy(self, quantity=None):
        return self.trading_engine.execute_buy(quantity)

    def execute_sell(self, quantity):
        return self.trading_engine.execute_sell(quantity)

    # ===========================
    # VI THE
    # ===========================

    def get_open_positions(self, symbol=None):
        with self.state.lock:
            positions = self.position_controller.get_open_positions(symbol)
            return list(positions) if positions else []

    def get_closed_positions(self, symbol=None):
        with self.state.lock:
            positions = self.position_controller.get_closed_positions(symbol)
            return list(positions) if positions else []

    def get_position_data(self):
        with self.state.lock:
            return self.position_controller.get_position_data()

    # ===========================
    # RESET
    # ===========================

    def reset_trade_history(self):
        return self.trade_controller.reset_trades()

    def clear_closed_positions(self):
        return self.position_controller.clear_closed_positions()

    def reset_positions(self):
        return self.position_controller.reset_positions()

    def reset_signals(self):
        return self.state.clear_signals()

    def reset_pnl(self):
        try:
            if hasattr(self, 'trade_controller') and self.trade_controller:
                if hasattr(self.trade_controller, 'trade_tracker'):
                    self.trade_controller.trade_tracker.reset_performance_stats()
            logger.info('Da reset thong tin lai/lo ve 0')
            return True
        except Exception as e:
            logger.error(f'Loi reset lai/lo: {e}')
            return False

    def reset_all_history(self):
        return all([
            self.reset_trade_history(),
            self.reset_positions(),
            self.reset_signals(),
        ])

    # ===========================
    # KHAC
    # ===========================

    def get_trade_history(self):
        return self.trade_controller.get_recent_trades(limit=100)

    def get_user_spot_balances(self):
        """Lay so du spot tu Binance"""
        try:
            if not self.client:
                return []
            from binance.exceptions import BinanceAPIException
            try:
                account_info = self.client.get_account()
            except BinanceAPIException as api_err:
                if api_err.status_code in (429, 418):
                    logger.warning(f'Rate Limit ({api_err.status_code})')
                    return []
                raise

            balances = [{
                'asset': b['asset'],
                'free': float(b['free']),
                'locked': float(b['locked']),
                'total': float(b['free']) + float(b['locked']),
            } for b in account_info['balances']
                if float(b['free']) > 0 or float(b['locked']) > 0]

            balances.sort(key=lambda x: x['total'], reverse=True)

            for b in balances:
                try:
                    if b['asset'] == 'USDT':
                        b['usd_value'] = b['total']
                    else:
                        for pair in [f"{b['asset']}USDT", f"{b['asset']}BUSD"]:
                            try:
                                t = self.client.get_symbol_ticker(symbol=pair)
                                b['usd_value'] = b['total'] * float(t['price'])
                                break
                            except Exception:
                                b['usd_value'] = 0
                except Exception:
                    b['usd_value'] = 0
            return balances
        except Exception as e:
            logger.error(f'Loi lay so du spot: {e}')
            return []

    def get_available_trading_pairs(self):
        try:
            balances = self.get_user_spot_balances()
            exchange_info = self.client.get_exchange_info()
            all_tickers = self.client.get_all_tickers()
            price_dict = {t['symbol']: float(t['price']) for t in all_tickers}

            assets_with_balance = {b['asset'] for b in balances if b['total'] > 0}
            available = []

            for sym in exchange_info['symbols']:
                base, quote = sym['baseAsset'], sym['quoteAsset']
                if quote not in ('USDT', 'BUSD') or base not in assets_with_balance:
                    continue
                if sym['status'] != 'TRADING':
                    continue

                price = price_dict.get(sym['symbol'], 0)
                for b in balances:
                    if b['asset'] == base:
                        vol = 0
                        try:
                            t24 = self.client.get_ticker(symbol=sym['symbol'])
                            vol = float(t24['volume']) * price
                        except Exception:
                            pass
                        if vol >= Config.MIN_VOLUME_24H:
                            available.append({
                                'symbol': sym['symbol'], 'asset': base, 'quote': quote,
                                'balance': b['total'], 'usd_value': b['usd_value'],
                                'price': price, 'volume_24h': vol,
                            })
                        break

            available.sort(key=lambda x: x['usd_value'], reverse=True)
            return available
        except Exception as e:
            logger.error(f'Loi lay danh sach cap: {e}')
            return []

    def get_usdt_balance(self):
        return self.trade_controller.get_usdt_balance()

    def add_trade(self, trade_data):
        return self.trade_controller.add_trade(trade_data)

    def update_market_sentiment(self, data):
        return True

    def reinitialize_strategy(self):
        return ConfigManager.reinitialize_strategy(self)

    def process_signals(self):
        self.trading_engine.process_signals()

    def save_signals_to_json(self, filename=None):
        return self.trading_engine.save_signals_to_json(filename)

    def load_signals_from_json(self, filepath):
        return self.trading_engine.load_signals_from_json(filepath)