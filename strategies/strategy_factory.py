import logging

logger = logging.getLogger(__name__)

class StrategyFactory:
    """Factory để tạo các chiến lược dựa trên cấu hình"""
    strategies = {}
    
    @classmethod
    def register_strategy(cls, strategy_name, strategy_class):
        """Đăng ký một chiến lược mới"""
        cls.strategies[strategy_name] = strategy_class
    
    @classmethod
    def create_strategy(cls, strategy_name, market_data, trade_executor, **kwargs):
        """Create strategy based on name"""
        try:
            # Normalize strategy name
            strategy_name = strategy_name.lower().strip()
            
            # Log which strategy we're trying to create
            logger.info(f"Creating strategy: {strategy_name}")
            
            if strategy_name == 'moving_average':
                from strategies.moving_average_strategy import MovingAverageStrategy
                return MovingAverageStrategy(market_data, trade_executor, **kwargs)
            elif strategy_name == 'rsi':
                from strategies.rsi_strategy import RSIStrategy
                return RSIStrategy(market_data, trade_executor, **kwargs)
            elif strategy_name == 'enhanced':
                from strategies.enhanced_strategy import EnhancedStrategy
                return EnhancedStrategy(market_data, trade_executor, **kwargs)
            else:
                logger.error(f"Unknown strategy: {strategy_name}")
                # Fall back to Enhanced Strategy as default
                from strategies.enhanced_strategy import EnhancedStrategy
                return EnhancedStrategy(market_data, trade_executor)
        except Exception as e:
            logger.error(f"Error creating strategy {strategy_name}: {e}")
            # Provide a fallback strategy to avoid None
            from strategies.moving_average_strategy import MovingAverageStrategy
            return MovingAverageStrategy(market_data, trade_executor)

# Đăng ký các chiến lược
from strategies.moving_average_strategy import MovingAverageStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.enhanced_strategy import EnhancedStrategy

StrategyFactory.register_strategy("moving_average", MovingAverageStrategy)
StrategyFactory.register_strategy("rsi", RSIStrategy)
StrategyFactory.register_strategy("enhanced", EnhancedStrategy)  # Đăng ký chiến lược mới