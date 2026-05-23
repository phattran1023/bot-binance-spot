"""PositionController — wrapper quanh PositionManager tu trading/position_manager.py"""

from trading.position_manager import Position, PositionManager
from utils.logger import logger


class PositionController:
    """Wrapper delegate toan bo sang PositionManager."""

    def __init__(self, client=None):
        self._manager = PositionManager(trade_executor=None)
        self.client = client
        self.market_controller = None

    def set_trade_executor(self, trade_executor):
        self._manager.trade_executor = trade_executor

    # --- Delegated methods ---

    def create_position(self, symbol, entry_price, quantity, stop_loss=None,
                        take_profit=None, trailing_stop=False, fee=0, direction='LONG'):
        return self._manager.create_position(symbol, entry_price, quantity,
                                             stop_loss=stop_loss, take_profit=take_profit,
                                             trailing_stop=trailing_stop, fee=fee,
                                             direction=direction)

    def close_position(self, position_id, current_price, reason="", close_type="Normal"):
        return self._manager.close_position(position_id, current_price, reason, close_type)

    def close_all_positions(self, symbol, exit_price, reason="SIGNAL"):
        return self._manager.close_all_positions(symbol, exit_price, reason)

    def smart_close_positions(self, symbol, current_price, sell_strength=5.0, sell_confidence=0.5):
        return self._manager.smart_close_positions(symbol, current_price,
                                                   sell_strength=sell_strength,
                                                   sell_confidence=sell_confidence)

    def close_profitable_positions(self, min_profit_percent=0.3):
        return self._manager.close_profitable_positions(min_profit_percent)

    def emergency_close_all_positions(self):
        return self._manager.emergency_close_all_positions()

    def update_positions(self, symbol, current_price):
        return self._manager.update_positions(symbol, current_price)

    def get_open_positions(self, symbol=None):
        return self._manager.get_open_positions(symbol)

    def get_closed_positions(self, symbol=None):
        return self._manager.get_closed_positions(symbol)

    def get_position_by_id(self, position_id):
        return self._manager.get_position_by_id(position_id)

    def get_total_value(self, symbol=None):
        return self._manager.get_total_value(symbol)

    def get_total_pnl(self, symbol=None):
        return self._manager.get_total_pnl(symbol)

    def calculate_position_size(self, symbol, risk_percent, account_balance=None, current_price=None):
        return self._manager.calculate_position_size(symbol, risk_percent,
                                                     account_balance=account_balance,
                                                     current_price=current_price)

    def save_positions(self):
        return self._manager.save_positions()

    def load_positions(self):
        return self._manager.load_positions()

    def clear_closed_positions(self):
        return self._manager.clear_closed_positions()

    def place_sl_tp_orders(self, position):
        """Dat lenh SL/TP that len Binance sau khi mo vi the."""
        return self._manager._place_sl_tp_orders(position)

    def cancel_sl_tp_orders(self, position):
        """Huy lenh SL/TP tren Binance."""
        return self._manager._cancel_sl_tp_orders(position)

    def sync_binance_positions(self, binance_positions=None):
        """Dong bo vi the local voi Binance (testnet hoac mainnet).

        Args:
            binance_positions: list[dict] tu Binance API. Neu None, tu fetch tu Binance.
        Returns:
            dict: {'created': int, 'closed': int, 'updated': int}
        """
        if binance_positions is None:
            if self.client is None:
                logger.error("Sync Binance: client chua duoc khoi tao.")
                return {'created': 0, 'closed': 0, 'updated': 0}

            # Fetch truc tiep tu Binance client de phan biet API error vs empty
            try:
                raw = self.client.futures_position_information()
                binance_positions = [p for p in raw if float(p.get('positionAmt', 0)) != 0]
                logger.info(f"Sync Binance: fetch thanh cong, co {len(binance_positions)} vi the dang mo.")
            except Exception as e:
                logger.error(f"Sync Binance: LOI khi fetch tu Binance API — {e}. Bo qua dong bo.")
                return {'created': 0, 'closed': 0, 'updated': 0}

        result = self._manager.sync_with_binance(binance_positions)
        return result

    def update_from_account_update(self, positions_data):
        """Cap nhat position tu ACCOUNT_UPDATE event P[] array.
        Neu position da co local → cap nhat.
        Neu position chua co local → tao moi (phuc hoi tu WS).
        """
        return self._manager.update_from_account_update(positions_data)

    def reset_positions(self):
        return self._manager.reset_positions()

    def get_position_data(self):
        """Tra ve du lieu vi the cho UI."""
        open_positions = self._manager.get_open_positions()
        closed_positions = self._manager.get_closed_positions()
        total_value = self._manager.get_total_value()
        total_margin = self._manager.get_total_margin()
        total_pnl = self._manager.get_total_pnl()
        total_pnl_percent = (total_pnl / total_margin * 100) if total_margin > 0 else 0.0
        return {
            'open': [p.to_dict() if hasattr(p, 'to_dict') else p for p in open_positions],
            'closed': [p.to_dict() if hasattr(p, 'to_dict') else p for p in closed_positions],
            'open_count': len(open_positions),
            'total_value': total_value,
            'total_margin': total_margin,
            'total_pnl': total_pnl,
            'total_pnl_percent': total_pnl_percent,
        }

    # --- Passthrough attributes ---

    @property
    def last_position_time(self):
        return self._manager.last_position_time

    @last_position_time.setter
    def last_position_time(self, value):
        self._manager.last_position_time = value

    @property
    def positions(self):
        return self._manager.positions

    @property
    def lock(self):
        return self._manager.lock
