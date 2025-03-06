from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QLabel,
                           QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
                           QTextBrowser, QProgressBar, QMessageBox, QGroupBox)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QDesktopServices
from PyQt5.QtCore import QUrl
from utils.logger import logger

class AdvancedAnalysisDialog(QDialog):
    """Hiển thị kết quả phân tích nâng cao từ backtest"""
    
    def __init__(self, backtest_results, bot_controller, parent=None):
        super().__init__(parent)
        self.backtest_results = backtest_results
        self.bot_controller = bot_controller
        self.analysis_results = None
        self.report_path = None
        
        # Lấy thông tin từ bot controller
        self.symbol = self.bot_controller.settings_controller.get_trading_params()['symbol']
        self.timeframe = "1h"  # Default
        self.strategy_settings = self.bot_controller.settings_controller.get_strategy_settings()
        self.strategy_name = bot_controller.settings_controller.get_strategy_settings().get('strategy_name', "moving_average")
        
        self.setupUI()
        self.analyze_results()
        
    def setupUI(self):
        self.setWindowTitle(f"Phân tích nâng cao - {self.symbol}")
        self.setMinimumSize(900, 600)
        
        layout = QVBoxLayout(self)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Phân tích nâng cao kết quả backtest")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addLayout(header_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        
        # Summary tab
        self.summary_tab = QWidget()
        self.summary_layout = QVBoxLayout(self.summary_tab)
        self.tabs.addTab(self.summary_tab, "Tóm tắt")
        
        # Detailed analysis tab
        self.detail_tab = QWidget()
        self.detail_layout = QVBoxLayout(self.detail_tab)
        self.tabs.addTab(self.detail_tab, "Phân tích chi tiết")
        
        # Optimization tab
        self.optimization_tab = QWidget()
        self.optimization_layout = QVBoxLayout(self.optimization_tab)
        self.tabs.addTab(self.optimization_tab, "Tối ưu hóa tham số")
        
        layout.addWidget(self.tabs)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # Bottom buttons
        button_layout = QHBoxLayout()
        
        self.generate_report_btn = QPushButton("Tạo báo cáo HTML")
        self.generate_report_btn.clicked.connect(self.generate_report)
        self.generate_report_btn.setEnabled(False)
        button_layout.addWidget(self.generate_report_btn)
        
        self.view_report_btn = QPushButton("Xem báo cáo")
        self.view_report_btn.clicked.connect(self.view_report)
        self.view_report_btn.setEnabled(False)
        button_layout.addWidget(self.view_report_btn)
        
        button_layout.addStretch()
        
        self.close_btn = QPushButton("Đóng")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)
        
        layout.addLayout(button_layout)
    
    def analyze_results(self):
        """Phân tích kết quả backtest và hiển thị"""
        if not self.backtest_results or not self.backtest_results.get('trades'):
            QMessageBox.warning(self, "Không có dữ liệu", 
                              "Không có đủ dữ liệu giao dịch để phân tích.")
            return
        
        # Cập nhật progress bar
        self.progress_bar.setValue(10)
        
        # Gọi phân tích từ bot controller
        self.analysis_results = self.bot_controller.analyze_backtest_results(self.backtest_results)
        
        # Cập nhật progress bar
        self.progress_bar.setValue(50)
        
        if not self.analysis_results or not self.analysis_results.get('success'):
            QMessageBox.warning(self, "Lỗi phân tích", 
                              f"Không thể phân tích kết quả: {self.analysis_results.get('message', 'Lỗi không xác định')}")
            self.progress_bar.setValue(0)
            return
        
        # Hiển thị kết quả phân tích
        self.display_summary()
        self.display_detail_analysis()
        self.display_optimization()
        
        # Cập nhật tiến trình và kích hoạt nút báo cáo
        self.progress_bar.setValue(100)
        self.generate_report_btn.setEnabled(True)
    
    def display_summary(self):
        """Hiển thị tóm tắt phân tích"""
        if not self.analysis_results:
            return
            
        # Xóa layout hiện tại
        for i in reversed(range(self.summary_layout.count())):
            widget = self.summary_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # Hiển thị khuyến nghị
        recommendations = self.analysis_results.get('recommendations', [])
        
        if recommendations:
            recommendations_group = QGroupBox("Khuyến nghị")
            recommendations_layout = QVBoxLayout(recommendations_group)
            
            for i, rec in enumerate(recommendations):
                rec_text = QLabel(f"<b>{i+1}. {rec['category']}: {rec['issue']}</b>")
                rec_text.setWordWrap(True)
                recommendations_layout.addWidget(rec_text)
                
                rec_detail = QLabel(f"<i>Khuyến nghị:</i> {rec['recommendation']}")
                rec_detail.setWordWrap(True)
                recommendations_layout.addWidget(rec_detail)
                
                # Add separator if not last item
                if i < len(recommendations) - 1:
                    separator = QLabel("")
                    separator.setStyleSheet("background-color: #e0e0e0; min-height: 1px; max-height: 1px;")
                    recommendations_layout.addWidget(separator)
            
            self.summary_layout.addWidget(recommendations_group)
        else:
            no_rec_label = QLabel("Không có khuyến nghị nào cho chiến lược này.")
            self.summary_layout.addWidget(no_rec_label)
        
        # Hiển thị thông tin thị trường
        if 'market_performance' in self.analysis_results:
            market_perf = self.analysis_results['market_performance']
            
            market_group = QGroupBox("Điều kiện thị trường tối ưu")
            market_layout = QVBoxLayout(market_group)
            
            best_condition = market_perf.get('best_market_condition', {})
            worst_condition = market_perf.get('worst_market_condition', {})
            
            if best_condition:
                best_label = QLabel(f"<b>Điều kiện tốt nhất:</b> {best_condition.get('condition', '')}")
                best_label.setWordWrap(True)
                market_layout.addWidget(best_label)
                
                best_return = QLabel(f"Lợi nhuận trung bình: <span style='color:green;'>{best_condition.get('avg_return', 0):.2f}%</span>")
                market_layout.addWidget(best_return)
                
                best_winrate = QLabel(f"Tỷ lệ thắng: {best_condition.get('win_rate', 0)*100:.1f}%")
                market_layout.addWidget(best_winrate)
            
            if worst_condition:
                worst_label = QLabel(f"<b>Điều kiện tệ nhất:</b> {worst_condition.get('condition', '')}")
                worst_label.setStyleSheet("margin-top: 10px;")
                worst_label.setWordWrap(True)
                market_layout.addWidget(worst_label)
                
                worst_return = QLabel(f"Lợi nhuận trung bình: <span style='color:red;'>{worst_condition.get('avg_return', 0):.2f}%</span>")
                market_layout.addWidget(worst_return)
                
                worst_winrate = QLabel(f"Tỷ lệ thắng: {worst_condition.get('win_rate', 0)*100:.1f}%")
                market_layout.addWidget(worst_winrate)
            
            self.summary_layout.addWidget(market_group)
        
        # Hiển thị dự báo hiệu suất
        if 'future_performance' in self.analysis_results:
            future = self.analysis_results['future_performance']
            
            future_group = QGroupBox("Dự đoán hiệu suất tương lai")
            future_layout = QVBoxLayout(future_group)
            
            next_30 = future.get('next_30_days', {})
            if next_30:
                next30_label = QLabel("<b>Dự đoán 30 ngày tới:</b>")
                future_layout.addWidget(next30_label)
                
                win_rate = QLabel(f"Tỷ lệ thắng dự kiến: {next_30.get('estimated_win_rate', 0)*100:.1f}%")
                future_layout.addWidget(win_rate)
                
                avg_return = next_30.get('estimated_avg_return_per_trade', 0)
                color = "green" if avg_return > 0 else "red"
                return_label = QLabel(f"Lợi nhuận/giao dịch: <span style='color:{color};'>{avg_return:.2f}</span>")
                future_layout.addWidget(return_label)
                
                trades_label = QLabel(f"Số giao dịch dự kiến: {next_30.get('estimated_trades', 0)}")
                future_layout.addWidget(trades_label)
                
                confidence_label = QLabel(f"Độ tin cậy: {next_30.get('confidence', 0)*100:.0f}%")
                future_layout.addWidget(confidence_label)
            
            self.summary_layout.addWidget(future_group)
        
        # Thêm khoảng trống ở cuối
        self.summary_layout.addStretch()
    
    def display_detail_analysis(self):
        """Hiển thị phân tích chi tiết"""
        if not self.analysis_results:
            return
            
        # Xóa layout hiện tại
        for i in reversed(range(self.detail_layout.count())):
            widget = self.detail_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # Hiển thị phân tích thời gian
        if 'timing_analysis' in self.analysis_results:
            timing = self.analysis_results['timing_analysis']
            
            timing_group = QGroupBox("Phân tích thời gian giao dịch")
            timing_layout = QVBoxLayout(timing_group)
            
            # Thời gian nắm giữ tối ưu
            hold_time = timing.get('optimal_hold_time', {})
            if hold_time:
                hold_label = QLabel(f"<b>Thời gian nắm giữ tối ưu:</b> {hold_time.get('category', '')}")
                hold_label.setWordWrap(True)
                timing_layout.addWidget(hold_label)
                
                hold_return = QLabel(f"Lợi nhuận trung bình: <span style='color:green;'>{hold_time.get('avg_return', 0):.2f}%</span>")
                timing_layout.addWidget(hold_return)
                
                hold_count = QLabel(f"Số giao dịch: {hold_time.get('trade_count', 0)}")
                timing_layout.addWidget(hold_count)
            
            # Thời điểm trong ngày tốt/tệ nhất
            best_time = timing.get('best_trading_time', {})
            worst_time = timing.get('worst_trading_time', {})
            
            if best_time:
                best_hour_label = QLabel(f"<b>Giờ giao dịch tốt nhất:</b> {best_time.get('hour', '')}:00")
                best_hour_label.setStyleSheet("margin-top: 10px;")
                timing_layout.addWidget(best_hour_label)
                
                best_hour_return = QLabel(f"Lợi nhuận trung bình: <span style='color:green;'>{best_time.get('avg_return', 0):.2f}%</span>")
                timing_layout.addWidget(best_hour_return)
            
            if worst_time:
                worst_hour_label = QLabel(f"<b>Giờ giao dịch tệ nhất:</b> {worst_time.get('hour', '')}:00")
                worst_hour_label.setStyleSheet("margin-top: 10px;")
                timing_layout.addWidget(worst_hour_label)
                
                worst_hour_return = QLabel(f"Lợi nhuận trung bình: <span style='color:red;'>{worst_time.get('avg_return', 0):.2f}%</span>")
                timing_layout.addWidget(worst_hour_return)
            
            self.detail_layout.addWidget(timing_group)
        
        # Hiển thị phân tích giao dịch thua lỗ
        if 'loss_analysis' in self.analysis_results:
            loss = self.analysis_results['loss_analysis']
            
            loss_group = QGroupBox("Phân tích giao dịch thua lỗ")
            loss_layout = QVBoxLayout(loss_group)
            
            loss_stats = loss.get('stats', {})
            if loss_stats:
                count_label = QLabel(f"Số giao dịch thua: <b>{loss_stats.get('count', 0)}</b>")
                loss_layout.addWidget(count_label)
                
                avg_loss_label = QLabel(f"Tỷ lệ lỗ trung bình: <span style='color:red;'>{loss_stats.get('avg_loss_percent', 0):.2f}%</span>")
                loss_layout.addWidget(avg_loss_label)
                
                max_loss_label = QLabel(f"Tỷ lệ lỗ lớn nhất: <span style='color:red;'>{loss_stats.get('max_loss_percent', 0):.2f}%</span>")
                loss_layout.addWidget(max_loss_label)
                
                consecutive_loss_label = QLabel(f"Chuỗi thua liên tiếp dài nhất: <b>{loss_stats.get('consecutive_losses', 0)}</b>")
                loss_layout.addWidget(consecutive_loss_label)
            
            loss_recs = loss.get('recommendations', [])
            if loss_recs:
                recs_label = QLabel("<b>Đề xuất cải thiện:</b>")
                recs_label.setStyleSheet("margin-top: 10px;")
                loss_layout.addWidget(recs_label)
                
                for rec in loss_recs:
                    rec_label = QLabel(f"• <b>{rec['issue']}</b>: {rec['suggestion']}")
                    rec_label.setWordWrap(True)
                    loss_layout.addWidget(rec_label)
            
            self.detail_layout.addWidget(loss_group)
        
        # Thêm khoảng trống ở cuối
        self.detail_layout.addStretch()
    
    def display_optimization(self):
        """Hiển thị tối ưu hóa tham số"""
        if not self.analysis_results:
            return
            
        # Xóa layout hiện tại
        for i in reversed(range(self.optimization_layout.count())):
            widget = self.optimization_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        if 'param_optimization' in self.analysis_results:
            param_opt = self.analysis_results['param_optimization']
            
            # Hiển thị tham số hiện tại và đề xuất
            if param_opt.get('success'):
                current = param_opt.get('current_params', {})
                recommended = param_opt.get('recommended_params', {})
                improvement = param_opt.get('improvement', {})
                
                # Tạo bảng so sánh
                param_table = QTableWidget(len(current), 3)
                param_table.setHorizontalHeaderLabels(["Tham số", "Hiện tại", "Đề xuất"])
                param_table.verticalHeader().setVisible(False)
                param_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
                
                # Điền dữ liệu vào bảng
                for i, (key, value) in enumerate(current.items()):
                    # Tham số
                    param_table.setItem(i, 0, QTableWidgetItem(key))
                    
                    # Giá trị hiện tại
                    param_table.setItem(i, 1, QTableWidgetItem(str(value)))
                    
                    # Giá trị đề xuất
                    new_value = recommended.get(key, value)
                    param_table.setItem(i, 2, QTableWidgetItem(str(new_value)))
                    
                    # Highlight nếu có thay đổi
                    if value != new_value:
                        param_table.item(i, 2).setBackground(Qt.yellow)
                
                self.optimization_layout.addWidget(QLabel("<b>So sánh tham số:</b>"))
                self.optimization_layout.addWidget(param_table)
                
                # Hiển thị cải thiện dự kiến
                improvement_group = QGroupBox("Cải thiện dự kiến")
                improvement_layout = QVBoxLayout(improvement_group)
                
                current_pnl = improvement.get('current_pnl', 0)
                estimated_pnl = improvement.get('estimated_pnl', 0)
                pnl_increase = improvement.get('pnl_increase', 0)
                pnl_increase_percent = improvement.get('pnl_increase_percent', 0)
                
                curr_pnl_label = QLabel(f"PnL hiện tại: <b>{current_pnl:.2f}</b>")
                improvement_layout.addWidget(curr_pnl_label)
                
                est_pnl_label = QLabel(f"PnL dự kiến: <b>{estimated_pnl:.2f}</b>")
                improvement_layout.addWidget(est_pnl_label)
                
                increase_label = QLabel(f"Tăng: <span style='color:green;'>{pnl_increase:.2f} ({pnl_increase_percent:.2f}%)</span>")
                improvement_layout.addWidget(increase_label)
                
                # Thêm giải thích
                if 'explanation' in param_opt and param_opt['explanation']:
                    explanation_label = QLabel("<b>Giải thích:</b>")
                    explanation_label.setStyleSheet("margin-top: 10px;")
                    improvement_layout.addWidget(explanation_label)
                    
                    for exp in param_opt['explanation']:
                        exp_label = QLabel(f"• {exp}")
                        exp_label.setWordWrap(True)
                        improvement_layout.addWidget(exp_label)
                
                self.optimization_layout.addWidget(improvement_group)
                
                # Thêm nút áp dụng tham số
                apply_btn = QPushButton("Áp dụng tham số đề xuất")
                apply_btn.clicked.connect(lambda: self.apply_recommended_params(recommended))
                self.optimization_layout.addWidget(apply_btn)
            else:
                # Hiển thị thông báo nếu không thể tối ưu hóa
                message = param_opt.get('message', 'Không thể tối ưu hóa tham số.')
                self.optimization_layout.addWidget(QLabel(message))
        
        # Thêm khoảng trống ở cuối
        self.optimization_layout.addStretch()
    
    def apply_recommended_params(self, recommended_params):
        """Áp dụng các tham số được đề xuất"""
        try:
            # Xác định loại chiến lược
            strategy_name = self.bot_controller.settings_controller.get_strategy_settings().get('strategy_name', 'moving_average')
            
            # Áp dụng tham số dựa trên loại chiến lược
            if strategy_name == 'moving_average':
                short_ma = recommended_params.get('short_window', 9)
                long_ma = recommended_params.get('long_window', 20)
                
                # Lưu tham số mới
                success = self.bot_controller.settings_controller.save_strategy_settings(
                    "Moving Average Crossover",  # Tên hiển thị
                    short_ma,
                    long_ma,
                    self.strategy_settings.get('rsi_period', 14)  # Giữ nguyên tham số RSI
                )
            elif strategy_name == 'rsi':
                period = recommended_params.get('period', 14)
                overbought = recommended_params.get('overbought', 70)
                oversold = recommended_params.get('oversold', 30)
                
                # Lưu tham số mới
                success = self.bot_controller.settings_controller.save_strategy_settings(
                    "RSI",  # Tên hiển thị
                    self.strategy_settings.get('short_ma_period', 9),  # Giữ nguyên tham số MA
                    self.strategy_settings.get('long_ma_period', 20),  # Giữ nguyên tham số MA
                    period,
                    overbought,
                    oversold
                )
            else:
                QMessageBox.warning(self, "Lỗi", f"Không hỗ trợ chiến lược {strategy_name}")
                return
                
            if success:
                QMessageBox.information(self, "Thành công", "Đã áp dụng tham số mới cho chiến lược.")
            else:
                QMessageBox.warning(self, "Lỗi", "Không thể áp dụng tham số mới.")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi áp dụng tham số: {str(e)}")
    
    def generate_report(self):
        """Tạo báo cáo HTML từ kết quả phân tích"""
        try:
            report_result = self.bot_controller.generate_advanced_report(
                self.analysis_results,
                self.symbol,
                self.timeframe,
                self.strategy_name
            )
            
            if report_result and report_result.get('success'):
                self.report_path = report_result.get('report_path')
                self.view_report_btn.setEnabled(True)
                QMessageBox.information(self, "Thành công", 
                                      f"Đã tạo báo cáo tại: {self.report_path}")
            else:
                QMessageBox.warning(self, "Lỗi", 
                                  f"Không thể tạo báo cáo: {report_result.get('message', 'Lỗi không xác định')}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi tạo báo cáo: {str(e)}")
    
    def view_report(self):
        """Mở báo cáo HTML trong trình duyệt"""
        if not self.report_path:
            QMessageBox.warning(self, "Lỗi", "Chưa có báo cáo nào được tạo.")
            return
            
        try:
            # Chuyển đổi đường dẫn thành URL
            url = QUrl.fromLocalFile(self.report_path)
            QDesktopServices.openUrl(url)
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Không thể mở báo cáo: {str(e)}")
