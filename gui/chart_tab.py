from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
                            QLabel, QGroupBox, QRadioButton, QButtonGroup, QCheckBox,
                            QPushButton, QSplitter)
from PyQt5.QtCore import Qt, pyqtSignal, QPointF, QTimer
from pyqtgraph import PlotWidget, mkPen, mkBrush, InfiniteLine, DateAxisItem, AxisItem
import pyqtgraph as pg
import numpy as np
from datetime import datetime, timedelta
import time


# Tạo lớp AxisTime để hiển thị mốc thời gian chi tiết khi zoom
class TimeAxisItem(pg.AxisItem):
    def __init__(self, timestamps, *args, **kwargs):
        pg.AxisItem.__init__(self, *args, **kwargs)
        self.timestamps = timestamps
        self.update_time_formats()
    
    def update_time_formats(self):
        """Cập nhật định dạng thời gian dựa trên khoảng zoom"""
        self.format_detailed = '%H:%M:%S'
        self.format_normal = '%H:%M'
        self.format_date = '%d/%m %H:%M'

    def tickStrings(self, values, scale, spacing):
        """Trả về chuỗi thời gian cho các mốc trên trục X"""
        if not hasattr(self, 'timestamps') or len(self.timestamps) == 0:
            return ['']
            
        # Xác định mức độ zoom dựa vào spacing
        if spacing < 10:  # khi zoom vào nhiều (khoảng cách giữa các mốc nhỏ)
            fmt = self.format_detailed
        else:
            fmt = self.format_normal
                
        strings = []
        for val in values:
            try:
                val_int = int(val)
                if val_int >= 0 and val_int < len(self.timestamps):
                    timestamp_str = self.timestamps[val_int]
                    try:
                        # Xử lý trường hợp timestamp có nhiều định dạng khác nhau
                        if len(timestamp_str) > 8:  # Định dạng nhiều ký tự - có ngày
                            dt = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S")
                            s = dt.strftime(self.format_date)
                        else:
                            dt = datetime.strptime(timestamp_str, "%H:%M:%S" if ":" in timestamp_str else "%H:%M")
                            s = dt.strftime(fmt)
                    except:
                        s = timestamp_str
                else:
                    s = ""
            except:
                s = ""
            strings.append(s)
                
        return strings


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
            painter.drawRect(pg.QtCore.QRectF(t - w, open, w * 2, close - open))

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

        # Tạo biểu đồ với trục X tùy chỉnh
        self.plot_widget = PlotWidget()
        self.plot_widget.setBackground('w')
        self.plot_widget.showGrid(x=True, y=True)
        
        # Thiết lập các thuộc tính cho biểu đồ
        self.plot_widget.setMouseEnabled(x=True, y=True)  # Bật chức năng tương tác chuột
        self.plot_widget.setClipToView(True)              # Chỉ vẽ phần dữ liệu hiển thị
        self.plot_widget.enableAutoRange(x=False)         # Tắt auto range cho trục X để tùy chỉnh zoom
        
        # Thiết lập trục Y chi tiết hơn
        y_axis = self.plot_widget.getAxis('left')
        y_axis.setLabel('Giá')
        y_axis.enableAutoSIPrefix(False)  # Tắt tiền tố tự động (k, M, etc.)
        
        # Tạo nút điều khiển zoom
        controls_layout = QHBoxLayout()
        
        self.zoom_in_btn = QPushButton("Zoom +")
        self.zoom_in_btn.clicked.connect(self.zoom_in)
        controls_layout.addWidget(self.zoom_in_btn)
        
        self.zoom_out_btn = QPushButton("Zoom -")
        self.zoom_out_btn.clicked.connect(self.zoom_out)
        controls_layout.addWidget(self.zoom_out_btn)
        
        self.zoom_reset_btn = QPushButton("Reset Zoom")
        self.zoom_reset_btn.clicked.connect(self.reset_zoom)
        controls_layout.addWidget(self.zoom_reset_btn)
        
        # Hiển thị giá tại vị trí chuột
        self.crosshair_label = QLabel("Giá: ---, Thời gian: ---")
        controls_layout.addWidget(self.crosshair_label)
        
        layout.addLayout(controls_layout)

        # Thêm proxy để xử lý sự kiện chuột
        self.proxy = pg.SignalProxy(self.plot_widget.scene().sigMouseMoved, rateLimit=60, slot=self.mouse_moved)
        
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
        
        # Chỉ thị giá hiện tại
        self.price_line_indicator = pg.InfiniteLine(angle=0, movable=False, pen=pg.mkPen('b', width=1, style=Qt.DashLine))
        self.plot_widget.addItem(self.price_line_indicator, ignoreBounds=True)
        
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

        # Cập nhật TimeAxisItem với các mốc thời gian mới
        if hasattr(self.plot_widget, 'getAxis'):
            x_axis = self.plot_widget.getAxis('bottom')
            if hasattr(x_axis, 'update_time_formats'):
                x_axis.timestamps = self.times
            else:
                # Nếu không phải TimeAxisItem, thay thế bằng TimeAxisItem mới
                new_axis = TimeAxisItem(self.times, orientation='bottom')
                self.plot_widget.setAxisItems({'bottom': new_axis})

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

            # Đặt giá trị chỉ báo giá hiện tại
            if len(self.prices) > 0:
                current_price = self.prices[-1]
                self.price_line_indicator.setPos(current_price)

            # AutoRange để hiển thị toàn bộ dữ liệu
            self.reset_zoom()

    def set_chart_mode(self, mode):
        """Đặt chế độ hiển thị biểu đồ"""
        self.chart_mode = mode
        self.redraw_chart()

    def zoom_in(self):
        """Zoom in biểu đồ"""
        view_box = self.plot_widget.getViewBox()
        view_box.scaleBy((0.5, 0.5))
        
    def zoom_out(self):
        """Zoom out biểu đồ"""
        view_box = self.plot_widget.getViewBox()
        view_box.scaleBy((2, 2))
        
    def reset_zoom(self):
        """Reset zoom về mặc định để hiển thị toàn bộ dữ liệu"""
        self.plot_widget.autoRange()
        
    def mouse_moved(self, event):
        """Xử lý sự kiện di chuyển chuột để hiển thị giá và thời gian tại vị trí chuột"""
        try:
            pos = event[0]
            if self.plot_widget.sceneBoundingRect().contains(pos):
                mouse_point = self.plot_widget.getPlotItem().vb.mapSceneToView(pos)
                x, y = int(mouse_point.x()), mouse_point.y()
                
                # Hiển thị giá tại vị trí chuột
                time_str = "---"
                if 0 <= x < len(self.times):
                    time_str = self.times[x]
                
                self.crosshair_label.setText(f"Giá: {y:.2f}, Thời gian: {time_str}")
        except:
            # Xử lý lỗi nếu có
            pass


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
        
        # Thiết lập chức năng zoom và di chuyển
        self.plot_widget.setMouseEnabled(x=True, y=True)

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

        # AutoRange để hiển thị toàn bộ dữ liệu
        self.plot_widget.autoRange()


class ChartTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.update_timer = None  
        self.initUI()

    def initUI(self):
        layout = QVBoxLayout(self)

        # === Market Info Bar (compact) ===
        market_bar = QHBoxLayout()

        self.price_display = QLabel("--")
        self.price_display.setStyleSheet("font-size: 22px; font-weight: bold; color: #2980b9;")
        market_bar.addWidget(self.price_display)

        self.change_display = QLabel("--")
        self.change_display.setStyleSheet("font-size: 14px; font-weight: bold;")
        market_bar.addWidget(self.change_display)

        self.volume_display = QLabel("Vol: --")
        self.volume_display.setStyleSheet("font-size: 12px; color: #666;")
        market_bar.addWidget(self.volume_display)

        self.spread_display = QLabel("Spread: --")
        self.spread_display.setStyleSheet("font-size: 12px; color: #e67e22;")
        market_bar.addWidget(self.spread_display)

        self.signal_badge = QLabel("HOLD")
        self.signal_badge.setStyleSheet("""
            font-size: 14px; font-weight: bold; color: white;
            background-color: #95a5a6; padding: 4px 12px; border-radius: 4px;
        """)
        market_bar.addWidget(self.signal_badge)

        market_bar.addStretch(1)
        layout.addLayout(market_bar)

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

        controls_layout.addWidget(QLabel("Kiểu biểu đồ:"))
        self.chart_type_combo = QComboBox()
        self.chart_type_combo.addItems(["Đường", "Nến", "Cả hai"])
        self.chart_type_combo.currentIndexChanged.connect(self.change_chart_type)
        controls_layout.addWidget(self.chart_type_combo)

        # Tự động cập nhật
        self.auto_update_checkbox = QCheckBox("Tự động cập nhật")
        self.auto_update_checkbox.setChecked(True)
        self.auto_update_checkbox.stateChanged.connect(self.toggle_auto_update)
        controls_layout.addWidget(self.auto_update_checkbox)
        
        controls_layout.addStretch(1)

        layout.addLayout(controls_layout)

        # Tạo splitter để có thể điều chỉnh kích thước giữa biểu đồ chính và biểu đồ tín hiệu
        splitter = QSplitter(Qt.Vertical)
        
        # Biểu đồ chính
        self.chart = ChartWidget("Biểu đồ")
        splitter.addWidget(self.chart)

        # Biểu đồ tín hiệu
        self.signal_marker = SignalMarker()
        splitter.addWidget(self.signal_marker)
        
        # Đặt tỷ lệ ban đầu giữa biểu đồ chính và biểu đồ tín hiệu (80/20)
        splitter.setSizes([400, 100])
        
        layout.addWidget(splitter)

        # Cập nhật dữ liệu ban đầu
        self.update_chart()
        
        # Bắt đầu auto-update
        self.start_updates()

    def update_chart(self):
        timeframe = self.get_current_timeframe()
        candle_count = self.get_current_candle_count()

        # Lấy dữ liệu từ bot controller
        chart_data = self.bot_controller.get_chart_data(timeframe, candle_count, include_ohlc=True)
        self.chart.update_chart(chart_data)

        signal_data = self.bot_controller.get_signal_data(timeframe, candle_count)
        self.signal_marker.update_signals(signal_data)

        # Cập nhật market info bar
        self._update_market_bar()

    def _update_market_bar(self):
        """Cập nhật thanh thông tin thị trường compact"""
        try:
            md = self.bot_controller.get_market_data()
            ad = self.bot_controller.get_analysis_data()

            if md:
                price = md.get('price', 0)
                self.price_display.setText(f"${price:.6f}")

                change = md.get('price_change_percent', 0)
                if change > 0:
                    self.change_display.setText(f"+{change:.2f}%")
                    self.change_display.setStyleSheet("font-size: 14px; font-weight: bold; color: #27ae60;")
                elif change < 0:
                    self.change_display.setText(f"{change:.2f}%")
                    self.change_display.setStyleSheet("font-size: 14px; font-weight: bold; color: #e74c3c;")
                else:
                    self.change_display.setText("0.00%")

                vol = md.get('volume', 0)
                self.volume_display.setText(f"Vol: {vol:.1f}")

                # Spread estimate from high-low range
                high = md.get('high', price)
                low = md.get('low', price)
                if price > 0:
                    spread_est = (high - low) / price * 100
                    self.spread_display.setText(f"Spread~: {spread_est:.3f}%")

            if ad:
                signal = ad.get('signal', 'HOLD')
                self.signal_badge.setText(signal)
                if signal == 'BUY':
                    self.signal_badge.setStyleSheet(
                        "font-size: 14px; font-weight: bold; color: white; "
                        "background-color: #27ae60; padding: 4px 12px; border-radius: 4px;")
                elif signal == 'SELL':
                    self.signal_badge.setStyleSheet(
                        "font-size: 14px; font-weight: bold; color: white; "
                        "background-color: #e74c3c; padding: 4px 12px; border-radius: 4px;")
                else:
                    self.signal_badge.setStyleSheet(
                        "font-size: 14px; font-weight: bold; color: white; "
                        "background-color: #95a5a6; padding: 4px 12px; border-radius: 4px;")
        except Exception:
            pass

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
        
    def toggle_auto_update(self, state):
        if state == Qt.Checked:
            self.start_updates()
        else:
            self.stop_updates()
    
    def start_updates(self):
        """Bắt đầu cập nhật tự động"""
        if not self.update_timer:
            self.update_timer = QTimer()
            self.update_timer.timeout.connect(self.update_chart)
        
        # Cập nhật mỗi 10 giây
        self.update_timer.start(10000)
    
    def stop_updates(self):
        """Dừng cập nhật tự động"""
        if self.update_timer:
            self.update_timer.stop()
