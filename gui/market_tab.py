from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout,
                             QGroupBox, QFrame, QScrollArea, QSizePolicy,QPushButton)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPalette
from gui.utils import StyleSheet, add_help_button
import pyqtgraph as pg
import numpy as np

class MarketTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
        # Cập nhật dữ liệu mỗi 3 giây
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(3000)
        
        # Gọi lần đầu tiên để hiển thị dữ liệu ban đầu
        self.update_data()
    
    def initUI(self):
        # Sử dụng QVBoxLayout làm layout chính
        main_layout = QVBoxLayout(self)
        main_layout.setSpacing(20)
        
        # ===== PHẦN 1: HEADER =====
        header_layout = QHBoxLayout()
        
        # Tiêu đề và nút trợ giúp
        title_label = QLabel("Thông tin thị trường")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.market")
        
        header_layout.addStretch()
        main_layout.addLayout(header_layout)
        
        # ===== PHẦN 2: THÔNG TIN GIÁ CẢ CHÍNH =====
        # Tạo widget hiển thị giá hiện tại nổi bật
        price_widget = self._create_price_widget()
        main_layout.addWidget(price_widget)
        
        # ===== PHẦN 3: THÔNG TIN CHI TIẾT & BIỂU ĐỒ =====
        # Sử dụng QHBoxLayout để chia thành 2 phần
        details_chart_layout = QHBoxLayout()
        
        # Phần bên trái: Thông tin chi tiết
        details_widget = self._create_details_widget()
        details_chart_layout.addWidget(details_widget, 1)  # Tỷ lệ 1
        
        # Phần bên phải: Biểu đồ tóm tắt (mini chart)
        chart_widget = self._create_chart_widget()
        details_chart_layout.addWidget(chart_widget, 2)  # Tỷ lệ 2
        
        main_layout.addLayout(details_chart_layout)
        
        # ===== PHẦN 4: BIỂU ĐỒ THANH KHOẢN & PHÂN TÍCH =====
        secondary_layout = QHBoxLayout()
        
        # Widget thanh khoản
        liquidity_widget = self._create_liquidity_widget()
        secondary_layout.addWidget(liquidity_widget)
        
        # Widget phân tích
        analysis_widget = self._create_analysis_widget()
        secondary_layout.addWidget(analysis_widget)
        
        main_layout.addLayout(secondary_layout)
        
        # Thêm stretch để đảm bảo các widget ở phía trên
        main_layout.addStretch()
    
    def _create_price_widget(self):
        """Tạo widget hiển thị giá hiện tại nổi bật với các chỉ báo trực quan"""
        price_group = QGroupBox("Giá thị trường")
        price_group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        
        price_layout = QHBoxLayout(price_group)
        
        # Tạo widget thông tin chính
        self.symbol_label = QLabel("BTCUSDT")
        self.symbol_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        
        # Giá hiện tại - hiển thị lớn và nổi bật
        self.price_label = QLabel("$0.00")
        self.price_label.setStyleSheet("""
            font-size: 28px; 
            font-weight: bold; 
            color: #2980b9;
            padding: 5px;
            border-radius: 5px;
        """)
        
        # Phần trăm thay đổi
        self.change_percent_label = QLabel("0.00%")
        self.change_percent_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #27ae60;")
        
        # Khối lượng 24h
        self.volume_label = QLabel("Volume: 0.00")
        
        # Layout cho thông tin giá
        price_info_layout = QVBoxLayout()
        price_info_layout.addWidget(self.symbol_label)
        price_info_layout.addWidget(self.price_label)
        
        change_layout = QHBoxLayout()
        change_layout.addWidget(self.change_percent_label)
        change_layout.addStretch()
        price_info_layout.addLayout(change_layout)
        
        price_info_layout.addWidget(self.volume_label)
        
        # Thêm vào layout chính
        price_layout.addLayout(price_info_layout)
        
        # Thêm visualizations phía bên phải
        visualization_layout = QVBoxLayout()
        
        # Add sparkline - dùng pyqtgraph
        self.sparkline = pg.PlotWidget(background='w')
        self.sparkline.setFixedHeight(70)
        self.sparkline.setFixedWidth(200)
        self.sparkline.getPlotItem().hideAxis('left')
        self.sparkline.getPlotItem().hideAxis('bottom')
        self.sparkline.setXRange(0, 30)
        
        # Dữ liệu mẫu cho sparkline
        x = np.arange(30)
        y = np.random.normal(size=30).cumsum()
        self.sparkline_data = self.sparkline.plot(x, y, pen=pg.mkPen(color='#2980b9', width=2))
        
        visualization_layout.addWidget(self.sparkline)
        
        # Thêm giá cao/thấp 24h
        high_low_frame = QFrame()
        high_low_frame.setFrameShape(QFrame.StyledPanel)
        high_low_layout = QGridLayout(high_low_frame)
        
        high_low_layout.addWidget(QLabel("Cao 24h:"), 0, 0)
        self.high_label = QLabel("$0.00")
        self.high_label.setStyleSheet("color: #27ae60; font-weight: bold;")
        high_low_layout.addWidget(self.high_label, 0, 1)
        
        high_low_layout.addWidget(QLabel("Thấp 24h:"), 1, 0)
        self.low_label = QLabel("$0.00")
        self.low_label.setStyleSheet("color: #e74c3c; font-weight: bold;")
        high_low_layout.addWidget(self.low_label, 1, 1)
        
        visualization_layout.addWidget(high_low_frame)
        
        # Thêm vào layout chính
        price_layout.addLayout(visualization_layout)
        price_layout.addStretch(1)
        
        return price_group
    
    def _create_details_widget(self):
        """Tạo widget hiển thị thông tin chi tiết về thị trường"""
        details_group = QGroupBox("Thông tin chi tiết")
        
        grid_layout = QGridLayout(details_group)
        grid_layout.setColumnStretch(1, 1)
        
        # Thông tin cơ bản
        row = 0
        grid_layout.addWidget(QLabel("Cặp giao dịch:"), row, 0)
        self.trading_pair_label = QLabel("-")
        self.trading_pair_label.setStyleSheet("font-weight: bold;")
        grid_layout.addWidget(self.trading_pair_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Giá mở cửa 24h:"), row, 0)
        self.open_price_label = QLabel("-")
        grid_layout.addWidget(self.open_price_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Biến động 24h:"), row, 0)
        self.volatility_label = QLabel("-")
        grid_layout.addWidget(self.volatility_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Khối lượng 24h:"), row, 0)
        self.volume_24h_label = QLabel("-")
        grid_layout.addWidget(self.volume_24h_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Khối lượng USDT 24h:"), row, 0)
        self.quote_volume_label = QLabel("-")
        grid_layout.addWidget(self.quote_volume_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Số lượng giao dịch:"), row, 0)
        self.trades_count_label = QLabel("-")
        grid_layout.addWidget(self.trades_count_label, row, 1)
        
        row += 1
        grid_layout.addWidget(QLabel("Chênh lệch mua/bán:"), row, 0)
        self.buy_sell_ratio_label = QLabel("-")
        grid_layout.addWidget(self.buy_sell_ratio_label, row, 1)
        
        # Thêm stretch để đẩy nội dung lên trên
        grid_layout.setRowStretch(row + 1, 1)
        
        return details_group
    
    def _create_chart_widget(self):
        """Tạo widget biểu đồ tóm tắt"""
        chart_group = QGroupBox("Biểu đồ giá")
        chart_layout = QVBoxLayout(chart_group)
        
        # Tạo biểu đồ sử dụng pyqtgraph
        self.price_chart = pg.PlotWidget(background='w')
        self.price_chart.setMinimumHeight(200)
        self.price_chart.showGrid(x=True, y=True, alpha=0.3)
        
        # Thiết lập trục Y và trục X
        self.price_chart.getAxis('left').setLabel('Giá')
        self.price_chart.getAxis('bottom').setLabel('Thời gian')
        
        # Dữ liệu mẫu
        x = np.arange(100)
        y = np.random.normal(size=100).cumsum()
        
        # Tạo đường biểu đồ
        self.price_line = self.price_chart.plot(x, y, pen=pg.mkPen(color='#2980b9', width=2))
        
        chart_layout.addWidget(self.price_chart)
        
        # Thêm các nút cho các khung thời gian
        timeframe_layout = QHBoxLayout()
        
        for tf in ["5m", "15m", "1h", "4h", "1d"]:
            btn = QPushButton(tf)
            btn.setFixedWidth(40)
            btn.clicked.connect(lambda checked, tf=tf: self._change_timeframe(tf))
            timeframe_layout.addWidget(btn)
        
        chart_layout.addLayout(timeframe_layout)
        
        return chart_group
    
    def _change_timeframe(self, timeframe):
        """Thay đổi khung thời gian của biểu đồ"""
        # Chức năng thay đổi timeframe của biểu đồ
        # Trong triển khai thực tế, bạn sẽ lấy dữ liệu mới ở đây
        self.update_data()
    
    def _create_liquidity_widget(self):
        """Tạo widget hiển thị thông tin thanh khoản"""
        liquidity_group = QGroupBox("Thanh khoản & Sổ lệnh")
        liquidity_layout = QVBoxLayout(liquidity_group)
        
        # Tạo visualization cho order book
        self.order_book_chart = pg.PlotWidget(background='w')
        self.order_book_chart.setFixedHeight(150)
        self.order_book_chart.showGrid(x=False, y=True, alpha=0.3)
        
        # Ẩn trục x
        self.order_book_chart.getAxis('bottom').setStyle(showValues=False)
        self.order_book_chart.getAxis('left').setLabel('Giá')
        
        # Dữ liệu mẫu cho order book
        price_levels = np.linspace(-10, 10, 20)
        asks = np.exp(-price_levels[price_levels > 0] * 0.3)
        bids = np.exp(-np.abs(price_levels[price_levels <= 0]) * 0.3)
        
        # Vẽ asks và bids
        self.ask_bars = pg.BarGraphItem(x=price_levels[price_levels > 0], height=asks, width=0.8, brush='r')
        self.bid_bars = pg.BarGraphItem(x=price_levels[price_levels <= 0], height=bids, width=0.8, brush='g')
        
        self.order_book_chart.addItem(self.ask_bars)
        self.order_book_chart.addItem(self.bid_bars)
        
        liquidity_layout.addWidget(self.order_book_chart)
        
        # Thông tin thanh khoản
        liquidity_info_layout = QGridLayout()
        
        liquidity_info_layout.addWidget(QLabel("Spread:"), 0, 0)
        self.spread_label = QLabel("0.01%")
        liquidity_info_layout.addWidget(self.spread_label, 0, 1)
        
        liquidity_info_layout.addWidget(QLabel("Độ sâu sổ lệnh:"), 1, 0)
        self.depth_label = QLabel("100 BTC")
        liquidity_info_layout.addWidget(self.depth_label, 1, 1)
        
        liquidity_info_layout.addWidget(QLabel("Điểm thanh khoản:"), 2, 0)
        self.liquidity_score_label = QLabel("75/100")
        liquidity_info_layout.addWidget(self.liquidity_score_label, 2, 1)
        
        liquidity_layout.addLayout(liquidity_info_layout)
        
        return liquidity_group
    
    def _create_analysis_widget(self):
        """Tạo widget hiển thị phân tích thị trường"""
        analysis_group = QGroupBox("Phân tích kỹ thuật")
        analysis_layout = QVBoxLayout(analysis_group)
        
        # Các chỉ báo kỹ thuật
        indicators_grid = QGridLayout()
        
        indicators_grid.addWidget(QLabel("MA Short (9):"), 0, 0)
        self.ma_short_label = QLabel("-")
        indicators_grid.addWidget(self.ma_short_label, 0, 1)
        
        indicators_grid.addWidget(QLabel("MA Long (21):"), 1, 0)
        self.ma_long_label = QLabel("-")
        indicators_grid.addWidget(self.ma_long_label, 1, 1)
        
        indicators_grid.addWidget(QLabel("RSI (14):"), 2, 0)
        self.rsi_label = QLabel("-")
        indicators_grid.addWidget(self.rsi_label, 2, 1)
        
        indicators_grid.addWidget(QLabel("MACD:"), 3, 0)
        self.macd_label = QLabel("-")
        indicators_grid.addWidget(self.macd_label, 3, 1)
        
        indicators_grid.addWidget(QLabel("Bollinger Bands:"), 4, 0)
        self.bb_label = QLabel("-")
        indicators_grid.addWidget(self.bb_label, 4, 1)
        
        analysis_layout.addLayout(indicators_grid)
        
        # Tín hiệu tổng thể
        signal_frame = QFrame()
        signal_frame.setFrameShape(QFrame.StyledPanel)
        signal_frame.setStyleSheet("background-color: #f0f0f0; border-radius: 5px;")
        
        signal_layout = QVBoxLayout(signal_frame)
        
        signal_title = QLabel("TÍN HIỆU")
        signal_title.setAlignment(Qt.AlignCenter)
        signal_title.setStyleSheet("font-weight: bold;")
        signal_layout.addWidget(signal_title)
        
        self.signal_label = QLabel("HOLD")
        self.signal_label.setAlignment(Qt.AlignCenter)
        self.signal_label.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #E67E22;
            padding: 5px;
        """)
        signal_layout.addWidget(self.signal_label)
        
        self.signal_strength_label = QLabel("Độ tin cậy: 50%")
        self.signal_strength_label.setAlignment(Qt.AlignCenter)
        signal_layout.addWidget(self.signal_strength_label)
        
        analysis_layout.addWidget(signal_frame)
        
        # Thêm khoảng trống
        analysis_layout.addStretch()
        
        return analysis_group
    
    def update_data(self):
        """Cập nhật dữ liệu thị trường từ bot_controller"""
        try:
            # Lấy dữ liệu từ bot_controller
            market_data = self.bot_controller.get_market_data()
            analysis_data = self.bot_controller.get_analysis_data()
            chart_data = self.bot_controller.get_chart_data(timeframe="1m", candle_count=100)
            
            # Kiểm tra dữ liệu thị trường
            if market_data:
                # Cập nhật thông tin giá cả
                symbol = market_data.get('symbol', 'UNKNOWN')
                self.symbol_label.setText(symbol)
                
                price = market_data.get('price', 0)
                self.price_label.setText(f"${price:.6f}")
                
                price_change_percent = market_data.get('price_change_percent', 0)
                change_text = f"{price_change_percent:.2f}%"
                
                # Đổi màu tùy theo giá trị âm/dương
                if price_change_percent > 0:
                    change_text = "+" + change_text
                    self.change_percent_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #27ae60;")
                elif price_change_percent < 0:
                    self.change_percent_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #e74c3c;")
                else:
                    self.change_percent_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #7f8c8d;")
                    
                self.change_percent_label.setText(change_text)
                
                # Thông tin khối lượng
                volume = market_data.get('volume', 0)
                self.volume_label.setText(f"Volume: {volume:.2f}")
                
                # Giá cao/thấp
                high = market_data.get('high', 0)
                low = market_data.get('low', 0)
                self.high_label.setText(f"${high:.6f}")
                self.low_label.setText(f"${low:.6f}")
                
                # Thông tin chi tiết
                self.trading_pair_label.setText(symbol)
                self.open_price_label.setText(f"${price - market_data.get('price_change', 0):.6f}")
                
                # Biến động tính bằng phần trăm chênh lệch giữa giá cao nhất và thấp nhất
                volatility = ((high - low) / low) * 100 if low > 0 else 0
                self.volatility_label.setText(f"{volatility:.2f}%")
                
                self.volume_24h_label.setText(f"{volume:.2f}")
                self.quote_volume_label.setText(f"{market_data.get('quote_volume', 0):.2f} USDT")
                self.trades_count_label.setText(f"{market_data.get('trades', 0)}")
                
                # Giả định MACD
                self.buy_sell_ratio_label.setText("1.25")
            
            # Kiểm tra dữ liệu phân tích
            if analysis_data:
                # Cập nhật các chỉ báo
                self.ma_short_label.setText(f"{analysis_data.get('short_ma', 0):.6f}")
                self.ma_long_label.setText(f"{analysis_data.get('long_ma', 0):.6f}")
                self.rsi_label.setText(f"{analysis_data.get('rsi', 0):.2f}")
                
                # MACD
                macd_value = analysis_data.get('macd', 0)
                macd_signal = analysis_data.get('macd_signal', 0)
                if macd_value > macd_signal:
                    self.macd_label.setText(f"{macd_value:.6f} > {macd_signal:.6f}")
                    self.macd_label.setStyleSheet("color: #27ae60;")
                elif macd_value < macd_signal:
                    self.macd_label.setText(f"{macd_value:.6f} < {macd_signal:.6f}")
                    self.macd_label.setStyleSheet("color: #e74c3c;")
                else:
                    self.macd_label.setText(f"{macd_value:.6f} = {macd_signal:.6f}")
                    self.macd_label.setStyleSheet("color: #7f8c8d;")
                
                # Tín hiệu
                signal = analysis_data.get('signal', 'HOLD')
                self.signal_label.setText(signal)
                
                # Đổi màu tùy theo tín hiệu
                if signal == 'BUY':
                    self.signal_label.setStyleSheet("""
                        font-size: 18px;
                        font-weight: bold;
                        color: #27ae60;
                        padding: 5px;
                    """)
                elif signal == 'SELL':
                    self.signal_label.setStyleSheet("""
                        font-size: 18px;
                        font-weight: bold;
                        color: #e74c3c;
                        padding: 5px;
                    """)
                else:
                    self.signal_label.setStyleSheet("""
                        font-size: 18px;
                        font-weight: bold;
                        color: #E67E22;
                        padding: 5px;
                    """)
                
                # Độ tin cậy
                confidence = analysis_data.get('confidence', 0.5) * 100
                self.signal_strength_label.setText(f"Độ tin cậy: {confidence:.0f}%")
            
            # Cập nhật biểu đồ nếu có dữ liệu
            if chart_data and 'prices' in chart_data and chart_data['prices']:
                prices = chart_data['prices']
                self.price_line.setData(range(len(prices)), prices)
                
                # Cũng cập nhật sparkline
                if len(prices) > 30:
                    self.sparkline_data.setData(range(30), prices[-30:])
                else:
                    self.sparkline_data.setData(range(len(prices)), prices)
            
            # Thông tin thanh khoản (giả định cho demo UI)
            # Trong triển khai thực tế, bạn sẽ lấy dữ liệu thực từ bot_controller
            self.spread_label.setText("0.01%")
            self.depth_label.setText("125.45 BTC")
            self.liquidity_score_label.setText("75/100")
            
            # Cập nhật Bollinger Bands
            self.bb_label.setText("Giá trong dải Bollinger")
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"Error updating market data: {e}")
        
    def showEvent(self, event):
        """Khi widget được hiển thị, cập nhật dữ liệu và khởi động timer"""
        super().showEvent(event)
        self.update_data()  # Cập nhật ngay lập tức
        self.timer.start(3000)  # Cập nhật mỗi 3 giây
        
    def hideEvent(self, event):
        """Khi widget bị ẩn, dừng timer để tiết kiệm tài nguyên"""
        super().hideEvent(event)
        self.timer.stop()

# Thêm class cho button timeframe
class QPushButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""
            QPushButton {
                background-color: #f0f0f0;
                border: 1px solid #ccc;
                border-radius: 3px;
                padding: 3px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:pressed {
                background-color: #2980b9;
                color: white;
            }
        """)
