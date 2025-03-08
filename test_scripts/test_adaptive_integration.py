# Import our test utility first
from test_utils import setup_test_environment
setup_test_environment()

# Now we can safely import modules from the main project
from adaptive.adaptive_integration import AdaptiveIntegration
import pandas as pd
import numpy as np
from datetime import datetime

# Mock classes for testing
class MockMarketData:
    def get_historical_klines(self, symbol, interval, start_str):
        # Return mock historical data
        return create_mock_klines()

class MockTradeExecutor:
    def place_market_buy(self, symbol, quantity):
        return {'orderId': 12345}
    
    def place_market_sell(self, symbol, quantity):
        return {'orderId': 12346}

class MockBotController:
    def __init__(self):
        self.market_controller = type('obj', (object,), {
            'market_data_obj': MockMarketData()
        })
        self.trade_controller = type('obj', (object,), {
            'trade_executor': MockTradeExecutor()
        })
        self.settings_controller = type('obj', (object,), {
            'get_trading_params': lambda: {'symbol': 'BTCUSDT'}
        })

def create_mock_klines():
    """Create mock kline data for testing"""
    klines = []
    base_price = 25000.0
    
    for i in range(200):
        open_price = base_price + np.random.normal(0, 100)
        close_price = open_price + np.random.normal(0, 150)
        high_price = max(open_price, close_price) + abs(np.random.normal(0, 50))
        low_price = min(open_price, close_price) - abs(np.random.normal(0, 50))
        volume = np.random.uniform(10, 100)
        
        # Format similar to Binance kline data
        kline = [
            int(datetime.now().timestamp() * 1000) - (i * 3600000),  # Open time
            f"{open_price:.2f}",  # Open
            f"{high_price:.2f}",  # High
            f"{low_price:.2f}",   # Low
            f"{close_price:.2f}", # Close
            f"{volume:.2f}",      # Volume
            int(datetime.now().timestamp() * 1000) - (i * 3600000) + 3599000,  # Close time
            "0",                  # Quote asset volume
            0,                    # Number of trades
            "0",                  # Taker buy base asset volume
            "0",                  # Taker buy quote asset volume
            "0"                   # Ignore
        ]
        klines.append(kline)
    
    return klines

def test_adaptive_integration():
    """Test AdaptiveIntegration functionality"""
    # Initialize with mock controller
    controller = MockBotController()
    integration = AdaptiveIntegration(controller)
    
    # Test initialization
    result = integration.initialize()
    print("Initialization result:", result)
    
    # Test enabling/disabling
    print("Enabled:", integration.set_enabled(True))
    print("Disabled:", integration.set_enabled(False))
    print("Enabled again:", integration.set_enabled(True))
    
    # Test manual detection
    detection_result = integration.manual_detect_regime()
    print("\nManual detection result:", detection_result)
    
    # Test getting current regime
    current_regime = integration.get_current_regime()
    print("\nCurrent regime:", current_regime)
    
    print("\nTest completed successfully!")

if __name__ == "__main__":
    test_adaptive_integration()
