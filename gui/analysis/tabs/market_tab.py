from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser)
from gui.analysis.widgets.analysis_plot import AnalysisPlot
from utils.logger import logger

class MarketTab(QWidget):
    def __init__(self, parent=None):
        super(MarketTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Biểu đồ phân tích biến động
        chart_group = QGroupBox("Hiệu suất theo biến động thị trường")
        chart_layout = QVBoxLayout(chart_group)
        
        self.volatility_plot = AnalysisPlot(width=8, height=4)
        chart_layout.addWidget(self.volatility_plot)
        
        layout.addWidget(chart_group)
        
        # Thông tin chi tiết
        details_group = QGroupBox("Phân tích chi tiết")
        details_layout = QVBoxLayout(details_group)
        
        self.market_details_browser = QTextBrowser()
        self.market_details_browser.setMinimumHeight(250)
        details_layout.addWidget(self.market_details_browser)
        
        layout.addWidget(details_group)
        
        # Thêm khoảng trắng ở dưới
        layout.addStretch()
    
    def update_tab(self, market_performance):
        try:
            if not market_performance:
                self.market_details_browser.setHtml("<p>Không có dữ liệu phân tích thị trường.</p>")
                return
                
            # Vẽ biểu đồ hiệu suất theo biến động
            if 'volatility_analysis' in market_performance:
                volatility_data = market_performance['volatility_analysis']
                if volatility_data:
                    # Biểu đồ trung bình lợi nhuận theo biến động
                    categories = [item['volatility_category'] for item in volatility_data]
                    avg_returns = [item['mean'] for item in volatility_data]
                    win_rates = [item['win_rate'] * 100 for item in volatility_data]
                    
                    self.volatility_plot.plot_comparison(
                        categories, avg_returns, win_rates,
                        title="Hiệu suất theo biến động thị trường",
                        xlabel="Mức biến động",
                        ylabel="Giá trị (%)",
                        labels=["% Lợi nhuận trung bình", "% Tỷ lệ thắng"]
                    )
            
            # Hiển thị thông tin chi tiết
            best_condition = market_performance.get('best_market_condition', {})
            worst_condition = market_performance.get('worst_market_condition', {})
            
            html_content = "<h3>Hiệu suất theo điều kiện thị trường</h3>"
            
            if best_condition:
                html_content += f"""
                <p><b>Điều kiện thị trường tốt nhất:</b> {best_condition.get('condition', 'N/A')}</p>
                <ul>
                    <li>Lợi nhuận trung bình: {best_condition.get('avg_return', 0):.2f}%</li>
                    <li>Tỷ lệ thắng: {best_condition.get('win_rate', 0)*100:.1f}%</li>
                    <li>Số giao dịch: {best_condition.get('trade_count', 0)}</li>
                </ul>
                """
                
            if worst_condition:
                html_content += f"""
                <p><b>Điều kiện thị trường tệ nhất:</b> {worst_condition.get('condition', 'N/A')}</p>
                <ul>
                    <li>Lợi nhuận trung bình: {worst_condition.get('avg_return', 0):.2f}%</li>
                    <li>Tỷ lệ thắng: {worst_condition.get('win_rate', 0)*100:.1f}%</li>
                    <li>Số giao dịch: {worst_condition.get('trade_count', 0)}</li>
                </ul>
                """
                
            # Thêm khuyến nghị về điều kiện thị trường
            html_content += "<h3>Khuyến nghị:</h3><ul>"
            
            # Tìm khuyến nghị liên quan đến thị trường
            recommendations = market_performance.get('recommendations', [])
            if recommendations:
                for rec in recommendations:
                    html_content += f"<li>{rec.get('recommendation', '')}</li>"
            else:
                html_content += "<li>Không có khuyến nghị cụ thể về điều kiện thị trường.</li>"
                
            html_content += "</ul>"
            
            self.market_details_browser.setHtml(html_content)
                
        except Exception as e:
            logger.error(f"Error updating market tab: {e}")
            self.market_details_browser.setHtml(f"<p>Lỗi khi cập nhật phân tích thị trường: {str(e)}</p>")
