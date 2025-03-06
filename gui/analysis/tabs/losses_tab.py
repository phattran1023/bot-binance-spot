from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, QFormLayout, 
                           QLabel, QTextBrowser, QScrollArea)
from utils.logger import logger

class LossesTab(QWidget):
    def __init__(self, parent=None):
        super(LossesTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Tạo khu vực cuộn để chứa nhiều nội dung
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # Nhóm thông số thống kê thua lỗ
        stats_group = QGroupBox("Thống kê thua lỗ")
        stats_layout = QFormLayout(stats_group)
        
        self.loss_count_label = QLabel("--")
        self.avg_loss_label = QLabel("--")
        self.max_loss_label = QLabel("--")
        self.consecutive_losses_label = QLabel("--")
        self.loss_rate_label = QLabel("--")
        
        stats_layout.addRow("Số giao dịch thua:", self.loss_count_label)
        stats_layout.addRow("Thua lỗ trung bình:", self.avg_loss_label)
        stats_layout.addRow("Thua lỗ lớn nhất:", self.max_loss_label)
        stats_layout.addRow("Chuỗi thua dài nhất:", self.consecutive_losses_label)
        stats_layout.addRow("Tỷ lệ thua:", self.loss_rate_label)
        
        scroll_layout.addWidget(stats_group)
        
        # Nhóm phân tích thời gian nắm giữ
        hold_time_group = QGroupBox("Phân tích thời gian nắm giữ")
        hold_time_layout = QFormLayout(hold_time_group)
        
        self.losing_hold_time_label = QLabel("--")
        self.winning_hold_time_label = QLabel("--")
        self.hold_time_diff_label = QLabel("--")
        self.worst_hold_time_label = QLabel("--")
        
        hold_time_layout.addRow("Thời gian nắm giữ trung bình (thua):", self.losing_hold_time_label)
        hold_time_layout.addRow("Thời gian nắm giữ trung bình (thắng):", self.winning_hold_time_label)
        hold_time_layout.addRow("Chênh lệch thời gian nắm giữ:", self.hold_time_diff_label)
        hold_time_layout.addRow("Khoảng thời gian nắm giữ tệ nhất:", self.worst_hold_time_label)
        
        scroll_layout.addWidget(hold_time_group)
        
        # Nhóm mẫu thua lỗ
        patterns_group = QGroupBox("Các mẫu thua lỗ phát hiện")
        patterns_layout = QVBoxLayout(patterns_group)
        
        self.patterns_browser = QTextBrowser()
        self.patterns_browser.setMinimumHeight(150)
        patterns_layout.addWidget(self.patterns_browser)
        
        scroll_layout.addWidget(patterns_group)
        
        # Nhóm khuyến nghị
        recommendations_group = QGroupBox("Khuyến nghị giảm thiểu thua lỗ")
        recommendations_layout = QVBoxLayout(recommendations_group)
        
        self.recommendations_browser = QTextBrowser()
        self.recommendations_browser.setMinimumHeight(180)
        recommendations_layout.addWidget(self.recommendations_browser)
        
        scroll_layout.addWidget(recommendations_group)
        
        # Thêm khoảng trắng cuối cùng để căn đẹp khi cuộn
        scroll_layout.addStretch()
        
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
    
    def update_tab(self, loss_data):
        try:
            # Kiểm tra xem có dữ liệu thua lỗ không
            if not loss_data or not loss_data.get('stats'):
                self.patterns_browser.setHtml("<p>Không có giao dịch thua lỗ để phân tích.</p>")
                self.recommendations_browser.setHtml("<p>Không có khuyến nghị về giảm thiểu thua lỗ.</p>")
                return
                
            # Cập nhật thông số thua lỗ
            stats = loss_data.get('stats', {})
            self.loss_count_label.setText(f"{stats.get('count', 0)}")
            self.avg_loss_label.setText(f"{stats.get('avg_loss_percent', 0):.2f}%")
            self.max_loss_label.setText(f"{stats.get('max_loss_percent', 0):.2f}%")
            self.consecutive_losses_label.setText(f"{stats.get('consecutive_losses', 0)}")
            self.loss_rate_label.setText(f"{stats.get('loss_rate', 0):.1%}")
            
            # Cập nhật phân tích thời gian nắm giữ
            hold_time = loss_data.get('hold_time_analysis', {})
            if hold_time:
                self.losing_hold_time_label.setText(f"{hold_time.get('losing_hold_mean', 0):.1f} giờ")
                self.winning_hold_time_label.setText(f"{hold_time.get('winning_hold_mean', 0):.1f} giờ")
                
                time_diff = hold_time.get('hold_time_difference', 0)
                diff_text = f"{abs(time_diff):.1f} giờ"
                if time_diff > 0:
                    diff_text += " (Thua lỗ nắm giữ lâu hơn)"
                elif time_diff < 0:
                    diff_text += " (Lãi nắm giữ lâu hơn)"
                self.hold_time_diff_label.setText(diff_text)
                
                worst_time = hold_time.get('worst_hold_time')
                if worst_time:
                    self.worst_hold_time_label.setText(
                        f"{worst_time} ({hold_time.get('worst_hold_time_rate', 0):.1%} giao dịch thua)"
                    )
            
            # Cập nhật mẫu thua lỗ
            patterns = loss_data.get('loss_patterns', [])
            if patterns:
                patterns_html = "<ul>"
                for pattern in patterns:
                    patterns_html += f"<li><b>{pattern.get('pattern', '')}</b>: {pattern.get('description', '')}</li>"
                patterns_html += "</ul>"
                self.patterns_browser.setHtml(patterns_html)
            else:
                self.patterns_browser.setHtml("<p>Không phát hiện mẫu thua lỗ nào đáng chú ý.</p>")
            
            # Cập nhật khuyến nghị
            recommendations = loss_data.get('recommendations', [])
            if recommendations:
                recs_html = "<ul>"
                for rec in recommendations:
                    recs_html += f"""<li>
                        <b>{rec.get('issue', '')}</b><br>
                        <p>{rec.get('description', '')}</p>
                        <p><i>Khuyến nghị: {rec.get('suggestion', '')}</i></p>
                    </li><br>"""
                recs_html += "</ul>"
                self.recommendations_browser.setHtml(recs_html)
            else:
                self.recommendations_browser.setHtml("<p>Không có khuyến nghị giảm thiểu thua lỗ.</p>")
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tab thua lỗ: {e}")
            self.patterns_browser.setHtml(f"<p>Lỗi khi hiển thị phân tích thua lỗ: {str(e)}</p>")
