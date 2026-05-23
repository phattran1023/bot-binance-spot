# File này giữ lại để tương thích ngược, chỉ import từ package mới

from gui.settings.settings_tab import SettingsTab
from gui.settings.api_settings import APISettingsWidget
from gui.settings.trading_params import TradingParamsWidget
from gui.settings.strategy_settings import StrategySettingsWidget
from gui.settings.risk_settings import RiskSettingsWidget
from gui.settings.futures_settings import FuturesSettingsWidget
from gui.settings.connection_test import ConnectionTestThread

# Re-export các lớp để các module khác vẫn có thể import từ gui.settings_tab
__all__ = [
    'SettingsTab',
    'APISettingsWidget',
    'TradingParamsWidget',
    'StrategySettingsWidget',
    'RiskSettingsWidget',
    'FuturesSettingsWidget',
    'ConnectionTestThread'
]