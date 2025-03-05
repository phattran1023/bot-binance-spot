from backtest.backtester import Backtester
from strategies.strategy_factory import StrategyFactory
from data.market_data import MarketData
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime, timedelta

class BacktestRunner:
    """Lớp chạy backtest cho chiến lược"""
    
    def __init__(self, client):
        self.client = client
        self.market_data = MarketData(client)
    
    def run_test(self, strategy_name, symbol, timeframe, start_date, end_date, params=None):
        """Chạy backtest cho một chiến lược"""
        # Nhận instance của chiến lược từ factory
        strategy_class = StrategyFactory.strategies.get(strategy_name)
        if not strategy_class:
            raise ValueError(f"Strategy {strategy_name} not found")
        
        # Tạo backtester
        backtester = Backtester(strategy_class, params, symbol, start_date, end_date)
        
        # Tải dữ liệu lịch sử
        data = self._load_historical_data(symbol, timeframe, start_date, end_date)
        
        if data is None or data.empty:
            raise ValueError("No historical data available for backtest")
            
        # Gán dữ liệu cho backtester
        backtester.set_data(data)
        
        # Chạy backtest
        results = backtester.run()
        
        # Hiển thị kết quả
        self._display_results(results)
        
        return results
    
    def _load_historical_data(self, symbol, timeframe, start_date, end_date):
        """Tải dữ liệu lịch sử cho backtest"""
        try:
            # Chuyển đổi ngày sang timestamps
            start_ts = int(datetime.strptime(start_date, "%Y-%m-%d").timestamp() * 1000)
            end_ts = int(datetime.strptime(end_date, "%Y-%m-%d").timestamp() * 1000)
            
            # Tải klines từ API
            klines = self.client.get_historical_klines(symbol, timeframe, start_str=start_ts, end_str=end_ts)
            
            if not klines:
                return None
            
            # Chuyển đổi sang DataFrame
            df = pd.DataFrame(klines, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignored'
            ])
            
            # Chuyển đổi kiểu dữ liệu
            numeric_columns = ['open', 'high', 'low', 'close', 'volume', 'quote_volume']
            df[numeric_columns] = df[numeric_columns].apply(pd.to_numeric)
            
            # Chuyển đổi timestamp
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
            
        except Exception as e:
            print(f"Error loading historical data: {e}")
            return None
    
    def _display_results(self, results):
        """Hiển thị kết quả backtest"""
        metrics = results.get('metrics', {})
        print("\n==== BACKTEST RESULTS ====")
        print(f"Total PnL: ${metrics.get('total_pnl', 0):.2f}")
        print(f"Win Rate: {metrics.get('win_rate', 0) * 100:.1f}%")
        print(f"Profit Factor: {metrics.get('profit_factor', 0):.2f}")
        print(f"Max Drawdown: {metrics.get('max_drawdown', 0):.2f}%")
        print(f"Total Trades: {metrics.get('total_trades', 0)}")
        
        # Hiển thị đường cong vốn
        if 'equity_curve' in results:
            plt.figure(figsize=(10, 6))
            plt.plot(results['equity_curve'])
            plt.title('Equity Curve')
            plt.ylabel('Balance')
            plt.grid(True)
            plt.show()
