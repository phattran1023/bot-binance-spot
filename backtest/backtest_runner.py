from backtest.backtester import Backtester
from strategies.strategy_factory import StrategyFactory
from data.market_data import MarketData
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime, timedelta
from utils.logger import logger

class BacktestRunner:
    """Lớp chạy backtest cho chiến lược"""
    
    def __init__(self, client):
        self.client = client
        self.market_data = MarketData(client)
    
    def run_test(self, strategy_name, symbol, timeframe, start_date, end_date, params=None, progress_callback=None):
        """
        Chạy backtest với các tham số đã cho.
        
        Parameters:
        -----------
        strategy_name : str
            Tên chiến lược - Luôn dùng 'enhanced' bất kể đầu vào
        symbol : str
            Cặp tiền (ví dụ: 'BTCUSDT')
        timeframe : str
            Khung thời gian (ví dụ: '1h', '4h', '1d')
        start_date : str
            Ngày bắt đầu (định dạng: 'YYYY-MM-DD')
        end_date : str
            Ngày kết thúc (định dạng: 'YYYY-MM-DD')
        params : dict, optional
            Các tham số tùy chỉnh cho chiến lược
            
        Returns:
        --------
        dict
            Kết quả backtest
        """
        try:
            # Luôn sử dụng Enhanced Strategy bất kể đầu vào
            strategy_name = 'enhanced'
            
            # Hiển thị thông báo đang sử dụng Enhanced Strategy
            logger.info(f"Chạy backtest với Enhanced Strategy cho {symbol} từ {start_date} đến {end_date}")
            
            # Báo cáo tiến trình 10%
            if progress_callback:
                progress_callback(10)
            
            # Nhận class của chiến lược từ factory
            from strategies.enhanced_strategy import EnhancedStrategy
            strategy_class = EnhancedStrategy
            
            # Báo cáo tiến trình 15%
            if progress_callback:
                progress_callback(15)
                
            # Tạo backtester
            backtester = Backtester(strategy_class, params, symbol, start_date, end_date)
            
            # Báo cáo tiến trình 20%
            if progress_callback:
                progress_callback(20)
            
            # Tải dữ liệu lịch sử - thêm báo cáo tiến trình
            logger.info(f"Loading historical data for {symbol} from {start_date} to {end_date}")
            
            # Tải dữ liệu lịch sử với cập nhật tiến trình nhỏ
            data = self._load_historical_data(symbol, timeframe, start_date, end_date, 
                                             lambda p: progress_callback(20 + p * 0.3) if progress_callback else None)
            
            # Báo cáo tiến trình 50%
            if progress_callback:
                progress_callback(50)
            
            if data is None or data.empty:
                raise ValueError("No historical data available for backtest")
            
            # Gán dữ liệu cho backtester
            backtester.set_data(data)
            
            # Báo cáo tiến trình 55%
            if progress_callback:
                progress_callback(55)
                
            # Tính toán kết quả backtest
            logger.info(f"Executing backtest strategy on {len(data)} data points")
            
            # Chạy backtest với callback tiến trình (55% -> 90%)
            def run_progress_callback(percent):
                if progress_callback:
                    progress_callback(55 + percent * 0.35)
                    
            results = backtester.run(run_progress_callback)
            
            # Báo cáo tiến trình 90%
            if progress_callback:
                progress_callback(90)
            
            # Hiển thị kết quả
            self._display_results(results)
            
            # Báo cáo tiến trình hoàn thành
            if progress_callback:
                progress_callback(100)
            
            return results
        
        except Exception as e:
            logger.error(f"Error in backtest: {e}")
            raise

    def _load_historical_data(self, symbol, timeframe, start_date, end_date, progress_callback=None):
        """Tải dữ liệu lịch sử cho backtest với cập nhật tiến trình"""
        try:
            logger.info(f"Loading historical data for {symbol} from {start_date} to {end_date}")
            
            # Tối ưu hóa tải dữ liệu cho khoảng thời gian ngắn
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            delta = end_dt - start_dt
            
            # Báo cáo tiến trình 10% của quá trình tải dữ liệu
            if progress_callback:
                progress_callback(10)
            
            # Nếu khoảng thời gian ngắn hơn 7 ngày, sử dụng cách tối ưu
            if delta.days <= 7:
                logger.info(f"Short time period detected ({delta.days} days), using optimized data loading")
                
                # Với khoảng thời gian ngắn, sử dụng klines với limit cố định
                limit_based_on_timeframe = {
                    "1m": 1440 * delta.days,  # Mỗi ngày có 1440 phút
                    "5m": 288 * delta.days,   # Mỗi ngày có 288 nến 5 phút
                    "15m": 96 * delta.days,   # Mỗi ngày có 96 nến 15 phút
                    "1h": 24 * delta.days,    # Mỗi ngày có 24 nến 1 giờ
                    "4h": 6 * delta.days,     # Mỗi ngày có 6 nến 4 giờ
                    "1d": delta.days          # Mỗi ngày có 1 nến 1 ngày
                }
                
                # Đảm bảo số lượng nến không vượt quá 1000 (giới hạn API Binance)
                limit = min(1000, limit_based_on_timeframe.get(timeframe, 200))
                
                # Tải klines với limit cố định
                klines = self.client.get_klines(
                    symbol=symbol, 
                    interval=timeframe,
                    startTime=int(start_dt.timestamp() * 1000),
                    endTime=int(end_dt.timestamp() * 1000),
                    limit=limit
                )
            else:
                # Với khoảng thời gian dài, sử dụng phương pháp timestamp như cũ
                start_ts = int(start_dt.timestamp() * 1000)
                end_ts = int(end_dt.timestamp() * 1000)
                
                # Tải klines từ API
                klines = self.client.get_historical_klines(
                    symbol, timeframe, start_str=start_ts, end_str=end_ts
                )
            
            if not klines:
                logger.warning("No historical data returned from API")
                return None
            
            logger.info(f"Loaded {len(klines)} candles from API")
            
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
            logger.error(f"Error loading historical data: {e}")
            return None
    
    def _display_results(self, results):
        """Hiển thị kết quả backtest"""
        metrics = results.get('metrics', {})
        logger.info("\n==== BACKTEST RESULTS ====")
        logger.info(f"Total PnL: ${metrics.get('total_pnl', 0):.2f}")
        logger.info(f"Win Rate: {metrics.get('win_rate', 0) * 100:.1f}%")
        logger.info(f"Profit Factor: {metrics.get('profit_factor', 0):.2f}")
        logger.info(f"Max Drawdown: {metrics.get('max_drawdown', 0):.2f}%")
        logger.info(f"Total Trades: {metrics.get('total_trades', 0)}")
