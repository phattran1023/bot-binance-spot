from strategies.moving_average_strategy import MovingAverageStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.enhanced_strategy import EnhancedStrategy
from utils.logger import logger

class StrategyFactory:
    """Factory class for creating strategy instances"""
    
    @staticmethod
    def create_strategy(strategy_name, market_data, trade_executor, **kwargs):
        """
        Create and return a strategy instance
        
        Parameters:
        -----------
        strategy_name : str
            Name of the strategy to create
        market_data : MarketData
            MarketData instance for the strategy
        trade_executor : TradeExecutor
            TradeExecutor instance for the strategy
        **kwargs : dict
            Additional parameters to pass to the strategy
            
        Returns:
        --------
        BaseStrategy
            Strategy instance
        """
        try:
            # Log các tham số được truyền vào để debug
            logger.debug(f"Creating strategy: {strategy_name} with params: {kwargs}")
            
            if strategy_name.lower() == "moving_average":
                # Mặc định nếu không có tham số
                short_window = kwargs.get('short_window', 9)
                long_window = kwargs.get('long_window', 21)
                
                return MovingAverageStrategy(
                    market_data, 
                    trade_executor, 
                    short_window=short_window, 
                    long_window=long_window
                )
            elif strategy_name.lower() == "rsi":
                # Mặc định nếu không có tham số
                period = kwargs.get('period', 14)
                overbought = kwargs.get('overbought', 70)
                oversold = kwargs.get('oversold', 30)
                
                return RSIStrategy(
                    market_data, 
                    trade_executor,
                    period=period,
                    overbought=overbought,
                    oversold=oversold
                )
            elif strategy_name.lower() == "enhanced":
                # Truyền tất cả các tham số được cung cấp
                return EnhancedStrategy(market_data, trade_executor, **kwargs)
            else:
                logger.error(f"Unknown strategy: {strategy_name}")
                # Mặc định sử dụng Enhanced Strategy
                return EnhancedStrategy(market_data, trade_executor)
        except Exception as e:
            logger.error(f"Error creating strategy instance: {e}")
            # Trả về None hoặc ném ngoại lệ tùy vào cách xử lý lỗi mong muốn
            raise