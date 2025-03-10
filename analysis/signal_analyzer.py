import pandas as pd
import numpy as np
import json
import os
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from utils.logger import logger

class SignalAnalyzer:
    """Phân tích tín hiệu giao dịch đã được lưu dưới dạng JSON"""
    
    def __init__(self):
        self.data = None
        self.signals_df = None
    
    def load_from_file(self, filepath):
        """Tải dữ liệu từ file JSON"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
            
            # Chuyển đổi tín hiệu thành DataFrame để dễ phân tích
            if 'signals' in self.data:
                self.signals_df = pd.DataFrame(self.data['signals'])
                # Chuyển đổi timestamp thành datetime
                if 'timestamp' in self.signals_df.columns:
                    self.signals_df['timestamp'] = pd.to_datetime(self.signals_df['timestamp'])
                
                logger.info(f"Đã tải {len(self.signals_df)} tín hiệu từ {filepath}")
                return True
            else:
                logger.error(f"Không tìm thấy dữ liệu tín hiệu trong file")
                return False
        except Exception as e:
            logger.error(f"Lỗi khi tải dữ liệu: {e}")
            return False
    
    def analyze_signal_distribution(self):
        """Phân tích phân phối các loại tín hiệu"""
        if self.signals_df is None:
            return None
            
        # Đếm số lượng các loại tín hiệu
        signal_counts = self.signals_df['signal'].value_counts()
        
        # Tính phần trăm
        total = len(self.signals_df)
        signal_percents = signal_counts / total * 100
        
        return {
            'counts': signal_counts.to_dict(),
            'percents': signal_percents.to_dict(),
            'total': total
        }
    
    def analyze_signal_performance(self, price_data=None):
        """Phân tích hiệu suất của các tín hiệu
        
        Parameters:
        -----------
        price_data : DataFrame, optional
            DataFrame chứa dữ liệu giá theo thời gian để tính toán hiệu suất
            Nếu không có, sẽ sử dụng giá trong tín hiệu
        """
        if self.signals_df is None:
            return None
            
        # Nếu không có dữ liệu giá, tạo một bản sao của signals_df để phân tích
        df = self.signals_df.copy()
        
        # Tạo cột 'next_price' đại diện cho giá tại tín hiệu tiếp theo
        df['next_price'] = df['price'].shift(-1)
        
        # Tính toán % thay đổi giá
        df['price_change_pct'] = (df['next_price'] - df['price']) / df['price'] * 100
        
        # Tính hiệu suất tín hiệu
        buy_signals = df[df['signal'] == 'BUY'].copy()
        sell_signals = df[df['signal'] == 'SELL'].copy()
        
        # Đánh giá tín hiệu BUY dựa trên giá tăng
        buy_signals['correct'] = buy_signals['price_change_pct'] > 0
        buy_win_rate = buy_signals['correct'].mean() if len(buy_signals) > 0 else np.nan
        buy_avg_gain = buy_signals['price_change_pct'].mean() if len(buy_signals) > 0 else np.nan
        
        # Đánh giá tín hiệu SELL dựa trên giá giảm
        sell_signals['correct'] = sell_signals['price_change_pct'] < 0
        sell_win_rate = sell_signals['correct'].mean() if len(sell_signals) > 0 else np.nan
        sell_avg_gain = -sell_signals['price_change_pct'].mean() if len(sell_signals) > 0 else np.nan
        
        return {
            'buy_signals': {
                'count': len(buy_signals),
                'win_rate': buy_win_rate * 100 if not np.isnan(buy_win_rate) else 0,
                'avg_gain': buy_avg_gain
            },
            'sell_signals': {
                'count': len(sell_signals),
                'win_rate': sell_win_rate * 100 if not np.isnan(sell_win_rate) else 0,
                'avg_gain': sell_avg_gain
            }
        }
    
    def analyze_time_distribution(self):
        """Phân tích phân phối tín hiệu theo thời gian (giờ trong ngày, ngày trong tuần)"""
        if self.signals_df is None or 'timestamp' not in self.signals_df.columns:
            return None
            
        df = self.signals_df.copy()
        
        # Thêm các cột thời gian
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek  # 0=Monday, 6=Sunday
        day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        # Phân tích theo giờ
        hourly_counts = df.groupby(['hour', 'signal']).size().unstack(fill_value=0)
        hourly_data = {
            'hours': list(range(24)),
            'buy_counts': hourly_counts['BUY'].values.tolist() if 'BUY' in hourly_counts.columns else [0] * 24,
            'sell_counts': hourly_counts['SELL'].values.tolist() if 'SELL' in hourly_counts.columns else [0] * 24,
            'hold_counts': hourly_counts['HOLD'].values.tolist() if 'HOLD' in hourly_counts.columns else [0] * 24
        }
        
        # Phân tích theo ngày
        daily_counts = df.groupby(['day_of_week', 'signal']).size().unstack(fill_value=0)
        daily_data = {
            'days': day_names,
            'buy_counts': daily_counts['BUY'].values.tolist() if 'BUY' in daily_counts.columns else [0] * 7,
            'sell_counts': daily_counts['SELL'].values.tolist() if 'SELL' in daily_counts.columns else [0] * 7,
            'hold_counts': daily_counts['HOLD'].values.tolist() if 'HOLD' in daily_counts.columns else [0] * 7
        }
        
        return {
            'hourly': hourly_data,
            'daily': daily_data
        }
    
    def generate_report(self, output_dir=None):
        """Tạo báo cáo phân tích tín hiệu"""
        if self.signals_df is None:
            return None
            
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reports')
        os.makedirs(output_dir, exist_ok=True)
        
        # Tổng hợp các phân tích
        distribution = self.analyze_signal_distribution()
        performance = self.analyze_signal_performance()
        time_dist = self.analyze_time_distribution()
        
        # Tạo báo cáo HTML
        current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
        symbol = self.data['metadata']['symbol'] if 'metadata' in self.data and 'symbol' in self.data['metadata'] else "UNKNOWN"
        report_path = os.path.join(output_dir, f"signal_analysis_{symbol}_{current_time}.html")
        
        # Tạo nội dung HTML
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Phân tích tín hiệu giao dịch - {symbol}</title>
            <meta charset="UTF-8">
            <style>
                body {{ font-family: Arial, sans-serif; padding: 20px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                .header {{ background-color: #f5f5f5; padding: 15px; margin-bottom: 20px; }}
                .section {{ margin-bottom: 30px; }}
                table {{ border-collapse: collapse; width: 100%; }}
                table, th, td {{ border: 1px solid #ddd; }}
                th, td {{ padding: 12px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                .stats {{ display: flex; flex-wrap: wrap; }}
                .stat-box {{ border: 1px solid #ddd; padding: 20px; margin: 10px; flex: 1; }}
                .buy {{ color: green; }}
                .sell {{ color: red; }}
                .hold {{ color: gray; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>Phân tích tín hiệu giao dịch</h1>
                    <p>Symbol: {symbol}</p>
                    <p>Ngày phân tích: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>Tổng số tín hiệu phân tích: {len(self.signals_df)}</p>
                </div>
                
                <div class="section">
                    <h2>Phân phối tín hiệu</h2>
                    <div class="stats">
                        <div class="stat-box">
                            <h3>Phân loại tín hiệu</h3>
                            <table>
                                <tr>
                                    <th>Tín hiệu</th>
                                    <th>Số lượng</th>
                                    <th>Phần trăm</th>
                                </tr>
        """
        
        for signal, count in distribution['counts'].items():
            percent = distribution['percents'][signal]
            color_class = "buy" if signal == "BUY" else "sell" if signal == "SELL" else "hold"
            html_content += f"""
                                <tr class="{color_class}">
                                    <td>{signal}</td>
                                    <td>{count}</td>
                                    <td>{percent:.2f}%</td>
                                </tr>
            """
        
        html_content += """
                            </table>
                        </div>
                    </div>
                </div>
        """
        
        # Thêm phần hiệu suất
        if performance:
            buy_perf = performance['buy_signals']
            sell_perf = performance['sell_signals']
            
            html_content += f"""
                <div class="section">
                    <h2>Hiệu suất tín hiệu</h2>
                    <div class="stats">
                        <div class="stat-box buy">
                            <h3>Tín hiệu MUA</h3>
                            <p>Số lượng: {buy_perf['count']}</p>
                            <p>Tỷ lệ thắng: {buy_perf['win_rate']:.2f}%</p>
                            <p>Lợi nhuận trung bình: {buy_perf['avg_gain']:.2f}%</p>
                        </div>
                        <div class="stat-box sell">
                            <h3>Tín hiệu BÁN</h3>
                            <p>Số lượng: {sell_perf['count']}</p>
                            <p>Tỷ lệ thắng: {sell_perf['win_rate']:.2f}%</p>
                            <p>Lợi nhuận trung bình: {sell_perf['avg_gain']:.2f}%</p>
                        </div>
                    </div>
                </div>
            """
        
        # Kết thúc HTML
        html_content += """
                </div>
            </body>
            </html>
        """
        
        # Lưu file
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"Đã tạo báo cáo phân tích tín hiệu: {report_path}")
        return report_path
    
    def plot_signals(self, output_dir=None, show_plots=False):
        """Tạo đồ thị từ dữ liệu tín hiệu"""
        if self.signals_df is None:
            return None
            
        if output_dir is None:
            output_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'reports', 'plots')
        os.makedirs(output_dir, exist_ok=True)
        
        plots_info = []
        
        # Đồ thị phân phối tín hiệu
        try:
            distribution = self.analyze_signal_distribution()
            plt.figure(figsize=(10, 5))
            plt.bar(distribution['counts'].keys(), distribution['counts'].values())
            plt.title('Phân phối tín hiệu')
            plt.xlabel('Loại tín hiệu')
            plt.ylabel('Số lượng')
            
            # Lưu đồ thị
            symbol = self.data['metadata']['symbol'] if 'metadata' in self.data and 'symbol' in self.data['metadata'] else "UNKNOWN"
            current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
            dist_plot_path = os.path.join(output_dir, f"signal_distribution_{symbol}_{current_time}.png")
            plt.savefig(dist_plot_path)
            plots_info.append(('Phân phối tín hiệu', dist_plot_path))
            if show_plots:
                plt.show()
            plt.close()
        except Exception as e:
            logger.error(f"Lỗi khi tạo đồ thị phân phối tín hiệu: {e}")
        
        # Đồ thị phân phối theo giờ
        try:
            time_dist = self.analyze_time_distribution()
            if time_dist:
                hourly = time_dist['hourly']
                plt.figure(figsize=(12, 6))
                hours = hourly['hours']
                width = 0.3
                plt.bar([h - width for h in hours], hourly['buy_counts'], width=width, label='BUY', color='green')
                plt.bar(hours, hourly['sell_counts'], width=width, label='SELL', color='red')
                plt.bar([h + width for h in hours], hourly['hold_counts'], width=width, label='HOLD', color='gray')
                plt.title('Phân phối tín hiệu theo giờ')
                plt.xlabel('Giờ')
                plt.ylabel('Số lượng')
                plt.legend()
                plt.xticks(hours)
                
                # Lưu đồ thị
                hour_plot_path = os.path.join(output_dir, f"hourly_distribution_{symbol}_{current_time}.png")
                plt.savefig(hour_plot_path)
                plots_info.append(('Phân phối theo giờ', hour_plot_path))
                if show_plots:
                    plt.show()
                plt.close()
        except Exception as e:
            logger.error(f"Lỗi khi tạo đồ thị phân phối theo giờ: {e}")
        
        return plots_info
