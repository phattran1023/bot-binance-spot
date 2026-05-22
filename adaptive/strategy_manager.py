"""Adaptive Strategy Manager — quan ly dieu chinh tham so theo regime.

Khac biet chinh so voi version cu:
  - Rule-based regime detection (khong KMeans)
  - Update params IN-PLACE tren strategy hien tai (giu state, confirmation_count...)
  - Khong tao strategy instance moi → khong mat internal state
"""

import pandas as pd
import numpy as np
from datetime import datetime
from utils.logger import logger
from adaptive.market_regime_detector import MarketRegimeDetector
from adaptive.parameter_handler import ParameterHandler
from strategies.strategy_factory import StrategyFactory


class AdaptiveStrategyManager:
    """Quan ly viec dieu chinh tham so theo che do thi truong."""

    def __init__(self, market_data, trade_executor):
        self.market_data = market_data
        self.trade_executor = trade_executor
        self.regime_detector = MarketRegimeDetector(n_regimes=6, window_size=20)
        self.parameter_handler = ParameterHandler()
        self.current_strategy = None
        self.current_strategy_type = None
        self.current_regime = None
        self.current_regime_name = None
        self.current_params = {}
        self.adaptive_enabled = True
        self.confidence_threshold = 0.3
        self.history = []

        self.parameter_handler.load_regime_parameters()

    def initialize(self, default_strategy='enhanced'):
        """Khoi tao chien luoc mac dinh."""
        try:
            default_params = self.parameter_handler.get_current_parameters(default_strategy)
            self.current_strategy = StrategyFactory.create_strategy(
                default_strategy, self.market_data, self.trade_executor, **default_params
            )
            self.current_strategy_type = default_strategy
            self.current_params = default_params
            logger.info(f"Da khoi tao chien luoc {default_strategy} voi tham so mac dinh")
            return True
        except Exception as e:
            logger.error(f"Loi khi khoi tao chien luoc: {e}")
            return False

    def init_regime_detector(self, n_regimes=6, window_size=20):
        """Khoi tao bo phat hien regime (rule-based — luon san sang)."""
        self.regime_detector = MarketRegimeDetector(n_regimes=n_regimes, window_size=window_size)
        logger.info(f"Da khoi tao bo phat hien regime (rule-based, {n_regimes} regime)")
        return True

    def train_regime_detector(self, historical_data):
        """Rule-based khong can train — luon thanh cong."""
        if historical_data is not None and isinstance(historical_data, pd.DataFrame) and len(historical_data) >= 30:
            self.regime_detector.fit(historical_data)
            self.parameter_handler.save_regime_parameters(self.regime_detector.regime_params)
            logger.info("Da nap tham so regime vao parameter_handler")
            return True
        logger.warning("Khong du du lieu lich su de nap tham so regime")
        return False

    def update(self, recent_data):
        """Cap nhat tham so chien luoc dua tren che do thi truong hien tai.

        KHONG thay the strategy instance — chi update params de giu state.
        """
        try:
            if not self.adaptive_enabled:
                return {'updated': False, 'message': 'Che do tham so dong dang tat'}

            if self.current_strategy is None:
                return {'updated': False, 'message': 'Chien luoc chua duoc khoi tao'}

            # Du doan regime
            regime_info = self.regime_detector.predict(recent_data)
            regime_id = regime_info.get('regime')
            regime_name = regime_info.get('regime_name', 'Unknown')
            confidence = regime_info.get('confidence', 0)

            if regime_id is None:
                return {'updated': False, 'message': 'Khong the xac dinh regime'}

            # Kiem tra thay doi regime
            regime_changed = (self.current_regime != regime_id)
            should_update = regime_changed and confidence >= self.confidence_threshold

            if not should_update:
                if not regime_changed:
                    return {'updated': False, 'regime_id': regime_id,
                            'regime_name': regime_name, 'message': 'Regime khong thay doi'}
                return {'updated': False, 'regime_id': regime_id,
                        'regime_name': regime_name,
                        'message': f'Do tin cay ({confidence:.2f}) < nguong ({self.confidence_threshold})'}

            # Lay tham so cho regime moi
            new_params = self.parameter_handler.get_params_for_regime(
                regime_id, self.current_strategy_type
            )

            if not new_params:
                return {'updated': False, 'message': f'Khong co tham so cho regime {regime_id}'}

            # --- UPDATE IN-PLACE: khong tao strategy moi ---
            old_params = self.current_params.copy()

            # Ap dung tham so vao strategy hien tai
            enhanced_params = new_params.get('enhanced', new_params)
            try:
                self.current_strategy._apply_params(
                    {k: v for k, v in enhanced_params.items()
                     if hasattr(self.current_strategy, k)}
                )
                self.current_strategy.on_params_updated()
            except Exception as e:
                logger.error(f"Loi apply params: {e} — thu tao strategy moi")
                self.current_strategy = StrategyFactory.create_strategy(
                    self.current_strategy_type, self.market_data,
                    self.trade_executor, **new_params
                )

            # Cap nhat state
            self.current_params = new_params
            self.current_regime = regime_id
            self.current_regime_name = regime_name

            # Ghi lich su
            self.history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'old_params': old_params,
                'new_params': new_params,
                'regime_id': regime_id,
                'regime_name': regime_name,
                'confidence': confidence,
            })
            if len(self.history) > 100:
                self.history.pop(0)

            logger.important(
                f"Cap nhat tham so cho regime {regime_name} "
                f"(ID={regime_id}, confidence={confidence:.2f})"
            )
            return {
                'updated': True, 'regime_id': regime_id,
                'regime_name': regime_name, 'strategy_type': self.current_strategy_type,
                'parameters': new_params, 'confidence': confidence,
            }

        except Exception as e:
            logger.error(f"Loi update chien luoc: {e}")
            return {'updated': False, 'message': str(e)}

    def get_current_strategy(self):
        return self.current_strategy

    def get_current_regime(self):
        return {
            'regime_id': self.current_regime,
            'regime_name': self.current_regime_name,
            'parameters': self.current_params,
        }

    def get_history(self):
        return self.history

    def set_adaptive_mode(self, enable=True):
        self.adaptive_enabled = enable
        self.parameter_handler.set_adaptive_mode(enable)
        if enable:
            logger.info("Da bat che do chien luoc thich ung (rule-based)")
        else:
            logger.info("Da tat che do chien luoc thich ung")
        return self.adaptive_enabled

    def reset(self, strategy_type='enhanced'):
        """Dat lai ve chien luoc mac dinh."""
        try:
            self.parameter_handler.reset_parameters()
            default_params = self.parameter_handler.get_current_parameters(strategy_type)
            self.current_strategy = StrategyFactory.create_strategy(
                strategy_type, self.market_data, self.trade_executor, **default_params
            )
            self.current_strategy_type = strategy_type
            self.current_params = default_params
            self.current_regime = None
            self.current_regime_name = None
            logger.info(f"Da dat lai chien luoc ve {strategy_type} mac dinh")
            return True
        except Exception as e:
            logger.error(f"Loi reset chien luoc: {e}")
            return False
