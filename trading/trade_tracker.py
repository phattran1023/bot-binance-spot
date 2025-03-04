import json
import os
import pandas as pd
from datetime import datetime
from utils.logger import logger

class TradeTracker:
    def __init__(self, config):
        self.config = config
        self.trades_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'trades.json')
        self.trades = self.load_trades()
        
    def load_trades(self):
        """Load trades history from file"""
        if os.path.exists(self.trades_file):
            try:
                with open(self.trades_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading trades: {e}")
                return []
        else:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(self.trades_file), exist_ok=True)
            return []
            
    def save_trades(self):
        """Save trades history to file"""
        try:
            with open(self.trades_file, 'w') as f:
                json.dump(self.trades, f, indent=4)
        except Exception as e:
            logger.error(f"Error saving trades: {e}")
            
    def add_trade(self, symbol, side, quantity, price, order_id=None):
        """Record a new trade"""
        trade = {
            'id': len(self.trades) + 1,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': symbol,
            'side': side,
            'quantity': quantity,
            'price': price,
            'order_id': order_id,
            'value': round(quantity * price, 2)
        }
        
        self.trades.append(trade)
        self.save_trades()
        logger.info(f"Trade recorded: {trade}")
        return trade
        
    def get_trades(self, symbol=None, limit=10):
        """Get recent trades"""
        if symbol:
            filtered = [t for t in self.trades if t['symbol'] == symbol]
            return filtered[-limit:] if limit else filtered
        else:
            return self.trades[-limit:] if limit else self.trades
            
    def calculate_pnl(self, symbol=None):
        """Calculate profit and loss"""
        trades = [t for t in self.trades if t['symbol'] == symbol] if symbol else self.trades
        
        buy_value = sum(t['value'] for t in trades if t['side'] == 'BUY')
        sell_value = sum(t['value'] for t in trades if t['side'] == 'SELL')
        
        pnl = sell_value - buy_value
        return {
            'total_buy_value': round(buy_value, 2),
            'total_sell_value': round(sell_value, 2),
            'pnl': round(pnl, 2),
            'pnl_percent': round((pnl / buy_value * 100) if buy_value else 0, 2)
        }

    def reset_trades(self):
        """Reset all trades history"""
        self.trades = []
        
        # Backup old file if exists
        if os.path.exists(self.trades_file):
            backup_file = self.trades_file.replace('.json', f'_backup_{datetime.now().strftime("%Y%m%d%H%M%S")}.json')
            try:
                # Copy current file to backup
                with open(self.trades_file, 'r') as src, open(backup_file, 'w') as dst:
                    dst.write(src.read())
                logger.info(f"Backed up trades to {backup_file}")
            except Exception as e:
                logger.error(f"Failed to backup trades: {e}")
        
        # Save empty trades list
        self.save_trades()
        logger.important("Trade history has been reset")
        return True
