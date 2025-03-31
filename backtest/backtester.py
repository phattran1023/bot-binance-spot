import pandas as pd
import numpy as np
from datetime import datetime
import matplotlib.pyplot as plt
import os
from utils.logger import logger
from trading.fee_calculator import FeeCalculator
import logging

class Backtester:
    def __init__(self, strategy_class, params, symbol, start_date, end_date):
        self.strategy_class = strategy_class
        self.params = params or {}
        self.symbol = symbol
        self.start_date = start_date
        self.end_date = end_date
        self.data = None
        self.results = {
            'trades': [],
            'equity_curve': [],
            'metrics': {}
        }
        
    def set_data(self, data):
        """Thiết lập dữ liệu cho backtest"""
        self.data = data
    
    def run(self, progress_callback=None):
        """Chạy backtest cho chiến lược"""
        if self.data is None or self.data.empty:
            raise ValueError("No data provided for backtesting")
            
        # Tạo một instance giả của các dependency cho chiến lược
        mock_market_data = MockMarketData(self.data)
        mock_trade_executor = MockTradeExecutor()
        
        # Tạm thời giảm cấp độ logger trong quá trình backtest
        original_level = logger.level
        logger.setLevel(logging.WARNING)  # Chỉ hiển thị warning và error trong backtest
        
        # Tạo instance của chiến lược với mock objects
        try:
            strategy = self.strategy_class(mock_market_data, mock_trade_executor, **self.params)
        except Exception as e:
            logger.error(f"Error creating strategy instance: {e}")
            self.results['error'] = f"Error creating strategy: {str(e)}"
            return self.results
        
        # Khởi tạo biến theo dõi
        balance = 1000  # Giả định vốn ban đầu 1000 USD
        equity_curve = [balance]
        position = None
        trades = []
        last_progress_report = 0
        
        # Kiểm tra xem có đủ dữ liệu cho phân tích không
        if len(self.data) < self.period_buffer:
            logger.warning(f"Not enough data points for strategy (need {self.period_buffer}, got {len(self.data)})")
            self.results['error'] = f"Not enough data points for strategy (need {self.period_buffer}, got {len(self.data)})"
            return self.results
            
        # Tối ưu: Kiểm tra số lượng dữ liệu và dùng chunksize phù hợp
        data_length = len(self.data)
        
        # Chạy chiến lược trên từng điểm dữ liệu
        total_iterations = data_length - self.period_buffer
        progress_step = max(1, total_iterations // 20)  # Báo cáo tiến độ thường xuyên hơn (5%)
        
        logger.info(f"Running backtest with {data_length} data points and {total_iterations} iterations")
        
        try:
            for i in range(self.period_buffer, data_length):
                # Báo cáo tiến trình thường xuyên hơn
                current_progress = ((i - self.period_buffer) / total_iterations) * 100
                if progress_callback and (current_progress - last_progress_report >= 5 or i == data_length - 1):
                    progress_callback(current_progress)
                    last_progress_report = current_progress
                    
                # Kiểm tra dữ liệu hiện tại
                date = self.data.index[i]
                
                # Chuẩn bị dữ liệu cho chiến lược phân tích
                current_data = self.data.iloc[:i+1]
                mock_market_data.update_data(current_data)
                
                # Giả lập đóng nến để chiến lược phân tích
                current_price = current_data['close'].iloc[-1]
                
                # Phân tích và tạo tín hiệu
                try:
                    analysis = strategy.analyze(self.symbol, "1m")
                    if not analysis:
                        continue
                        
                    signal = analysis['signal']
                    
                    # Thực hiện giao dịch dựa trên tín hiệu
                    if signal == "BUY" and position is None:
                        # Mua với toàn bộ số dư
                        position_size = balance / current_price
                        
                        # Tính phí và điều chỉnh số lượng thực tế nhận được
                        fee_info = FeeCalculator.calculate_buy_fee(position_size, current_price)
                        effective_size = fee_info['effective_quantity']
                        fee_amount = fee_info['fee_amount']
                        
                        position = {
                            'entry_price': current_price,
                            'size': effective_size,  # Số lượng đã trừ phí
                            'entry_date': date,
                            'entry_fee': fee_amount
                        }
                        
                        # Cập nhật số dư sau khi trừ giá trị giao dịch và phí
                        balance -= (position_size * current_price)
                    
                    elif signal == "SELL" and position is not None:
                        # Tính lãi/lỗ
                        exit_price = current_price
                        
                        # Tính phí bán
                        fee_info = FeeCalculator.calculate_sell_fee(position['size'], exit_price, 'taker')
                        fee_amount = fee_info['fee_amount']
                        effective_value = fee_info['effective_value']
                        
                        # PnL là giá trị thực nhận được trừ đi giá trị ban đầu
                        initial_value = position['entry_price'] * position['size']
                        pnl = effective_value - initial_value
                        
                        # Cập nhật số dư
                        balance += effective_value
                        
                        # Lưu giao dịch
                        trades.append({
                            'entry_date': position['entry_date'],
                            'exit_date': date,
                            'entry_price': position['entry_price'],
                            'exit_price': exit_price,
                            'size': position['size'],
                            'entry_fee': position.get('entry_fee', 0),
                            'exit_fee': fee_amount,
                            'pnl': pnl,
                            'pnl_percent': (pnl / initial_value) * 100
                        })
                        
                        # Reset vị thế
                        position = None
                        
                    # Cập nhật đường cong vốn
                    if position is not None:
                        # Nếu đang có vị thế, cập nhật giá trị hiện tại
                        current_value = (current_price * position['size'])
                        unrealized_pnl = current_value - (position['entry_price'] * position['size'])
                        equity_curve.append(balance + unrealized_pnl)
                    else:
                        equity_curve.append(balance)
                
                except Exception as e:
                    logger.error(f"Error analyzing data point {i}: {e}")
                    continue
        
        except Exception as e:
            logger.error(f"Error during backtest execution: {e}")
            self.results['error'] = f"Error during backtest: {str(e)}"
            
        # Khôi phục cấp độ logger
        logger.setLevel(original_level)
        
        # Trả về kết quả ngay cả khi có lỗi
        self.results['trades'] = trades
        self.results['equity_curve'] = equity_curve
        
        # Đảm bảo metrics chứa ít nhất các trường cần thiết để tránh lỗi
        self.results['metrics'] = {
            'total_pnl': 0,
            'win_rate': 0,
            'profit_factor': 0,
            'max_drawdown': 0,
            'total_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0
        }
        
        # Tính các chỉ số hiệu suất nếu có giao dịch
        if trades:
            self.calculate_metrics()
        
        logger.info(f"Backtest completed with {len(trades)} trades")
        return self.results
    
    def calculate_metrics(self):
        """Tính toán các chỉ số hiệu suất"""
        trades = self.results['trades']
        equity = self.results['equity_curve']
        
        if not trades:
            return
            
        # Tính tổng lãi/lỗ
        total_pnl = sum(trade['pnl'] for trade in trades)
        
        # Tính win rate
        winning_trades = sum(1 for trade in trades if trade['pnl'] > 0)
        win_rate = winning_trades / len(trades) if trades else 0
        
        # Tính profit factor
        gross_profit = sum(trade['pnl'] for trade in trades if trade['pnl'] > 0)
        gross_loss = sum(abs(trade['pnl']) for trade in trades if trade['pnl'] < 0)
        profit_factor = gross_profit / gross_loss if gross_loss else float('inf')
        
        # Tính drawdown
        max_equity = 0
        max_drawdown = 0
        
        for eq in equity:
            if eq > max_equity:
                max_equity = eq
            else:
                drawdown = (max_equity - eq) / max_equity * 100
                if drawdown > max_drawdown:
                    max_drawdown = drawdown
        
        self.results['metrics'] = {
            'total_pnl': total_pnl,
            'win_rate': win_rate,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'total_trades': len(trades),
            'winning_trades': winning_trades,
            'losing_trades': len(trades) - winning_trades
        }
        
        logger.info(f"Metrics calculated: Win rate {win_rate*100:.1f}%, Total PnL {total_pnl:.2f}")
    
    @property
    def period_buffer(self):
        """Số lượng nến cần thiết cho chiến lược tính toán chỉ báo"""
        # RSI và MA cần khoảng thời gian để tính toán
        if 'period' in self.params:  # RSI
            return max(30, int(self.params.get('period', 14) * 1.5))
        elif 'long_window' in self.params:  # MA
            return max(30, int(self.params.get('long_window', 20) * 1.5))
        return 30  # Mặc định

    def _create_strategy(self, strategy_name, params=None):
        """
        Tạo đối tượng chiến lược dựa trên tên
        
        Parameters:
        -----------
        strategy_name : str
            Tên chiến lược - sẽ luôn dùng Enhanced bất kể đầu vào
        params : dict, optional
            Tham số tùy chỉnh cho chiến lược
            
        Returns:
        --------
        StrategyBase
            Đối tượng chiến lược đã tạo
        """
        logger.info(f"Tạo chiến lược cho backtest: {strategy_name}")
        
        # Luôn sử dụng Enhanced Strategy bất kể đầu vào
        strategy_name = 'enhanced'
        
        # Tạo phiên bản chiến lược mặc định
        from strategies.enhanced_strategy import EnhancedStrategy
        strategy = EnhancedStrategy(self.market_data, self.trade_executor)
        
        # Cập nhật tham số nếu có
        if params:
            for key, value in params.items():
                if hasattr(strategy, key):
                    setattr(strategy, key, value)
        
        return strategy


class MockMarketData:
    """Lớp giả lập MarketData cho backtest"""
    def __init__(self, data):
        self.data = data
        self.current_data = data
    
    def update_data(self, data):
        """Cập nhật dữ liệu hiện tại"""
        self.current_data = data
    
    def get_historical_klines(self, symbol, timeframe, lookback):
        """Giả lập hàm get_historical_klines, trả về dữ liệu đã chuẩn bị"""
        # Chuyển DataFrame thành định dạng klines như từ API Binance
        klines = []
        
        for idx, row in self.current_data.iterrows():
            kline = [
                int(idx.timestamp() * 1000),  # open_time
                str(row['open']),
                str(row['high']),
                str(row['low']),
                str(row['close']),
                str(row['volume']),
                0,  # close_time (không quan trọng cho backtest)
                "0",  # quote_volume
                0,  # number_of_trades
                "0",  # taker_buy_base
                "0",  # taker_buy_quote
                "0"   # ignore
            ]
            klines.append(kline)
            
        return klines
    
    def get_current_price(self, symbol=None):
        """Lấy giá hiện tại từ dữ liệu"""
        if self.current_data.empty:
            return 0
        return self.current_data['close'].iloc[-1]


class MockTradeExecutor:
    """Lớp giả lập TradeExecutor cho backtest"""
    def __init__(self):
        pass
    
    def place_market_buy(self, symbol, quantity):
        # Không cần thực hiện gì trong backtest
        return None
    
    def place_market_sell(self, symbol, quantity):
        # Không cần thực hiện gì trong backtest
        return None
