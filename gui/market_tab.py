from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, 
                           QTableWidget, QTableWidgetItem, QPushButton, QHeaderView,
                           QFileDialog, QMessageBox)  # Thêm QFileDialog và QMessageBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
import pandas as pd
from datetime import datetime
from gui.utils import add_help_button, create_label

class MarketInfoWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        info_layout = QHBoxLayout()
        
        # Cột thông tin bên trái
        left_layout = QVBoxLayout()
        self.symbol_label = create_label("Cặp tiền: --", bold=True)
        self.price_label = create_label("Giá hiện tại: --")
        self.high_label = create_label("Giá cao 24h: --")
        self.low_label = create_label("Giá thấp 24h: --")
        
        left_layout.addWidget(self.symbol_label)
        left_layout.addWidget(self.price_label)
        left_layout.addWidget(self.high_label)
        left_layout.addWidget(self.low_label)
        
        # Cột thông tin bên phải
        right_layout = QVBoxLayout()
        self.volume_label = create_label("Khối lượng 24h: --")
        self.change_label = create_label("Thay đổi 24h: --")
        self.trend_label = create_label("Xu hướng: --")
        
        right_layout.addWidget(self.volume_label)
        right_layout.addWidget(self.change_label)
        right_layout.addWidget(self.trend_label)
        
        info_layout.addLayout(left_layout)
        info_layout.addLayout(right_layout)
        
        layout.addLayout(info_layout)
        
    def update_info(self, market_data):
        if not market_data:
            return
            
        self.symbol_label.setText(f"Cặp tiền: {market_data.get('symbol', '--')}")
        self.price_label.setText(f"Giá hiện tại: {market_data.get('price', '--')}")
        self.high_label.setText(f"Giá cao 24h: {market_data.get('high', '--')}")
        self.low_label.setText(f"Giá thấp 24h: {market_data.get('low', '--')}")
        self.volume_label.setText(f"Khối lượng 24h: {market_data.get('volume', '--')}")
        
        change = market_data.get('price_change_percent', 0)
        if change > 0:
            self.change_label.setText(f"Thay đổi 24h: +{change}%")
            self.change_label.setStyleSheet("color: green;")
        else:
            self.change_label.setText(f"Thay đổi 24h: {change}%")
            self.change_label.setStyleSheet("color: red;")
            
        trend = market_data.get('trend', '--')
        if trend == 'BULLISH':
            self.trend_label.setText("Xu hướng: TĂNG")
            self.trend_label.setStyleSheet("color: green;")
        elif trend == 'BEARISH':
            self.trend_label.setText("Xu hướng: GIẢM")
            self.trend_label.setStyleSheet("color: red;")
        else:
            self.trend_label.setText("Xu hướng: TRUNG LẬP")
            self.trend_label.setStyleSheet("")


class AnalysisWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        self.signal_label = create_label("Tín hiệu hiện tại: --", bold=True, size=12)
        self.short_ma_label = create_label("MA ngắn: --")
        self.long_ma_label = create_label("MA dài: --")
        self.rsi_label = create_label("RSI: --")
        
        layout.addWidget(self.signal_label)
        layout.addWidget(self.short_ma_label)
        layout.addWidget(self.long_ma_label)
        layout.addWidget(self.rsi_label)
        
    def update_analysis(self, analysis_data):
        if not analysis_data:
            return
            
        signal = analysis_data.get('signal', '--')
        self.signal_label.setText(f"Tín hiệu hiện tại: {signal}")
        
        if signal == 'BUY':
            self.signal_label.setStyleSheet("color: green; font-weight: bold;")
        elif signal == 'SELL':
            self.signal_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.signal_label.setStyleSheet("font-weight: bold;")
            
        self.short_ma_label.setText(f"MA ngắn: {analysis_data.get('short_ma', '--'):.2f}")
        self.long_ma_label.setText(f"MA dài: {analysis_data.get('long_ma', '--'):.2f}")
        self.rsi_label.setText(f"RSI: {analysis_data.get('rsi', '--')}")


class TradeHistoryWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Bảng lịch sử giao dịch
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Thời gian", "Lệnh", "Số lượng", "Giá", "Giá trị"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True)
        
        layout.addWidget(self.table)
        
    def update_trades(self, trades):
        self.table.setRowCount(0)
        
        if not trades:
            return
            
        for row, trade in enumerate(trades):
            self.table.insertRow(row)
            
            # Thêm các thông tin vào bảng
            self.table.setItem(row, 0, QTableWidgetItem(trade.get('timestamp', '--')))
            
            side_item = QTableWidgetItem(trade.get('side', '--'))
            if trade.get('side') == 'BUY':
                side_item.setForeground(Qt.green)
            elif trade.get('side') == 'SELL':
                side_item.setForeground(Qt.red)
            self.table.setItem(row, 1, side_item)
            
            self.table.setItem(row, 2, QTableWidgetItem(str(trade.get('quantity', '--'))))
            self.table.setItem(row, 3, QTableWidgetItem(str(trade.get('price', '--'))))
            self.table.setItem(row, 4, QTableWidgetItem(str(trade.get('value', '--'))))


class PnLWidget(QGroupBox):
    def __init__(self, title, parent=None):
        super().__init__(title, parent)
        self.initUI()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        self.buy_value_label = create_label("Tổng giá trị mua: $0.00")
        self.sell_value_label = create_label("Tổng giá trị bán: $0.00")
        self.pnl_label = create_label("Tổng lãi/lỗ: $0.00 (0.00%)", bold=True, size=12)
        
        layout.addWidget(self.buy_value_label)
        layout.addWidget(self.sell_value_label)
        layout.addWidget(self.pnl_label)
        
    def update_pnl(self, pnl_data):
        if not pnl_data:
            return
            
        self.buy_value_label.setText(f"Tổng giá trị mua: ${pnl_data.get('total_buy_value', 0):.2f}")
        self.sell_value_label.setText(f"Tổng giá trị bán: ${pnl_data.get('total_sell_value', 0):.2f}")
        
        pnl = pnl_data.get('pnl', 0)
        pnl_percent = pnl_data.get('pnl_percent', 0)
        
        if pnl >= 0:
            self.pnl_label.setText(f"Tổng lãi/lỗ: ${pnl:.2f} (+{pnl_percent:.2f}%)")
            self.pnl_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.pnl_label.setText(f"Tổng lãi/lỗ: ${pnl:.2f} ({pnl_percent:.2f}%)")
            self.pnl_label.setStyleSheet("color: red; font-weight: bold;")


