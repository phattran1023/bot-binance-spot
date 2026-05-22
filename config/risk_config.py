"""Risk Configuration — stop-loss, take-profit, drawdown, liquidity"""

from config.base_config import BaseConfig


class RiskConfig(BaseConfig):
    # Risk Management - Scalping optimization: SL/TP hẹp, giao dịch nhiều
    RISK_PERCENT_PER_TRADE = 1.0
    STOP_LOSS_PERCENT = 0.005      # Stop loss 0.5% (từ 2%) - cắt lỗ nhanh
    TAKE_PROFIT_PERCENT = 0.015    # Take profit 1.5% (từ 4%) - chốt lời nhanh
    USE_TRAILING_STOP = True
    TRAILING_STOP_OFFSET = 0.003   # Trailing 0.3% (từ 1%)

    # Drawdown Protection
    MAX_ACCOUNT_DRAWDOWN = 10.0
    ENABLE_DRAWDOWN_PROTECTION = True
    DRAWDOWN_CALCULATION_DAYS = 30
    DRAWDOWN_RESET_ON_DEPOSIT = True

    # Scalping Risk Management
    MAX_DAILY_LOSS_PERCENT = 5.0       # Dung neu lo 5% trong ngay
    MAX_CONSECUTIVE_LOSSES = 3         # Dung neu thua 3 lenh lien tiep
    PAUSE_AFTER_MAX_LOSS_MINUTES = 30  # Tam dung 30 phut

    # Liquidity settings
    MIN_LIQUIDITY_SCORE = 40
    CHECK_LIQUIDITY = True
    LIQUIDITY_CHECK_INTERVAL = 2
