from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox, 
                            QLabel, QGroupBox, QRadioButton, QButtonGroup, QCheckBox)
from PyQt5.QtCore import Qt, pyqtSignal
from pyqtgraph import PlotWidget, mkPen, mkBrush, InfiniteLine
import pyqtgraph as pg
import numpy as np
from datetime import datetime, timedelta

# Tạo lớp CandlestickItem để vẽ biểu đồ nến
class CandlestickItem(pg.GraphicsObject):
    def __init__(self, data):
        pg.GraphicsObject.__init__(self)
        self.data = data
        self.picture = None
        self.generatePicture()
        
    def generatePicture(self):
        self.picture = pg.QtGui.QPicture()
        painter = pg.QtGui.QPainter(self.picture)
        
        w = 0.4  # Chiều rộng của nến
        for (t, open, high, low, close) in self.data:
            if close > open:
                # Nến tăng - màu xanh
                color = pg.mkColor('g')
            else:
                # Nến giảm - màu đỏ
                color = pg.mkColor('r')
                
            painter.setPen(pg.mkPen(color))
            painter.setBrush(pg.mkBrush(color))
            
            # Vẽ thân nến
            painter.drawRect(pg.QtCore.QRectF(t-w, open, w*2, close-open))
            
            # Vẽ bóng nến
            painter.setPen(pg.mkPen(color))
            painter.drawLine(pg.QtCore.QPointF(t, low), pg.QtCore.QPointF(t, high))
        
        painter.end()
    
    def paint(self, p, *args):
        p.drawPicture(0, 0, self.picture)
    
    def boundingRect(self):
        return pg.QtCore.QRectF(self.picture.boundingRect())

class ChartWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo biểu đồ
        self.plot_widget = PlotWidget()
        self.plot_widget.setBackground('w')
        self.plot_widget.showGrid(x=True, y=True)
        self.plot_widget.setLabel('left', 'Giá')
        self.plot_widget.setLabel('bottom', 'Thời gian')
        
        # Các đường cho biểu đồ
        self.price_line = self.plot_widget.plot(pen=mkPen(color='#1c71d8', width=2), name="Giá")
        self.short_ma_line = self.plot_widget.plot(pen=mkPen(color='#c01c28', width=1), name="MA ngắn")
        self.long_ma_line = self.plot_widget.plot(pen=mkPen(color='#26a269', width=1), name="MA dài")
        
        # Biểu đồ nến
        self.candle_item = None
        
        # Dữ liệu ban đầu
        self.times = []
        self.prices = []
        self.short_mas = []
        self.long_mas = []
        self.ohlc_data = []  # Dữ liệu OHLC cho biểu đồ nến
        
        # Chế độ hiển thị
        self.chart_mode = "line"  # line, candle, both
        
        layout.addWidget(self.plot_widget)
        
    def update_chart(self, chart_data):
        if not chart_data or not chart_data.get('timestamps'):
            return
            
        self.times = chart_data.get('timestamps', [])
        self.prices = chart_data.get('prices', [])
        self.short_mas = chart_data.get('short_mas', [])
        self.long_mas = chart_data.get('long_mas', [])
        
        # Lấy dữ liệu OHLC nếu có
        self.ohlc_data = chart_data.get('ohlc_data', [])
        
        # Vẽ lại biểu đồ dựa vào mode
        self.redraw_chart()
        
    def redraw_chart(self):
        """Vẽ lại biểu đồ dựa vào chế độ hiển thị"""
        # Xóa item cũ
        if self.candle_item:
            self.plot_widget.removeItem(self.candle_item)
            self.candle_item = None
        
        # Xóa các đường
        self.price_line.clear()
        self.short_ma_line.clear()
        self.long_ma_line.clear()
        
        if len(self.times) > 0:
            x_values = list(range(len(self.times)))
            
            if self.chart_mode in ["line", "both"]:
                # Vẽ biểu đồ đường
                self.price_line.setData(x=x_values, y=self.prices)
                
                if len(self.short_mas) > 0:
                    self.short_ma_line.setData(x=x_values[-len(self.short_mas):], 
                                              y=self.short_mas)
                
                if len(self.long_mas) > 0:
                    self.long_ma_line.setData(x=x_values[-len(self.long_mas):], 
                                             y=self.long_mas)
            
            if self.chart_mode in ["candle", "both"] and self.ohlc_data:
                # Vẽ biểu đồ nến
                data = []
                for i, (timestamp, ohlc) in enumerate(zip(x_values, self.ohlc_data)):
                    open_price, high, low, close = ohlc
                    data.append((i, open_price, high, low, close))
                
                self.candle_item = CandlestickItem(data)
                self.plot_widget.addItem(self.candle_item)
                
                # Nếu ở chế độ only candle, ẩn biểu đồ đường
                if self.chart_mode == "candle":
                    self.price_line.clear()
                    
            # Cập nhật trục x với nhãn thời gian
            ticks = []
            for i, t in enumerate(self.times):
                if i % 5 == 0:  # Hiển thị mỗi 5 điểm để tránh chen chúc
                    ticks.append((i, t))
            
            self.plot_widget.getAxis('bottom').setTicks([ticks])
    
    def set_chart_mode(self, mode):
        """Đặt chế độ hiển thị biểu đồ"""
        self.chart_mode = mode
        self.redraw_chart()


