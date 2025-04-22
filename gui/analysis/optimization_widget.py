import os
import sys
import threading
import pandas as pd
import matplotlib.pyplot as plt
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QComboBox, QSpinBox, QDoubleSpinBox, 
                            QCheckBox, QProgressBar, QGroupBox, QTabWidget,
                            QTableWidget, QTableWidgetItem, QHeaderView, 
                            QMessageBox, QFileDialog, QTextEdit, QFormLayout)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer
from PyQt5.QtGui import QFont

from gui.utils import create_separator, create_group
from utils.logger import logger

class OptimizationWidget(QWidget):
    """
    Widget cho việc tối ưu hóa tham số bot giao dịch sử dụng thuật toán di truyền
    """
    # Signal báo hiệu quá trình tối ưu hóa hoàn tất
    optimization_complete = pyqtSignal(dict, float)
    # Signal cập nhật tiến trình
    progress_update = pyqtSignal(int, str)
    
    def __init__(self, bot_controller, parent=None):
        super().__init__(parent)
        self.bot_controller = bot_controller
        self.current_task = None
        
        # Khởi tạo giao diện
        self.init_ui()
        
        # Kết nối signals
        self.optimization_complete.connect(self.on_optimization_complete)
        self.progress_update.connect(self.update_progress)
    
    def init_ui(self):
        """Khởi tạo giao diện người dùng"""
        # Layout chính
        main_layout = QVBoxLayout(self)
        
        # Tiêu đề
        title_label = QLabel("Tối Ưu Hóa Tham Số Bằng Thuật Toán Di Truyền")
        title_label.setFont(QFont("Arial", 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Giới thiệu
        intro_text = QLabel(
            "Công cụ này sử dụng thuật toán di truyền để tìm bộ tham số tối ưu dựa trên dữ liệu lịch sử. "
            "Quá trình này có thể mất thời gian tùy thuộc vào cấu hình và lượng dữ liệu."
        )
        intro_text.setWordWrap(True)
        main_layout.addWidget(intro_text)
        
        main_layout.addSpacing(10)
        
        # Tab widget cho các phần khác nhau
        tab_widget = QTabWidget()
        main_layout.addWidget(tab_widget)
        
        # ===== Tab 1: Cấu hình tối ưu hóa =====
        config_tab = QWidget()
        config_layout = QVBoxLayout(config_tab)
        
        # Phần cấu hình dữ liệu
        data_group = QGroupBox("Cấu Hình Dữ Liệu")
        data_layout = QFormLayout(data_group)
        
        # Chọn cặp tiền
        self.symbol_combo = QComboBox()
        self.load_symbols()
        data_layout.addRow("Cặp tiền:", self.symbol_combo)
        
        # Chọn khung thời gian
        self.timeframe_combo = QComboBox()
        self.timeframe_combo.addItems(['1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h', '6h', '12h', '1d'])
        self.timeframe_combo.setCurrentText('1h')
        data_layout.addRow("Khung thời gian:", self.timeframe_combo)
        
        # Số lượng nến
        self.candles_spin = QSpinBox()
        self.candles_spin.setRange(500, 5000)
        self.candles_spin.setValue(1000)
        self.candles_spin.setSingleStep(100)
        data_layout.addRow("Số lượng nến:", self.candles_spin)
        
        config_layout.addWidget(data_group)
        
        # Phần cấu hình thuật toán
        algo_group = QGroupBox("Cấu Hình Thuật Toán Di Truyền")
        algo_layout = QFormLayout(algo_group)
        
        # Kích thước quần thể
        self.population_spin = QSpinBox()
        self.population_spin.setRange(20, 200)
        self.population_spin.setValue(50)
        self.population_spin.setSingleStep(10)
        algo_layout.addRow("Kích thước quần thể:", self.population_spin)
        
        # Số thế hệ
        self.generations_spin = QSpinBox()
        self.generations_spin.setRange(10, 100)
        self.generations_spin.setValue(30)
        self.generations_spin.setSingleStep(5)
        algo_layout.addRow("Số thế hệ:", self.generations_spin)
        
        # Tỷ lệ đột biến
        self.mutation_spin = QDoubleSpinBox()
        self.mutation_spin.setRange(0.05, 0.5)
        self.mutation_spin.setValue(0.2)
        self.mutation_spin.setSingleStep(0.05)
        self.mutation_spin.setDecimals(2)
        algo_layout.addRow("Tỷ lệ đột biến:", self.mutation_spin)
        
        # Tỷ lệ lai ghép
        self.crossover_spin = QDoubleSpinBox()
        self.crossover_spin.setRange(0.5, 0.95)
        self.crossover_spin.setValue(0.7)
        self.crossover_spin.setSingleStep(0.05)
        self.crossover_spin.setDecimals(2)
        algo_layout.addRow("Tỷ lệ lai ghép:", self.crossover_spin)
        
        # Mục tiêu tối ưu
        self.objective_combo = QComboBox()
        self.objective_combo.addItems(['sharpe_ratio', 'sortino_ratio', 'profit', 'win_rate'])
        self.objective_combo.setCurrentText('sharpe_ratio')
        algo_layout.addRow("Mục tiêu tối ưu:", self.objective_combo)
        
        # Số luồng xử lý song song
        self.workers_spin = QSpinBox()
        self.workers_spin.setRange(1, 16)  # Tăng lên 16 luồng thay vì 8
        self.workers_spin.setValue(8)  # Mặc định 8 luồng cho CPU hiện đại
        algo_layout.addRow("Số luồng xử lý:", self.workers_spin)
        
        config_layout.addWidget(algo_group)
        
        # Phần cấu hình tham số
        param_group = QGroupBox("Tham Số Cần Tối Ưu")
        param_layout = QVBoxLayout(param_group)
        
        # Checkbox cho từng tham số
        self.ma_params_check = QCheckBox("Tham số Moving Average (MA Short, MA Long, MA Trend)")
        self.ma_params_check.setChecked(True)
        param_layout.addWidget(self.ma_params_check)
        
        self.rsi_params_check = QCheckBox("Tham số RSI (Chu kỳ, Ngưỡng quá mua/bán)")
        self.rsi_params_check.setChecked(True)
        param_layout.addWidget(self.rsi_params_check)
        
        self.macd_params_check = QCheckBox("Tham số MACD (Fast, Slow, Signal)")
        self.macd_params_check.setChecked(True)
        param_layout.addWidget(self.macd_params_check)
        
        self.bb_params_check = QCheckBox("Tham số Bollinger Bands (Chu kỳ, Độ lệch chuẩn)")
        self.bb_params_check.setChecked(True)
        param_layout.addWidget(self.bb_params_check)
        
        self.confirmation_params_check = QCheckBox("Tham số xác nhận và biến động")
        self.confirmation_params_check.setChecked(True)
        param_layout.addWidget(self.confirmation_params_check)
        
        config_layout.addWidget(param_group)
        
        # Thêm tab cấu hình vào tab widget
        tab_widget.addTab(config_tab, "Cấu Hình")
        
        # ===== Tab 2: Kết quả tối ưu hóa =====
        results_tab = QWidget()
        results_layout = QVBoxLayout(results_tab)
        
        # Kết quả hiện tại
        current_group = QGroupBox("Tham Số Hiện Tại")
        current_layout = QVBoxLayout(current_group)
        self.current_params_text = QTextEdit()
        self.current_params_text.setReadOnly(True)
        current_layout.addWidget(self.current_params_text)
        results_layout.addWidget(current_group)
        
        # Kết quả tối ưu
        optimized_group = QGroupBox("Tham Số Tối Ưu")
        optimized_layout = QVBoxLayout(optimized_group)
        self.optimized_params_text = QTextEdit()
        self.optimized_params_text.setReadOnly(True)
        optimized_layout.addWidget(self.optimized_params_text)
        results_layout.addWidget(optimized_group)
        
        # Biểu đồ tiến trình
        chart_group = QGroupBox("Tiến Trình Hội Tụ")
        chart_layout = QVBoxLayout(chart_group)
        self.chart_label = QLabel("Biểu đồ sẽ hiển thị sau khi hoàn thành tối ưu hóa")
        chart_layout.addWidget(self.chart_label)
        results_layout.addWidget(chart_group)
        
        # Thêm tab kết quả vào tab widget
        tab_widget.addTab(results_tab, "Kết Quả")
        
        # Tiến trình và nút bấm
        progress_layout = QHBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar, 2)
        
        self.status_label = QLabel("Sẵn sàng")
        progress_layout.addWidget(self.status_label, 3)
        
        main_layout.addLayout(progress_layout)
        
        # Nút bấm
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Bắt Đầu Tối Ưu Hóa")
        self.start_button.setMinimumHeight(40)
        self.start_button.clicked.connect(self.start_optimization)
        button_layout.addWidget(self.start_button)
        
        self.apply_button = QPushButton("Áp Dụng Tham Số Tối Ưu")
        self.apply_button.setMinimumHeight(40)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.apply_optimized_parameters)
        button_layout.addWidget(self.apply_button)
        
        self.save_button = QPushButton("Lưu Tham Số")
        self.save_button.setMinimumHeight(40)
        self.save_button.setEnabled(False)
        self.save_button.clicked.connect(self.save_parameters)
        button_layout.addWidget(self.save_button)
        
        main_layout.addLayout(button_layout)
        
        # Khởi tạo
        self.update_current_parameters()
    
    def load_symbols(self):
        """Tải danh sách các cặp tiền từ bot controller"""
        try:
            self.symbol_combo.clear()
            # Lấy danh sách symbols từ market controller
            symbols = self.bot_controller.market_controller.get_available_symbols()
            popular_symbols = [s for s in symbols if s.endswith('USDT')]
            popular_symbols = sorted(popular_symbols)
            self.symbol_combo.addItems(popular_symbols)
            
            # Đặt symbol hiện tại làm mặc định
            current_symbol = self.bot_controller.get_trading_params().get('symbol', '')
            if current_symbol and current_symbol in popular_symbols:
                self.symbol_combo.setCurrentText(current_symbol)
            elif popular_symbols:
                self.symbol_combo.setCurrentText(popular_symbols[0])
        except Exception as e:
            logger.error(f"Lỗi khi tải danh sách cặp tiền: {e}")
            self.symbol_combo.addItems(['BTCUSDT', 'ETHUSDT', 'BNBUSDT', 'XRPUSDT'])
    
    def update_current_parameters(self):
        """Cập nhật hiển thị tham số hiện tại"""
        try:
            strategy_settings = self.bot_controller.get_strategy_settings()
            
            # Tạo text định dạng
            params_text = "Tham số hiện tại của chiến lược:\n\n"
            
            # Moving Average
            params_text += "Moving Average:\n"
            params_text += f"- MA Short: {strategy_settings.get('ma_short', 'N/A')}\n"
            params_text += f"- MA Long: {strategy_settings.get('ma_long', 'N/A')}\n"
            params_text += f"- MA Trend: {strategy_settings.get('ma_trend', 'N/A')}\n\n"
            
            # RSI
            params_text += "RSI:\n"
            params_text += f"- Chu kỳ: {strategy_settings.get('rsi_period', 'N/A')}\n"
            params_text += f"- Ngưỡng quá mua: {strategy_settings.get('rsi_overbought', 'N/A')}\n"
            params_text += f"- Ngưỡng quá bán: {strategy_settings.get('rsi_oversold', 'N/A')}\n\n"
            
            # MACD
            params_text += "MACD:\n"
            params_text += f"- Fast: {strategy_settings.get('macd_fast', 'N/A')}\n"
            params_text += f"- Slow: {strategy_settings.get('macd_slow', 'N/A')}\n"
            params_text += f"- Signal: {strategy_settings.get('macd_signal', 'N/A')}\n\n"
            
            # Bollinger Bands
            params_text += "Bollinger Bands:\n"
            params_text += f"- Chu kỳ: {strategy_settings.get('bb_period', 'N/A')}\n"
            params_text += f"- Độ lệch chuẩn: {strategy_settings.get('bb_std', 'N/A')}\n\n"
            
            # Tham số khác
            params_text += "Tham số khác:\n"
            params_text += f"- Xác nhận tối thiểu: {strategy_settings.get('min_confirmation', 'N/A')}\n"
            params_text += f"- Biến động tối thiểu: {strategy_settings.get('min_volatility', 'N/A')}%\n"
            
            # Hiển thị
            self.current_params_text.setText(params_text)
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tham số hiện tại: {e}")
            self.current_params_text.setText("Không thể tải tham số hiện tại")
    
    def start_optimization(self):
        """Bắt đầu quá trình tối ưu hóa"""
        # Kiểm tra xem đã có tác vụ đang chạy chưa
        if self.current_task and self.current_task.is_alive():
            QMessageBox.warning(self, "Đang xử lý", "Một tác vụ tối ưu hóa đang chạy. Vui lòng đợi cho đến khi hoàn tất.")
            return
        
        # Xác nhận từ người dùng
        reply = QMessageBox.question(
            self, 
            "Xác nhận tối ưu hóa", 
            "Quá trình tối ưu hóa có thể mất vài phút đến vài giờ tùy thuộc vào cấu hình. Bạn có muốn tiếp tục?",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.No:
            return
            
        # Lấy cấu hình từ giao diện
        config = self.get_optimization_config()
        
        # Vô hiệu hóa các nút trong quá trình tối ưu hóa
        self.start_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.save_button.setEnabled(False)
        
        # Cập nhật trạng thái
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang chuẩn bị dữ liệu...")
        
        # Tạo và khởi động thread tối ưu hóa
        self.current_task = threading.Thread(target=self.optimization_task, args=(config,))
        self.current_task.daemon = True
        self.current_task.start()
    
    def get_optimization_config(self):
        """Lấy cấu hình tối ưu hóa từ giao diện"""
        # Thông tin dữ liệu
        symbol = self.symbol_combo.currentText()
        timeframe = self.timeframe_combo.currentText()
        candles = self.candles_spin.value()
        
        # Cấu hình thuật toán
        population_size = self.population_spin.value()
        generations = self.generations_spin.value()
        mutation_rate = self.mutation_spin.value()
        crossover_rate = self.crossover_spin.value()
        objective = self.objective_combo.currentText()
        workers = self.workers_spin.value()
        
        # Xác định tham số cần tối ưu
        parameter_space = {}
        
        if self.ma_params_check.isChecked():
            parameter_space.update({
                'ma_short': {'min': 5, 'max': 50, 'type': 'int'},
                'ma_long': {'min': 20, 'max': 200, 'type': 'int'},
                'ma_trend': {'min': 50, 'max': 400, 'type': 'int'},
            })
        
        if self.rsi_params_check.isChecked():
            parameter_space.update({
                'rsi_period': {'min': 7, 'max': 30, 'type': 'int'},
                'rsi_overbought': {'min': 60, 'max': 85, 'type': 'int'},
                'rsi_oversold': {'min': 15, 'max': 40, 'type': 'int'},
            })
        
        if self.macd_params_check.isChecked():
            parameter_space.update({
                'macd_fast': {'min': 8, 'max': 20, 'type': 'int'},
                'macd_slow': {'min': 15, 'max': 40, 'type': 'int'},
                'macd_signal': {'min': 5, 'max': 15, 'type': 'int'},
            })
        
        if self.bb_params_check.isChecked():
            parameter_space.update({
                'bb_period': {'min': 10, 'max': 50, 'type': 'int'},
                'bb_std': {'min': 1.5, 'max': 3.0, 'type': 'float', 'step': 0.1},
            })
        
        if self.confirmation_params_check.isChecked():
            parameter_space.update({
                'min_confirmation': {'min': 1, 'max': 5, 'type': 'int'},
                'min_volatility': {'min': 0.1, 'max': 2.0, 'type': 'float', 'step': 0.1},
            })
        
        # Tạo cấu hình
        config = {
            'symbol': symbol,
            'timeframe': timeframe,
            'candles': candles,
            'population_size': population_size,
            'generations': generations,
            'mutation_rate': mutation_rate,
            'crossover_rate': crossover_rate,
            'objective': objective,
            'parallel_workers': workers,
            'parameter_space': parameter_space
        }
        
        return config
    
    def optimization_task(self, config):
        """Thực hiện tối ưu hóa trong một thread riêng biệt"""
        try:
            # Thông báo bắt đầu
            self.progress_update.emit(5, "Đang tải dữ liệu lịch sử...")
            
            # Lấy dữ liệu lịch sử
            historical_data = self.bot_controller.market_controller.get_historical_klines(
                symbol=config['symbol'],
                interval=config['timeframe'],
                limit=config['candles']
            )
            
            # Chuyển đổi historical_data thành DataFrame
            df = pd.DataFrame(historical_data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume', 
                'close_time', 'quote_volume', 'trades', 'taker_buy_base', 
                'taker_buy_quote', 'ignored'
            ])
            
            # Chuyển đổi kiểu dữ liệu
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)
            
            self.progress_update.emit(10, f"Đã tải {len(df)} nến dữ liệu. Chuẩn bị tối ưu hóa...")
            
            # Tạo cấu hình tối ưu hóa cho chiến lược
            optimization_config = {
                'population_size': config['population_size'],
                'generations': config['generations'],
                'mutation_rate': config['mutation_rate'],
                'crossover_rate': config['crossover_rate'],
                'objective': config['objective'],
                'parallel_workers': config['parallel_workers']
            }
            
            # Lấy strategy từ bot_controller
            strategy = self.bot_controller.strategy
            
            # Kiểm tra và đảm bảo strategy không phải None
            if strategy is None:
                raise ValueError("Strategy không được khởi tạo")
                
            # Thêm custom progress update callback
            # Chỉ kiểm tra và lưu trữ hàm run ban đầu sau khi optimizer đã được khởi tạo
            # trong quá trình optimize_parameters
            
            # Bắt đầu tối ưu hóa
            self.progress_update.emit(15, "Đang chạy thuật toán di truyền...")
            
            # Override parameter_space
            strategy_class = type(strategy)
            strategy._original_parameter_space = getattr(strategy, 'parameter_space', {})
            strategy.parameter_space = config['parameter_space']
            
            # Chạy tối ưu hóa
            best_params, best_fitness = strategy.optimize_parameters(df, optimization_config)
            
            # Khôi phục parameter_space
            strategy.parameter_space = getattr(strategy, '_original_parameter_space', {})
            
            # Cập nhật biểu đồ hội tụ
            self.save_convergence_chart(strategy)
            
            # Hoàn tất
            self.progress_update.emit(100, "Tối ưu hóa hoàn tất")
            
            # Gửi kết quả
            self.optimization_complete.emit(best_params, best_fitness)
            
        except Exception as e:
            logger.error(f"Lỗi trong quá trình tối ưu hóa: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.progress_update.emit(0, f"Lỗi: {str(e)}")
            
            # Hiển thị thông báo lỗi
            QMessageBox.critical(
                None, 
                "Lỗi tối ưu hóa", 
                f"Đã xảy ra lỗi trong quá trình tối ưu hóa: {str(e)}"
            )
    
    def save_convergence_chart(self, strategy):
        """Lưu biểu đồ hội tụ từ optimizer"""
        try:
            if hasattr(strategy, 'optimizer') and hasattr(strategy.optimizer, 'generation_stats'):
                # Tạo thư mục charts nếu chưa có
                charts_dir = os.path.join('reports', 'charts')
                os.makedirs(charts_dir, exist_ok=True)
                
                # Tạo tên file
                import time
                timestamp = time.strftime("%Y%m%d_%H%M%S")
                chart_path = os.path.join(charts_dir, f"optimization_chart_{timestamp}.png")
                
                # Vẽ đồ thị
                strategy.optimizer.plot_convergence(save_path=chart_path, show=False)
                
                # Cập nhật UI
                from PyQt5.QtGui import QPixmap
                pixmap = QPixmap(chart_path)
                if not pixmap.isNull():
                    scaled_pixmap = pixmap.scaled(600, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    self.chart_label.setPixmap(scaled_pixmap)
                    self.chart_label.setAlignment(Qt.AlignCenter)
                else:
                    self.chart_label.setText("Không thể tải biểu đồ")
        except Exception as e:
            logger.error(f"Lỗi khi lưu biểu đồ hội tụ: {e}")
            self.chart_label.setText(f"Không thể tạo biểu đồ: {str(e)}")
    
    def on_optimization_complete(self, best_params, best_fitness):
        """Xử lý khi tối ưu hóa hoàn tất"""
        # Lưu kết quả
        self.optimized_params = best_params
        self.optimized_fitness = best_fitness
        
        # Hiển thị kết quả
        objective = self.objective_combo.currentText()
        params_text = f"Tham số tối ưu (Điểm {objective}: {best_fitness:.4f}):\n\n"
        
        # Moving Average
        if any(p in best_params for p in ['ma_short', 'ma_long', 'ma_trend']):
            params_text += "Moving Average:\n"
            if 'ma_short' in best_params:
                params_text += f"- MA Short: {best_params['ma_short']}\n"
            if 'ma_long' in best_params:
                params_text += f"- MA Long: {best_params['ma_long']}\n"
            if 'ma_trend' in best_params:
                params_text += f"- MA Trend: {best_params['ma_trend']}\n"
            params_text += "\n"
        
        # RSI
        if any(p in best_params for p in ['rsi_period', 'rsi_overbought', 'rsi_oversold']):
            params_text += "RSI:\n"
            if 'rsi_period' in best_params:
                params_text += f"- Chu kỳ: {best_params['rsi_period']}\n"
            if 'rsi_overbought' in best_params:
                params_text += f"- Ngưỡng quá mua: {best_params['rsi_overbought']}\n"
            if 'rsi_oversold' in best_params:
                params_text += f"- Ngưỡng quá bán: {best_params['rsi_oversold']}\n"
            params_text += "\n"
        
        # MACD
        if any(p in best_params for p in ['macd_fast', 'macd_slow', 'macd_signal']):
            params_text += "MACD:\n"
            if 'macd_fast' in best_params:
                params_text += f"- Fast: {best_params['macd_fast']}\n"
            if 'macd_slow' in best_params:
                params_text += f"- Slow: {best_params['macd_slow']}\n"
            if 'macd_signal' in best_params:
                params_text += f"- Signal: {best_params['macd_signal']}\n"
            params_text += "\n"
        
        # Bollinger Bands
        if any(p in best_params for p in ['bb_period', 'bb_std']):
            params_text += "Bollinger Bands:\n"
            if 'bb_period' in best_params:
                params_text += f"- Chu kỳ: {best_params['bb_period']}\n"
            if 'bb_std' in best_params:
                params_text += f"- Độ lệch chuẩn: {best_params['bb_std']}\n"
            params_text += "\n"
        
        # Tham số khác
        if any(p in best_params for p in ['min_confirmation', 'min_volatility']):
            params_text += "Tham số khác:\n"
            if 'min_confirmation' in best_params:
                params_text += f"- Xác nhận tối thiểu: {best_params['min_confirmation']}\n"
            if 'min_volatility' in best_params:
                params_text += f"- Biến động tối thiểu: {best_params['min_volatility']}%\n"
        
        # Cập nhật UI
        self.optimized_params_text.setText(params_text)
        
        # Kích hoạt các nút
        self.start_button.setEnabled(True)
        self.apply_button.setEnabled(True)
        self.save_button.setEnabled(True)
        
        # Hiển thị thông báo
        QMessageBox.information(
            self, 
            "Tối ưu hóa hoàn tất", 
            f"Quá trình tối ưu hóa đã hoàn tất với kết quả tốt nhất: {best_fitness:.4f}\n\n"
            "Bạn có thể xem kết quả chi tiết trong tab Kết Quả và áp dụng tham số mới."
        )
    
    def apply_optimized_parameters(self):
        """Áp dụng tham số tối ưu vào chiến lược hiện tại"""
        if not hasattr(self, 'optimized_params'):
            QMessageBox.warning(self, "Lỗi", "Không có tham số tối ưu để áp dụng")
            return
        
        reply = QMessageBox.question(
            self, 
            "Xác nhận áp dụng tham số", 
            "Bạn có muốn áp dụng tham số tối ưu vào chiến lược hiện tại không?",
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.No:
            return
            
        try:
            # Áp dụng tham số mới
            if self.bot_controller.strategy.apply_optimized_parameters(self.optimized_params):
                # Cập nhật tham số trong cấu hình
                self.bot_controller.settings_controller.save_strategy_settings(self.optimized_params)
                
                # Cập nhật hiển thị
                self.update_current_parameters()
                
                QMessageBox.information(
                    self, 
                    "Thành công", 
                    "Đã áp dụng tham số tối ưu vào chiến lược hiện tại"
                )
            else:
                QMessageBox.warning(
                    self, 
                    "Lỗi", 
                    "Không thể áp dụng tham số tối ưu"
                )
        except Exception as e:
            logger.error(f"Lỗi khi áp dụng tham số tối ưu: {e}")
            QMessageBox.critical(
                self, 
                "Lỗi", 
                f"Lỗi khi áp dụng tham số tối ưu: {str(e)}"
            )
    
    def save_parameters(self):
        """Lưu tham số tối ưu vào file"""
        if not hasattr(self, 'optimized_params'):
            QMessageBox.warning(self, "Lỗi", "Không có tham số tối ưu để lưu")
            return
            
        try:
            import json
            import time
            
            # Tạo thư mục reports nếu chưa có
            os.makedirs('reports', exist_ok=True)
            
            # Tạo tên file
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            default_filename = f"optimized_params_{timestamp}.json"
            
            # Mở dialog lưu file
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "Lưu tham số tối ưu", 
                os.path.join('reports', default_filename), 
                "JSON Files (*.json)"
            )
            
            if not file_path:
                return
                
            # Chuẩn bị dữ liệu
            data = {
                'timestamp': timestamp,
                'params': self.optimized_params,
                'fitness': self.optimized_fitness,
                'objective': self.objective_combo.currentText(),
                'symbol': self.symbol_combo.currentText(),
                'timeframe': self.timeframe_combo.currentText()
            }
            
            # Lưu file
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=4)
                
            QMessageBox.information(
                self, 
                "Thành công", 
                f"Đã lưu tham số tối ưu vào file:\n{file_path}"
            )
        except Exception as e:
            logger.error(f"Lỗi khi lưu tham số tối ưu: {e}")
            QMessageBox.critical(
                self, 
                "Lỗi", 
                f"Lỗi khi lưu tham số tối ưu: {str(e)}"
            )
    
    def update_progress(self, value, text):
        """Cập nhật tiến trình"""
        self.progress_bar.setValue(value)
        self.status_label.setText(text)