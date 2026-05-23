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
            
            if strategy_name.lower() == "enhanced":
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