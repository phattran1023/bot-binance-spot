from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, 
                          QLabel, QComboBox, QPushButton, QDateEdit, QMessageBox,
                          QLineEdit, QGroupBox, QSpinBox, QTableWidget,
                          QTableWidgetItem, QHeaderView, QProgressBar, QTextBrowser,
                          QApplication, QScrollArea, QFrame, QWidget)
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
        self.strategy_combo = QComboBox()
        self.strategy_combo.addItems(["Moving Average Crossover", "RSI"])
        form_layout.addRow("Chiến lược:", self.strategy_combo)
        
        # Symbol
        self.symbol_edit = QLineEdit("BTCUSDT")
        form_layout.addRow("Symbol:", self.symbol_edit)
        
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
        
        # Moving Average params
        self.ma_group = QGroupBox("Tham số Moving Average")
        ma_layout = QFormLayout(self.ma_group)
        
        self.short_ma_input = QSpinBox()
        self.short_ma_input.setRange(2, 50)
        self.short_ma_input.setValue(9)
        ma_layout.addRow("MA ngắn:", self.short_ma_input)
        
        self.long_ma_input = QSpinBox()
        self.long_ma_input.setRange(5, 200)
        self.long_ma_input.setValue(20)
        ma_layout.addRow("MA dài:", self.long_ma_input)
        
        form_layout.addRow(self.ma_group)
        
        # RSI params
        self.rsi_group = QGroupBox("Tham số RSI")
        rsi_layout = QFormLayout(self.rsi_group)
        
        self.rsi_period_input = QSpinBox()
        self.rsi_period_input.setRange(2, 30)
        self.rsi_period_input.setValue(14)
        rsi_layout.addRow("Chu kỳ RSI:", self.rsi_period_input)
        
        self.rsi_overbought_input = QSpinBox()
        self.rsi_overbought_input.setRange(50, 90)
        self.rsi_overbought_input.setValue(70)
        rsi_layout.addRow("RSI quá mua:", self.rsi_overbought_input)
        
        self.rsi_oversold_input = QSpinBox()
        self.rsi_oversold_input.setRange(10, 50)
        self.rsi_oversold_input.setValue(30)
        rsi_layout.addRow("RSI quá bán:", self.rsi_oversold_input)
        
        form_layout.addRow(self.rsi_group)
        
        # Chuyển đổi khi chiến lược thay đổi
        self.strategy_combo.currentIndexChanged.connect(self.on_strategy_changed)
        self.on_strategy_changed(0)  # Mặc định là MA
        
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
    
    def on_strategy_changed(self, index):
        """Xử lý khi chiến lược thay đổi"""
        if index == 0:  # Moving Average
            self.ma_group.setVisible(True)
            self.rsi_group.setVisible(False)
        else:  # RSI
            self.ma_group.setVisible(False)
            self.rsi_group.setVisible(True)
    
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
            strategy = self.strategy_combo.currentText()
            symbol = self.symbol_edit.text()
            timeframe = self.timeframe_combo.currentText()
            start_date = self.start_date.date().toString("yyyy-MM-dd")
            end_date = self.end_date.date().toString("yyyy-MM-dd")
            
            # Kiểm tra thông số
            if self.end_date.date() <= self.start_date.date():
                QMessageBox.warning(self, "Lỗi", "Ngày kết thúc phải sau ngày bắt đầu!")
                self.run_btn.setEnabled(True)
                self.run_btn.setText("Chạy Backtest")
                self.progress_bar.setVisible(False)
                return
                
            if strategy == "Moving Average Crossover":
                strategy_name = "moving_average"
                params = {
                    'short_window': self.short_ma_input.value(),
                    'long_window': self.long_ma_input.value()
                }
            else:  # RSI
                strategy_name = "rsi"
                params = {
                    'period': self.rsi_period_input.value(),
                    'overbought': self.rsi_overbought_input.value(),
                    'oversold': self.rsi_oversold_input.value()
                }
                
            backtest_params = {
                'strategy_name': strategy_name,
                'symbol': symbol,
                'timeframe': timeframe,
                'start_date': start_date,
                'end_date': end_date,
                'strategy_params': params
            }
            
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
            strategy = self.strategy_combo.currentText()
            strategy_name = "moving_average" if strategy == "Moving Average Crossover" else "rsi"
            
            # Bổ sung thông tin ảnh hưởng đến phân tích nâng cao
            results['symbol'] = self.symbol_edit.text()
            results['timeframe'] = self.timeframe_combo.currentText()
            results['strategy_name'] = strategy_name
            
            # Thêm tham số chiến lược
            if strategy == "Moving Average Crossover":
                results['params'] = {
                    'short_window': self.short_ma_input.value(),
                    'long_window': self.long_ma_input.value()
                }
            else:  # RSI
                results['params'] = {
                    'period': self.rsi_period_input.value(),
                    'overbought': self.rsi_overbought_input.value(),
                    'oversold': self.rsi_oversold_input.value()
                }
            
            # Lưu kết quả backtest vào object
            self.backtest_results = results
            
            # Hiển thị kết quả trong bảng
            metrics = results['metrics']
            
            self.results_table.setItem(0, 1, QTableWidgetItem(f"{metrics['total_pnl']:.2f} USDT"))
            self.results_table.setItem(1, 1, QTableWidgetItem(f"{metrics['win_rate'] * 100:.1f}%"))
            self.results_table.setItem(2, 1, QTableWidgetItem(f"{metrics['profit_factor']:.2f}"))
            self.results_table.setItem(3, 1, QTableWidgetItem(f"{metrics['max_drawdown']:.2f}%"))
            self.results_table.setItem(4, 1, QTableWidgetItem(f"{metrics['total_trades']}"))
            
            # Vẽ đường cong vốn
            if 'equity_curve' in results and results['equity_curve']:
                self.plot_canvas.plot_equity_curve(results['equity_curve'])
            
            # Thông báo hoàn thành
            QMessageBox.information(self, "Hoàn thành", 
                                   f"Backtest hoàn tất cho {self.symbol_edit.text()} từ {self.start_date.date().toString('dd/MM/yyyy')} đến {self.end_date.date().toString('dd/MM/yyyy')}")
            
            # Lưu kết quả vào file
            self.save_backtest_results(results)
            
            # Phân tích và hiển thị đề xuất tối ưu hóa
            self.show_optimization_recommendations(results)
            
        except Exception as e:
            logger.error(f"Error displaying backtest results: {e}")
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
            symbol = self.symbol_edit.text()
            strategy = "MA" if self.strategy_combo.currentText() == "Moving Average Crossover" else "RSI"
            
            filename = f"data/backtest_results/backtest_{symbol}_{strategy}_{timestamp}.json"
            
            # Chuẩn bị dữ liệu để lưu
            save_data = {
                'strategy': self.strategy_combo.currentText(),
                'symbol': symbol,
                'timeframe': self.timeframe_combo.currentText(),
                'start_date': self.start_date.date().toString("yyyy-MM-dd"),
                'end_date': self.end_date.date().toString("yyyy-MM-dd"),
                'metrics': results.get('metrics', {}),
                # Không lưu equity_curve vì có thể rất lớn
                'trades_count': len(results.get('trades', [])),
            }
            
            # Thêm tham số chiến lược
            if strategy == "MA":
                save_data['strategy_params'] = {
                    'short_ma': self.short_ma_input.value(),
                    'long_ma': self.long_ma_input.value()
                }
            else:
                save_data['strategy_params'] = {
                    'period': self.rsi_period_input.value(),
                    'overbought': self.rsi_overbought_input.value(),
                    'oversold': self.rsi_oversold_input.value()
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
            # Lấy chiến lược và tham số đã sử dụng
            strategy = self.strategy_combo.currentText()
            strategy_name = "moving_average" if strategy == "Moving Average Crossover" else "rsi"
            
            if strategy_name == "moving_average":
                params = {
                    'short_window': self.short_ma_input.value(),
                    'long_window': self.long_ma_input.value()
                }
            else:  # RSI
                params = {
                    'period': self.rsi_period_input.value(),
                    'overbought': self.rsi_overbought_input.value(),
                    'oversold': self.rsi_oversold_input.value()
                }
            
            # Phân tích kết quả để có được đề xuất
            recommendations = self.recommender.analyze_backtest_results(results, strategy_name, params)
            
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
            strategy = self.strategy_combo.currentText()
            
            # Áp dụng đề xuất dựa trên chiến lược
            if strategy == "Moving Average Crossover":
                if rec['param'] == 'short_window':
                    self.short_ma_input.setValue(int(rec['suggestion']))
                elif rec['param'] == 'long_window':
                    self.long_ma_input.setValue(int(rec['suggestion']))
                elif rec['param'] == 'window_distance':
                    # Tăng MA dài dựa trên khoảng cách đề xuất
                    current_distance = self.long_ma_input.value() - self.short_ma_input.value()
                    suggested_distance = int(rec['suggestion'])
                    self.long_ma_input.setValue(self.short_ma_input.value() + suggested_distance)
                elif rec['param'] == 'combined':
                    # Parse combined suggestion format "short=X, long=Y"
                    try:
                        short_val = int(rec['suggestion'].split('short=')[1].split(',')[0])
                        long_val = int(rec['suggestion'].split('long=')[1])
                        self.short_ma_input.setValue(short_val)
                        self.long_ma_input.setValue(long_val)
                    except:
                        pass
            
            elif strategy == "RSI":
                if rec['param'] == 'period':
                    self.rsi_period_input.setValue(int(rec['suggestion']))
                elif rec['param'] == 'thresholds':
                    # Parse thresholds format "overbought=X, oversold=Y"
                    try:
                        ob_val = int(rec['suggestion'].split('overbought=')[1].split(',')[0])
                        os_val = int(rec['suggestion'].split('oversold=')[1])
                        self.rsi_overbought_input.setValue(ob_val)
                        self.rsi_oversold_input.setValue(os_val)
                    except:
                        pass
                elif rec['param'] == 'combined':
                    # Parse combined suggestion
                    try:
                        period_val = int(rec['suggestion'].split('period=')[1].split(',')[0])
                        ob_val = int(rec['suggestion'].split('overbought=')[1].split(',')[0])
                        os_val = int(rec['suggestion'].split('oversold=')[1])
                        self.rsi_period_input.setValue(period_val)
                        self.rsi_overbought_input.setValue(ob_val)
                        self.rsi_oversold_input.setValue(os_val)
                    except:
                        pass
                        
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

    def _run_backtest(self):
        try:
            # Lấy thông số từ UI
            symbol = self.symbol_combo.currentText()
            timeframe = self.timeframe_combo.currentText()
            strategy = self.strategy_combo.currentText()
            lookback_period = self.lookback_combo.currentText()
            
            # Lấy tham số chiến lược từ các trường nhập liệu
            strategy_params = self._get_strategy_params()
            
            # Hiển thị thanh tiến trình
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(10)
            
            # Cập nhật trạng thái
            self.status_label.setText("Đang tải dữ liệu...")
            QApplication.processEvents()
            
            # Tạo đối tượng backtest
            self.backtester = Backtester(self.bot_controller.get_client())
            
            # Đặt callback cập nhật tiến độ
            def progress_callback(progress, msg):
                self.progress_bar.setValue(int(progress * 100))
                self.status_label.setText(msg)
                QApplication.processEvents()
                
            self.backtester.set_progress_callback(progress_callback)
            
            # Chạy backtest
            strategy_name_mapped = {
                "Moving Average Crossover": "moving_average",
                "RSI": "rsi",
                "MACD": "macd"
            }
            
            # Lấy tên kỹ thuật của chiến lược
            technical_strategy_name = strategy_name_mapped.get(strategy, "unknown")
            
            # Chạy backtest
            results = self.backtester.run_backtest(
                symbol, 
                timeframe, 
                technical_strategy_name,
                lookback_period,
                strategy_params
            )
            
            # Bổ sung thêm thông tin để dùng cho phân tích nâng cao
            results['symbol'] = symbol
            results['timeframe'] = timeframe
            results['strategy_name'] = technical_strategy_name
            results['params'] = strategy_params
            
            # Cập nhật UI
            self.progress_bar.setValue(100)
            self.status_label.setText("Hoàn thành backtest!")
            
            # Hiển thị kết quả
            self.display_results(results)
            
            # Lưu kết quả để sử dụng sau này
            self.backtest_results = results
            
            # Lưu kết quả vào tệp
            self._save_results_to_file(results)
            
            # Hiển thị nút phân tích nâng cao
            self.analyze_btn.setEnabled(True)
            
        except Exception as e:
            logger.error(f"Lỗi khi chạy backtest: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
            self.progress_bar.setVisible(False)
