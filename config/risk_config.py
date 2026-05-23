"""Risk Configuration — stop-loss, take-profit, drawdown, liquidity"""

from config.base_config import BaseConfig


class RiskConfig(BaseConfig):
    # Risk Management - Scalping optimization: SL/TP hẹp, giao dịch nhiều
    RISK_PERCENT_PER_TRADE = 1.0
    STOP_LOSS_PERCENT = 0.025      # Stop loss 2.5% - cắt lỗ
    TAKE_PROFIT_PERCENT = 0.05     # Take profit 5% - chốt lời
    USE_TRAILING_STOP = True
    TRAILING_STOP_OFFSET = 0.003   # Trailing 0.3% (từ 1%)

    # Break-even Stop — dời SL về entry khi giá đi đúng hướng
    BREAKEVEN_ACTIVATION_PCT = 0.015   # Kích hoạt khi lời 1.5%
    BREAKEVEN_OFFSET_PCT = 0.0005      # SL lệch 0.05% so với entry (phí + buffer)

    # Partial Take Profit — chốt 1 phần, để phần còn lại chạy trend
    PARTIAL_TP_ENABLED = True
    PARTIAL_TP_PERCENT = 0.025         # TP1: 2.5% — chốt 50%
    PARTIAL_TP_RATIO = 0.5             # Tỉ lệ chốt (50%)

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
