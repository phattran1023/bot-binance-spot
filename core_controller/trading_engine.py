"""TradingEngine — Phan tich va thuc thi giao dich

Tach ra tu BotController._analyze_and_trade va cac phuong thuc lien quan.
"""

import time
import json
import os
from datetime import datetime
from binance.client import Client
from config import Config
from utils.logger import logger


class TradingEngine:
    """Engine phan tich tin hieu va thuc thi giao dich.

    Nhan vao cac tham chieu den cac controller va strategy de thuc hien:
      - Xu ly kline message tu WebSocket
      - Phan tich va tao tin hieu giao dich
      - Thuc thi lenh mua/ban
      - Tinh toan kich thuoc vi the voi dieu chinh thoi diem
    """

    def __init__(self, bot_controller):
        """
        Args:
            bot_controller: BotController instance — de truy cap state, strategy,
                           market_controller, trade_controller, position_controller,
                           adaptive_integration, timing_optimizer
        """
        self.bot = bot_controller

    # --- Helper ---

    def _get_mode_indicator(self):
        """Return mode indicator for logging"""
        return '[DEMO]' if Config.DEMO_MODE else '[LIVE]'

    # --- Kline processing ---

    def process_kline_message(self, msg):
        """Xu ly tin nhan websocket kline tu Binance"""
        try:
            self.bot.state.update_ws_message_time()

            if msg.get('e') == 'kline':
                kline = msg['k']
                symbol = kline['s']
                close = float(kline['c'])
                high = float(kline['h'])
                low = float(kline['l'])
                volume = float(kline['v'])
                is_closed = kline['x']

                # Cap nhat thi truong
                self.bot.market_controller.update_from_kline(symbol, close, high, low, volume)
                self.bot.position_controller.update_positions(symbol, close)

                logger.debug(f"WebSocket: Nhan du lieu {symbol} | Close: {close} | Is closed: {is_closed}")

                if is_closed:
                    logger.info(f"Phat hien nen dong cho {symbol}: {close} | H: {high} | L: {low}")
                    self.analyze_and_trade(symbol)

        except Exception as e:
            logger.error(f"Loi xu ly du lieu kline: {e}")
            import traceback
            traceback.print_exc()

    # --- Phan tich & giao dich ---

    def analyze_and_trade(self, symbol):
        """Phan tich va tao tin hieu giao dich khi co nen moi"""
        try:
            # Kiem bien dong cao bat thuong
            if self.bot.market_controller.detect_high_volatility(symbol):
                logger.warning(f"Phat hien bien dong cao cho {symbol}, tam dung giao dich")
                return

            # Kiem drawdown
            if self.bot.trade_controller.is_drawdown_limit_exceeded():
                dd_info = self.bot.trade_controller.get_account_drawdown()
                logger.warning(
                    f"Da dat gioi han drawdown: {dd_info['drawdown_pct']:.2f}% > "
                    f"{dd_info['max_drawdown']:.2f}%. Tam dung giao dich"
                )
                return

            # Kiem daily loss / consecutive loss
            if hasattr(self.bot, 'daily_tracker'):
                allowed, reason = self.bot.daily_tracker.is_trading_allowed()
                if not allowed:
                    logger.warning(f"Dung giao dich: {reason}")
                    return
                # Cap nhat balance vao tracker
                balance = self.bot.trade_controller.get_usdt_balance()
                self.bot.daily_tracker.set_balance(balance)

            # Phan tich chien luoc scalping
            analysis = self.bot.strategy.analyze(symbol, Client.KLINE_INTERVAL_1MINUTE)

            if not analysis:
                return

            # Luu tin hieu
            self._save_signal(symbol, analysis)

            # Thuc thi giao dich neu co tin hieu (ca DEMO lan LIVE)
            # TradeExecutor da ho tro DEMO mode, tra ve lenh gia lap
            if analysis['signal'] in ('BUY', 'SELL'):
                self._execute_trade_signal(symbol, analysis)

        except Exception as e:
            logger.error(f"Loi trong analyze_and_trade: {e}")
            import traceback
            traceback.print_exc()

    def _save_signal(self, symbol, analysis):
        """Luu tin hieu vao bot state"""
        current_time = datetime.now().strftime('%H:%M')

        signal_info = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': symbol,
            'signal': analysis['signal'],
            'price': self.bot.market_controller.get_current_price(),
            'short_ma': analysis.get('short_ma', 0),
            'long_ma': analysis.get('long_ma', 0),
            'rsi': analysis.get('rsi', 0),
            'volatility': analysis.get('volatility', 0),
            'buy_signals': analysis.get('buy_signals', 0),
            'sell_signals': analysis.get('sell_signals', 0),
            'confidence': analysis.get('confidence', 0),
        }
        self.bot.state.add_signal(signal_info)

        # Tu dong luu sau moi 100 tin hieu
        if self.bot.state.get_signal_count() % 100 == 0:
            self.save_signals_to_json()

        # Log tin hieu quan trong
        if analysis['signal'] in ('BUY', 'SELL'):
            price = self.bot.market_controller.get_current_price()
            logger.info(f"PHAT HIEN TIN HIEU {analysis['signal']} cho {symbol} tai gia {price}")

            if 'short_ma' in analysis and 'long_ma' in analysis:
                logger.info(f"MA ngan: {analysis['short_ma']:.5f}, MA dai: {analysis['long_ma']:.5f}")
            elif 'rsi' in analysis:
                logger.info(f"RSI: {analysis['rsi']:.2f}")

            # Dang ky tin hieu len bieu do
            if analysis['signal'] == 'BUY':
                self.bot.market_controller.register_buy_signal(current_time, price)
            elif analysis['signal'] == 'SELL':
                self.bot.market_controller.register_sell_signal(current_time, price)

    def _is_futures(self):
        return getattr(Config, 'TRADING_MODE', 'spot') == 'futures'

    def _execute_trade_signal(self, symbol, analysis):
        """Thuc thi giao dich khi co tin hieu BUY/SELL.
        - Spot mode: BUY = mua, SELL = ban dong vi the
        - Futures mode: BUY = mo LONG (hoac dong SHORT), SELL = mo SHORT (hoac dong LONG)
        """
        try:
            signal = analysis['signal']

            if signal == 'BUY':
                if self._is_futures():
                    # Futures: uu tien dong SHORT truoc, sau do mo LONG
                    short_positions = self.bot.position_controller.get_open_positions(symbol)
                    short_positions = [p for p in short_positions if getattr(p, 'direction', 'LONG') == 'SHORT']
                    if short_positions:
                        closed = self.bot.position_controller.smart_close_positions(
                            symbol, self.bot.market_controller.get_current_price(),
                            sell_strength=9.0, sell_confidence=1.0
                        )
                        logger.info(f"BUY signal: dong {closed} SHORT vi the")
                    else:
                        self._execute_buy_signal(symbol, analysis, direction='LONG')
                else:
                    self._execute_buy_signal(symbol, analysis)

            elif signal == 'SELL':
                if self._is_futures():
                    # Futures: uu tien dong LONG truoc, sau do mo SHORT
                    long_positions = self.bot.position_controller.get_open_positions(symbol)
                    long_positions = [p for p in long_positions if getattr(p, 'direction', 'LONG') == 'LONG']
                    if long_positions:
                        self._execute_sell_signal(symbol, analysis)
                    else:
                        self._execute_sell_signal(symbol, analysis, open_short=True)
                else:
                    self._execute_sell_signal(symbol, analysis)

        except Exception as e:
            logger.error(f"Loi khi thuc thi giao dich: {e}")
            import traceback
            traceback.print_exc()

    def _execute_buy_signal(self, symbol, analysis, direction='LONG'):
        """Thuc thi tin hieu MUA — mo LONG (spot hoac futures)"""
        open_positions = self.bot.position_controller.get_open_positions(symbol)
        if len(open_positions) >= Config.MAX_OPEN_TRADES:
            logger.warning(
                f"Bo qua tin hieu MUA - Da dat gioi han vi the mo "
                f"({len(open_positions)}/{Config.MAX_OPEN_TRADES})"
            )
            return

        current_time = datetime.now()
        if symbol in self.bot.position_controller.last_position_time:
            last_time = self.bot.position_controller.last_position_time[symbol]
            diff_min = (current_time - last_time).total_seconds() / 60.0
            if diff_min < Config.MIN_TIME_BETWEEN_POSITIONS:
                logger.warning(
                    f"Bo qua tin hieu MUA - Mo vi the {diff_min:.1f} phut truoc "
                    f"(can toi thieu {Config.MIN_TIME_BETWEEN_POSITIONS} phut)"
                )
                return

        pos_info = self.calculate_position_size_with_timing(symbol, Config.RISK_PERCENT_PER_TRADE)
        position_size = pos_info['adjusted_size']

        if pos_info['factor'] != 1.0:
            logger.info(
                f"Dieu chinh vi the: {pos_info['base_size']:.4f} -> "
                f"{position_size:.4f} (he so: {pos_info['factor']:.2f})"
            )

        if Config.CHECK_LIQUIDITY:
            if not self.bot.market_controller.is_liquidity_sufficient(symbol, position_size):
                logger.warning(f"Bo qua giao dich - Thanh khoan khong du cho {symbol}")
                return

        if not position_size:
            return

        order = self.bot.trade_controller.trade_executor.place_market_buy(symbol, position_size)
        if order:
            entry_price = float(order['fills'][0]['price'])
            fee_amount = sum(float(fill.get('commission', 0)) for fill in order.get('fills', []))
            actual_qty = sum(float(fill.get('qty', 0)) for fill in order.get('fills', []))

            stop_loss_pct = Config.STOP_LOSS_PERCENT
            take_profit_pct = Config.TAKE_PROFIT_PERCENT
            use_trailing = Config.USE_TRAILING_STOP

            if direction == 'SHORT':
                # SHORT: SL o tren, TP o duoi
                stop_loss_price = round(entry_price * (1 + stop_loss_pct), 8)
                take_profit_price = round(entry_price * (1 - take_profit_pct), 8)
                # Mo SHORT = SELL, dong = BUY
                side = 'SELL'
            else:
                stop_loss_price = round(entry_price * (1 - stop_loss_pct), 8)
                take_profit_price = round(entry_price * (1 + take_profit_pct), 8)
                side = 'BUY'

            position = self.bot.position_controller.create_position(
                symbol, entry_price, actual_qty,
                stop_loss=stop_loss_price,
                take_profit=take_profit_price,
                trailing_stop=use_trailing,
                fee=fee_amount,
                direction=direction
            )

            self.bot.trade_controller.trade_tracker.add_trade(
                symbol, side, actual_qty, entry_price,
                order['orderId'], fee=fee_amount
            )

            logger.info(
                f"[{direction}] Gia vao lenh: {entry_price}, "
                f"SL: {position.stop_loss} ({stop_loss_pct*100:.1f}%), "
                f"TP: {position.take_profit} ({take_profit_pct*100:.1f}%), "
                f"Trailing: {use_trailing}, "
                f"Phi: {fee_amount}"
            )

    def _execute_sell_signal(self, symbol, analysis, open_short=False):
        """Thuc thi tin hieu BAN.
        - Spot / close LONG: dong vi the
        - Futures open_short: mo SHORT moi
        """
        if open_short and self._is_futures():
            # Mo SHORT position
            self._execute_buy_signal(symbol, analysis, direction='SHORT')
            return

        # Dong vi the LONG (spot hoac futures)
        if hasattr(self.bot.strategy, 'sell_signal_strength'):
            sell_strength = self.bot.strategy.sell_signal_strength
            sell_confidence = self.bot.strategy.sell_signal_confidence
        else:
            sell_signals = analysis.get('sell_signals', 0)
            if sell_signals >= 3:
                sell_strength, sell_confidence = 8.0, 0.8
            elif sell_signals >= 2:
                sell_strength, sell_confidence = 6.0, 0.6
            else:
                sell_strength, sell_confidence = 4.0, 0.4

        closed_count = self.bot.position_controller.smart_close_positions(
            symbol,
            self.bot.market_controller.get_current_price(),
            sell_strength=sell_strength,
            sell_confidence=sell_confidence
        )

        if closed_count > 0:
            logger.info(
                f"{self._get_mode_indicator()} Da dong {closed_count} vi the "
                f"cho {symbol} tai gia {self.bot.market_controller.get_current_price()}"
            )

    # --- Giao dich thu cong ---

    def execute_buy(self, quantity=None, direction='LONG'):
        """Thuc hien lenh mua thu cong (mo LONG hoac dong SHORT)"""
        try:
            symbol = Config.TRADING_SYMBOL
            if quantity is None:
                pos_info = self.calculate_position_size_with_timing(symbol, Config.RISK_PERCENT_PER_TRADE)
                quantity = pos_info['adjusted_size']

                if pos_info['factor'] != 1.0:
                    logger.info(
                        f"Dieu chinh vi the: {pos_info['base_size']:.6f} -> "
                        f"{quantity:.6f} (he so: {pos_info['factor']:.2f}x)"
                    )

            result = self.bot.trade_controller.execute_buy(quantity)

            if isinstance(result, dict) and result.get('success'):
                entry_price = result.get('price', 0)
                if entry_price <= 0:
                    entry_price = self.bot.market_controller.get_current_price()

                stop_loss_pct = Config.STOP_LOSS_PERCENT
                take_profit_pct = Config.TAKE_PROFIT_PERCENT
                use_trailing = Config.USE_TRAILING_STOP

                if direction == 'SHORT':
                    stop_loss_price = round(entry_price * (1 + stop_loss_pct), 8)
                    take_profit_price = round(entry_price * (1 - take_profit_pct), 8)
                else:
                    stop_loss_price = round(entry_price * (1 - stop_loss_pct), 8)
                    take_profit_price = round(entry_price * (1 + take_profit_pct), 8)

                self.bot.position_controller.create_position(
                    symbol, entry_price, quantity,
                    stop_loss=stop_loss_price,
                    take_profit=take_profit_price,
                    trailing_stop=use_trailing,
                    fee=0,
                    direction=direction
                )

                logger.info(
                    f"{self._get_mode_indicator()} [{direction}] Mua thu cong {quantity} "
                    f"{symbol} tai gia {entry_price}, "
                    f"SL: {stop_loss_price}, TP: {take_profit_price}"
                )

            return result
        except Exception as e:
            logger.error(f"Loi execute_buy: {e}")
            return {'success': False, 'error': str(e)}

    def execute_sell(self, quantity):
        """Thuc hien lenh ban thu cong"""
        try:
            result = self.bot.trade_controller.execute_sell(quantity)
            if isinstance(result, dict) and result.get('success'):
                logger.info(
                    f"{self._get_mode_indicator()} Ban thu cong {quantity} "
                    f"{result.get('symbol', 'unknown')} tai gia {result.get('price', 0)}"
                )
            return result
        except Exception as e:
            logger.error(f"Loi execute_sell: {e}")
            return {'success': False, 'error': str(e)}

    # --- Position sizing ---

    def calculate_position_size_with_timing(self, symbol, risk_percent):
        """Tinh kich thuoc vi the cho scalping.
        Trong futures, leverage cho phep khuych dai vi the.
        """
        try:
            current_price = self.bot.market_controller.get_current_price()
            balance = self.bot.trade_controller.get_usdt_balance()
            if balance <= 0:
                balance = 1000.0

            base_size = self.bot.position_controller.calculate_position_size(
                symbol, risk_percent, account_balance=balance, current_price=current_price
            )
            if base_size is None or base_size <= 0:
                base_size = 0.001
                logger.warning(f"Su dung kich thuoc mac dinh: {base_size}")

            # Futures: leverage khuych dai vi the
            if self._is_futures():
                leverage = getattr(Config, 'LEVERAGE', 5)
                adjusted = base_size * leverage
                return {'base_size': base_size, 'adjusted_size': adjusted, 'factor': float(leverage)}

            return {'base_size': base_size, 'adjusted_size': base_size, 'factor': 1.0}
        except Exception as e:
            logger.error(f"Loi tinh kich thuoc vi the: {e}")
            return {'base_size': 0.001, 'adjusted_size': 0.001, 'factor': 1.0}

    # --- Luu/Tai tin hieu ---

    def save_signals_to_json(self, filename=None):
        """Luu lich su tin hieu vao file JSON"""
        try:
            data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'signals')
            os.makedirs(data_dir, exist_ok=True)

            if not filename:
                current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"signals_{Config.TRADING_SYMBOL}_{current_time}.json"

            signals = self.bot.state.get_signals()
            data_to_save = {
                'metadata': {
                    'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': Config.TRADING_SYMBOL,
                    'strategy': Config.STRATEGY_NAME,
                    'count': len(signals),
                },
                'signals': signals,
            }

            filepath = os.path.join(data_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data_to_save, f, indent=4, default=str)

            logger.info(f"Da luu {len(signals)} tin hieu vao {filepath}")
            return {'success': True, 'filepath': filepath, 'count': len(signals)}
        except Exception as e:
            logger.error(f"Loi khi luu tin hieu: {e}")
            return {'success': False, 'error': str(e)}

    def load_signals_from_json(self, filepath):
        """Tai lich su tin hieu tu file JSON"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            logger.info(f"Da tai {len(data.get('signals', []))} tin hieu tu {filepath}")
            return data
        except Exception as e:
            logger.error(f"Loi khi tai tin hieu: {e}")
            return None

    # --- Process signals (cho GUI) ---

    def process_signals(self):
        """Xu ly cac tin hieu giao dich (cho GUI manual trigger)"""
        pos_info = self.calculate_position_size_with_timing(
            Config.TRADING_SYMBOL, Config.RISK_PERCENT_PER_TRADE
        )
