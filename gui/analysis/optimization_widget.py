import os
import threading
import pandas as pd
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                            QLabel, QComboBox, QSpinBox, QDoubleSpinBox, 
                            QCheckBox, QProgressBar, QGroupBox, QTabWidget,
                            QMessageBox, QFileDialog, QTextEdit, QFormLayout)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont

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
        
        self.stop_button = QPushButton("Dừng Tối Ưu Hóa")
        self.stop_button.setMinimumHeight(40)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_optimization)
        button_layout.addWidget(self.stop_button)
        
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
        
        # Kích hoạt nút dừng
        self.stop_button.setEnabled(True)
        
        # Cập nhật trạng thái
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang chuẩn bị dữ liệu...")
        
        # Tạo và khởi động thread tối ưu hóa
        self.current_task = threading.Thread(target=self.optimization_task, args=(config,))
        self.current_task.daemon = True
        self.current_task.start()
    
    def stop_optimization(self):
        """Dừng quá trình tối ưu hóa đang chạy"""
        try:
            # Kiểm tra xem có đang chạy tối ưu hóa hay không
            if not self.current_task or not self.current_task.is_alive():
                QMessageBox.information(self, "Thông báo", "Không có quá trình tối ưu hóa nào đang chạy")
                return
            
            reply = QMessageBox.question(
                self, 
                "Xác nhận dừng tối ưu hóa", 
                "Bạn có chắc chắn muốn dừng quá trình tối ưu hóa không? Kết quả tốt nhất hiện tại sẽ được giữ lại.",
                QMessageBox.Yes | QMessageBox.No, 
                QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                return
            
            # Lấy access tới strategy và optimizer
            strategy = self.bot_controller.strategy
            
            # Gửi tín hiệu hủy đến optimizer
            if hasattr(strategy, 'optimizer') and strategy.optimizer is not None:
                try:
                    strategy.optimizer.cancel_optimization()
                    
                    # Cập nhật trạng thái
                    self.progress_update.emit(self.progress_bar.value(), "Đang dừng tối ưu hóa...")
                    self.stop_button.setEnabled(False)
                    
                    # Hiển thị thông báo
                    QMessageBox.information(
                        self, 
                        "Đang dừng", 
                        "Đã gửi tín hiệu dừng đến quá trình tối ưu hóa. Vui lòng đợi cho đến khi quá trình hiện tại kết thúc."
                    )
                    
                except Exception as e:
                    logger.error(f"Lỗi khi hủy quá trình tối ưu hóa: {e}")
                    QMessageBox.warning(
                        self, 
                        "Lỗi", 
                        f"Không thể dừng quá trình tối ưu hóa: {str(e)}"
                    )
            else:
                QMessageBox.warning(
                    self, 
                    "Không thể dừng", 
                    "Không thể truy cập optimizer để dừng quá trình tối ưu hóa"
                )
        except Exception as e:
            logger.error(f"Lỗi khi dừng tối ưu hóa: {e}")
            QMessageBox.critical(
                self, 
                "Lỗi", 
                f"Đã xảy ra lỗi: {str(e)}"
            )
    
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
            original_run = None
            
            # Override parameter_space
            strategy_class = type(strategy)
            strategy._original_parameter_space = getattr(strategy, 'parameter_space', {})
            strategy.parameter_space = config['parameter_space']
            
            # Đăng ký callback theo dõi tiến trình
            def progress_callback(generation, total_generations, best_fitness):
                progress = 15 + int(85 * (generation / total_generations))
                self.progress_update.emit(progress, f"Thế hệ {generation}/{total_generations}, điểm số tốt nhất: {best_fitness:.4f}")
            
            # Mở rộng phương thức run của ParameterOptimizer để báo cáo tiến trình
            from analysis.parameter_optimizer import ParameterOptimizer
            original_run = ParameterOptimizer.run
            
            def patched_run(self, fitness_function):
                self.cancel_flag = False
                self.generation_stats = []
                self.fitness_function = fitness_function
                population = self._initialize_population()
                
                best_individual = None
                best_fitness = float('-inf')
                no_improvement_count = 0
                max_no_improvement = 5
                
                import time
                start_time = time.time()
                
                # Vòng lặp chính
                for generation in range(self.generations):
                    # Báo cáo tiến trình
                    if hasattr(self, 'progress_callback') and self.progress_callback:
                        current_best_fitness = best_fitness if best_fitness > float('-inf') else 0.0
                        self.progress_callback(generation+1, self.generations, current_best_fitness)
                    
                    # Kiểm tra cờ hủy
                    if self.cancel_flag:
                        logger.info(f"Quá trình tối ưu bị hủy sau {generation} thế hệ")
                        self.generation_stats.append({
                            'generation': generation,
                            'best_fitness': best_fitness if best_individual else float('-inf'),
                            'was_cancelled': True,
                            'avg_fitness': 0
                        })
                        break
                        
                    # Đánh giá quần thể
                    evaluated_population = self._evaluate_population(population)
                    
                    # Tìm cá thể tốt nhất trong thế hệ này
                    current_best = evaluated_population[0]
                    current_best_fitness = current_best[1]
                    
                    # Lưu thống kê về thế hệ
                    avg_fitness = sum(ind[1] for ind in evaluated_population) / len(evaluated_population)
                    self.generation_stats.append({
                        'generation': generation,
                        'best_fitness': current_best_fitness,
                        'avg_fitness': avg_fitness,
                        'best_params': current_best[0].copy()
                    })
                    
                    # Kiểm tra cải tiến
                    if current_best_fitness > best_fitness:
                        best_individual = current_best[0].copy()
                        best_fitness = current_best_fitness
                        no_improvement_count = 0
                        logger.info(f"Thế hệ {generation+1}/{self.generations}: Tìm thấy bộ tham số tốt hơn, điểm số = {best_fitness:.4f}")
                    else:
                        no_improvement_count += 1
                    
                    # Dừng sớm nếu không có cải tiến
                    if no_improvement_count >= max_no_improvement:
                        logger.info(f"Dừng sớm sau {generation+1} thế hệ do không có cải tiến")
                        break
                    
                    # Tiếp tục với quá trình tiến hóa như bình thường
                    elites, selected = self._selection(evaluated_population)
                    next_generation = elites.copy()
                    
                    while len(next_generation) < self.population_size:
                        import random
                        parent1 = random.choice(selected)
                        parent2 = random.choice(selected)
                        child1, child2 = self._crossover(parent1, parent2)
                        child1 = self._mutation(child1)
                        child2 = self._mutation(child2)
                        next_generation.append(child1)
                        if len(next_generation) < self.population_size:
                            next_generation.append(child2)
                    
                    population = next_generation
                
                # Đánh giá lần cuối
                if not self.cancel_flag:
                    final_evaluated = self._evaluate_population(population)
                    final_best = final_evaluated[0]
                    if final_best[1] > best_fitness:
                        best_individual = final_best[0].copy()
                        best_fitness = final_best[1]
                
                execution_time = time.time() - start_time
                logger.info(f"Quá trình tối ưu {('bị hủy' if self.cancel_flag else 'hoàn tất')} sau {execution_time:.2f} giây")
                
                if best_individual:
                    return best_individual, best_fitness
                else:
                    default_params = {}
                    for param, config in self.parameter_space.items():
                        if config['type'] == 'int':
                            default_params[param] = (config['min'] + config['max']) // 2
                        else:
                            default_params[param] = (config['min'] + config['max']) / 2
                    return default_params, float('-inf')
            
            try:
                # Patch phương thức run và gán progress_callback
                ParameterOptimizer.run = patched_run
                
                # Bắt đầu tối ưu hóa
                self.progress_update.emit(15, "Đang chạy thuật toán di truyền...")
                
                # Chạy tối ưu hóa
                best_params, best_fitness = strategy.optimize_parameters(df, optimization_config)
                
                # Đăng ký callback theo dõi tiến trình
                if hasattr(strategy, 'optimizer') and strategy.optimizer:
                    strategy.optimizer.progress_callback = progress_callback
                
                # Cập nhật biểu đồ hội tụ
                self.save_convergence_chart(strategy)
                
                # Hoàn tất
                self.progress_update.emit(100, "Tối ưu hóa hoàn tất")
                
                # Gửi kết quả
                self.optimization_complete.emit(best_params, best_fitness)
                
            finally:
                # Khôi phục lại phương thức run ban đầu
                if original_run:
                    ParameterOptimizer.run = original_run
                
                # Khôi phục parameter_space
                strategy.parameter_space = getattr(strategy, '_original_parameter_space', {})
            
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
            
            # Reset các nút
            self.start_button.setEnabled(True)
            self.stop_button.setEnabled(False)
    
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
                
                # Kiểm tra xem quá trình có bị hủy hay không
                was_cancelled = strategy.optimizer.cancel_flag
                
                # Vẽ đồ thị
                strategy.optimizer.plot_convergence(save_path=chart_path, show=False)
                
                # Cập nhật UI
                from PyQt5.QtGui import QPixmap
                pixmap = QPixmap(chart_path)
                if not pixmap.isNull():
                    scaled_pixmap = pixmap.scaled(600, 400, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    self.chart_label.setPixmap(scaled_pixmap)
                    self.chart_label.setAlignment(Qt.AlignCenter)
                    
                    # Hiển thị trạng thái nếu bị hủy
                    if was_cancelled:
                        status_text = "(Quá trình tối ưu hóa đã bị dừng)"
                        status_label = QLabel(status_text)
                        status_label.setStyleSheet("color: red; font-weight: bold;")
                        status_label.setAlignment(Qt.AlignCenter)
                        
                        # Tìm parent layout của chart_label
                        parent_layout = self.chart_label.parent().layout()
                        if parent_layout:
                            parent_layout.addWidget(status_label)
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
        self.stop_button.setEnabled(False)
        self.apply_button.setEnabled(True)
        self.save_button.setEnabled(True)
        
        # Kiểm tra xem quá trình có bị hủy hay không
        strategy = self.bot_controller.strategy
        was_cancelled = False
        
        if hasattr(strategy, 'optimizer') and strategy.optimizer is not None:
            was_cancelled = strategy.optimizer.cancel_flag
        
        # Hiển thị thông báo phù hợp
        if was_cancelled:
            QMessageBox.information(
                self, 
                "Tối ưu hóa bị dừng", 
                f"Quá trình tối ưu hóa đã bị dừng. Đã lưu kết quả tốt nhất tìm được: {best_fitness:.4f}\n\n"
                "Bạn có thể xem kết quả chi tiết trong tab Kết Quả và áp dụng tham số nếu muốn."
            )
        else:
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