"""AdaptiveIntegration — tich hop chuc nang thich ung vao bot trading.

Khac biet so voi version cu:
  - Rule-based detection (khong KMeans, khong train ML)
  - Strategy params duoc update IN-PLACE (khong thay instance)
  - Du lieu detect regime lay tu market_data cua bot (khong fetch rieng)
"""

import time
import threading
from datetime import datetime, timedelta
from utils.logger import logger
from adaptive.strategy_manager import AdaptiveStrategyManager
from config.settings import Config


class AdaptiveIntegration:
    """Tich hop chuc nang thich ung vao bot trading."""

    def __init__(self, bot_controller):
        self.bot_controller = bot_controller
        self.market_data = bot_controller.market_controller.market_data_obj
        self.trade_executor = bot_controller.trade_controller.trade_executor
        self.adaptive_manager = AdaptiveStrategyManager(self.market_data, self.trade_executor)

        self.last_update_time = datetime.now()
        self.update_interval = timedelta(
            minutes=Config.ADAPTIVE_UPDATE_INTERVAL if hasattr(Config, 'ADAPTIVE_UPDATE_INTERVAL') else 15
        )
        self.enabled = Config.ADAPTIVE_PARAMETERS_ENABLED if hasattr(Config, 'ADAPTIVE_PARAMETERS_ENABLED') else False
        self.initialized = False
        self.training_in_progress = False
        self.market_conditions = []
        self._lock = threading.Lock()

    def initialize(self):
        """Khoi tao quan ly chien luoc thich ung."""
        if self.initialized:
            return True

        try:
            if not self.adaptive_manager.initialize('enhanced'):
                logger.error("Khong the khoi tao chien luoc mac dinh")
                return False

            # Rule-based: nap tham so regime tu du lieu gan day
            try:
                symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
                recent_data = self._get_recent_market_data(symbol)
                if recent_data is not None and len(recent_data) >= 20:
                    self.adaptive_manager.train_regime_detector(recent_data)
                    self.adaptive_manager.update(recent_data)
                    logger.info("Da nap tham so regime ban dau")
            except Exception as e:
                logger.warning(f"Chua the nap regime ban dau: {e}")

            self.initialized = True
            logger.info(f"Da khoi tao tich hop thich ung (Che do: {'BAT' if self.enabled else 'TAT'})")
            return True

        except Exception as e:
            logger.error(f"Loi khi khoi tao tich hop thich ung: {e}")
            return False

    def _get_recent_market_data(self, symbol):
        """Lay du lieu gia gan day de detect regime."""
        try:
            klines = self.market_data.get_historical_klines(symbol, '1h', '100 candles')
            if not klines or len(klines) < 10:
                return None

            import pandas as pd
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignored'
            ])
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
            return df
        except Exception as e:
            logger.error(f"Loi lay du lieu thi truong: {e}")
            return None

    # ===========================
    # Training (don gian hoa)
    # ===========================

    def _train_regime_detector_async(self):
        """Rule-based khong can train — chi nap tham so regime."""
        with self._lock:
            if self.training_in_progress:
                return False
            self.training_in_progress = True

        try:
            symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            data = self._get_recent_market_data(symbol)
            if data is not None and len(data) >= 20:
                self.adaptive_manager.train_regime_detector(data)
            with self._lock:
                self.training_in_progress = False
            return True
        except Exception as e:
            logger.error(f"Loi nap tham so regime: {e}")
            with self._lock:
                self.training_in_progress = False
            return False

    # ===========================
    # Update check (goi dinh ky)
    # ===========================

    def update_check(self):
        """Kiem tra va cap nhat regime neu den chu ky."""
        with self._lock:
            if not self.enabled or not self.initialized:
                return False

        current_time = datetime.now()
        if current_time - self.last_update_time < self.update_interval:
            return False

        symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
        recent_data = self._get_recent_market_data(symbol)

        if recent_data is None or len(recent_data) < 20:
            logger.warning("Khong du du lieu de cap nhat regime")
            return False

        update_result = self.adaptive_manager.update(recent_data)
        self.last_update_time = current_time

        if update_result.get('updated', False):
            self._record_regime_change(update_result)
            logger.important(
                f"Da cap nhat regime: {update_result.get('regime_name')}"
            )
            return True
        else:
            logger.debug(f"Regime khong thay doi: {update_result.get('message', '')}")
            return False

    def _record_regime_change(self, update_result):
        """Ghi nhan thay doi regime."""
        with self._lock:
            self.market_conditions.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'regime_name': update_result.get('regime_name', 'Unknown'),
                'regime_id': update_result.get('regime_id'),
                'confidence': update_result.get('confidence', 0),
            })
            if len(self.market_conditions) > 50:
                self.market_conditions.pop(0)

    # ===========================
    # Manual detect
    # ===========================

    def manual_detect_regime(self, force_update=False):
        """Phat hien regime thu cong."""
        try:
            if not self.initialized:
                success = self.initialize()
                if not success:
                    return {'success': False, 'message': 'Khong the khoi tao'}

            symbol = self.bot_controller.settings_controller.get_trading_params().get('symbol', 'BTCUSDT')
            recent_data = self._get_recent_market_data(symbol)

            if recent_data is None or len(recent_data) < 10:
                return {'success': False, 'message': 'Khong du du lieu thi truong'}

            update_result = self.adaptive_manager.update(recent_data)
            self.last_update_time = datetime.now()

            if update_result.get('updated', False):
                self._record_regime_change(update_result)

            regime_name = update_result.get('regime_name', 'Unknown')
            confidence = update_result.get('confidence', 0)

            return {
                'success': True,
                'regime_name': regime_name,
                'regime_id': update_result.get('regime_id'),
                'confidence': confidence,
                'message': f'Regime hien tai: {regime_name} (confidence: {confidence:.0%})',
            }
        except Exception as e:
            logger.error(f"Loi phat hien regime thu cong: {e}")
            return {'success': False, 'message': str(e)}

    # ===========================
    # Helpers & getters
    # ===========================

    def get_market_conditions(self):
        with self._lock:
            return list(self.market_conditions)

    def set_enabled(self, enabled=True):
        with self._lock:
            prev = self.enabled
            self.enabled = enabled
        if self.initialized:
            self.adaptive_manager.set_adaptive_mode(enabled)
        if enabled != prev:
            logger.info(f"Adaptive: {'BAT' if enabled else 'TAT'}")
        return self.enabled

    def get_current_regime(self):
        if not self.initialized:
            return {'regime_id': None, 'regime_name': 'Chua khoi tao', 'parameters': {}}
        return self.adaptive_manager.get_current_regime()

    def get_regime_change_history(self):
        if not self.initialized:
            return []
        return self.adaptive_manager.get_history()

    def set_update_interval(self, minutes):
        self.update_interval = timedelta(minutes=minutes)
        logger.info(f"Adaptive update interval: {minutes} phut")
        return True

    def get_all_regimes(self):
        """Lay thong tin ve tat ca cac regime."""
        detector = self.adaptive_manager.regime_detector
        regimes = []
        for regime_id, params in detector.regime_params.items():
            name = detector.regime_names.get(regime_id, f"Regime {regime_id}")
            desc = detector._get_regime_description(regime_id)
            regimes.append({
                'regime_id': regime_id,
                'regime_name': name,
                'description': desc,
                'parameters': params,
            })
        return regimes
