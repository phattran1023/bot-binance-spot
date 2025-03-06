from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QTabWidget, QWidget, QLabel, 
                           QPushButton, QHBoxLayout, QFileDialog, QMessageBox, QStatusBar)
from PyQt5.QtCore import Qt
import pandas as pd
import os
from datetime import datetime

from analysis.advanced_analyzer import AdvancedAnalyzer
from analysis.loss_analyzer import LossAnalyzer
from utils.logger import logger

# Import các tab đã refactor
from gui.analysis.tabs.overview_tab import OverviewTab
from gui.analysis.tabs.market_tab import MarketTab
from gui.analysis.tabs.timing_tab import TimingTab
from gui.analysis.tabs.losses_tab import LossesTab
from gui.analysis.tabs.risk_tab import RiskTab
from gui.analysis.tabs.optimization_tab import OptimizationTab
from gui.analysis.tabs.prediction_tab import PredictionTab

class AdvancedAnalysisDialog(QDialog):
    """Hộp thoại hiển thị phân tích nâng cao"""
    
    def __init__(self, backtest_results, bot_controller, parent=None):
        super().__init__(parent)
        self.backtest_results = backtest_results
        self.bot_controller = bot_controller
        self.analyzer = AdvancedAnalyzer()
        self.loss_analyzer = LossAnalyzer()
        self.analysis_results = None
        self.setupUI()
        self.run_analysis()
    
    def setupUI(self):
        self.setWindowTitle("Phân tích nâng cao")
        self.setMinimumSize(900, 700)
        
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        title_label = QLabel("Phân tích kết quả giao dịch")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Tab container
        self.tab_widget = QTabWidget()
        
        # Khởi tạo các tab
        self.tab_overview = OverviewTab()
        self.tab_market = MarketTab()
        self.tab_timing = TimingTab()
        self.tab_losses = LossesTab()
        self.tab_risk = RiskTab()
        self.tab_optimization = OptimizationTab()
        self.tab_prediction = PredictionTab()
        
        # Thêm các tab vào tab widget
        self.tab_widget.addTab(self.tab_overview, "Tổng quan")
        self.tab_widget.addTab(self.tab_market, "Phân tích thị trường")
        self.tab_widget.addTab(self.tab_timing, "Phân tích thời gian")
        self.tab_widget.addTab(self.tab_losses, "Phân tích giao dịch thua lỗ")
        self.tab_widget.addTab(self.tab_risk, "Đánh giá rủi ro")
        self.tab_widget.addTab(self.tab_optimization, "Tối ưu hóa tham số")
        self.tab_widget.addTab(self.tab_prediction, "Dự đoán hiệu suất")
        
        layout.addWidget(self.tab_widget)
        
        # Button area
        button_layout = QHBoxLayout()
        self.export_btn = QPushButton("Xuất báo cáo HTML")
        self.export_btn.clicked.connect(self.export_report)
        self.close_btn = QPushButton("Đóng")
        self.close_btn.clicked.connect(self.accept)
        
        button_layout.addStretch()
        button_layout.addWidget(self.export_btn)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def run_analysis(self):
        """Chạy phân tích nâng cao"""
        try:
            if not self.backtest_results or not self.backtest_results.get('trades'):
                self.show_error_message("Không đủ dữ liệu để phân tích")
                return
                
            # Lấy thông tin cơ bản từ kết quả backtest
            symbol = self.backtest_results.get('symbol', 'UNKNOWN')
            timeframe = self.backtest_results.get('timeframe', '1h')
            strategy_name = self.backtest_results.get('strategy_name', 'unknown')
            strategy_params = self.backtest_results.get('params', {})
            
            # Hiển thị thông báo đang phân tích
            self.status_bar = QStatusBar()
            self.layout().addWidget(self.status_bar)
            self.status_bar.showMessage(f"Đang phân tích {symbol} với chiến lược {strategy_name}...")
            
            # Chạy phân tích nâng cao
            self.analysis_results = self.analyzer.analyze_backtest_results(
                self.backtest_results,
                symbol,
                timeframe,
                strategy_name,
                strategy_params
            )
            
            # Đặc biệt phân tích thêm giao dịch thua lỗ riêng để đảm bảo có kết quả
            trades = self.backtest_results.get('trades', [])
            if not isinstance(trades, pd.DataFrame):
                trades = pd.DataFrame(trades)
                
            self.loss_analysis = self.loss_analyzer.analyze(trades)
            
            # Xóa status bar sau khi hoàn thành
            self.status_bar.clearMessage()
            self.status_bar.setVisible(False)
            
            # Hiển thị kết quả phân tích
            self.update_ui_with_analysis()
            
        except Exception as e:
            logger.error(f"Lỗi khi chạy phân tích nâng cao: {e}")
            self.show_error_message(f"Lỗi khi phân tích: {str(e)}")
    
    def update_ui_with_analysis(self):
        """Cập nhật giao diện với kết quả phân tích"""
        try:
            if not self.analysis_results:
                return
            
            # Cập nhật từng tab
            self.tab_overview.update_tab(self.analysis_results, self.backtest_results)
            self.tab_market.update_tab(self.analysis_results.get('market_performance', {}))
            self.tab_timing.update_tab(self.analysis_results.get('timing_analysis', {}))
            
            # Ưu tiên sử dụng phân tích thua lỗ riêng
            if hasattr(self, 'loss_analysis') and self.loss_analysis:
                self.tab_losses.update_tab(self.loss_analysis)
            else:
                self.tab_losses.update_tab(self.analysis_results.get('loss_analysis', {}))
                
            self.tab_risk.update_tab(self.analysis_results.get('risk_analysis', {}))
            self.tab_optimization.update_tab(self.analysis_results.get('param_optimization', {}))
            self.tab_prediction.update_tab(self.analysis_results.get('future_performance', {}))
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật UI với kết quả phân tích: {e}")
    
    def export_report(self):
        """Xuất báo cáo phân tích nâng cao ra file HTML"""
        try:
            if not self.analysis_results:
                self.show_error_message("Chưa có kết quả phân tích để xuất báo cáo.")
                return
                
            # Tạo đường dẫn mặc định
            symbol = self.analysis_results.get('symbol', 'unknown')
            strategy = self.analysis_results.get('strategy_name', 'strategy')
            date_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            default_path = f"D:/BotTrading/reports/analysis_{symbol}_{strategy}_{date_str}.html"
            
            # Tạo thư mục nếu chưa tồn tại
            os.makedirs("D:/BotTrading/reports", exist_ok=True)
            
            # Hiển thị dialog chọn nơi lưu file
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Lưu báo cáo phân tích", 
                default_path, "HTML Files (*.html)"
            )
            
            if not file_path:
                return
            
            # Sử dụng report generator để tạo báo cáo HTML
            symbol = self.analysis_results.get('symbol', 'UNKNOWN')
            timeframe = self.analysis_results.get('timeframe', '1h')
            strategy_name = self.analysis_results.get('strategy_name', 'unknown')
            
            report_result = self.analyzer.generate_advanced_report(
                self.analysis_results, symbol, timeframe, strategy_name
            )
            
            if report_result and report_result.get('success'):
                # Lưu báo cáo
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(report_result.get('html', ''))
                
                QMessageBox.information(self, "Xuất báo cáo", 
                                     f"Báo cáo đã được lưu thành công tại {file_path}")
            else:
                self.show_error_message("Lỗi khi tạo báo cáo HTML.")
                
        except Exception as e:
            logger.error(f"Lỗi khi xuất báo cáo: {e}")
            self.show_error_message(f"Lỗi khi xuất báo cáo: {str(e)}")
    
    def show_error_message(self, message):
        """Hiển thị thông báo lỗi"""
        QMessageBox.critical(self, "Lỗi", message)
