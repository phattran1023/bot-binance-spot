"""ParameterHandler — quan ly tham so cho cac regime thi truong.

KHONG blending tham so nua — tra ve truc tiep tham so regime.
"""

import json
import os
from datetime import datetime
from utils.logger import logger
from config.settings import Config


class ParameterHandler:
    """Xu ly va quan ly tham so cho cac che do thi truong."""

    def __init__(self, config_dir="config"):
        self.config_dir = config_dir
        self.regime_params = {}
        self.default_params = {}
        self.current_regime = None
        self.current_params = {}
        self.enable_adaptive = True
        self.param_history = []
        self.load_default_parameters()

    def load_default_parameters(self):
        """Tai tham so mac dinh tu Config."""
        try:
            self.default_params['moving_average'] = {
                'short_window': Config.SHORT_MA_PERIOD,
                'long_window': Config.LONG_MA_PERIOD,
            }
            self.default_params['rsi'] = {
                'period': Config.RSI_PERIOD,
                'overbought': Config.RSI_OVERBOUGHT,
                'oversold': Config.RSI_OVERSOLD,
            }
            self.default_params['enhanced'] = {
                'ma_short': Config.ENHANCED_MA_SHORT,
                'ma_long': Config.ENHANCED_MA_LONG,
                'ma_trend': Config.ENHANCED_MA_TREND,
                'rsi_period': Config.ENHANCED_RSI_PERIOD,
                'rsi_overbought': Config.ENHANCED_RSI_OVERBOUGHT,
                'rsi_oversold': Config.ENHANCED_RSI_OVERSOLD,
                'macd_fast': Config.ENHANCED_MACD_FAST,
                'macd_slow': Config.ENHANCED_MACD_SLOW,
                'macd_signal': Config.ENHANCED_MACD_SIGNAL,
                'bb_period': Config.ENHANCED_BB_PERIOD,
                'bb_std': Config.ENHANCED_BB_STD,
                'min_confirmation': Config.ENHANCED_MIN_CONFIRMATION,
                'min_volatility': Config.ENHANCED_MIN_VOLATILITY,
            }
            self.default_params['risk'] = {
                'stop_loss_percent': Config.STOP_LOSS_PERCENT,
                'take_profit_percent': Config.TAKE_PROFIT_PERCENT,
                'trailing_stop_offset': getattr(Config, 'TRAILING_STOP_OFFSET', 0.003),
            }
            self.current_params = self.default_params.copy()
            logger.info("Da tai tham so mac dinh")
            return True
        except Exception as e:
            logger.error(f"Loi tai tham so mac dinh: {e}")
            return False

    def save_regime_parameters(self, regime_params):
        """Luu tham so regime vao file JSON."""
        try:
            self.regime_params = regime_params
            os.makedirs(self.config_dir, exist_ok=True)
            file_path = os.path.join(self.config_dir, 'regime_params.json')
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(regime_params, f, indent=4, ensure_ascii=False)
            logger.info(f"Da luu tham so regime vao {file_path}")
            return True
        except Exception as e:
            logger.error(f"Loi luu tham so regime: {e}")
            return False

    def load_regime_parameters(self):
        """Tai tham so regime tu file JSON."""
        try:
            file_path = os.path.join(self.config_dir, 'regime_params.json')
            if not os.path.exists(file_path):
                logger.warning("File regime_params.json khong ton tai — se dung mac dinh")
                return False
            with open(file_path, 'r', encoding='utf-8') as f:
                self.regime_params = json.load(f)
            logger.info(f"Da tai tham so regime tu {file_path}")
            return True
        except Exception as e:
            logger.error(f"Loi tai tham so regime: {e}")
            return False

    def get_params_for_regime(self, regime_id, strategy_type='enhanced'):
        """Lay tham so cho mot regime va strategy type.

        Tra ve truc tiep tham so regime (KHONG blending).
        Neu khong co regime params → fallback ve default.
        """
        if not self.enable_adaptive:
            return self.default_params.get(strategy_type, {})

        regime_key = str(regime_id) if isinstance(regime_id, int) else regime_id

        # Uu tien regime_params tu file JSON
        if regime_key in self.regime_params:
            regime_data = self.regime_params[regime_key]
            if isinstance(regime_data, dict):
                # Neu la dict long nhau (cu) → lay strategy_type
                if strategy_type in regime_data:
                    return regime_data[strategy_type]
                # Neu la enhanced params truc tiep
                if 'ma_short' in regime_data:
                    return regime_data
            return regime_data

        # Fallback: dung default
        logger.debug(f"Khong co tham so regime {regime_id}, dung default")
        return self.default_params.get(strategy_type, {})

    def update_current_parameters(self, regime_id, strategy_type, confidence=0.0):
        """Cap nhat tham so hien tai (giu API tuong thich cu).

        KHONG blending — tra ve truc tiep tham so regime.
        """
        params = self.get_params_for_regime(regime_id, strategy_type)

        if params:
            self.current_params[strategy_type] = params
            self.current_regime = regime_id

            self.param_history.append({
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'regime_id': regime_id, 'strategy_type': strategy_type,
                'confidence': confidence, 'params': params.copy(),
            })
            if len(self.param_history) > 100:
                self.param_history.pop(0)

        return params

    def get_current_parameters(self, strategy_type):
        if strategy_type not in self.current_params:
            return self.default_params.get(strategy_type, {})
        return self.current_params[strategy_type]

    def get_parameter_history(self):
        return self.param_history

    def set_adaptive_mode(self, enable=True):
        self.enable_adaptive = enable
        if not enable:
            self.current_params = self.default_params.copy()
        return self.enable_adaptive

    def reset_parameters(self):
        self.current_params = self.default_params.copy()
        logger.info("Da dat lai tham so ve mac dinh")
        return True
