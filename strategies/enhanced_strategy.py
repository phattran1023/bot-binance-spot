import threading

from strategies.base_strategy import BaseStrategy
import pandas as pd
import numpy as np
from utils.technical_indicators import TechnicalIndicators as ti
from utils.logger import logger
from datetime import datetime
from config.settings import Config


class EnhancedStrategy(BaseStrategy):
    """
    Chien luoc Scalping thuan tuy:
    - MA crossover nhanh (5/13) xac dinh xu huong ngan
    - RSI (35/65) phat hien qua mua/qua ban
    - MACD xac dinh dong luong
    - Bollinger Bands xac dinh kenh gia
    - VWAP xac dinh gia hop ly
    - Volume xac nhan suc manh
    - Candlestick patterns (hammer, engulfing, shooting star)

    Vao lenh ngay khi du tin hieu — khong delay, khong MTF.
    """

    def __init__(self, market_data, trade_executor, **kwargs):
        self._lock = threading.Lock()

        self.signal = "HOLD"
        self.previous_signals = []
        self.confirmation_count = 0
        self.last_analysis = None
        self.last_buy_signals = []
        self.last_sell_signals = []
        self.last_signal_type = "HOLD"

        super().__init__(market_data, trade_executor)

        self.name = "Scalping Strategy"
        self.params = kwargs
        self._init_params()

    def _init_params(self):
        self.ma_short = self.params.get('ma_short', Config.ENHANCED_MA_SHORT)
        self.ma_long = self.params.get('ma_long', Config.ENHANCED_MA_LONG)
        self.ma_trend = self.params.get('ma_trend', Config.ENHANCED_MA_TREND)

        self.rsi_period = self.params.get('rsi_period', Config.ENHANCED_RSI_PERIOD)
        self.rsi_overbought = self.params.get('rsi_overbought', Config.ENHANCED_RSI_OVERBOUGHT)
        self.rsi_oversold = self.params.get('rsi_oversold', Config.ENHANCED_RSI_OVERSOLD)

        self.macd_fast = self.params.get('macd_fast', Config.ENHANCED_MACD_FAST)
        self.macd_slow = self.params.get('macd_slow', Config.ENHANCED_MACD_SLOW)
        self.macd_signal = self.params.get('macd_signal', Config.ENHANCED_MACD_SIGNAL)

        self.bb_period = self.params.get('bb_period', Config.ENHANCED_BB_PERIOD)
        self.bb_std = self.params.get('bb_std', Config.ENHANCED_BB_STD)
        self.min_confirmation = self.params.get('min_confirmation', Config.ENHANCED_MIN_CONFIRMATION)
        self.min_volatility = self.params.get('min_volatility', Config.ENHANCED_MIN_VOLATILITY)
        self.volatility_timeframe = self.params.get('volatility_timeframe', Config.VOLATILITY_TIMEFRAME)

        logger.info(f"Scalping Strategy: MA({self.ma_short}/{self.ma_long}/{self.ma_trend}), "
                    f"RSI({self.rsi_period}/{self.rsi_overbought}/{self.rsi_oversold}), "
                    f"MACD({self.macd_fast}/{self.macd_slow}/{self.macd_signal}), "
                    f"BB({self.bb_period}/{self.bb_std}), Xac nhan: {self.min_confirmation}")

    def on_params_updated(self):
        self._init_params()
        logger.important("Da cap nhat tham so Scalping Strategy")

    def calculate_volatility(self, df, timeframe=None):
        if timeframe is None:
            timeframe = self.volatility_timeframe
        timeframe = max(2, min(timeframe, len(df)))
        recent_data = df[-timeframe:]
        highest_price = recent_data['high'].max()
        lowest_price = recent_data['low'].min()
        current_price = recent_data['close'].iloc[-1]
        return ((highest_price - lowest_price) / current_price) * 100.0

    def _check_mtf_trend(self, symbol, mtf_timeframe='5m'):
        """Kiem tra xu huong khung thoi gian lon hon.
        Tra ve: 'UP' (bullish), 'DOWN' (bearish), hoac 'NEUTRAL'."""
        try:
            klines = self.market_data.get_historical_klines(
                symbol, mtf_timeframe, f"{self.ma_trend + 50} candles"
            )
            if not klines or len(klines) < self.ma_trend:
                logger.warning(f"MTF: khong du du lieu {mtf_timeframe}, bo qua xac nhan")
                return 'NEUTRAL'

            df_mtf = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignored'
            ])
            for col in ['close', 'volume']:
                df_mtf[col] = df_mtf[col].astype(float)

            # Tinh MA dai han de xac dinh trend
            df_mtf['ma_trend'] = ti.SMA(df_mtf['close'].values, self.ma_trend)
            df_mtf['ma_short'] = ti.SMA(df_mtf['close'].values, 20)
            df_mtf = df_mtf.ffill().bfill()

            current = df_mtf.iloc[-1]
            prev = df_mtf.iloc[-5] if len(df_mtf) >= 5 else df_mtf.iloc[-1]

            price = current['close']
            ma_trend = current['ma_trend']
            ma_short_slope = current['ma_short'] - prev['ma_short'] if 'ma_short' in prev else 0

            # Trend UP: gia tren MA dai han + MA ngan dang tang
            if price > ma_trend and ma_short_slope > 0:
                return 'UP'
            # Trend DOWN: gia duoi MA dai han + MA ngan dang giam
            elif price < ma_trend and ma_short_slope < 0:
                return 'DOWN'
            elif price > ma_trend:
                return 'UP'
            elif price < ma_trend:
                return 'DOWN'
            return 'NEUTRAL'

        except Exception as e:
            logger.warning(f"MTF: loi kiem tra {mtf_timeframe}: {e}")
            return 'NEUTRAL'

    def analyze(self, symbol, timeframe, sentiment_data=None):
        """Phan tich va tra ve tin hieu scalping"""
        try:
            klines = self.market_data.get_historical_klines(
                symbol, timeframe, f"{self.ma_trend + 100} candles"
            )

            if not klines:
                logger.error("Failed to get klines data")
                return False

            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignored'
            ])

            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)

            # 1. Moving Averages
            df['ma_short'] = ti.SMA(df['close'].values, self.ma_short)
            df['ma_long'] = ti.SMA(df['close'].values, self.ma_long)
            df['ma_trend'] = ti.SMA(df['close'].values, self.ma_trend)

            # 2. RSI
            df['rsi'] = ti.RSI(df['close'].values, self.rsi_period)

            # 3. MACD
            macd, signal, hist = ti.MACD(
                df['close'].values,
                fast_period=self.macd_fast,
                slow_period=self.macd_slow,
                signal_period=self.macd_signal
            )
            df['macd'] = macd
            df['macd_signal'] = signal
            df['macd_hist'] = hist

            # 4. Bollinger Bands
            upper, middle, lower = ti.BBANDS(
                df['close'].values, period=self.bb_period, std_dev=self.bb_std
            )
            df['bb_upper'] = upper
            df['bb_middle'] = middle
            df['bb_lower'] = lower

            # 5. VWAP
            df['vwap'] = ti.VWAP(
                df['high'].values, df['low'].values,
                df['close'].values, df['volume'].values
            )

            # 6. Volatility
            df['volatility'] = (df['high'] - df['low']) / df['close'] * 100

            # 7. Candlestick patterns
            self._add_candlestick_patterns(df)

            # 8. Volume trend
            df['volume_sma'] = ti.SMA(df['volume'].values, 10)
            df['volume_sma'] = np.where(df['volume_sma'] == 0, 0.001, df['volume_sma'])
            df['volume_trend'] = df['volume'] / df['volume_sma']

            # Fill NaN
            df = df.ffill().bfill()

            # Lay dong hien tai va truoc do
            current = df.iloc[-1].copy()
            previous = df.iloc[-2]

            # Tinh volatility
            volatility = self.calculate_volatility(df, self.volatility_timeframe)
            current['volatility'] = volatility

            # Kiem tra volatility
            if volatility < self.min_volatility:
                logger.info(f"Bien dong qua thap: {volatility:.2f}% < {self.min_volatility:.2f}%")
                return {
                    'signal': 'HOLD',
                    'reason': f"Bien dong thap ({volatility:.2f}%)",
                    'price': current['close'],
                    'short_ma': current['ma_short'],
                    'long_ma': current['ma_long'],
                    'rsi': current['rsi'],
                    'volatility': volatility,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'buy_signals': 0,
                    'sell_signals': 0,
                }

            # Kiem tra tin hieu
            buy_signals = self._check_buy_signals(df, current, previous)
            sell_signals = self._check_sell_signals(df, current, previous)

            # Quyet dinh giao dich - scalping: vao lenh ngay
            self._make_trading_decision(buy_signals, sell_signals, df, current)

            # Multi-Timeframe Confirmation: filter tin hieu nguoc trend khung lon
            if (self.signal != 'HOLD'
                    and getattr(Config, 'USE_MTF_CONFIRMATION', False)):
                mtf_tf = getattr(Config, 'MTF_TIMEFRAME', '5m')
                mtf_trend = self._check_mtf_trend(symbol, mtf_tf)

                if self.signal == 'BUY' and mtf_trend == 'DOWN':
                    logger.info(
                        f"MTF filter: huy BUY — {mtf_tf} trend DOWN (nguoc huong)"
                    )
                    self.signal = 'HOLD'
                elif self.signal == 'SELL' and mtf_trend == 'UP':
                    logger.info(
                        f"MTF filter: huy SELL — {mtf_tf} trend UP (nguoc huong)"
                    )
                    self.signal = 'HOLD'
                elif mtf_trend != 'NEUTRAL':
                    logger.debug(f"MTF confirm: {self.signal} khop trend {mtf_tf} ({mtf_trend})")

            # Tao ket qua
            analysis_result = {
                'signal': self.signal,
                'short_ma': current['ma_short'],
                'long_ma': current['ma_long'],
                'rsi': current['rsi'],
                'macd': current['macd'],
                'macd_signal': current['macd_signal'],
                'vwap': current['vwap'],
                'volatility': current['volatility'],
                'buy_signals': len(buy_signals),
                'sell_signals': len(sell_signals),
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'last_price': current['close'],
                'timeframe': timeframe
            }

            # Log chi tiet
            if self.signal != "HOLD":
                logger.info(f"Scalping signal: {self.signal} | Buy: {len(buy_signals)}, Sell: {len(sell_signals)}")
                if buy_signals:
                    logger.info(f"Buy signals: {', '.join(buy_signals)}")
                if sell_signals:
                    logger.info(f"Sell signals: {', '.join(sell_signals)}")

            return analysis_result

        except Exception as e:
            logger.error(f"Error in ScalpingStrategy.analyze: {e}")
            return False

    def _check_buy_signals(self, df, current, previous):
        buy_signals = []

        # 1. MA crossover
        if previous['ma_short'] <= previous['ma_long'] and current['ma_short'] > current['ma_long']:
            buy_signals.append("MA Crossover")

        # 2. RSI tu vuong qua ban di len
        if previous['rsi'] < self.rsi_oversold and current['rsi'] >= self.rsi_oversold:
            buy_signals.append("RSI Oversold")

        # 3. MACD cat len Signal
        if previous['macd'] <= previous['macd_signal'] and current['macd'] > current['macd_signal']:
            buy_signals.append("MACD Crossover")

        # 4. BB Lower bounce
        if previous['close'] <= previous['bb_lower'] and current['close'] > current['bb_lower']:
            buy_signals.append("BB Lower Bounce")

        # 5. Volume spike (>1.1x SMA) — giam nguong cho scalping
        if 'volume_trend' in current and current['volume_trend'] > 1.1:
            buy_signals.append("Volume Spike")

        # 6. Gia tren MA dai han — xac nhan xu huong
        if current['close'] > current['ma_trend']:
            buy_signals.append("Above Trend MA")

        # 7. Gia duoi VWAP — mua gia re
        if 'vwap' in current and current['close'] < current['vwap']:
            buy_signals.append("Below VWAP")

        # 8. Candlestick patterns
        if 'bullish_engulfing' in current and current['bullish_engulfing'] == 1:
            buy_signals.append("Bullish Engulfing")
        if 'hammer' in current and current['hammer'] == 1:
            buy_signals.append("Hammer")

        return buy_signals

    def _check_sell_signals(self, df, current, previous):
        sell_signals = []

        # 1. MA crossover xuong
        if previous['ma_short'] >= previous['ma_long'] and current['ma_short'] < current['ma_long']:
            sell_signals.append("MA Crossover")

        # 2. RSI tu vuong qua mua di xuong
        if previous['rsi'] > self.rsi_overbought and current['rsi'] <= self.rsi_overbought:
            sell_signals.append("RSI Overbought")

        # 3. MACD cat xuong Signal
        if previous['macd'] >= previous['macd_signal'] and current['macd'] < current['macd_signal']:
            sell_signals.append("MACD Crossover")

        # 4. BB Upper rejection
        if previous['close'] >= previous['bb_upper'] and current['close'] < current['bb_upper']:
            sell_signals.append("BB Upper Rejection")

        # 5. Volume spike
        if 'volume_trend' in current and current['volume_trend'] > 1.1:
            sell_signals.append("Volume Spike")

        # 6. Gia duoi MA dai han
        if current['close'] < current['ma_trend']:
            sell_signals.append("Below Trend MA")

        # 7. Gia tren VWAP — ban gia cao
        if 'vwap' in current and current['close'] > current['vwap']:
            sell_signals.append("Above VWAP")

        # 8. Candlestick patterns
        if current['bearish_engulfing'] == 1:
            sell_signals.append("Bearish Engulfing")
        if current['shooting_star'] == 1:
            sell_signals.append("Shooting Star")

        return sell_signals

    def _make_trading_decision(self, buy_signals, sell_signals, df, current):
        """Scalping: vao lenh ngay khi du tin hieu, khong can confirmation delay"""

        with self._lock:
            previous_signal = self.signal

        # Loc tin hieu yeu
        weak_signals = {"Above Trend MA", "Below Trend MA"}
        filtered_buy = [s for s in buy_signals if s not in weak_signals]
        filtered_sell = [s for s in sell_signals if s not in weak_signals]

        buy_count = len(filtered_buy)
        sell_count = len(filtered_sell)

        # Volume + spread check
        volume_trend = current.get('volume_trend', 0)
        volume_ok = volume_trend > 1.1  # Giam tu 1.3 xuong 1.1 cho scalping
        current_vol = current.get('volatility', 0)
        spread_ok = current_vol < 3.0

        new_signal = "HOLD"

        if buy_count > 0 or sell_count > 0:
            logger.info(f"Buy: {buy_count} | Sell: {sell_count} | Vol: {volume_trend:.1f}x | Var: {current_vol:.2f}%")

        if not volume_ok:
            logger.info(f"Volume thap ({volume_trend:.1f}x), giu HOLD")
        elif not spread_ok:
            logger.info(f"Bien dong cao ({current_vol:.2f}%), spread rong, giu HOLD")
        elif buy_count >= self.min_confirmation and buy_count > sell_count:
            new_signal = "BUY"
            logger.info(f"SCALPING BUY — {buy_count} tin hieu: {', '.join(filtered_buy)}")
        elif sell_count >= self.min_confirmation and sell_count > buy_count:
            new_signal = "SELL"
            logger.info(f"SCALPING SELL — {sell_count} tin hieu: {', '.join(filtered_sell)}")

        # Scalping: vao lenh ngay, khong can consistency check
        with self._lock:
            self.previous_signals.append(new_signal)
            if len(self.previous_signals) > 5:
                self.previous_signals.pop(0)

            self.last_buy_signals = list(filtered_buy)
            self.last_sell_signals = list(filtered_sell)
            self.last_signal_type = new_signal

            # Vao lenh ngay lap tuc cho scalping
            self.signal = new_signal
            if new_signal != "HOLD":
                self.confirmation_count = self.min_confirmation
            else:
                self.confirmation_count = 0

    def _add_candlestick_patterns(self, df):
        df['hammer'] = ti.HAMMER(
            df['open'].values, df['high'].values,
            df['low'].values, df['close'].values
        )

        df['bullish_engulfing'] = ti.CDLENGULFING(
            df['open'].values, df['high'].values,
            df['low'].values, df['close'].values
        )
        df['bullish_engulfing'] = np.where(df['bullish_engulfing'] > 0, 1, 0)

        df['shooting_star'] = ti.CDLSHOOTINGSTAR(
            df['open'].values, df['high'].values,
            df['low'].values, df['close'].values
        )
        df['shooting_star'] = np.where(df['shooting_star'] < 0, 1, 0)

        df['bearish_engulfing'] = ti.CDLENGULFING(
            df['open'].values, df['high'].values,
            df['low'].values, df['close'].values
        )
        df['bearish_engulfing'] = np.where(df['bearish_engulfing'] < 0, 1, 0)

    def get_signal(self):
        with self._lock:
            return self.signal

    def get_confirmation_count(self):
        with self._lock:
            return self.confirmation_count

    def get_last_analysis(self):
        with self._lock:
            return self.last_analysis
