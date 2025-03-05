import sqlite3
import json

class DatabaseManager:
    def __init__(self, db_path="data/trading_bot.db"):
        self.db_path = db_path
        self.conn = None
        self.init_db()
    
    def init_db(self):
        """Khởi tạo database và các bảng cần thiết"""
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # Tạo bảng trades
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id TEXT PRIMARY KEY,
            timestamp TEXT,
            symbol TEXT,
            side TEXT,
            quantity REAL,
            price REAL,
            value REAL,
            order_id TEXT
        )
        ''')
        
        # Tạo bảng positions
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS positions (
            position_id TEXT PRIMARY KEY,
            symbol TEXT,
            entry_price REAL,
            quantity REAL,
            status TEXT,
            data TEXT,
            entry_time TEXT,
            exit_time TEXT,
            exit_price REAL
        )
        ''')
        
        self.conn.commit()
