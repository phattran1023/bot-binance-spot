"""Adaptive Configuration — regime detection, multi-timeframe analysis"""

from config.base_config import BaseConfig


class AdaptiveConfig(BaseConfig):
    # Adaptive Parameters
    ADAPTIVE_PARAMETERS_ENABLED = False
    ADAPTIVE_UPDATE_INTERVAL = 30
    ADAPTIVE_CONFIDENCE_THRESHOLD = 0.6
    ADAPTIVE_REGIMES_COUNT = 3

    # Multi-timeframe Configuration
    MULTI_TIMEFRAME_ENABLED = True
    MULTI_TIMEFRAME_FRAMES = ["15m", "1h", "4h", "1d"]
    MULTI_TIMEFRAME_WEIGHTS = {
        "15m": 1,
        "1h": 1.5,
        "4h": 2,
        "1d": 3,
    }
    MULTI_TIMEFRAME_CONSENSUS_THRESHOLD = 0.65
    MULTI_TIMEFRAME_CONFLICT_TOLERANCE = 0.30