class SignalMarker(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        self.plot_widget = PlotWidget()
        self.plot_widget.setBackground('w')
        self.plot_widget.showGrid(x=True, y=True)
        self.plot_widget.setMaximumHeight(150)
        
        layout.addWidget(self.plot_widget)
        
    def update_signals(self, signal_data):
        self.plot_widget.clear()
        
        if not signal_data:
            return
        
        times = signal_data.get('timestamps', [])
        buys = signal_data.get('buys', [])
        sells = signal_data.get('sells', [])
        
        # Vẽ các điểm mua
        for i, price in enumerate(buys):
            if price > 0:  # Nếu có tín hiệu mua
                self.plot_widget.plot([i], [price], pen=None, 
                                     symbol='t', symbolPen=None, 
                                     symbolBrush='g', symbolSize=10)
        
        # Vẽ các điểm bán
        for i, price in enumerate(sells):
            if price > 0:  # Nếu có tín hiệu bán
                self.plot_widget.plot([i], [price], pen=None, 
                                     symbol='t1', symbolPen=None, 
                                     symbolBrush='r', symbolSize=10)


class ChartTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo controls cho biểu đồ
        controls_layout = QHBoxLayout()
        
        # Khung thời gian
        controls_layout.addWidget(QLabel("Khung thời gian:"))
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(["1 phút", "5 phút", "15 phút", "1 giờ", "4 giờ", "1 ngày"])
        self.timeframe_combo.currentIndexChanged.connect(self.change_timeframe)
        controls_layout.addWidget(self.timeframe_combo)
        
        # Số nến
        controls_layout.addWidget(QLabel("Số nến:"))
        self.candle_count_combo = QComboBox()
        self.candle_count_combo.addItems(["50", "100", "200", "500"])
        self.candle_count_combo.currentIndexChanged.connect(self.change_candle_count)
        controls_layout.addWidget(self.candle_count_combo)
        
        # Chọn loại biểu đồ
        controls_layout.addWidget(QLabel("Kiểu biểu đồ:"))
        self.chart_type_combo = QComboBox()
        self.chart_type_combo.addItems(["Đường", "Nến", "Cả hai"])
        self.chart_type_combo.currentIndexChanged.connect(self.change_chart_type)
        controls_layout.addWidget(self.chart_type_combo)
        
        controls_layout.addStretch(1)
        
        layout.addLayout(controls_layout)
        
        # Biểu đồ chính
        self.chart = ChartWidget("Biểu đồ")
        layout.addWidget(self.chart, stretch=4)
        
        # Biểu đồ tín hiệu
        self.signal_marker = SignalMarker()
        layout.addWidget(self.signal_marker, stretch=1)
        
        # Cập nhật dữ liệu ban đầu
        self.update_chart()
        
    def update_chart(self):
        timeframe = self.get_current_timeframe()
        candle_count = self.get_current_candle_count()
        
        # Lấy dữ liệu từ bot controller
        chart_data = self.bot_controller.get_chart_data(timeframe, candle_count, include_ohlc=True)
        self.chart.update_chart(chart_data)
        
        signal_data = self.bot_controller.get_signal_data(timeframe, candle_count)
        self.signal_marker.update_signals(signal_data)
        
    def change_timeframe(self, index):
        self.update_chart()
        
    def change_candle_count(self, index):
        self.update_chart()
        
    def change_chart_type(self, index):
        chart_modes = ["line", "candle", "both"]
        self.chart.set_chart_mode(chart_modes[index])
        
    def get_current_timeframe(self):
        timeframe_map = {
            0: "1m",
            1: "5m",
            2: "15m",
            3: "1h",
            4: "4h",
            5: "1d"
        }
        return timeframe_map.get(self.timeframe_combo.currentIndex(), "1m")
        
    def get_current_candle_count(self):
        return int(self.candle_count_combo.currentText())
