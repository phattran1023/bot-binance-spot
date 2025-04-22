import pandas as pd
from datetime import datetime, timedelta
from config.settings import Config
from trading.position_manager import PositionManager
from risk.risk_manager import RiskManager
from utils.logger import logger
from trading.fee_calculator import FeeCalculator

class PositionController:
    def __init__(self, client):
        self.client = client
        self.trade_executor = None  # Sẽ được set từ BotController sau khi khởi tạo
        self.position_manager = PositionManager()  # Khởi tạo không có TradeExecutor trước
        self.risk_manager = RiskManager(client, Config)
        self.market_controller = None
        self.last_position_time = {}
    
    def set_trade_executor(self, trade_executor):
        """Thiết lập TradeExecutor và cập nhật vào PositionManager để thực hiện lệnh bán thực tế"""
        self.trade_executor = trade_executor
        # Tạo instance PositionManager mới với TradeExecutor
        positions_backup = self.position_manager.positions if hasattr(self.position_manager, 'positions') else []
        self.position_manager = PositionManager(trade_executor)
        self.position_manager.positions = positions_backup

    def create_position(self, symbol, entry_price, quantity, stop_loss=None, take_profit=None, trailing_stop=None, fee=0):
        """Tạo vị thế mới"""
        # Kiểm tra số lượng vị thế đang mở cho cặp giao dịch
        open_positions = self.get_open_positions(symbol)
        
        # Kiểm tra số lượng vị thế đối đa cho phép
        max_positions = getattr(Config, 'MAX_OPEN_TRADES', 3)  # Mặc định 3 nếu không tìm thấy trong Config
        if len(open_positions) >= max_positions:
            logger.warning(f"Đã đạt giới hạn vị thế cho {symbol}: {len(open_positions)}/{max_positions}. Bỏ qua tín hiệu mua mới.")
            return None
        
        # Kiểm tra thời gian tối thiểu giữa các vị thế
        current_time = datetime.now()
        min_time_between_positions = getattr(Config, 'MIN_TIME_BETWEEN_POSITIONS', 10)  # Mặc định 10 phút
        
        if symbol in self.last_position_time:
            time_since_last = (current_time - self.last_position_time[symbol]).total_seconds() / 60.0
            if time_since_last < min_time_between_positions:
                logger.warning(f"Thời gian chờ giữa các vị thế cho {symbol} chưa đủ: {time_since_last:.1f}/{min_time_between_positions} phút. Bỏ qua tín hiệu mua mới.")
                return None
        
        # Nếu không cung cấp stop_loss và take_profit, tính dựa trên Config
        if stop_loss is None and Config.USE_STOP_LOSS:
            stop_loss = self.risk_manager.set_stop_loss(symbol, entry_price, Config.STOP_LOSS_PERCENT)
            
        if take_profit is None and Config.USE_TAKE_PROFIT:
            take_profit = self.risk_manager.set_take_profit(symbol, entry_price, Config.TAKE_PROFIT_PERCENT)
            
        # Nếu không chỉ định trailing_stop, lấy từ Config
        if trailing_stop is None:
            trailing_stop = Config.USE_TRAILING_STOP
        
        # Tạo vị thế mới
        position = self.position_manager.create_position(
            symbol,
            entry_price,
            quantity,
            stop_loss=stop_loss,
            take_profit=take_profit,
            trailing_stop=trailing_stop,
            fee=fee
        )
        
        # Cập nhật thời gian mở vị thế cuối cùng
        self.last_position_time[symbol] = current_time
        
        # Log thông tin rõ ràng về số vị thế và thời gian cần chờ
        mode_indicator = "[DEMO]" if Config.DEMO_MODE else "[LIVE]"
        logger.important(f"{mode_indicator} Đã mở vị thế mới cho {symbol}. Vị thế mở: {len(open_positions) + 1}/{max_positions}. Chờ {min_time_between_positions} phút cho vị thế tiếp theo.")
        
        # Send Telegram notification about position opening
        from bot_controller import BotController
        if hasattr(BotController, 'instance') and BotController.instance:
            bot_controller = BotController.instance
            if hasattr(bot_controller, 'telegram_notifier') and bot_controller.telegram_notifier and bot_controller.telegram_notifier.enabled:
                # Calculate risk-reward ratio if stop loss and take profit are available
                risk_reward = None
                if stop_loss and take_profit:
                    risk = abs(entry_price - stop_loss)
                    reward = abs(take_profit - entry_price)
                    if risk > 0:
                        risk_reward = round(reward / risk, 2)
                
                # Send position update notification
                bot_controller.telegram_notifier.send_position_update(
                    symbol=symbol,
                    action="OPENED",
                    entry_price=entry_price,
                    quantity=quantity,
                    stop_loss=stop_loss,
                    take_profit=take_profit,
                    risk_reward=risk_reward
                )
        
        return position
    
    def close_position(self, position_id, exit_price):
        """Đóng vị thế"""
        return self.position_manager.close_position(position_id, exit_price)
    
    def close_all_positions(self, symbol, exit_price):
        """Đóng tất cả vị thế của một symbol"""
        return self.position_manager.close_all_positions(symbol, exit_price)
    
    def update_positions(self, symbol, current_price):
        """Cập nhật trạng thái các vị thế khi có thay đổi giá"""
        return self.position_manager.update_positions(symbol, current_price)
    
    def get_open_positions(self, symbol=None):
        """Lấy danh sách vị thế đang mở"""
        return self.position_manager.get_open_positions(symbol)
    
    def get_closed_positions(self, symbol=None):
        """Lấy danh sách vị thế đã đóng"""
        return self.position_manager.get_closed_positions(symbol)
    
    def get_position_by_id(self, position_id):
        """Lấy vị thế theo ID"""
        return self.position_manager.get_position_by_id(position_id)
    
    def get_position_data(self):
        """Lấy dữ liệu vị thế tổng hợp"""
        open_positions = self.position_manager.get_open_positions()
        total_value = self.position_manager.get_total_value()
        total_pnl = self.position_manager.get_total_pnl()
        
        return {
            'open_positions': [p.to_dict() for p in open_positions],
            'open_count': len(open_positions),
            'total_value': total_value,
            'total_pnl': total_pnl,
            'total_pnl_percent': (total_pnl / total_value * 100) if total_value else 0
        }
    
    def calculate_position_size(self, symbol, risk_percent):
        """Tính toán kích thước vị thế dựa theo mức độ rủi ro và số dư khả dụng"""
        try:
            # Lấy số dư khả dụng
            available_balance = self.get_available_balance()
            
            if available_balance <= 0:
                logger.warning("Không đủ số dư khả dụng để tính toán kích thước vị thế")
                return self._get_minimum_safe_quantity(symbol)
                
            # Tính số tiền rủi ro dựa trên phần trăm
            risk_amount = available_balance * (risk_percent / 100)
            
            # Lấy giá hiện tại
            current_price = self.market_controller.get_current_price() if self.market_controller else 0
            if current_price is None or current_price <= 0:
                logger.warning(f"Không thể lấy giá hiện tại cho {symbol}, sử dụng giá mặc định")
                return self._get_minimum_safe_quantity(symbol)
                
            # Tính kích thước vị thế cơ bản
            base_size = risk_amount / current_price
            
            # Điều chỉnh kích thước vị thế để tính đến phí
            adjusted_size = FeeCalculator.adjust_quantity_for_fees(base_size, current_price, risk_percent)
            
            # Làm tròn số lượng theo quy tắc của Binance
            precision = self._get_quantity_precision(symbol)
            position_size = round(adjusted_size, precision)
            
            # Đảm bảo giá trị của lệnh đạt yêu cầu tối thiểu của Binance (5 USDT)
            min_notional = 5.0  # Giá trị tối thiểu của lệnh trên Binance là 5 USDT
            order_value = position_size * current_price
            
            if order_value < min_notional:
                # Tính lại kích thước để đạt giá trị tối thiểu, cộng thêm 5% để đảm bảo
                min_size = (min_notional * 1.05) / current_price
                # Làm tròn lại theo độ chính xác yêu cầu
                position_size = round(min_size, precision)
                logger.warning(f"Điều chỉnh kích thước vị thế từ {adjusted_size:.6f} lên {position_size:.6f} để đáp ứng yêu cầu tối thiểu")
            
            logger.debug(f"Kích thước vị thế đã tính: {position_size} (đã tính phí), giá trị ước tính: {position_size * current_price:.2f} USDT")
            return position_size if position_size > 0 else self._get_minimum_safe_quantity(symbol)
        except Exception as e:
            logger.error(f"Lỗi khi tính kích thước vị thế: {e}")
            return self._get_minimum_safe_quantity(symbol)
    
    def _get_minimum_safe_quantity(self, symbol):
        """Trả về kích thước vị thế tối thiểu an toàn cho symbol"""
        try:
            # Lấy giá hiện tại
            current_price = self.market_controller.get_current_price() if self.market_controller else 0
            if current_price is None or current_price <= 0:
                logger.warning(f"Không thể lấy giá hiện tại cho {symbol}, sử dụng giá trị mặc định an toàn")
                return 5.0  # Giá trị mặc định an toàn
            
            # Tính kích thước tối thiểu để đạt 6 USDT (thêm 20% để đảm bảo)
            min_notional = 6.0  # 5 USDT + 20% biên an toàn
            min_quantity = min_notional / current_price
            
            # Làm tròn theo độ chính xác yêu cầu
            precision = self._get_quantity_precision(symbol)
            safe_quantity = round(min_quantity, precision)
            
            logger.info(f"Sử dụng kích thước vị thế tối thiểu an toàn: {safe_quantity} ({safe_quantity * current_price:.2f} USDT)")
            return safe_quantity
        except Exception as e:
            logger.error(f"Lỗi khi tính kích thước tối thiểu an toàn: {e}")
            # Trả về một giá trị đủ lớn để vượt qua min_notional
            return 5.0
    
    def get_available_balance(self):
        """Lấy số dư khả dụng cho giao dịch"""
        try:
            if self.client is None or not hasattr(self.client, 'API_KEY') or not self.client.API_KEY:
                # Nếu không có kết nối API, sử dụng số dư mặc định
                logger.warning("Không có kết nối API, sử dụng số dư mặc định")
                return 1000.0

            if Config.DEMO_MODE:
                return 1000.0
            
            # Lấy thông tin tài khoản
            account_info = self.client.get_account()
            
            # Lấy số dư USDT khả dụng
            quote_currency = Config.TRADING_SYMBOL.replace(Config.TRADING_SYMBOL.rstrip('USDT'), '')
            if quote_currency == '':
                quote_currency = 'USDT'
                
            for balance in account_info['balances']:
                if balance['asset'] == quote_currency:
                    free_balance = float(balance['free'])
                    logger.debug(f"Số dư {quote_currency} khả dụng: {free_balance}")
                    return free_balance
            
            # Nếu không tìm thấy quote_currency
            logger.warning(f"Không tìm thấy số dư cho {quote_currency}, sử dụng số dư mặc định")
            return 1000.0
        except Exception as e:
            logger.error(f"Lỗi khi lấy số dư khả dụng: {e}")
            return 1000.0  # Giá trị mặc định an toàn
    
    def _get_quantity_precision(self, symbol):
        """Lấy độ chính xác của số lượng cho symbol"""
        try:
            if self.client is None:
                return 5
                
            info = self.client.get_symbol_info(symbol)
            if info is None:
                return 5
                
            for filter_item in info['filters']:
                if filter_item['filterType'] == 'LOT_SIZE':
                    step_size = float(filter_item['stepSize'])
                    precision = 0
                    while step_size < 1:
                        step_size *= 10
                        precision += 1
                    return precision
            
            return 5
        except Exception as e:
            logger.error(f"Error getting quantity precision: {e}")
            return 5
    
    def reset_positions(self):
        """Reset tất cả vị thế"""
        return self.position_manager.reset_positions()
    
    def update_risk_settings(self, stop_loss_percent=None, take_profit_percent=None, 
                             use_stop_loss=None, use_take_profit=None, use_trailing_stop=None):
        """Cập nhật cài đặt quản lý rủi ro cho các vị thế mới"""
        from config.settings import Config
        
        if stop_loss_percent is not None:
            Config.STOP_LOSS_PERCENT = stop_loss_percent
        
        if take_profit_percent is not None:
            Config.TAKE_PROFIT_PERCENT = take_profit_percent
        
        if use_stop_loss is not None:
            Config.USE_STOP_LOSS = use_stop_loss
        
        if use_take_profit is not None:
            Config.USE_TAKE_PROFIT = use_take_profit
        
        if use_trailing_stop is not None:
            Config.USE_TRAILING_STOP = use_trailing_stop
        
        logger.info("Đã cập nhật cài đặt quản lý rủi ro")
        return True

    def close_profitable_positions(self, symbol=None, min_profit_percent=0.5):
        """
        Đóng các vị thế có lời đạt mức lợi nhuận tối thiểu
        
        Args:
            symbol: Symbol cụ thể hoặc None để áp dụng cho tất cả vị thế
            min_profit_percent: Phần trăm lợi nhuận tối thiểu để đóng vị thế (mặc định 0.5%)
            
        Returns:
            int: Số vị thế đã đóng
        """
        # Lấy tất cả vị thế đang mở
        open_positions = self.get_open_positions(symbol)
        if not open_positions:
            logger.info("Không có vị thế nào đang mở để kiểm tra lợi nhuận")
            return 0
            
        # Lọc các vị thế có lời theo ngưỡng
        profitable_positions = [p for p in open_positions if p.pnl_percent >= min_profit_percent]
        
        if not profitable_positions:
            logger.info(f"Không có vị thế nào đạt ngưỡng lợi nhuận {min_profit_percent}%")
            return 0
            
        closed_count = 0
        positions_closed = []
        
        # Đóng các vị thế có lời
        for position in profitable_positions:
            # Lấy giá hiện tại cho symbol của vị thế
            current_price = self.market_controller.get_current_price(position.symbol) if self.market_controller else position.current_price
            
            # Đóng vị thế
            result = self.position_manager.close_position(position.position_id, current_price)
            if result:
                closed_count += 1
                positions_closed.append(f"{position.position_id[:6]} ({position.pnl_percent:.2f}%)")
        
        # Log kết quả
        if closed_count > 0:
            if symbol:
                logger.important(f"Đã đóng {closed_count} vị thế có lời cho {symbol}: {', '.join(positions_closed)}")
            else:
                logger.important(f"Đã đóng {closed_count} vị thế có lời: {', '.join(positions_closed)}")
        
        return closed_count

    def emergency_close_all_positions(self):
        """
        Đóng tất cả vị thế mở trong trường hợp khẩn cấp
        
        Returns:
            dict: Kết quả với thông tin về số vị thế đã đóng và chi tiết
        """
        # Lấy tất cả vị thế đang mở
        open_positions = self.get_open_positions()
        if not open_positions:
            logger.info("Không có vị thế nào đang mở để đóng khẩn cấp")
            return {'success': True, 'closed_count': 0, 'message': "Không có vị thế nào đang mở"}
        
        closed_count = 0
        failed_count = 0
        positions_closed = []
        positions_failed = []
        
        # Log thông báo khẩn cấp
        logger.critical("⚠️ ĐÓNG KHẨN CẤP: Đóng tất cả vị thế!")
        
        # Đóng tất cả vị thế
        for position in open_positions:
            try:
                # Lấy giá hiện tại cho symbol của vị thế
                current_price = self.market_controller.get_current_price(position.symbol) if self.market_controller else position.current_price
                
                # Đóng vị thế
                result = self.position_manager.close_position(position.position_id, current_price)
                if result:
                    closed_count += 1
                    positions_closed.append(f"{position.symbol}: {position.position_id[:6]} ({position.pnl_percent:.2f}%)")
                else:
                    failed_count += 1
                    positions_failed.append(f"{position.symbol}: {position.position_id[:6]}")
            except Exception as e:
                logger.error(f"Lỗi khi đóng khẩn cấp vị thế {position.position_id}: {e}")
                failed_count += 1
                positions_failed.append(f"{position.symbol}: {position.position_id[:6]} (lỗi)")
        
        # Tạo thông báo kết quả
        if closed_count > 0:
            logger.critical(f"✅ Đã đóng khẩn cấp {closed_count}/{len(open_positions)} vị thế")
            
        if failed_count > 0:
            logger.critical(f"❌ Không thể đóng {failed_count}/{len(open_positions)} vị thế")
        
        # Trả về kết quả chi tiết
        return {
            'success': failed_count == 0,
            'total_positions': len(open_positions),
            'closed_count': closed_count,
            'failed_count': failed_count,
            'positions_closed': positions_closed,
            'positions_failed': positions_failed,
            'message': f"Đã đóng {closed_count}/{len(open_positions)} vị thế. {failed_count} thất bại."
        }
        
    def smart_close_positions(self, symbol, current_price, sell_strength=0, sell_confidence=0):
        """
        Đóng vị thế một cách thông minh dựa trên độ mạnh của tín hiệu bán
        
        Args:
            symbol: Symbol của vị thế
            current_price: Giá hiện tại
            sell_strength: Độ mạnh của tín hiệu bán (thang điểm 0-10)
            sell_confidence: Độ tin cậy của tín hiệu (0-1)
            
        Returns:
            int: Số vị thế đã đóng
        """
        # Lấy các vị thế đang mở
        open_positions = self.get_open_positions(symbol)
        if not open_positions:
            logger.info(f"Không có vị thế nào đang mở cho {symbol} để đóng")
            return 0
            
        # Số lượng vị thế đóng mặc định
        positions_to_close = len(open_positions)
        
        # Quyết định tỷ lệ đóng vị thế dựa trên độ mạnh của tín hiệu bán
        if sell_strength < 5.0:  # Tín hiệu bán yếu
            # Nếu tín hiệu bán yếu, chỉ đóng vị thế lỗ nhất
            logger.warning(f"Tín hiệu BÁN yếu (độ mạnh: {sell_strength:.2f}/10), chỉ đóng vị thế lỗ nhất")
            positions_to_close = 1
            
            # Sắp xếp vị thế theo P&L tăng dần (lỗ nhất -> ít lỗ nhất)
            open_positions.sort(key=lambda p: p.pnl_percent)
            
        elif 5.0 <= sell_strength < 7.0:  # Tín hiệu bán trung bình
            # Nếu tín hiệu bán trung bình, đóng 50% vị thế
            close_ratio = 0.5
            positions_to_close = max(1, int(len(open_positions) * close_ratio))
            logger.warning(f"Tín hiệu BÁN trung bình (độ mạnh: {sell_strength:.2f}/10), đóng {positions_to_close}/{len(open_positions)} vị thế")
            
            # Sắp xếp vị thế theo P&L tăng dần (lỗ nhất -> ít lỗ nhất)
            open_positions.sort(key=lambda p: p.pnl_percent)
            
        else:  # Tín hiệu bán mạnh (>= 7.0)
            # Nếu tín hiệu bán mạnh, đóng tất cả vị thế
            logger.warning(f"Tín hiệu BÁN mạnh (độ mạnh: {sell_strength:.2f}/10), đóng tất cả {len(open_positions)} vị thế")
            
        # Đóng số lượng vị thế được quyết định
        closed_count = 0
        positions_closed = []
        
        # Đóng các vị thế đã chọn
        for position in open_positions[:positions_to_close]:
            result = self.position_manager.close_position(position.position_id, current_price)
            if result:
                closed_count += 1
                positions_closed.append(f"{position.position_id[:6]} ({position.pnl_percent:.2f}%)")
                
        if closed_count > 0:
            logger.important(f"Đóng {closed_count}/{positions_to_close} vị thế đã chọn: {', '.join(positions_closed)}")
        
        return closed_count
