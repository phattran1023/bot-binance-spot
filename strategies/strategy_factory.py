class StrategyFactory:
    """Factory để tạo các chiến lược dựa trên cấu hình"""
    strategies = {}
    
    @classmethod
    def register_strategy(cls, strategy_name, strategy_class):
        """Đăng ký một chiến lược mới"""
        cls.strategies[strategy_name] = strategy_class
    
    @classmethod
    def create_strategy(cls, strategy_name, market_data, trade_executor, **kwargs):
        """Tạo một instance của chiến lược theo tên"""
        if strategy_name not in cls.strategies:
            raise ValueError(f"Strategy {strategy_name} not found")
        
        return cls.strategies[strategy_name](market_data, trade_executor, **kwargs)

# Đăng ký các chiến lược
from strategies.moving_average_strategy import MovingAverageStrategy
from strategies.rsi_strategy import RSIStrategy
from strategies.enhanced_strategy import EnhancedStrategy

StrategyFactory.register_strategy("moving_average", MovingAverageStrategy)
StrategyFactory.register_strategy("rsi", RSIStrategy)
StrategyFactory.register_strategy("enhanced", EnhancedStrategy)  # Đăng ký chiến lược mới