class MarketTab(QWidget):
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        
        # Khởi tạo QTimer để cập nhật dữ liệu thị trường định kỳ
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_data)
        self.update_timer.start(2000)  # Cập nhật mỗi 2 giây
        
        # Cập nhật lần đầu
        self.update_data()
        
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Tiêu đề và nút trợ giúp
        header_layout = QHBoxLayout()
        title_label = QLabel("Thông tin thị trường")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.market")
        
        header_layout.addStretch(1)
        layout.addLayout(header_layout)
        
        # Thông tin thị trường
        market_group = QGroupBox("Thông tin thị trường")
        market_layout = QVBoxLayout(market_group)
        
        # Thông tin cơ bản
        info_layout = QHBoxLayout()
        
        self.symbol_label = QLabel("Symbol: -")
        self.symbol_label.setStyleSheet("font-weight: bold;")
        info_layout.addWidget(self.symbol_label)
        
        self.price_label = QLabel("Giá hiện tại: -")
        info_layout.addWidget(self.price_label)
        
        self.price_change_label = QLabel("Thay đổi: -")
        info_layout.addWidget(self.price_change_label)
        
        info_layout.addStretch(1)
        market_layout.addLayout(info_layout)
        
        # Chi tiết thị trường
        detail_layout = QHBoxLayout()
        
        self.high_label = QLabel("Cao nhất 24h: -")
        detail_layout.addWidget(self.high_label)
        
        self.low_label = QLabel("Thấp nhất 24h: -")
        detail_layout.addWidget(self.low_label)
        
        self.volume_label = QLabel("Khối lượng: -")
        detail_layout.addWidget(self.volume_label)
        
        detail_layout.addStretch(1)
        market_layout.addLayout(detail_layout)
        
        layout.addWidget(market_group)
        
        # Phân tích
        analysis_group = QGroupBox("Phân tích")
        analysis_layout = QVBoxLayout(analysis_group)
        
        # Chỉ số kỹ thuật
        indicators_layout = QHBoxLayout()
        
        self.ma_short_label = QLabel("MA ngắn: -")
        indicators_layout.addWidget(self.ma_short_label)
        
        self.ma_long_label = QLabel("MA dài: -")
        indicators_layout.addWidget(self.ma_long_label)
        
        self.rsi_label = QLabel("RSI: -")
        indicators_layout.addWidget(self.rsi_label)
        
        indicators_layout.addStretch(1)
        analysis_layout.addLayout(indicators_layout)
        
        # Tín hiệu giao dịch
        signal_layout = QHBoxLayout()
        
        self.signal_label = QLabel("Tín hiệu hiện tại: -")
        self.signal_label.setStyleSheet("font-weight: bold;")
        signal_layout.addWidget(self.signal_label)
        
        # Thêm thông tin xu hướng
        self.trend_label = QLabel("Xu hướng: -")
        signal_layout.addWidget(self.trend_label)
        
        signal_layout.addStretch(1)
        analysis_layout.addLayout(signal_layout)
        
        # Sức mạnh tín hiệu
        strength_layout = QHBoxLayout()
        self.signal_strength_label = QLabel("Sức mạnh tín hiệu: -")
        strength_layout.addWidget(self.signal_strength_label)
        strength_layout.addStretch(1)
        analysis_layout.addLayout(strength_layout)
        
        # Nút làm mới
        refresh_btn = QPushButton("Làm mới phân tích")
        refresh_btn.clicked.connect(self.refresh_analysis)
        analysis_layout.addWidget(refresh_btn)
        
        layout.addWidget(analysis_group)
        
        # Lịch sử tín hiệu
        signals_group = QGroupBox("Lịch sử tín hiệu")
        signals_layout = QVBoxLayout(signals_group)
        
        self.signals_table = QTableWidget(0, 4)
        self.signals_table.setHorizontalHeaderLabels(["Thời gian", "Tín hiệu", "Giá", "Chỉ báo"])
        self.signals_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.signals_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.signals_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.signals_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.Stretch)
        signals_layout.addWidget(self.signals_table)
        
        layout.addWidget(signals_group)
        
        # Thông tin lãi/lỗ
        pnl_group = QGroupBox("Lãi/lỗ")
        pnl_layout = QVBoxLayout(pnl_group)
        
        pnl_info_layout = QHBoxLayout()
        
        self.total_buy_label = QLabel("Tổng mua: -")
        pnl_info_layout.addWidget(self.total_buy_label)
        
        self.total_sell_label = QLabel("Tổng bán: -")
        pnl_info_layout.addWidget(self.total_sell_label)
        
        self.pnl_label = QLabel("Lãi/lỗ: -")
        self.pnl_label.setStyleSheet("font-weight: bold;")
        pnl_info_layout.addWidget(self.pnl_label)
        
        self.pnl_percent_label = QLabel("Lãi/lỗ %: -")
        pnl_info_layout.addWidget(self.pnl_percent_label)
        
        pnl_info_layout.addStretch(1)
        pnl_layout.addLayout(pnl_info_layout)
        
        layout.addWidget(pnl_group)
        
        # Thêm các nút xuất và phân tích tín hiệu ở cuối layout
        self.add_signal_export_buttons(layout)
        
        # Thêm spacer để các widget không bị giãn quá mức
        layout.addStretch()
    
    def add_signal_export_buttons(self, layout):
        """Thêm các nút để xuất và phân tích tín hiệu thị trường"""
        # Tạo group box để nhóm các nút lại
        export_group = QGroupBox("Lưu và phân tích dữ liệu")
        export_layout = QVBoxLayout(export_group)
        
        # Thêm mô tả
        description = QLabel("Lưu lại lịch sử tín hiệu và phân tích thông tin thị trường")
        description.setWordWrap(True)
        export_layout.addWidget(description)
        
        # Tạo layout nút
        buttons_layout = QHBoxLayout()
        
        # Nút xuất tín hiệu
        self.export_signals_btn = QPushButton("Xuất tín hiệu (JSON)")
        self.export_signals_btn.setToolTip("Lưu lịch sử tín hiệu vào file JSON để phân tích sau")
        self.export_signals_btn.clicked.connect(self.export_signals_to_json)
        buttons_layout.addWidget(self.export_signals_btn)
        
        # Nút phân tích tín hiệu
        self.analyze_signals_btn = QPushButton("Phân tích tín hiệu")
        self.analyze_signals_btn.setToolTip("Phân tích các tín hiệu giao dịch đã lưu")
        self.analyze_signals_btn.clicked.connect(self.analyze_signals)
        buttons_layout.addWidget(self.analyze_signals_btn)
        
        # Nút xóa tín hiệu
        self.clear_signals_btn = QPushButton("Xóa lịch sử tín hiệu")
        self.clear_signals_btn.clicked.connect(self.clear_signals)
        buttons_layout.addWidget(self.clear_signals_btn)
        
        export_layout.addLayout(buttons_layout)
        layout.addWidget(export_group)
        
    def export_signals_to_json(self):
        """Xuất lịch sử tín hiệu vào file JSON"""
        try:
            result = self.bot_controller.save_signals_to_json()
            
            if result['success']:
                QMessageBox.information(
                    self,
                    "Xuất tín hiệu thành công",
                    f"Đã lưu {result['count']} tín hiệu vào:\n{result['filepath']}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "Xuất tín hiệu thất bại",
                    f"Không thể lưu tín hiệu: {result.get('error', 'Lỗi không xác định')}"
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Đã xảy ra lỗi khi xuất tín hiệu: {str(e)}"
            )

    def analyze_signals(self):
        """Mở hộp thoại để chọn tệp JSON và phân tích tín hiệu"""
        try:
            # Mở hộp thoại chọn file
            file_dialog = QFileDialog()
            file_dialog.setNameFilter("JSON files (*.json)")
            file_dialog.setFileMode(QFileDialog.ExistingFile)
            
            if file_dialog.exec_():
                files = file_dialog.selectedFiles()
                if files:
                    filepath = files[0]
                    from analysis.signal_analyzer import SignalAnalyzer
                    
                    # Phân tích tín hiệu
                    analyzer = SignalAnalyzer()
                    if analyzer.load_from_file(filepath):
                        # Tạo báo cáo và đồ thị
                        report_path = analyzer.generate_report()
                        plots = analyzer.plot_signals()
                        
                        # Hiển thị thông báo thành công và mở báo cáo
                        reply = QMessageBox.information(
                            self,
                            "Phân tích tín hiệu thành công",
                            f"Đã tạo báo cáo phân tích tại:\n{report_path}\n\nBạn có muốn mở báo cáo ngay không?",
                            QMessageBox.Yes | QMessageBox.No,
                            QMessageBox.Yes
                        )
                        
                        if reply == QMessageBox.Yes:
                            # Mở báo cáo bằng trình duyệt mặc định
                            import webbrowser
                            webbrowser.open(report_path)
                    else:
                        QMessageBox.warning(
                            self,
                            "Phân tích tín hiệu thất bại",
                            "Không thể tải và phân tích dữ liệu từ tệp đã chọn."
                        )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Lỗi",
                f"Đã xảy ra lỗi khi phân tích tín hiệu: {str(e)}"
            )
            
    def clear_signals(self):
        """Xóa lịch sử tín hiệu"""
        reply = QMessageBox.question(
            self,
            "Xác nhận xóa tín hiệu",
            "Bạn có chắc chắn muốn xóa tất cả lịch sử tín hiệu không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            if self.bot_controller.reset_signals():
                QMessageBox.information(self, "Thành công", "Đã xóa lịch sử tín hiệu.")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể xóa lịch sử tín hiệu.")
    
    def update_data(self):
        """Cập nhật dữ liệu thị trường"""
        try:
            # Lấy dữ liệu thị trường từ controller
            market_data = self.bot_controller.get_market_data()
            
            if market_data:
                # Cập nhật thông tin thị trường
                self.symbol_label.setText(f"Symbol: {market_data.get('symbol', '-')}")

                price = market_data.get('price', 0)
                self.price_label.setText(f"Giá hiện tại: {price:.8f}")
                
                price_change = market_data.get('price_change_percent', 0)
                if price_change > 0:
                    self.price_change_label.setText(f"Thay đổi: +{price_change:.2f}%")
                    self.price_change_label.setStyleSheet("color: green;")
                else:
                    self.price_change_label.setText(f"Thay đổi: {price_change:.2f}%")
                    self.price_change_label.setStyleSheet("color: red;")
                
                self.high_label.setText(f"Cao nhất 24h: {market_data.get('high', 0): .8f}")
                self.low_label.setText(f"Thấp nhất 24h: {market_data.get('low', 0): .8f}")
                self.volume_label.setText(f"Khối lượng: {market_data.get('volume', 0): .2f}")
            
            # Cập nhật phân tích
            self.update_analysis()
            
            # Cập nhật lãi/lỗ
            self.update_pnl()
            
            # Cập nhật lịch sử tín hiệu
            self.update_signals()
            
        except Exception as e:
            print(f"Lỗi khi cập nhật dữ liệu thị trường: {e}")
    
    def update_analysis(self):
        """Cập nhật dữ liệu phân tích"""
        try:
            # Lấy kết quả phân tích mới nhất
            analysis_data = self.bot_controller.get_analysis_data()
            
            # Kiểm tra nếu có dữ liệu phân tích
            if analysis_data:
                # Cập nhật các chỉ báo kỹ thuật
                if 'short_ma' in analysis_data:
                    self.ma_short_label.setText(f"MA ngắn: {analysis_data['short_ma']:.8f}")
                
                if 'long_ma' in analysis_data:
                    self.ma_long_label.setText(f"MA dài: {analysis_data['long_ma']:.8f}")
                
                if 'rsi' in analysis_data:
                    self.rsi_label.setText(f"RSI: {analysis_data['rsi']:.2f}")
                
                # Cập nhật tín hiệu
                if 'signal' in analysis_data:
                    signal = analysis_data['signal']
                    self.signal_label.setText(f"Tín hiệu hiện tại: {signal}")
                    
                    if signal == "BUY":
                        self.signal_label.setStyleSheet("font-weight: bold; color: green;")
                    elif signal == "SELL":
                        self.signal_label.setStyleSheet("font-weight: bold; color: red;")
                    else:
                        self.signal_label.setStyleSheet("font-weight: bold;")
                
                # Cập nhật xu hướng
                if 'trend' in analysis_data:
                    trend = analysis_data['trend']
                    self.trend_label.setText(f"Xu hướng: {trend}")
                    
                    if trend == "UPTREND":
                        self.trend_label.setStyleSheet("color: green;")
                    elif trend == "DOWNTREND":
                        self.trend_label.setStyleSheet("color: red;")
                    else:
                        self.trend_label.setStyleSheet("color: black;")
                
                # Cập nhật sức mạnh tín hiệu
                if 'signal_strength' in analysis_data:
                    signal_strength = analysis_data.get('signal_strength', 0)
                    self.signal_strength_label.setText(f"Sức mạnh tín hiệu: {signal_strength:.2f}")
                
            else:
                # Nếu không có dữ liệu, thử cập nhật dữ liệu từ chart data
                chart_data = self.bot_controller.get_chart_data("1m", 20)
                if chart_data and 'short_mas' in chart_data and 'long_mas' in chart_data:
                    if chart_data['short_mas'] and chart_data['long_mas']:
                        short_ma = chart_data['short_mas'][-1]
                        long_ma = chart_data['long_mas'][-1]
                        
                        self.ma_short_label.setText(f"MA ngắn: {short_ma:.8f}")
                        self.ma_long_label.setText(f"MA dài: {long_ma:.8f}")
                        
                        # Tính toán tín hiệu đơn giản từ MA
                        if short_ma > long_ma:
                            self.trend_label.setText("Xu hướng: UPTREND")
                            self.trend_label.setStyleSheet("color: green;")
                        else:
                            self.trend_label.setText("Xu hướng: DOWNTREND")
                            self.trend_label.setStyleSheet("color: red;")
                
                # Thay đổi từ print sang một biến cờ để không in liên tục
                # Chỉ in log này một lần khi cần debug thực sự
                if hasattr(self, 'analysis_data_missing_logged') and not self.analysis_data_missing_logged:
                    from utils.logger import logger
                    logger.debug("Không có dữ liệu phân tích hoặc dữ liệu không đầy đủ")
                    self.analysis_data_missing_logged = True
                elif not hasattr(self, 'analysis_data_missing_logged'):
                    self.analysis_data_missing_logged = True
        
        except Exception as e:
            from utils.logger import logger
            logger.error(f"Lỗi khi cập nhật phân tích: {e}")
    
    def refresh_analysis(self):
        """Thực hiện phân tích mới và cập nhật UI"""
        try:
            # Tính toán lại phân tích từ dữ liệu gần đây
            chart_data = self.bot_controller.get_chart_data("1m", 100, True)
            
            if not chart_data or not chart_data.get('prices'):
                print("Không có đủ dữ liệu để phân tích")
                return
                
            # Cập nhật UI sau khi phân tích
            self.update_analysis()
            
        except Exception as e:
            print(f"Lỗi khi làm mới phân tích: {e}")
    
    def update_pnl(self):
        """Cập nhật thông tin lãi/lỗ"""
        try:
            pnl_data = self.bot_controller.get_pnl_data()
            
            if pnl_data:
                self.total_buy_label.setText(f"Tổng mua: {pnl_data.get('total_buy', 0):.4f}")
                self.total_sell_label.setText(f"Tổng bán: {pnl_data.get('total_sell', 0):.4f}")
                
                pnl = pnl_data.get('pnl', 0)
                if pnl > 0:
                    self.pnl_label.setText(f"Lãi/lỗ: +{pnl:.4f}")
                    self.pnl_label.setStyleSheet("font-weight: bold; color: green;")
                else:
                    self.pnl_label.setText(f"Lãi/lỗ: {pnl:.4f}")
                    self.pnl_label.setStyleSheet("font-weight: bold; color: red;")
                
                pnl_percent = pnl_data.get('pnl_percent', 0)
                if pnl_percent > 0:
                    self.pnl_percent_label.setText(f"Lãi/lỗ %: +{pnl_percent:.2f}%")
                    self.pnl_percent_label.setStyleSheet("color: green;")
                else:
                    self.pnl_percent_label.setText(f"Lãi/lỗ %: {pnl_percent:.2f}%")
                    self.pnl_percent_label.setStyleSheet("color: red;")
            
        except Exception as e:
            print(f"Lỗi khi cập nhật lãi/lỗ: {e}")
    
    def update_signals(self):
        """Cập nhật lịch sử tín hiệu"""
        try:
            signals = self.bot_controller.get_signal_history()
            
            if signals:
                # Xóa dữ liệu cũ
                self.signals_table.setRowCount(0)
                
                for i, signal in enumerate(reversed(signals)):  # Hiển thị tín hiệu mới nhất lên trên
                    self.signals_table.insertRow(i)
                    
                    # Thời gian
                    timestamp_item = QTableWidgetItem(signal.get('timestamp', ''))
                    self.signals_table.setItem(i, 0, timestamp_item)
                    
                    # Tín hiệu
                    signal_type = signal.get('signal', '')
                    signal_item = QTableWidgetItem(signal_type)
                    
                    if signal_type == "BUY":
                        signal_item.setForeground(QBrush(QColor("green")))
                    elif signal_type == "SELL":
                        signal_item.setForeground(QBrush(QColor("red")))
                        
                    self.signals_table.setItem(i, 1, signal_item)
                    
                    # Giá
                    price_item = QTableWidgetItem(f"{signal.get('price', 0):.8f}")
                    self.signals_table.setItem(i, 2, price_item)
                    
                    # Chỉ báo (MA)
                    short_ma = signal.get('short_ma', 0)
                    long_ma = signal.get('long_ma', 0)
                    
                    indicators_text = f"MA ngắn: {short_ma:.8f}, MA dài: {long_ma:.8f}"
                    indicators_item = QTableWidgetItem(indicators_text)
                    self.signals_table.setItem(i, 3, indicators_item)
            
        except Exception as e:
            print(f"Lỗi khi cập nhật lịch sử tín hiệu: {e}")
