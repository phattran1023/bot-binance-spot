from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser)
from PyQt5.QtCore import Qt
from utils.logger import logger

class PredictionTab(QWidget):
    def __init__(self, parent=None):
        super(PredictionTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Nhóm hiệu suất gần đây
        recent_group = QGroupBox("Hiệu suất gần đây")
        recent_layout = QFormLayout(recent_group)
        
        self.recent_win_rate_label = QLabel("--")
        self.recent_avg_return_label = QLabel("--")
        self.recent_trade_count_label = QLabel("--")
        
        recent_layout.addRow("Tỷ lệ thắng gần đây:", self.recent_win_rate_label)
        recent_layout.addRow("Lợi nhuận trung bình gần đây:", self.recent_avg_return_label)
        recent_layout.addRow("Số giao dịch gần đây:", self.recent_trade_count_label)
        
        layout.addWidget(recent_group)
        
        # Nhóm dự đoán 30 ngày tới
        prediction_group = QGroupBox("Dự đoán 30 ngày tới")
        prediction_layout = QFormLayout(prediction_group)
        
        self.estimated_win_rate_label = QLabel("--")
        self.estimated_avg_return_label = QLabel("--")
        self.estimated_trades_label = QLabel("--")
        self.prediction_confidence_label = QLabel("--")
        
        prediction_layout.addRow("Tỷ lệ thắng ước tính:", self.estimated_win_rate_label)
        prediction_layout.addRow("Lợi nhuận trung bình ước tính:", self.estimated_avg_return_label)
        prediction_layout.addRow("Số giao dịch ước tính:", self.estimated_trades_label)
        prediction_layout.addRow("Độ tin cậy dự đoán:", self.prediction_confidence_label)
        
        layout.addWidget(prediction_group)
        
        # Nhóm phân tích kịch bản thị trường
        scenarios_group = QGroupBox("Phân tích kịch bản thị trường")
        scenarios_layout = QVBoxLayout(scenarios_group)
        
        self.scenarios_browser = QTextBrowser()
        self.scenarios_browser.setMinimumHeight(200)
        scenarios_layout.addWidget(self.scenarios_browser)
        
        layout.addWidget(scenarios_group)
        
        # Nhóm đánh giá rủi ro tương lai
        future_risk_group = QGroupBox("Đánh giá rủi ro tương lai")
        future_risk_layout = QVBoxLayout(future_risk_group)
        
        self.future_risk_label = QLabel("--")
        self.future_risk_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        self.future_risk_label.setAlignment(Qt.AlignCenter)
        future_risk_layout.addWidget(self.future_risk_label)
        
        layout.addWidget(future_risk_group)
        
        # Thêm khoảng trắng ở dưới
        layout.addStretch()
    
    def update_tab(self, future_performance):
        try:
            if not future_performance:
                self.scenarios_browser.setHtml("<p>Không có dữ liệu dự đoán hiệu suất.</p>")
                return
                
            if not future_performance.get('success'):
                self.scenarios_browser.setHtml(f"<p>{future_performance.get('message', 'Không thể dự đoán hiệu suất.')}</p>")
                return
                
            # Cập nhật hiệu suất gần đây
            recent = future_performance.get('recent_performance', {})
            if recent:
                self.recent_win_rate_label.setText(f"{recent.get('win_rate', 0):.1%}")
                self.recent_avg_return_label.setText(f"{recent.get('avg_return', 0):.2f}%")
                self.recent_trade_count_label.setText(f"{recent.get('trade_count', 0)}")
                
            # Cập nhật dự đoán 30 ngày tới
            next_30 = future_performance.get('next_30_days', {})
            if next_30:
                self.estimated_win_rate_label.setText(f"{next_30.get('estimated_win_rate', 0):.1%}")
                self.estimated_avg_return_label.setText(f"{next_30.get('estimated_avg_return_per_trade', 0):.2f}%")
                self.estimated_trades_label.setText(f"{next_30.get('estimated_trades', 0)}")
                
                confidence = next_30.get('confidence', 0)
                self.prediction_confidence_label.setText(f"{confidence:.1%}")
                
                # Thêm màu sắc cho độ tin cậy
                if confidence >= 0.8:
                    self.prediction_confidence_label.setStyleSheet("color: green; font-weight: bold;")
                elif confidence >= 0.6:
                    self.prediction_confidence_label.setStyleSheet("color: #006400; font-weight: bold;") # Dark green
                else:
                    self.prediction_confidence_label.setStyleSheet("color: orange; font-weight: bold;")
                
            # Cập nhật phân tích kịch bản
            scenarios = future_performance.get('market_scenarios', [])
            if scenarios:
                scenarios_html = "<table border='1' cellspacing='0' cellpadding='4' width='100%'>"
                scenarios_html += "<tr bgcolor='#f0f0f0'><th>Kịch bản</th><th>Xác suất</th><th>Tỷ lệ thắng</th><th>Lợi nhuận TB</th><th>Mô tả</th></tr>"
                
                for scenario in scenarios:
                    scenarios_html += "<tr>"
                    scenarios_html += f"<td>{scenario.get('scenario', '')}</td>"
                    scenarios_html += f"<td>{scenario.get('probability', 0):.1%}</td>"
                    scenarios_html += f"<td>{scenario.get('win_rate', 0):.1%}</td>"
                    scenarios_html += f"<td>{scenario.get('avg_return', 0):.2f}%</td>"
                    scenarios_html += f"<td>{scenario.get('description', '')}</td>"
                    scenarios_html += "</tr>"
                    
                scenarios_html += "</table>"
                self.scenarios_browser.setHtml(scenarios_html)
            else:
                self.scenarios_browser.setHtml("<p>Không có phân tích kịch bản thị trường.</p>")
                
            # Cập nhật đánh giá rủi ro
            risk = future_performance.get('risk_assessment', 'Không xác định')
            self.future_risk_label.setText(risk)
            
            # Thêm màu sắc cho đánh giá rủi ro
            if risk == 'Thấp':
                self.future_risk_label.setStyleSheet("color: green; font-size: 16px; font-weight: bold;")
            elif risk == 'Trung bình':
                self.future_risk_label.setStyleSheet("color: orange; font-size: 16px; font-weight: bold;")
            else:
                self.future_risk_label.setStyleSheet("color: red; font-size: 16px; font-weight: bold;")
                
        except Exception as e:
            logger.error(f"Error updating prediction tab: {e}")