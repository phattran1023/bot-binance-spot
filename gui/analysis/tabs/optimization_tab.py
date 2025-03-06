from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser)
from utils.logger import logger

class OptimizationTab(QWidget):
    def __init__(self, parent=None):
        super(OptimizationTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo label thông báo trên cùng
        self.status_label = QLabel("Đang tải dữ liệu phân tích...")
        self.status_label.setStyleSheet("color: blue;")
        layout.addWidget(self.status_label)
        
        # Nhóm tham số hiện tại
        current_group = QGroupBox("Tham số hiện tại")
        current_layout = QFormLayout(current_group)
        
        self.current_params_browser = QTextBrowser()
        self.current_params_browser.setMaximumHeight(100)
        current_layout.addRow(self.current_params_browser)
        
        layout.addWidget(current_group)
        
        # Nhóm tham số đề xuất
        recommended_group = QGroupBox("Tham số đề xuất")
        recommended_layout = QFormLayout(recommended_group)
        
        self.recommended_params_browser = QTextBrowser()
        self.recommended_params_browser.setMaximumHeight(100)
        recommended_layout.addRow(self.recommended_params_browser)
        
        layout.addWidget(recommended_group)
        
        # Nhóm ước tính cải thiện
        improvement_group = QGroupBox("Ước tính cải thiện")
        improvement_layout = QFormLayout(improvement_group)
        
        self.current_pnl_label = QLabel("--")
        self.estimated_pnl_label = QLabel("--")
        self.pnl_increase_label = QLabel("--")
        self.pnl_increase_percent_label = QLabel("--")
        
        improvement_layout.addRow("PnL hiện tại:", self.current_pnl_label)
        improvement_layout.addRow("PnL ước tính:", self.estimated_pnl_label)
        improvement_layout.addRow("Tăng PnL:", self.pnl_increase_label)
        improvement_layout.addRow("Tăng PnL (%):", self.pnl_increase_percent_label)
        
        layout.addWidget(improvement_group)
        
        # Nhóm giải thích tối ưu hóa
        explanation_group = QGroupBox("Giải thích tối ưu hóa")
        explanation_layout = QVBoxLayout(explanation_group)
        
        self.optimization_explanation_browser = QTextBrowser()
        self.optimization_explanation_browser.setMinimumHeight(200)
        explanation_layout.addWidget(self.optimization_explanation_browser)
        
        layout.addWidget(explanation_group)
        
        # Thêm khoảng trắng ở dưới
        layout.addStretch()
    
    def update_tab(self, optimization_data):
        try:
            if not optimization_data:
                self.status_label.setText("Không có dữ liệu tối ưu hóa tham số.")
                self.status_label.setStyleSheet("color: orange;")
                self.optimization_explanation_browser.setHtml("<p>Không có dữ liệu tối ưu hóa tham số.</p>")
                return
                
            self.status_label.setVisible(False)  # Ẩn thông báo khi đã có dữ liệu
                
            if not optimization_data.get('success'):
                message = optimization_data.get('message', 'Không thể tối ưu hóa tham số.')
                self.optimization_explanation_browser.setHtml(f"<p>{message}</p>")
                return
                
            # Cập nhật tham số hiện tại
            current_params = optimization_data.get('current_params', {})
            if current_params:
                current_html = "<ul>"
                for key, value in current_params.items():
                    current_html += f"<li><b>{key}</b>: {value}</li>"
                current_html += "</ul>"
                self.current_params_browser.setHtml(current_html)
            else:
                self.current_params_browser.setHtml("<p>Không có thông tin về tham số hiện tại.</p>")
                
            # Cập nhật tham số đề xuất
            recommended_params = optimization_data.get('recommended_params', {})
            if recommended_params:
                recommended_html = "<ul>"
                for key, value in recommended_params.items():
                    recommended_html += f"<li><b>{key}</b>: {value}</li>"
                recommended_html += "</ul>"
                self.recommended_params_browser.setHtml(recommended_html)
            else:
                self.recommended_params_browser.setHtml("<p>Không có tham số được đề xuất.</p>")
                
            # Cập nhật ước tính cải thiện
            improvement = optimization_data.get('improvement', {})
            if improvement:
                self.current_pnl_label.setText(f"{improvement.get('current_pnl', 0):.2f} USDT")
                self.estimated_pnl_label.setText(f"{improvement.get('estimated_pnl', 0):.2f} USDT")
                self.pnl_increase_label.setText(f"{improvement.get('pnl_increase', 0):.2f} USDT")
                
                pnl_increase_pct = improvement.get('pnl_increase_percent', 0)
                self.pnl_increase_percent_label.setText(f"{pnl_increase_pct:.2f}%")
                
                # Thêm màu sắc cho % tăng
                if pnl_increase_pct >= 10:
                    self.pnl_increase_percent_label.setStyleSheet("color: green; font-weight: bold;")
                elif pnl_increase_pct >= 5:
                    self.pnl_increase_percent_label.setStyleSheet("color: #006400; font-weight: bold;") # Dark green
                else:
                    self.pnl_increase_percent_label.setStyleSheet("color: black;")
                
            # Cập nhật giải thích
            explanation = optimization_data.get('explanation', [])
            if explanation:
                html_content = "<ul>"
                for exp in explanation:
                    html_content += f"<li>{exp}</li>"
                html_content += "</ul>"
                self.optimization_explanation_browser.setHtml(html_content)
            else:
                self.optimization_explanation_browser.setHtml("<p>Không có giải thích chi tiết về tối ưu hóa.</p>")
                
        except Exception as e:
            logger.error(f"Error updating optimization tab: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
            self.status_label.setStyleSheet("color: red;")
