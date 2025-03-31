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
            
            # Luôn sử dụng Enhanced Strategy bất kể đầu vào là gì
            from strategies.enhanced_strategy import EnhancedStrategy
            return EnhancedStrategy(market_data, trade_executor, **kwargs)
            
        except Exception as e:
            logger.error(f"Error creating strategy {strategy_name}: {e}")
            # Fallback strategy
            from strategies.enhanced_strategy import EnhancedStrategy
            return EnhancedStrategy(market_data, trade_executor)

# Chỉ đăng ký Enhanced Strategy
from strategies.enhanced_strategy import EnhancedStrategy
StrategyFactory.register_strategy("enhanced", EnhancedStrategy)