"""Market Regime Detector — Rule-based (khong dung KMeans/ML)

Phat hien che do thi truong dua tren:
  - EMA slope → xu huong (tang / giam / sideway)
  - ATR/price → bien dong (cao / thap)
  - Volume ratio → xac nhan

6 regime duoc phan loai ro rang, moi regime co bo tham so scalping tuong ung.
"""

import numpy as np
import pandas as pd
from utils.logger import logger


class MarketRegimeDetector:
    """Phat hien che do thi truong bang rule-based — deterministic, khong can train."""

    def __init__(self, n_regimes=6, window_size=20):
        self.n_regimes = n_regimes
        self.window_size = window_size
        self.current_regime = None
        self.trained = True  # Rule-based: luon san sang

        # Ten va tham so cho 6 regime
        self.regime_names = {
            0: "Tang gia - Bien dong thap",
            1: "Tang gia - Bien dong cao",
            2: "Giam gia - Bien dong thap",
            3: "Giam gia - Bien dong cao",
            4: "Sideway - Bien dong thap",
            5: "Sideway - Bien dong cao",
        }

        self.regime_params = {
            0: self._make_params(ma_short=5, ma_long=13, ma_trend=50,
                                  rsi_period=14, rsi_overbought=65, rsi_oversold=35,
                                  min_confirmation=1, min_volatility=0.01,
                                  stop_loss=0.005, take_profit=0.015, trailing_offset=0.003),
            1: self._make_params(ma_short=7, ma_long=18, ma_trend=50,
                                  rsi_period=14, rsi_overbought=70, rsi_oversold=30,
                                  min_confirmation=2, min_volatility=0.05,
                                  stop_loss=0.008, take_profit=0.02, trailing_offset=0.005),
            2: self._make_params(ma_short=7, ma_long=15, ma_trend=50,
                                  rsi_period=14, rsi_overbought=65, rsi_oversold=35,
                                  min_confirmation=2, min_volatility=0.01,
                                  stop_loss=0.005, take_profit=0.015, trailing_offset=0.003),
            3: self._make_params(ma_short=8, ma_long=20, ma_trend=50,
                                  rsi_period=14, rsi_overbought=75, rsi_oversold=25,
                                  min_confirmation=3, min_volatility=0.05,
                                  stop_loss=0.008, take_profit=0.02, trailing_offset=0.006),
            4: self._make_params(ma_short=5, ma_long=12, ma_trend=50,
                                  rsi_period=14, rsi_overbought=60, rsi_oversold=40,
                                  min_confirmation=2, min_volatility=0.01,
                                  stop_loss=0.003, take_profit=0.008, trailing_offset=0.002),
            5: self._make_params(ma_short=9, ma_long=21, ma_trend=50,
                                  rsi_period=14, rsi_overbought=75, rsi_oversold=25,
                                  min_confirmation=3, min_volatility=0.1,
                                  stop_loss=0.01, take_profit=0.025, trailing_offset=0.007),
        }

    @staticmethod
    def _make_params(ma_short, ma_long, ma_trend, rsi_period, rsi_overbought,
                     rsi_oversold, min_confirmation, min_volatility,
                     stop_loss, take_profit, trailing_offset):
        """Tao bo tham so day du cho mot regime."""
        return {
            'enhanced': {
                'ma_short': ma_short, 'ma_long': ma_long, 'ma_trend': ma_trend,
                'rsi_period': rsi_period, 'rsi_overbought': rsi_overbought,
                'rsi_oversold': rsi_oversold, 'macd_fast': 12, 'macd_slow': 26,
                'macd_signal': 9, 'bb_period': 20, 'bb_std': 2.0,
                'min_confirmation': min_confirmation, 'min_volatility': min_volatility,
            },
            'moving_average': {'short_window': ma_short, 'long_window': ma_long},
            'rsi': {'period': rsi_period, 'overbought': rsi_overbought, 'oversold': rsi_oversold},
            'risk': {
                'stop_loss_percent': stop_loss, 'take_profit_percent': take_profit,
                'trailing_stop_offset': trailing_offset,
            },
        }

    # ===========================
    # API tuong thich voi cu
    # ===========================

    def fit(self, historical_data):
        """Khong can train — luon tra ve True."""
        if historical_data is None or not isinstance(historical_data, pd.DataFrame):
            logger.warning("MarketRegimeDetector.fit: du lieu khong hop le — bo qua")
        self.trained = True
        return True

    def predict(self, recent_data):
        """Du doan regime hien tai tu du lieu gan day.

        Returns:
            dict: regime, regime_name, confidence, parameters, description
        """
        try:
            if recent_data is None or not isinstance(recent_data, pd.DataFrame) or len(recent_data) < 5:
                return self._fallback_result()

            # Trich xuat dac trung
            trend_dir, trend_strength = self._detect_trend(recent_data)
            vol_pct, vol_level = self._detect_volatility(recent_data)
            volume_ok = self._detect_volume(recent_data)

            # Phan loai regime
            regime_id = self._classify(trend_dir, vol_level)

            # Confidence: ket hop trend strength + vol confidence
            confidence = round((trend_strength + vol_level) / 2, 2)
            if not volume_ok:
                confidence = min(confidence, 0.5)  # Volume thap → giam tin cay

            self.current_regime = regime_id

            return {
                'regime': regime_id,
                'regime_name': self.regime_names.get(regime_id, f"Regime {regime_id}"),
                'confidence': confidence,
                'parameters': self.regime_params.get(regime_id, {}),
                'description': self._get_regime_description(regime_id),
            }

        except Exception as e:
            logger.error(f"Loi predict regime: {e}")
            return self._fallback_result()

    def _fallback_result(self):
        return {
            'regime': 0, 'regime_name': 'Tang gia - Bien dong thap',
            'confidence': 0.3, 'parameters': self.regime_params.get(0, {}),
            'description': 'Mac dinh (khong du du lieu)',
        }

    # ===========================
    # Feature detection
    # ===========================

    def _detect_trend(self, data):
        """Tinh huong va suc manh xu huong tu EMA slope.

        Returns:
            (direction, strength): direction: 1=up, -1=down, 0=sideway
                                   strength: 0.0-1.0
        """
        closes = data['close'].values.astype(float)
        period = min(20, len(closes) // 2)
        if period < 2:
            return 0, 0.3

        ema = self._calc_ema(closes, period)
        if len(ema) < 3:
            return 0, 0.3

        # Slope = % thay doi EMA trong 3 nen gan nhat
        slope = (ema[-1] - ema[-4]) / ema[-4] * 100 if len(ema) >= 4 else 0

        # Nguong cho scalping 1m
        if slope > 0.05:
            direction = 1
        elif slope < -0.05:
            direction = -1
        else:
            direction = 0

        # Strength: normalize slope → 0..1
        strength = min(abs(slope) / 0.15, 1.0)
        strength = round(strength, 2)

        return direction, strength

    def _detect_volatility(self, data):
        """Tinh ATR/price de do bien dong.

        Returns:
            (atr_pct, level): atr_pct: % ATR so voi gia
                              level: 0.0-1.0 (cao = bien dong manh)
        """
        if len(data) < 14:
            return 0.3, 0.5

        high = data['high'].values.astype(float)
        low = data['low'].values.astype(float)
        close = data['close'].values.astype(float)

        atr = self._calc_atr(high, low, close, min(14, len(data) - 1))
        current_price = close[-1]

        atr_pct = (atr / current_price) * 100 if current_price > 0 else 0.5
        atr_pct = round(atr_pct, 3)

        # Nguong cho scalping: SL=0.5%, TP=1.5%
        # ATR < 0.3%: thap, 0.3-0.8%: trung binh, > 0.8%: cao
        if atr_pct < 0.3:
            vol_level = min(atr_pct / 0.3, 1.0)
        elif atr_pct < 0.8:
            vol_level = 0.5 + (atr_pct - 0.3) / 1.0
        else:
            vol_level = min(0.7 + atr_pct / 2.0, 1.0)

        vol_level = round(vol_level, 2)
        return atr_pct, vol_level

    def _detect_volume(self, data):
        """Kiem tra volume co du lon khong."""
        if len(data) < 10 or 'volume' not in data.columns:
            return True
        volumes = data['volume'].values.astype(float)[-10:]
        avg_vol = np.mean(volumes)
        if avg_vol <= 0:
            return True
        latest_vol = volumes[-1]
        return latest_vol >= avg_vol * 0.5  # Khong qua thap so voi trung binh

    def _classify(self, trend_dir, vol_level):
        """Phan loai 1 trong 6 regime tu trend + volatility.

        regime_id:
          0: uptrend + low vol
          1: uptrend + high vol
          2: downtrend + low vol
          3: downtrend + high vol
          4: sideways + low vol
          5: sideways + high vol
        """
        is_high_vol = vol_level >= 0.5

        if trend_dir == 1:
            return 1 if is_high_vol else 0
        elif trend_dir == -1:
            return 3 if is_high_vol else 2
        else:
            return 5 if is_high_vol else 4

    # ===========================
    # Indicator helpers
    # ===========================

    @staticmethod
    def _calc_ema(data, period):
        """Tinh EMA bang numpy."""
        if len(data) < period:
            return data
        alpha = 2.0 / (period + 1)
        ema = np.zeros_like(data)
        ema[0] = data[0]
        for i in range(1, len(data)):
            ema[i] = alpha * data[i] + (1 - alpha) * ema[i - 1]
        return ema

    @staticmethod
    def _calc_atr(high, low, close, period=14):
        """Tinh ATR (Average True Range)."""
        if len(close) < 2:
            return 0
        prev_close = np.roll(close, 1)
        prev_close[0] = close[0]
        tr = np.maximum(high - low, np.abs(high - prev_close))
        tr = np.maximum(tr, np.abs(low - prev_close))
        if len(tr) < period:
            return float(np.mean(tr))
        alpha = 1.0 / period
        atr = np.mean(tr[:period])
        for i in range(period, len(tr)):
            atr = alpha * tr[i] + (1 - alpha) * atr
        return float(atr)

    # ===========================
    # Backward compat
    # ===========================

    def get_optimal_parameters(self, regime_id=None):
        """Lay tham so toi uu cho mot regime."""
        if regime_id is None:
            regime_id = self.current_regime
        return self.regime_params.get(regime_id, self.regime_params.get(0, {}))

    def _get_regime_description(self, regime_id):
        """Mo ta chi tiet regime."""
        name = self.regime_names.get(regime_id, f"Regime {regime_id}")
        params = self.regime_params.get(regime_id, {}).get('enhanced', {})
        risk = self.regime_params.get(regime_id, {}).get('risk', {})

        desc = f"Che do: {name}\n"
        desc += f"MA: {params.get('ma_short', '?')}/{params.get('ma_long', '?')}/{params.get('ma_trend', '?')}\n"
        desc += f"RSI: {params.get('rsi_period', '?')} [{params.get('rsi_oversold', '?')}-{params.get('rsi_overbought', '?')}]\n"
        desc += f"SL: {risk.get('stop_loss_percent', 0)*100:.1f}% | TP: {risk.get('take_profit_percent', 0)*100:.1f}%\n"
        desc += f"Xac nhan: {params.get('min_confirmation', '?')} | Vol min: {params.get('min_volatility', '?')}%"
        return desc
