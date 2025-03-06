from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser)
from gui.analysis.widgets.analysis_plot import AnalysisPlot
from utils.logger import logger

class TimingTab(QWidget):
    def __init__(self, parent=None):
        super(TimingTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Biểu đồ phân tích thời điểm giao dịch
        timing_group = QGroupBox("Hiệu suất theo giờ trong ngày")
        timing_layout = QVBoxLayout(timing_group)
        
        self.timing_plot = AnalysisPlot(width=8, height=3)
        timing_layout.addWidget(self.timing_plot)
        
        layout.addWidget(timing_group)
        
        # Biểu đồ phân tích thời gian nắm giữ
        hold_group = QGroupBox("Hiệu suất theo thời gian nắm giữ")
        hold_layout = QVBoxLayout(hold_group)
        
        self.holdtime_plot = AnalysisPlot(width=8, height=3)
        hold_layout.addWidget(self.holdtime_plot)
        
        layout.addWidget(hold_group)
        
        # Tổng kết
        summary_group = QGroupBox("Tổng kết phân tích thời gian")
        summary_layout = QFormLayout(summary_group)
        
        self.best_hour_label = QLabel("--")
        self.worst_hour_label = QLabel("--")
        self.best_day_label = QLabel("--")
        self.optimal_hold_time_label = QLabel("--")
        
        summary_layout.addRow("Giờ hiệu quả nhất:", self.best_hour_label)
        summary_layout.addRow("Giờ kém hiệu quả nhất:", self.worst_hour_label)
        summary_layout.addRow("Ngày hiệu quả nhất:", self.best_day_label)
        summary_layout.addRow("Thời gian nắm giữ tối ưu:", self.optimal_hold_time_label)
        
        layout.addWidget(summary_group)
        
        # Thêm khoảng trắng ở dưới
        layout.addStretch()
    
    def update_tab(self, timing_analysis):
        try:
            if not timing_analysis:
                return
                
            # Vẽ biểu đồ hiệu suất theo giờ
            if 'hour_performance' in timing_analysis:
                hour_data = timing_analysis['hour_performance']
                if hour_data:
                    hours = [item['hour'] for item in hour_data]
                    returns = [item['pnl_percent'] for item in hour_data]
                    
                    self.timing_plot.plot_bar(
                        hours, returns,
                        title="Lợi nhuận trung bình theo giờ trong ngày",
                        xlabel="Giờ trong ngày",
                        ylabel="Lợi nhuận (%)"
                    )
            
            # Vẽ biểu đồ hiệu suất theo thời gian nắm giữ
            if 'hold_time_performance' in timing_analysis:
                hold_data = timing_analysis['hold_time_performance']
                if hold_data:
                    categories = [item['hold_time_category'] for item in hold_data]
                    returns = [item['mean'] for item in hold_data]
                    counts = [item['count'] for item in hold_data]
                    
                    # Chuẩn hóa số lượng giao dịch để có thể hiển thị trên cùng một biểu đồ
                    max_return = max(returns) if returns else 1
                    normalized_counts = [c * max_return / max(counts) for c in counts] if counts else []
                    
                    self.holdtime_plot.plot_comparison(
                        categories, returns, normalized_counts,
                        title="Hiệu suất theo thời gian nắm giữ",
                        xlabel="Thời gian nắm giữ",
                        ylabel="Lợi nhuận (%)",
                        labels=["Lợi nhuận trung bình (%)", "Số lượng giao dịch (chuẩn hóa)"]
                    )
            
            # Cập nhật thông tin tổng kết
            if 'best_trading_time' in timing_analysis:
                best_time = timing_analysis['best_trading_time']
                self.best_hour_label.setText(f"{best_time.get('hour', '--')}:00 ({best_time.get('avg_return', 0):.2f}%)")
                
            if 'worst_trading_time' in timing_analysis:
                worst_time = timing_analysis['worst_trading_time']
                self.worst_hour_label.setText(f"{worst_time.get('hour', '--')}:00 ({worst_time.get('avg_return', 0):.2f}%)")
                
            if 'day_performance' in timing_analysis:
                day_perf = timing_analysis['day_performance']
                if day_perf:
                    best_day = max(day_perf, key=lambda x: x['pnl_percent'])
                    self.best_day_label.setText(f"{best_day['day_name']} ({best_day['pnl_percent']:.2f}%)")
                    
            if 'optimal_hold_time' in timing_analysis:
                optimal_hold = timing_analysis['optimal_hold_time']
                if optimal_hold:
                    self.optimal_hold_time_label.setText(
                        f"{optimal_hold.get('category', '--')} ({optimal_hold.get('avg_return', 0):.2f}%)"
                    )
                
        except Exception as e:
            logger.error(f"Error updating timing tab: {e}")
