from PyQt5.QtWidgets import QWidget
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import numpy as np

class AnalysisPlot(FigureCanvas):
    """Canvas để hiển thị biểu đồ phân tích"""
    def __init__(self, width=6, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super(AnalysisPlot, self).__init__(self.fig)
        self.fig.tight_layout()

    def plot_bar(self, x_data, y_data, title='', xlabel='', ylabel=''):
        """Vẽ biểu đồ cột"""
        self.axes.clear()
        self.axes.bar(x_data, y_data)
        self.axes.set_title(title)
        self.axes.set_xlabel(xlabel)
        self.axes.set_ylabel(ylabel)
        self.axes.grid(True, axis='y', linestyle='--', alpha=0.7)
        
        # Thêm giá trị trên đỉnh của mỗi cột
        for i, v in enumerate(y_data):
            self.axes.text(i, v + 0.1, f"{v:.1f}", ha='center')
        
        self.fig.tight_layout()
        self.draw()

    def plot_comparison(self, categories, values1, values2, title='', xlabel='', ylabel='', labels=None):
        """Vẽ biểu đồ so sánh cột"""
        self.axes.clear()
        x = np.arange(len(categories))
        width = 0.35
        
        rects1 = self.axes.bar(x - width/2, values1, width, label=labels[0] if labels else 'Giá trị 1')
        rects2 = self.axes.bar(x + width/2, values2, width, label=labels[1] if labels else 'Giá trị 2')
        
        self.axes.set_title(title)
        self.axes.set_xlabel(xlabel)
        self.axes.set_ylabel(ylabel)
        self.axes.set_xticks(x)
        self.axes.set_xticklabels(categories)
        self.axes.legend()
        self.axes.grid(True, axis='y', linestyle='--', alpha=0.7)
        
        self.fig.tight_layout()
        self.draw()
