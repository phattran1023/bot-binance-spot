"""Core Controller Package

Chua cac thanh phan core duoc tach ra tu BotController:
  - BotState: Quan ly trang thai bot
  - TradingEngine: Engine phan tich va thuc thi giao dich
  - ConfigManager: Quan ly tham so cau hinh
  - DailyLossTracker: Theo doi rui ro hang ngay
"""

from core_controller.bot_state import BotState
from core_controller.trading_engine import TradingEngine
from core_controller.config_manager import ConfigManager
from core_controller.daily_tracker import DailyLossTracker

__all__ = ['BotState', 'TradingEngine', 'ConfigManager', 'DailyLossTracker']
