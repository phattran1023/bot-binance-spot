from config.settings import Config

class FeeCalculator:
    """Tính toán phí giao dịch cho các lệnh mua/bán"""
    
    @staticmethod
    def calculate_buy_fee(quantity, price, fee_type='taker'):
        """Tính phí mua và kích thước thực tế nhận được sau khi trừ phí"""
        fee_rate = Config.TRADING_FEES.get(fee_type, Config.TRADING_FEES['default'])
        
        # Tổng giá trị giao dịch
        total_value = quantity * price
        
        # Phí giao dịch
        fee_amount = total_value * fee_rate
        
        # Giá trị thực nhận được sau phí
        effective_quantity = quantity - (fee_amount / price)
        
        return {
            'original_quantity': quantity,
            'effective_quantity': effective_quantity,
            'fee_amount': fee_amount,
            'fee_coin': 'Quote',  # Phí tính bằng quote currency (e.g., USDT)
            'fee_rate': fee_rate
        }
    
    @staticmethod
    def calculate_sell_fee(quantity, price, fee_type='taker'):
        """Tính phí bán và số tiền thực tế nhận được sau khi trừ phí"""
        fee_rate = Config.TRADING_FEES.get(fee_type, Config.TRADING_FEES['default'])
        
        # Tổng giá trị giao dịch
        total_value = quantity * price
        
        # Phí giao dịch
        fee_amount = total_value * fee_rate
        
        # Giá trị thực nhận được sau phí
        effective_value = total_value - fee_amount
        
        return {
            'original_value': total_value,
            'effective_value': effective_value,
            'fee_amount': fee_amount,
            'fee_coin': 'Quote',
            'fee_rate': fee_rate
        }
    
    @staticmethod
    def adjust_quantity_for_fees(quantity, price, risk_percent):
        """Điều chỉnh kích thước lệnh để tính đến phí giao dịch"""
        fee_rate = Config.TRADING_FEES.get('taker', Config.TRADING_FEES['default'])
        
        # Giảm kích thước vị thế để bù phí mua và bán
        total_fee_factor = 1 + (fee_rate * 2)  # Nhân 2 vì có cả phí mua và bán
        
        adjusted_quantity = quantity / total_fee_factor
        
        return adjusted_quantity
