from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                          QLabel, QComboBox, QPushButton, QDateEdit, QMessageBox,
                          QLineEdit, QGroupBox, QSpinBox, QTableWidget,
                          QTableWidgetItem, QHeaderView, QProgressBar, QTextBrowser,
                          QApplication, QScrollArea, QFrame, QWidget, QDoubleSpinBox)
from PyQt5.QtCore import Qt, QDate, QThread, pyqtSignal
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import pandas as pd
from datetime import datetime
from utils.logger import logger
from backtest.optimization_recommender import OptimizationRecommender
from gui.dialogs.analysis_dialog import AdvancedAnalysisDialog
from backtest.backtester import Backtester

class BacktestPlot(FigureCanvas):
    def __init__(self, width=10, height=6, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super(BacktestPlot, self).__init__(self.fig)
        self.fig.tight_layout()
        
    def plot_equity_curve(self, equity_curve):
        self.axes.clear()
        self.axes.plot(equity_curve)
        self.axes.set_title("Equity Curve")
        self.axes.set_ylabel("Balance")
        self.axes.grid(True)
        self.draw()

class BacktestThread(QThread):
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    progress = pyqtSignal(int)  # Thêm signal tiến trình
    
    def __init__(self, bot_controller, params):
        super().__init__()
        self.bot_controller = bot_controller
        self.params = params

    def run(self):
        try:
            # Gửi tiến trình 5% sau khi khởi tạo
            self.progress.emit(5)
            
            # Gọi phương thức backtest từ bot_controller
            from backtest.backtest_runner import BacktestRunner
            
            # Gửi tiến trình 10% sau khi import
            self.progress.emit(10)
            
            # Tính thời gian dự kiến dựa trên khoảng thời gian đã chọn
            start_dt = datetime.strptime(self.params['start_date'], "%Y-%m-%d")
            end_dt = datetime.strptime(self.params['end_date'], "%Y-%m-%d")
            time_delta = (end_dt - start_dt).days
            
            logger.info(f"Starting backtest for {self.params['symbol']} over {time_delta} days")
            self.progress.emit(15)
            
            runner = BacktestRunner(self.bot_controller.client)
            
            # Debug log để theo dõi tiến trình
            def detailed_progress_callback(percent):
                logger.debug(f"Backtest progress: {percent:.1f}%")
                self.progress.emit(int(percent))
            
            # Chạy backtest với callback chi tiết
            results = runner.run_test(
                self.params['strategy_name'],
                self.params['symbol'],
                self.params['timeframe'],
                self.params['start_date'],
                self.params['end_date'],
                self.params['strategy_params'],
                progress_callback=detailed_progress_callback
            )
            
            # Gửi tiến trình 95% sau khi hoàn thành backtest
            self.progress.emit(95)
            
            # Hoàn thành và trả về kết quả
            self.finished.emit(results)
            self.progress.emit(100)
            
        except Exception as e:
            logger.error(f"Error during backtest: {e}")
            self.progress.emit(0)  # Reset progress bar
            self.error.emit(str(e))

class BacktestDialog(QDialog):
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.recommender = OptimizationRecommender()  # Thêm đối tượng recommender
        self.setupUI()
        
    def setupUI(self):
        self.setWindowTitle("Backtesting")
        self.setMinimumSize(900, 700)  # Tăng kích thước tối thiểu của dialog
        
        # Tạo main layout là QVBoxLayout với scroll area
        main_layout = QVBoxLayout(self)
        
        # Tạo scroll area để chứa toàn bộ nội dung
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)  # Không hiển thị khung viền
        
        # Widget container cho toàn bộ nội dung
        container_widget = QWidget()
        layout = QVBoxLayout(container_widget)
        layout.setContentsMargins(10, 10, 10, 10)  # Thêm margins hợp lý
        
        # Tạo form nhập cấu hình backtest
        form_group = QGroupBox("Cấu hình Backtest")
        form_layout = QFormLayout(form_group)
        
        # Chiến lược
        strategy_layout = self._setup_strategy_section()
        form_layout.addRow(strategy_layout)
        
        # Symbol
        symbol_layout = QHBoxLayout()
        symbol_label = QLabel("Symbol:")
        
        # Thay thế QLineEdit bằng QComboBox cho symbols
        self.symbol_combo = QComboBox()
        self.symbol_combo.setEditable(True)  # Cho phép người dùng tự nhập nếu muốn
        self.symbol_combo.addItem("BTCUSDT")  # Mặc định BTCUSDT
        self.symbol_combo.addItem("ETHUSDT")
        self.symbol_combo.addItem("BNBUSDT")
        self.symbol_combo.addItem("DOGEUSDT")
        self.symbol_combo.addItem("ADAUSDT")
        self.symbol_combo.addItem("XRPUSDT")
        self.symbol_combo.addItem("SOLUSDT")
        self.symbol_combo.addItem("DOTUSDT")
        self.symbol_combo.addItem("AVAXUSDT")
        self.symbol_combo.addItem("MATICUSDT")
        
        # Nút để tải/làm mới danh sách symbols từ Binance
        refresh_btn = QPushButton("Làm mới")
        refresh_btn.setToolTip("Tải danh sách symbols từ Binance")
        refresh_btn.clicked.connect(self.load_available_symbols)
        refresh_btn.setFixedWidth(70)
        
        symbol_layout.addWidget(symbol_label)
        symbol_layout.addWidget(self.symbol_combo)
        symbol_layout.addWidget(refresh_btn)
        
        form_layout.addRow("", symbol_layout)
        
        # Timeframe
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(["1m", "5m", "15m", "1h", "4h", "1d"])
        form_layout.addRow("Khung thời gian:", self.timeframe_combo)
        
        # Thêm lựa chọn khoảng thời gian nhanh
        self.period_combo = QComboBox()
        self.period_combo.addItems(["1 ngày", "3 ngày", "1 tuần", "2 tuần", "1 tháng", "3 tháng"])
        self.period_combo.setCurrentIndex(2)  # Mặc định là 1 tuần
        self.period_combo.currentIndexChanged.connect(self.on_period_changed)
        form_layout.addRow("Khoảng thời gian:", self.period_combo)
        
        # Thời gian bắt đầu
        self.start_date = QDateEdit()
        self.start_date.setDate(QDate.currentDate().addDays(-7))
        form_layout.addRow("Ngày bắt đầu:", self.start_date)
        
        # Thời gian kết thúc
        self.end_date = QDateEdit()
        self.end_date.setDate(QDate.currentDate())
        form_layout.addRow("Ngày kết thúc:", self.end_date)
        
        layout.addWidget(form_group)
        
        # Nút điều khiển
        controls_layout = QHBoxLayout()
        self.run_btn = QPushButton("Chạy Backtest")
        self.run_btn.clicked.connect(self.run_backtest)
        self.run_btn.setMinimumHeight(30)  # Tăng chiều cao nút
        
        self.analyze_btn = QPushButton("Phân tích nâng cao")
        self.analyze_btn.clicked.connect(self.show_advanced_analysis)
        self.analyze_btn.setMinimumHeight(30)
        
        self.close_btn = QPushButton("Đóng")
        self.close_btn.clicked.connect(self.accept)
        self.close_btn.setMinimumHeight(30)
        
        controls_layout.addWidget(self.run_btn)
        controls_layout.addWidget(self.analyze_btn)
        controls_layout.addWidget(self.close_btn)
        
        layout.addLayout(controls_layout)
        layout.addSpacing(15)  # Thêm khoảng cách
        
        # Thêm thanh tiến trình
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)  # Ẩn khi không có backtest đang chạy
        self.progress_bar.setMinimumHeight(25)
        layout.addWidget(self.progress_bar)
        layout.addSpacing(10)
        
        # Khu vực hiển thị kết quả
        results_group = QGroupBox("Kết quả Backtest")
        results_layout = QVBoxLayout(results_group)
        
        # Bảng kết quả - cải thiện hiển thị
        self.results_table = QTableWidget(5, 2)
        self.results_table.setHorizontalHeaderLabels(["Chỉ số", "Giá trị"])
        self.results_table.verticalHeader().setVisible(False)
        self.results_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.results_table.setMinimumHeight(170)  # Tăng chiều cao tối thiểu cho bảng
        self.results_table.setAlternatingRowColors(True)  # Màu sắc xen kẽ giữa các dòng
        self.results_table.setStyleSheet("QTableWidget { gridline-color: #d0d0d0; }")
        
        # Thiết lập các hàng cho bảng kết quả
        metrics = ["Tổng lãi/lỗ", "Tỷ lệ thắng", "Profit factor", "Drawdown tối đa", "Tổng số giao dịch"]
        for i, metric in enumerate(metrics):
            item = QTableWidgetItem(metric)
            item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.results_table.setItem(i, 0, item)
            
            value_item = QTableWidgetItem("--")
            value_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.results_table.setItem(i, 1, value_item)
        
        # Tăng chiều cao của các hàng
        for i in range(5):
            self.results_table.setRowHeight(i, 30)
        
        # Đồ thị kết quả - cải thiện hiển thị
        self.plot_canvas = BacktestPlot(width=8, height=5)  # Tăng chiều cao đồ thị
        self.plot_canvas.setMinimumHeight(250)  # Đảm bảo chiều cao tối thiểu
        
        results_layout.addWidget(self.results_table)
        results_layout.addWidget(self.plot_canvas)
        
        layout.addWidget(results_group)
        
        # Thêm nhóm đề xuất tối ưu hóa
        self.optimization_group = QGroupBox("Đề xuất tối ưu hóa")
        self.optimization_group.setVisible(False)  # Ẩn ban đầu
        opt_layout = QVBoxLayout(self.optimization_group)
        
        # Thêm nhãn điểm số
        self.score_label = QLabel("Điểm đánh giá: --")
        self.score_label.setAlignment(Qt.AlignCenter)
        self.score_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        opt_layout.addWidget(self.score_label)
        
        # Thêm phần hiển thị đề xuất
        self.recommendation_browser = QTextBrowser()
        self.recommendation_browser.setMinimumHeight(150)
        opt_layout.addWidget(self.recommendation_browser)
        
        # Nút áp dụng đề xuất
        apply_layout = QHBoxLayout()
        self.apply_btn = QPushButton("Áp dụng đề xuất")
        self.apply_btn.clicked.connect(self.apply_recommendation)
        self.apply_btn.setEnabled(False)
        self.apply_btn.setMinimumHeight(30)
        apply_layout.addStretch()
        apply_layout.addWidget(self.apply_btn)
        opt_layout.addLayout(apply_layout)
        
        # Thêm nhóm đề xuất vào layout chính
        layout.addWidget(self.optimization_group)
        
        # Thiết lập scroll area
        scroll_area.setWidget(container_widget)
        main_layout.addWidget(scroll_area)
        
        # Định dạng chung cho dialog
        self.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
    
    def _setup_strategy_section(self):
        # Tạo layout cho phần Chiến lược
        strategy_layout = QFormLayout()
        
        # Chỉ hiển thị Enhanced Strategy
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItem("Enhanced Strategy")
        strategy_layout.addRow("Chiến lược:", self.strategy_combo)
        
        # Tạo các tham số cho Enhanced Strategy
        self.params_group = QGroupBox("Tham số Enhanced Strategy")
        params_layout = QFormLayout(self.params_group)
        
        # MA ngắn
        self.short_ma_input = QSpinBox()
        self.short_ma_input.setRange(2, 50)
        self.short_ma_input.setValue(9)
        params_layout.addRow("MA ngắn:", self.short_ma_input)
        
        # MA dài
        self.long_ma_input = QSpinBox()
        self.long_ma_input.setRange(5, 200)
        self.long_ma_input.setValue(21)
        params_layout.addRow("MA dài:", self.long_ma_input)
        
        # MA xu hướng
        self.trend_ma_input = QSpinBox()
        self.trend_ma_input.setRange(20, 200)
        self.trend_ma_input.setValue(50)
        params_layout.addRow("MA xu hướng:", self.trend_ma_input)
        
        # RSI chu kỳ
        self.rsi_period_input = QSpinBox()
        self.rsi_period_input.setRange(2, 30)
        self.rsi_period_input.setValue(14)
        params_layout.addRow("RSI chu kỳ:", self.rsi_period_input)
        
        # RSI ngưỡng
        self.rsi_overbought_input = QSpinBox()
        self.rsi_overbought_input.setRange(50, 90)
        self.rsi_overbought_input.setValue(70)
        params_layout.addRow("RSI quá mua:", self.rsi_overbought_input)
        
        self.rsi_oversold_input = QSpinBox()
        self.rsi_oversold_input.setRange(10, 50)
        self.rsi_oversold_input.setValue(30)
        params_layout.addRow("RSI quá bán:", self.rsi_oversold_input)
        
        # MACD
        self.macd_fast_input = QSpinBox()
        self.macd_fast_input.setRange(5, 20)
        self.macd_fast_input.setValue(12)
        params_layout.addRow("MACD Fast:", self.macd_fast_input)
        
        self.macd_slow_input = QSpinBox()
        self.macd_slow_input.setRange(10, 40)
        self.macd_slow_input.setValue(26)
        params_layout.addRow("MACD Slow:", self.macd_slow_input)
        
        self.macd_signal_input = QSpinBox()
        self.macd_signal_input.setRange(5, 15)
        self.macd_signal_input.setValue(9)
        params_layout.addRow("MACD Signal:", self.macd_signal_input)
        
        # Bollinger Bands
        self.bb_period_input = QSpinBox()
        self.bb_period_input.setRange(5, 50)
        self.bb_period_input.setValue(20)
        params_layout.addRow("BB Period:", self.bb_period_input)
        
        self.bb_std_input = QDoubleSpinBox()
        self.bb_std_input.setRange(1.0, 4.0)
        self.bb_std_input.setSingleStep(0.1)
        self.bb_std_input.setValue(2.0)
        params_layout.addRow("BB Std Dev:", self.bb_std_input)
        
        # Xác nhận tối thiểu
        self.min_confirm_input = QSpinBox()
        self.min_confirm_input.setRange(1, 5)
        self.min_confirm_input.setValue(2)
        params_layout.addRow("Xác nhận tối thiểu:", self.min_confirm_input)
        
        # Biến động tối thiểu
        self.min_volatility_input = QDoubleSpinBox()
        self.min_volatility_input.setRange(0.01, 1.0)
        self.min_volatility_input.setSingleStep(0.01)
        self.min_volatility_input.setValue(0.05)
        params_layout.addRow("Biến động tối thiểu (%):", self.min_volatility_input)
        
        strategy_layout.addRow("", self.params_group)
        return strategy_layout

    def get_params(self):
        """Lấy tham số cho backtest"""
        # Luôn trả về tham số cho Enhanced Strategy
        return {
            'strategy_name': 'enhanced',
            'symbol': self.symbol_combo.currentText(),
            'timeframe': self.timeframe_combo.currentText(),
            'start_date': self.start_date.date().toString('yyyy-MM-dd'),
            'end_date': self.end_date.date().toString('yyyy-MM-dd'),
            'strategy_params': {
                'ma_short': self.short_ma_input.value(),
                'ma_long': self.long_ma_input.value(),
                'ma_trend': self.trend_ma_input.value(),
                'rsi_period': self.rsi_period_input.value(),
                'rsi_overbought': self.rsi_overbought_input.value(),
                'rsi_oversold': self.rsi_oversold_input.value(),
                'macd_fast': self.macd_fast_input.value(),
                'macd_slow': self.macd_slow_input.value(),
                'macd_signal': self.macd_signal_input.value(),
                'bb_period': self.bb_period_input.value(),
                'bb_std': self.bb_std_input.value(),
                'min_confirmation': self.min_confirm_input.value(),
                'min_volatility': self.min_volatility_input.value() / 100.0
            }
        }

    def on_period_changed(self, index):
        """Xử lý khi thay đổi khoảng thời gian"""
        current_date = QDate.currentDate()
        
        # Cập nhật ngày bắt đầu dựa trên lựa chọn
        if index == 0:  # 1 ngày
            self.start_date.setDate(current_date.addDays(-1))
        elif index == 1:  # 3 ngày
            self.start_date.setDate(current_date.addDays(-3))
        elif index == 2:  # 1 tuần
            self.start_date.setDate(current_date.addDays(-7))
        elif index == 3:  # 2 tuần
            self.start_date.setDate(current_date.addDays(-14))
        elif index == 4:  # 1 tháng
            self.start_date.setDate(current_date.addMonths(-1))
        elif index == 5:  # 3 tháng
            self.start_date.setDate(current_date.addMonths(-3))
    
    def run_backtest(self):
        """Chạy backtest với cấu hình đã chọn"""
        try:
            self.run_btn.setEnabled(False)
            self.run_btn.setText("Đang chạy...")
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            # Lấy thông tin cấu hình
            backtest_params = self.get_params()
            
            # Kiểm tra thông số
            if self.end_date.date() <= self.start_date.date():
                QMessageBox.warning(self, "Lỗi", "Ngày kết thúc phải sau ngày bắt đầu!")
                self.run_btn.setEnabled(True)
                self.run_btn.setText("Chạy Backtest")
                self.progress_bar.setVisible(False)
                return
                
            # Tạo và chạy thread backtest
            self.backtest_thread = BacktestThread(self.bot_controller, backtest_params)
            self.backtest_thread.finished.connect(self.on_backtest_finished)
            self.backtest_thread.error.connect(self.on_backtest_error)
            self.backtest_thread.progress.connect(self.update_progress)
            self.backtest_thread.start()
            
        except Exception as e:
            logger.error(f"Error setting up backtest: {e}")
            self.run_btn.setEnabled(True)
            self.run_btn.setText("Chạy Backtest")
            self.progress_bar.setVisible(False)
            QMessageBox.critical(self, "Lỗi", f"Lỗi thiết lập backtest: {str(e)}")
    
    def on_backtest_finished(self, results):
        """Xử lý khi backtest hoàn thành"""
        self.run_btn.setEnabled(True)
        self.run_btn.setText("Chạy Backtest")
        self.progress_bar.setVisible(False)
        
        try:
            # Thêm thông tin cơ bản vào kết quả để phục vụ phân tích
            results['symbol'] = self.symbol_combo.currentText()
            results['timeframe'] = self.timeframe_combo.currentText()
            
            # Lưu kết quả backtest vào object
            self.backtest_results = results
            
            # Hiển thị kết quả trong bảng
            metrics = results.get('metrics', {})
            
            # Xử lý trường hợp không có giao dịch hoặc metrics bị thiếu
            if not metrics:
                metrics = {
                    'total_pnl': 0,
                    'win_rate': 0,
                    'profit_factor': 0,
                    'max_drawdown': 0,
                    'total_trades': 0
                }
            
            total_pnl = metrics.get('total_pnl', 0)
            win_rate = metrics.get('win_rate', 0) 
            profit_factor = metrics.get('profit_factor', 0)
            max_drawdown = metrics.get('max_drawdown', 0)
            total_trades = metrics.get('total_trades', 0)
            
            self.results_table.setItem(0, 1, QTableWidgetItem(f"{total_pnl:.2f} USDT"))
            self.results_table.setItem(1, 1, QTableWidgetItem(f"{win_rate * 100:.1f}%"))
            self.results_table.setItem(2, 1, QTableWidgetItem(f"{profit_factor:.2f}"))
            self.results_table.setItem(3, 1, QTableWidgetItem(f"{max_drawdown:.2f}%"))
            self.results_table.setItem(4, 1, QTableWidgetItem(f"{total_trades}"))
            
            # Vẽ đường cong vốn
            if 'equity_curve' in results and results['equity_curve']:
                self.plot_canvas.plot_equity_curve(results['equity_curve'])
            
            # Thông báo hoàn thành
            message = f"Backtest hoàn tất cho {self.symbol_combo.currentText()} từ {self.start_date.date().toString('dd/MM/yyyy')} đến {self.end_date.date().toString('dd/MM/yyyy')}"
            if total_trades == 0:
                message += "\n\nKhông có giao dịch nào được thực hiện trong khoảng thời gian này."
            
            QMessageBox.information(self, "Hoàn thành", message)
            
            # Lưu kết quả vào file
            self.save_backtest_results(results)
            
            # Chỉ hiển thị đề xuất tối ưu hóa nếu có giao dịch
            if total_trades > 0:
                self.show_optimization_recommendations(results)
            else:
                self.optimization_group.setVisible(False)
                
        except Exception as e:
            logger.error(f"Error displaying backtest results: {e}")
            import traceback
            traceback.print_exc()
            QMessageBox.warning(self, "Cảnh báo", f"Lỗi hiển thị kết quả: {str(e)}")
    
    def on_backtest_error(self, error_msg):
        """Xử lý khi backtest gặp lỗi"""
        self.run_btn.setEnabled(True)
        self.run_btn.setText("Chạy Backtest")
        self.progress_bar.setVisible(False)
        QMessageBox.critical(self, "Lỗi Backtest", f"Lỗi khi chạy backtest: {error_msg}")
    
    def update_progress(self, value):
        """Cập nhật thanh tiến trình"""
        self.progress_bar.setValue(value)
    
    def save_backtest_results(self, results):
        """Lưu kết quả backtest vào file"""
        try:
            import json
            import os
            from datetime import datetime
            
            # Tạo thư mục nếu chưa tồn tại
            os.makedirs("data/backtest_results", exist_ok=True)
            
            # Tạo tên file với timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            symbol = self.symbol_combo.currentText()
            
            filename = f"data/backtest_results/backtest_{symbol}_{timestamp}.json"
            
            # Chuẩn bị dữ liệu để lưu
            save_data = {
                'symbol': symbol,
                'timeframe': self.timeframe_combo.currentText(),
                'start_date': self.start_date.date().toString("yyyy-MM-dd"),
                'end_date': self.end_date.date().toString("yyyy-MM-dd"),
                'metrics': results.get('metrics', {}),
                # Không lưu equity_curve vì có thể rất lớn
                'trades_count': len(results.get('trades', [])),
            }
            
            # Lưu vào file
            with open(filename, 'w') as f:
                json.dump(save_data, f, indent=4)
                
            logger.info(f"Saved backtest results to {filename}")
            
        except Exception as e:
            logger.error(f"Error saving backtest results: {e}")
    
    def show_optimization_recommendations(self, results):
        """Hiển thị đề xuất tối ưu hóa chiến lược"""
        try:
            # Lấy các tham số hiện tại từ UI
            current_params = {
                'ma_short': self.short_ma_input.value(),
                'ma_long': self.long_ma_input.value(),
                'ma_trend': self.trend_ma_input.value(),
                'rsi_period': self.rsi_period_input.value(),
                'rsi_overbought': self.rsi_overbought_input.value(),
                'rsi_oversold': self.rsi_oversold_input.value(),
                'macd_fast': self.macd_fast_input.value(),
                'macd_slow': self.macd_slow_input.value(),
                'macd_signal': self.macd_signal_input.value(),
                'bb_period': self.bb_period_input.value(),
                'bb_std': self.bb_std_input.value(),
                'min_confirmation': self.min_confirm_input.value(),
                'min_volatility': self.min_volatility_input.value() / 100.0
            }
            
            # Phân tích kết quả với tham số đúng
            recommendations = self.recommender.analyze_backtest_results(
                results,
                strategy_name='enhanced',
                current_params=current_params
            )
            
            if not recommendations['success']:
                self.optimization_group.setVisible(False)
                return
                
            # Hiển thị nhóm đề xuất
            self.optimization_group.setVisible(True)
            
            # Hiển thị điểm số
            score = recommendations['score']
            self.score_label.setText(f"Điểm đánh giá chiến lược: {score}/100")
            
            # Đặt màu cho điểm số
            if score >= 80:
                self.score_label.setStyleSheet("font-size: 14px; font-weight: bold; color: green;")
            elif score >= 60:
                self.score_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #ffa500;")
            else:
                self.score_label.setStyleSheet("font-size: 14px; font-weight: bold; color: red;")
            
            # Xây dựng nội dung đề xuất
            html_content = f"<p><b>{recommendations['message']}</b></p>"
            
            # Thêm bảng đề xuất nếu có
            if recommendations['recommendations']:
                html_content += "<p>Dưới đây là một số đề xuất để cải thiện chiến lược:</p>"
                html_content += "<table border='1' cellspacing='0' cellpadding='4' width='100%'>"
                html_content += "<tr bgcolor='#f0f0f0'><th>Tham số</th><th>Hiện tại</th><th>Đề xuất</th><th>Giải thích</th></tr>"
                
                for rec in recommendations['recommendations']:
                    html_content += "<tr>"
                    html_content += f"<td>{rec['param']}</td>"
                    html_content += f"<td>{rec['current']}</td>"
                    html_content += f"<td><b>{rec['suggestion']}</b></td>"
                    html_content += f"<td>{rec['description']}</td>"
                    html_content += "</tr>"
                    
                html_content += "</table>"
                
                # Kích hoạt nút áp dụng đề xuất nếu có đề xuất
                self.apply_btn.setEnabled(True)
                self.current_recommendations = recommendations
            else:
                html_content += "<p>Không có đề xuất cụ thể. Chiến lược của bạn đã được tối ưu hóa tốt!</p>"
                self.apply_btn.setEnabled(False)
                
            # Hiển thị nội dung đề xuất
            self.recommendation_browser.setHtml(html_content)
            
        except Exception as e:
            logger.error(f"Error showing optimization recommendations: {e}")
            self.optimization_group.setVisible(False)

    def apply_recommendation(self):
        """Áp dụng đề xuất tối ưu hóa"""
        try:
            if not hasattr(self, 'current_recommendations') or not self.current_recommendations['recommendations']:
                return
                
            # Lấy đề xuất đầu tiên
            rec = self.current_recommendations['recommendations'][0]
            
            # Áp dụng đề xuất
            if rec['param'] == 'ma_short':
                self.short_ma_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'ma_long':
                self.long_ma_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'ma_trend':
                self.trend_ma_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'rsi_period':
                self.rsi_period_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'rsi_overbought':
                self.rsi_overbought_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'rsi_oversold':
                self.rsi_oversold_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'macd_fast':
                self.macd_fast_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'macd_slow':
                self.macd_slow_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'macd_signal':
                self.macd_signal_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'bb_period':
                self.bb_period_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'bb_std':
                self.bb_std_input.setValue(float(rec['suggestion']))
            elif rec['param'] == 'min_confirmation':
                self.min_confirm_input.setValue(int(rec['suggestion']))
            elif rec['param'] == 'min_volatility':
                self.min_volatility_input.setValue(float(rec['suggestion']) * 100.0)
                        
            # Thông báo đã áp dụng đề xuất
            QMessageBox.information(self, "Áp dụng đề xuất", 
                "Đã áp dụng đề xuất tối ưu hóa. Bạn có thể chạy lại backtest để xem kết quả mới.")
            
        except Exception as e:
            logger.error(f"Error applying recommendation: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể áp dụng đề xuất: {str(e)}")

    def show_advanced_analysis(self):
        """Hiển thị hộp thoại phân tích nâng cao"""
        try:
            # Kiểm tra xem có kết quả backtest đã được tạo chưa
            if not hasattr(self, 'backtest_results') or not self.backtest_results:
                QMessageBox.warning(self, "Không có dữ liệu", 
                                 "Bạn cần chạy backtest trước khi phân tích.")
                return
                
            # Mở dialog phân tích nâng cao
            dialog = AdvancedAnalysisDialog(self.backtest_results, self.bot_controller, self)
            dialog.exec_()
        except Exception as e:
            logger.error(f"Lỗi khi mở hộp thoại phân tích nâng cao: {e}")
            QMessageBox.critical(self, "Lỗi", f"Không thể mở phân tích nâng cao: {str(e)}")

    def load_available_symbols(self):
        """Tải danh sách các symbols có sẵn từ Binance và cập nhật combo box"""
        try:
            # Hiển thị thông báo đang tải
            self.symbol_combo.clear()
            self.symbol_combo.addItem("Đang tải symbols...")
            self.symbol_combo.setEnabled(False)
            
            # Sử dụng client từ bot_controller để lấy thông tin exchange
            client = self.bot_controller.client
            
            # Tạo một thread riêng để không làm đóng băng giao diện
            class SymbolLoaderThread(QThread):
                symbols_loaded = pyqtSignal(list)
                error = pyqtSignal(str)
                
                def __init__(self, client):
                    super().__init__()
                    self.client = client
                    
                def run(self):
                    try:
                        # Lấy thông tin exchange từ Binance
                        exchange_info = self.client.get_exchange_info()
                        
                        # Lọc các symbols giao dịch với USDT
                        usdt_symbols = []
                        
                        # Lọc các cặp tiền tệ đang giao dịch với USDT
                        for symbol_info in exchange_info['symbols']:
                            if symbol_info['status'] == 'TRADING' and symbol_info['quoteAsset'] == 'USDT':
                                # Kiểm tra thêm khối lượng giao dịch để lọc ra các cặp có thanh khoản tốt
                                symbol = symbol_info['symbol']
                                try:
                                    # Lấy dữ liệu ticker 24h
                                    ticker = self.client.get_ticker(symbol=symbol)
                                    volume_24h = float(ticker['volume']) * float(ticker['lastPrice'])
                                    
                                    # Chỉ lấy các cặp có khối lượng giao dịch > 500,000 USDT
                                    if volume_24h > 500000:  # 500,000 USDT
                                        usdt_symbols.append({
                                            'symbol': symbol,
                                            'volume': volume_24h
                                        })
                                except:
                                    continue
                                    
                        # Sắp xếp theo khối lượng giao dịch
                        usdt_symbols.sort(key=lambda x: x['volume'], reverse=True)
                        
                        # Lấy danh sách các symbols đã sắp xếp
                        sorted_symbols = [item['symbol'] for item in usdt_symbols]
                        
                        # Thêm các cặp phổ biến lên đầu danh sách
                        popular_symbols = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'XRPUSDT', 'ADAUSDT', 'DOGEUSDT', 'SOLUSDT']
                        for symbol in reversed(popular_symbols):
                            if symbol in sorted_symbols:
                                sorted_symbols.remove(symbol)
                                sorted_symbols.insert(0, symbol)
                                
                        # Trả về kết quả
                        self.symbols_loaded.emit(sorted_symbols)
                    except Exception as e:
                        self.error.emit(str(e))
            
            # Tạo và chạy thread
            self.symbol_loader = SymbolLoaderThread(client)
            
            # Xử lý kết quả
            def on_symbols_loaded(symbols):
                # Xóa mục "Đang tải symbols..."
                self.symbol_combo.clear()
                # Thêm các symbols vào combo box
                self.symbol_combo.addItems(symbols)
                # Kích hoạt lại combo box
                self.symbol_combo.setEnabled(True)
                
            def on_loader_error(error_msg):
                # Xóa mục "Đang tải symbols..."
                self.symbol_combo.clear()
                # Thêm lại các symbols mặc định
                self.symbol_combo.addItem("BTCUSDT")
                self.symbol_combo.addItem("ETHUSDT")
                self.symbol_combo.addItem("BNBUSDT")
                self.symbol_combo.addItem("DOGEUSDT")
                self.symbol_combo.addItem("ADAUSDT")
                self.symbol_combo.addItem("XRPUSDT")
                self.symbol_combo.addItem("SOLUSDT")
                # Kích hoạt lại combo box
                self.symbol_combo.setEnabled(True)
                # Hiển thị thông báo lỗi
                QMessageBox.warning(self, "Lỗi tải symbols", f"Không thể tải danh sách symbols: {error_msg}")
                
            # Kết nối signals và slots
            self.symbol_loader.symbols_loaded.connect(on_symbols_loaded)
            self.symbol_loader.error.connect(on_loader_error)
            
            # Bắt đầu thread
            self.symbol_loader.start()
            
        except Exception as e:
            logger.error(f"Lỗi khi tải symbols: {e}")
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi tải danh sách symbols: {str(e)}")
            
            # Đặt lại trạng thái combo box
            self.symbol_combo.clear()
            self.symbol_combo.addItem("BTCUSDT")  # Mặc định BTCUSDT
            self.symbol_combo.addItem("ETHUSDT")
            self.symbol_combo.addItem("BNBUSDT")
            self.symbol_combo.addItem("DOGEUSDT")
            self.symbol_combo.addItem("ADAUSDT")
            self.symbol_combo.addItem("XRPUSDT")
            self.symbol_combo.addItem("SOLUSDT")
            self.symbol_combo.setEnabled(True)
