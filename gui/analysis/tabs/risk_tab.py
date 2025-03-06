from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser)
from utils.logger import logger

class RiskTab(QWidget):
    def __init__(self, parent=None):
        super(RiskTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Nhóm metrics rủi ro
        risk_group = QGroupBox("Chỉ số rủi ro")
        risk_layout = QFormLayout(risk_group)
        
        self.max_dd_label = QLabel("--")
        self.avg_dd_label = QLabel("--")
        self.dd_duration_label = QLabel("--")
        self.volatility_label = QLabel("--")
        self.var_label = QLabel("--")
        self.es_label = QLabel("--")
        
        risk_layout.addRow("Drawdown tối đa:", self.max_dd_label)
        risk_layout.addRow("Drawdown trung bình:", self.avg_dd_label)
        risk_layout.addRow("Thời gian drawdown dài nhất:", self.dd_duration_label)
        risk_layout.addRow("Biến động (Volatility):", self.volatility_label)
        risk_layout.addRow("Value at Risk (95%):", self.var_label)
        risk_layout.addRow("Expected Shortfall (95%):", self.es_label)
        
        layout.addWidget(risk_group)
        
        # Nhóm metrics hiệu suất
        perf_group = QGroupBox("Chỉ số hiệu suất")
        perf_layout = QFormLayout(perf_group)
        
        self.sharpe_label = QLabel("--")
        self.sortino_label = QLabel("--")
        self.calmar_label = QLabel("--")
        self.profit_factor_label = QLabel("--")
        self.recovery_label = QLabel("--")
        self.win_streak_label = QLabel("--")
        self.loss_streak_label = QLabel("--")
        
        perf_layout.addRow("Sharpe Ratio:", self.sharpe_label)
        perf_layout.addRow("Sortino Ratio:", self.sortino_label)
        perf_layout.addRow("Calmar Ratio:", self.calmar_label)
        perf_layout.addRow("Profit Factor:", self.profit_factor_label)
        perf_layout.addRow("Recovery Factor:", self.recovery_label)
        perf_layout.addRow("Chuỗi thắng dài nhất:", self.win_streak_label)
        perf_layout.addRow("Chuỗi thua dài nhất:", self.loss_streak_label)
        
        layout.addWidget(perf_group)
        
        # Nhóm phân phối lợi nhuận
        dist_group = QGroupBox("Phân phối lợi nhuận")
        dist_layout = QFormLayout(dist_group)
        
        self.mean_return_label = QLabel("--")
        self.median_return_label = QLabel("--")
        self.std_return_label = QLabel("--")
        self.min_return_label = QLabel("--")
        self.max_return_label = QLabel("--")
        
        dist_layout.addRow("Lợi nhuận trung bình:", self.mean_return_label)
        dist_layout.addRow("Lợi nhuận trung vị:", self.median_return_label)
        dist_layout.addRow("Độ lệch chuẩn:", self.std_return_label)
        dist_layout.addRow("Lỗ lớn nhất:", self.min_return_label)
        dist_layout.addRow("Lãi lớn nhất:", self.max_return_label)
        
        layout.addWidget(dist_group)
        
        # Nhóm diễn giải
        interpretation_group = QGroupBox("Diễn giải kết quả")
        interpretation_layout = QVBoxLayout(interpretation_group)
        
        self.interpretation_browser = QTextBrowser()
        self.interpretation_browser.setMinimumHeight(150)
        interpretation_layout.addWidget(self.interpretation_browser)
        
        layout.addWidget(interpretation_group)
    
    def update_tab(self, risk_analysis):
        try:
            if not risk_analysis:
                return
                
            # Cập nhật metrics rủi ro
            risk_metrics = risk_analysis.get('risk_metrics', {})
            self.max_dd_label.setText(f"{risk_metrics.get('max_drawdown', 0):.2f}%")
            self.avg_dd_label.setText(f"{risk_metrics.get('avg_drawdown', 0):.2f}%")
            self.dd_duration_label.setText(f"{risk_metrics.get('longest_drawdown_duration', 0)} giao dịch")
            self.volatility_label.setText(f"{risk_metrics.get('volatility', 0):.2f}%")
            self.var_label.setText(f"{risk_metrics.get('var_95', 0):.2f}%")
            self.es_label.setText(f"{risk_metrics.get('expected_shortfall', 0):.2f}%")
            
            # Cập nhật metrics hiệu suất
            perf_metrics = risk_analysis.get('performance_metrics', {})
            self.sharpe_label.setText(f"{perf_metrics.get('sharpe_ratio', 0):.2f}")
            self.sortino_label.setText(f"{perf_metrics.get('sortino_ratio', 0):.2f}")
            self.calmar_label.setText(f"{perf_metrics.get('calmar_ratio', 0):.2f}")
            self.profit_factor_label.setText(f"{perf_metrics.get('profit_factor', 0):.2f}")
            self.recovery_label.setText(f"{perf_metrics.get('recovery_factor', 0):.2f}")
            self.win_streak_label.setText(f"{perf_metrics.get('win_streak', 0)}")
            self.loss_streak_label.setText(f"{perf_metrics.get('loss_streak', 0)}")
            
            # Cập nhật phân phối lợi nhuận
            dist = risk_analysis.get('distribution_metrics', {}).get('return_distribution', {})
            self.mean_return_label.setText(f"{dist.get('mean', 0):.2f}%")
            self.median_return_label.setText(f"{dist.get('median', 0):.2f}%")
            self.std_return_label.setText(f"{dist.get('std_dev', 0):.2f}%")
            self.min_return_label.setText(f"{dist.get('min', 0):.2f}%")
            self.max_return_label.setText(f"{dist.get('max', 0):.2f}%")
            
            # Cập nhật diễn giải
            interpretations = risk_analysis.get('interpretation', [])
            if interpretations:
                html_content = "<ul>"
                for interp in interpretations:
                    html_content += f"<li>{interp}</li>"
                html_content += "</ul>"
                self.interpretation_browser.setHtml(html_content)
            else:
                self.interpretation_browser.setHtml("<p>Không có diễn giải.</p>")
                
        except Exception as e:
            logger.error(f"Error updating risk tab: {e}")
