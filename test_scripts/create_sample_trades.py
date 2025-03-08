import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json
import os

def create_sample_trades(num_trades=100, days_back=60):
    """Tạo dữ liệu giao dịch mẫu cho việc phân tích thời điểm"""
    
    # Tạo thời gian ngẫu nhiên trong khoảng [now - days_back, now]
    end_time = datetime.now()
    start_time = end_time - timedelta(days=days_back)
    
    trade_times = [start_time + timedelta(
        seconds=np.random.randint(0, int((end_time - start_time).total_seconds()))
    ) for _ in range(num_trades)]
    
    # Sắp xếp thời gian theo thứ tự tăng dần
    trade_times.sort()
    
    symbols = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "DOGEUSDT"]
    timeframes = ["1m", "5m", "15m", "1h", "4h"]
    
    # Tạo dữ liệu giao dịch với hiệu suất phụ thuộc vào giờ trong ngày
    trades = []
    for i in range(num_trades):
        entry_time = trade_times[i]
        hour = entry_time.hour
        day_of_week = entry_time.weekday()  # 0 = Monday, 6 = Sunday
        
        # Tạo hiệu suất phụ thuộc vào giờ và ngày để tạo ra mẫu
        # Giờ 9-11 và 19-21 là tốt nhất, 0-4 là tệ nhất
        hour_factor = 0.5
        if 9 <= hour <= 11:
            hour_factor = 2.0  # Giờ tốt
        elif 19 <= hour <= 21:
            hour_factor = 1.8  # Giờ tốt
        elif 0 <= hour <= 4:
            hour_factor = -0.5  # Giờ tệ
            
        # Thứ 2 và thứ 5 là ngày tốt, thứ 7 và chủ nhật là tệ
        day_factor = 0.0
        if day_of_week in [0, 3]:  # Monday & Thursday
            day_factor = 1.0  # Ngày tốt
        elif day_of_week in [5, 6]:  # Sat & Sun
            day_factor = -1.0  # Ngày tệ
        
        # Tính lợi nhuận dựa trên các yếu tố
        base_return = np.random.normal(0.5, 3.0)  # Lợi nhuận cơ sở, trung bình 0.5%, độ lệch 3%
        pnl_percent = base_return + hour_factor + day_factor
        
        # Tạo thời gian exit cách entry từ 1-24 giờ
        hold_hours = np.random.choice([0.5, 1, 3, 6, 12, 24, 48], p=[0.1, 0.2, 0.3, 0.2, 0.1, 0.05, 0.05])
        exit_time = entry_time + timedelta(hours=hold_hours)
        
        symbol = np.random.choice(symbols)
        timeframe = np.random.choice(timeframes)
        
        # Tạo giá entry và exit
        entry_price = 100 + np.random.random() * 900  # Giá từ 100-1000
        exit_price = entry_price * (1 + pnl_percent/100)
        
        trade = {
            "trade_id": i + 1,
            "symbol": symbol,
            "timeframe": timeframe,
            "entry_date": entry_time.strftime('%Y-%m-%d %H:%M:%S'),
            "exit_date": exit_time.strftime('%Y-%m-%d %H:%M:%S'),
            "entry_price": entry_price,
            "exit_price": exit_price,
            "quantity": round(100 / entry_price, 6),
            "pnl": (exit_price - entry_price) * (100 / entry_price),
            "pnl_percent": pnl_percent,
            "hold_time": hold_hours,
            "status": "CLOSED",
            "exit_reason": np.random.choice(["TAKE_PROFIT", "STOP_LOSS", "SIGNAL", "MANUAL"], p=[0.4, 0.3, 0.2, 0.1])
        }
        
        trades.append(trade)
    
    return trades

def save_trades(trades, filename='sample_trades.json'):
    """Lưu dữ liệu giao dịch vào file JSON"""
    # Đảm bảo thư mục tồn tại
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    with open(filename, 'w') as f:
        json.dump(trades, f, indent=4)
    print(f"Đã lưu {len(trades)} giao dịch vào file {filename}")

if __name__ == "__main__":
    # Tạo 200 giao dịch trong 60 ngày qua
    trades = create_sample_trades(200, 60)
    
    # Lưu vào file
    save_trades(trades, 'd:/BotTrading/test_scripts/data/sample_trades.json')
    
    # Tạo DataFrame để phân tích nhanh
    df = pd.DataFrame(trades)
    
    # Thêm các cột phân tích thời gian
    df['entry_date'] = pd.to_datetime(df['entry_date'])
    df['hour'] = df['entry_date'].dt.hour
    df['day_of_week'] = df['entry_date'].dt.dayofweek
    
    # In thống kê tỷ lệ thắng theo giờ
    print("\n=== Tỷ lệ thắng theo giờ ===")
    hour_stats = df.groupby('hour')['pnl'].agg(['count', 'mean', lambda x: (x > 0).mean()]).reset_index()
    hour_stats.columns = ['hour', 'count', 'avg_pnl', 'win_rate']
    print(hour_stats.sort_values('avg_pnl', ascending=False))
    
    # In thống kê tỷ lệ thắng theo ngày - FIX LỖI Ở ĐÂY
    print("\n=== Tỷ lệ thắng theo ngày ===")
    day_mapping = {0: 'Monday', 1: 'Tuesday', 2: 'Wednesday', 3: 'Thursday', 4: 'Friday', 5: 'Saturday', 6: 'Sunday'}
    day_stats = df.groupby('day_of_week')['pnl'].agg(['count', 'mean', lambda x: (x > 0).mean()]).reset_index()
    # Sửa lỗi mismatch length của columns
    day_stats['day'] = day_stats['day_of_week'].map(day_mapping)
    # Đảm bảo số cột khớp nhau
    day_stats.columns = ['day_of_week', 'count', 'avg_pnl', 'win_rate', 'day']
    print(day_stats[['day_of_week', 'day', 'count', 'avg_pnl', 'win_rate']].sort_values('avg_pnl', ascending=False))
