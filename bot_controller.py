import time
from datetime import datetime, timedelta
from threading import Thread
from config import Config
from data.websocket_client import BinanceWebsocket
from utils.logger import logger

# Import cac controller con
from controllers.market_controller import MarketController
from controllers.trade_controller import TradeController
from controllers.position_controller import PositionController
from controllers.settings_controller import SettingsController
from strategies.strategy_factory import StrategyFactory
from analysis.advanced_analyzer import AdvancedAnalyzer
from adaptive.adaptive_integration import AdaptiveIntegration
from adaptive.timing_optimizer import TimingOptimizer

# Import core_controller modules
from core_controller import BotState, TradingEngine, ConfigManager


class BotController:
    """
    Orchestrator chinh cua bot.
    
    Da duoc tinh gon bang cach tach cac thanh phan:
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
        self.strategy = None

        # Khoi tao advanced analyzer
        self.advanced_analyzer = AdvancedAnalyzer()

        # Ket noi va khoi tao cac controller con
        self.connect()

        # Khoi tao module tham so dong
        self.adaptive_integration = AdaptiveIntegration(self)
        self.adaptive_integration.initialize()

        # Khoi tao TimingOptimizer
        self.timing_optimizer = TimingOptimizer(self)

        # Khoi tao TradingEngine (delegate cho logic giao dich)
        self.trading_engine = TradingEngine(self)

        # Khoi tao ConfigManager
        self.config_manager = ConfigManager()

    # ===========================
    # KET NOI
    # ===========================

    def connect(self):
        """Ket noi toi Binance API"""
        from binance.client import Client as BinanceClient
        try:
            if not Config.API_KEY or len(Config.API_KEY) < 10 or not Config.API_SECRET:
                logger.warning('API key hoac secret khong hop le. Chuyen sang che do DEMO.')
                self.client = BinanceClient('', '')
                Config.DEMO_MODE = True
            else:
                self.client = BinanceClient(Config.API_KEY, Config.API_SECRET)
                from gui.utils import sync_binance_time
                if not sync_binance_time(self.client):
                    logger.warning('Khong the dong bo thoi gian voi may chu Binance.')
                logger.info('Ket noi thanh cong voi Binance API')

            # Khoi tao cac controller con
            self.market_controller = MarketController(self.client)
            self.trade_controller = TradeController(self.client, self.market_controller)
            self.position_controller = PositionController(self.client)
            self.settings_controller = SettingsController()

            self.position_controller.set_trade_executor(self.trade_controller.trade_executor)
            self.position_controller.market_controller = self.market_controller

            # Khoi tao chien luoc
            self.strategy = StrategyFactory.create_strategy(
                'enhanced',
                self.market_controller.market_data_obj,
                self.trade_controller.trade_executor,
                **ConfigManager.get_strategy_params_dict()
            )
            return True
        except Exception as e:
            logger.error(f'Loi ket noi den Binance: {e}')
            self.client = BinanceClient('', '')
            Config.DEMO_MODE = True
            return False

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
        self._stop_websocket()

        self.state.start()
        self.thread = Thread(target=self._run_bot, daemon=True)
        self.thread.start()

        self.timing_optimizer.update_timing_analysis()
        logger.info(f"Bot da khoi dong o che do {'DEMO' if Config.DEMO_MODE else 'LIVE'}")
        return True

    def stop(self):
        """Dung bot"""
        if not self.state.is_running():
            return False

        self.state.stop()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self._stop_websocket()

        logger.info('Bot da dung lai')
        return True

    def _stop_websocket(self):
        """Dong WebSocket neu dang mo"""
        if self.ws_client:
            try:
                self.ws_client.stop_socket()
            except Exception:
                pass
            self.ws_client = None

    # ===========================
    # VONG LAP CHINH
    # ===========================

    def _run_bot(self):
        """Ham chinh cua bot, chay trong thread rieng"""
        try:
            self._stop_websocket()

            # Khoi tao websocket
            self.ws_client = BinanceWebsocket(self.client)
            socket_started = self.ws_client.start_kline_socket(
                Config.TRADING_SYMBOL, '1m',
                self.trading_engine.process_kline_message
            )
            if not socket_started:
                logger.error('Khong the khoi dong WebSocket. Bot se dung.')
                self.state.stop()
                return

            logger.info(f'WebSocket da duoc khoi dong cho {Config.TRADING_SYMBOL}')

            if not self.adaptive_integration.initialized:
                self.adaptive_integration.initialize()

            # Phan tich lan dau
            self.trading_engine.analyze_and_trade(Config.TRADING_SYMBOL)
            self.state.update_ws_message_time()

            # Loop chinh
            while self.state.is_running():
                # Kiem tra WS timeout > 3 phut
                if self.state.is_ws_stale(180):
                    logger.warning('WebSocket mat du lieu > 3 phut, dang reconnect...')
                    self._stop_websocket()
                    self.state.increment_ws_reconnect()

                    self.ws_client = BinanceWebsocket(self.client)
                    if self.ws_client.start_kline_socket(
                        Config.TRADING_SYMBOL, '1m',
                        self.trading_engine.process_kline_message
                    ):
                        logger.info('Da reconnect WebSocket thanh cong.')
                        self.state.update_ws_message_time()
                    else:
                        logger.error('Khong the reconnect WebSocket.')

                # Cap nhat thi truong & lenh mo
                self.market_controller.update_market_data()
                self.trade_controller.update_open_orders()

                # Cap nhat thich ung dinh ky
                self.adaptive_integration.update_check()

                # Kiem timing optimizer dinh ky
                if not hasattr(self, '_last_timing_check') or \
                   datetime.now() - self._last_timing_check > timedelta(minutes=10):
                    should_trade, reason = self.timing_optimizer.should_trade_now()
                    logger.info(f'Timing: {should_trade}, Ly do: {reason}')
                    self._last_timing_check = datetime.now()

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
    # ADAPTIVE
    # ===========================

    def get_adaptive_status(self):
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return {'enabled': False, 'initialized': False, 'current_regime': None,
                    'message': 'Chua duoc khoi tao', 'available_regimes': []}
        if not self.adaptive_integration.initialized:
            return {'enabled': False, 'initialized': False, 'current_regime': None,
                    'message': 'Chua duoc khoi tao', 'available_regimes': []}

        all_regimes = self.adaptive_integration.get_all_regimes() if hasattr(
            self.adaptive_integration, 'get_all_regimes') else []
        available = [r['regime_name'] for r in all_regimes if 'regime_name' in r]
        if not available:
            available = ['Tang gia on dinh', 'Tang gia bien dong cao',
                         'Giam gia on dinh', 'Giam gia bien dong cao',
                         'Sideway bien dong thap', 'Sideway bien dong cao']

        return {
            'enabled': self.adaptive_integration.enabled,
            'initialized': self.adaptive_integration.initialized,
            'current_regime': self.adaptive_integration.get_current_regime(),
            'market_conditions': self.adaptive_integration.get_market_conditions(),
            'available_regimes': available,
            'regimes_data': all_regimes,
        }

    def set_adaptive_mode(self, enabled=True, update_interval_minutes=None):
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return False
        if update_interval_minutes is not None and hasattr(self.adaptive_integration, 'set_update_interval'):
            self.adaptive_integration.set_update_interval(update_interval_minutes)
        return self.adaptive_integration.set_enabled(enabled)

    def detect_market_regime(self, force_update=False):
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return {'success': False, 'message': 'Chua duoc khoi tao'}
        return self.adaptive_integration.manual_detect_regime(force_update)

    def get_regime_history(self):
        if not hasattr(self, 'adaptive_integration') or not self.adaptive_integration:
            return []
        return self.adaptive_integration.get_regime_change_history()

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