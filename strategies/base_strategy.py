from abc import ABC, abstractmethod
from utils.logger import logger

class BaseStrategy(ABC):
    def __init__(self, market_data, trade_executor):
        self.market_data = market_data
        self.trade_executor = trade_executor
        self.name = self.__class__.__name__
        
    @abstractmethod
    def analyze(self, symbol, timeframe):
        """Analyze market data and return signals"""
        pass
        
    @abstractmethod
    def get_signal(self):
        """Return trading signal (BUY, SELL, HOLD)"""
        pass

    def on_params_updated(self):
        """
        Được gọi khi tham số được cập nhật
        Các lớp con cần ghi đè phương thức này để xử lý cập nhật tham số
        """
        pass
