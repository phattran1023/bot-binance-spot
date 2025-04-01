import json
import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QLabel, QTextBrowser, 
                            QPushButton, QDialogButtonBox, QTabWidget, QHBoxLayout, QTextEdit)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
import markdown
from utils.logger import logger
from utils.text_provider import text_provider

class HelpDialog(QDialog):
    """Dialog hiển thị nội dung trợ giúp từ file help_texts.json"""
    
    def __init__(self, help_id, parent=None):
        """
        Khởi tạo dialog trợ giúp
        
        Parameters:
        -----------
        help_id : str
            ID của mục trợ giúp cần hiển thị (ví dụ: "tabs.market")
        parent : QWidget, optional
            Widget cha
        """
        super().__init__(parent)
        self.help_id = help_id
        self.help_data = self._load_help_text()
        self.initUI()
        
    def _load_help_text(self):
        """Tải nội dung trợ giúp từ file JSON"""
        try:
            # Tìm đường dẫn đến file help_texts.json
            help_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                                    'resources', 'help_texts.json')
            
            if not os.path.exists(help_file):
                logger.error(f"File help_texts.json không tồn tại: {help_file}")
                return None
            
            with open(help_file, 'r', encoding='utf-8') as f:
                help_texts = json.load(f)
            
            # Phân tích ID trợ giúp (vd: "tabs.market")
            parts = self.help_id.split('.')
            
            # Tìm dữ liệu trợ giúp tương ứng
            data = help_texts
            for part in parts:
                if part in data:
                    data = data[part]
                else:
                    logger.warning(f"Không tìm thấy mục trợ giúp: {self.help_id}")
                    return None
            
            return data
        except Exception as e:
            logger.error(f"Lỗi khi tải nội dung trợ giúp: {e}")
            return None
    
    def initUI(self):
        """Khởi tạo giao diện dialog"""
        # Thiết lập cửa sổ
        self.setWindowTitle("Trợ giúp")
        self.setMinimumSize(700, 500)
        
        layout = QVBoxLayout(self)
        
        # Kiểm tra xem có dữ liệu trợ giúp không
        if not self.help_data:
            label = QLabel("Không tìm thấy nội dung trợ giúp cho mục này.")
            layout.addWidget(label)
            
            # Thêm nút đóng
            close_btn = QPushButton("Đóng")
            close_btn.clicked.connect(self.accept)
            layout.addWidget(close_btn)
            return
        
        # Hiển thị tiêu đề
        if 'title' in self.help_data:
            title_label = QLabel(self.help_data['title'])
            title_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 10px;")
            layout.addWidget(title_label)
        
        # Tạo trình duyệt văn bản để hiển thị nội dung
        self.text_browser = QTextBrowser()
        self.text_browser.setOpenExternalLinks(True)
        
        # Xử lý nội dung - hỗ trợ cả nội dung văn bản và danh sách
        if 'content' in self.help_data:
            # Nếu content là danh sách các đoạn, chuyển thành văn bản Markdown
            if isinstance(self.help_data['content'], list):
                content_text = "\n\n".join(self.help_data['content'])
                html_content = markdown.markdown(content_text)
                self.text_browser.setHtml(html_content)
            else:
                # Nếu là chuỗi thì hiển thị trực tiếp
                self.text_browser.setText(self.help_data['content'])
        # Hoặc hiển thị mô tả nếu không có content
        elif 'description' in self.help_data:
            self.text_browser.setText(self.help_data['description'])
        
        # Log để debug
        logger.debug(f"Nội dung trợ giúp: {self.help_data}")
        
        layout.addWidget(self.text_browser)
        
        # Thêm nút đóng
        button_box = QDialogButtonBox(QDialogButtonBox.Ok)
        button_box.accepted.connect(self.accept)
        layout.addWidget(button_box)

class MainHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUI()
        
    def setupUI(self):
        self.setWindowTitle("Hướng dẫn sử dụng")
        self.setMinimumSize(600, 400)
        
        layout = QVBoxLayout(self)
        
        # Main title
        title = text_provider.get_text("main.title", "Bot Trading")
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Description
        description = text_provider.get_text("main.description", "")
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(desc_label)
        
        # Disclaimer
        disclaimer = text_provider.get_text("main.disclaimer", "")
        if disclaimer:
            disclaimer_label = QLabel(disclaimer)
            disclaimer_label.setStyleSheet("color: red;")
            disclaimer_label.setWordWrap(True)
            disclaimer_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(disclaimer_label)
        
        # Main help content
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        
        # Build content from help_texts.json
        content = "<h2>Thông tin về các tab</h2>"
        
        for tab_key in ["market", "chart", "positions", "signals", "settings"]:
            tab_title = text_provider.get_text(f"tabs.{tab_key}.title", f"Tab {tab_key}")
            tab_desc = text_provider.get_text(f"tabs.{tab_key}.description", "")
            
            content += f"<h3>{tab_title}</h3>"
            content += f"<p>{tab_desc}</p>"
            
            # Add additional info for each tab if available
            for info_key in ["market_info", "analysis", "pnl", "trade_history", 
                            "chart_types", "timeframes", "signals", "moving_averages",
                            "open_positions", "position_history", "modify_position", "trailing_stop",
                            "signal_list", "manual_trading", "quantity", "modes",
                            "api_settings", "trading_params", "strategy_settings", "risk_settings"]:
                
                info_text = text_provider.get_text(f"tabs.{tab_key}.{info_key}", "")
                if info_text:
                    content += f"<p><b>• {info_text}</b></p>"
        
        # Add strategies info
        content += "<h2>Chiến lược giao dịch</h2>"
        
        for strat_key in ["moving_average", "rsi"]:
            strat_title = text_provider.get_text(f"strategies.{strat_key}.title", "")
            strat_desc = text_provider.get_text(f"strategies.{strat_key}.description", "")
            
            content += f"<h3>{strat_title}</h3>"
            content += f"<p>{strat_desc}</p>"
            
            for strat_info in ["buy_signal", "sell_signal", "parameters"]:
                info_text = text_provider.get_text(f"strategies.{strat_key}.{strat_info}", "")
                if info_text:
                    content += f"<p>{info_text}</p>"
        
        # Add risk management info
        content += "<h2>Quản lý rủi ro</h2>"
        risk_title = text_provider.get_text("risk_management.title", "")
        risk_desc = text_provider.get_text("risk_management.description", "")
        
        content += f"<p>{risk_desc}</p>"
        
        for risk_info in ["position_sizing", "stop_loss", "take_profit", "trailing_stop"]:
            info_text = text_provider.get_text(f"risk_management.{risk_info}", "")
            if info_text:
                content += f"<p><b>{risk_info.replace('_', ' ').title()}:</b> {info_text}</p>"
        
        help_text.setHtml(content)
        layout.addWidget(help_text)
        
        # Close button  
        button_layout = QHBoxLayout()
        close_button = QPushButton("Đóng")
        close_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        
        layout.addLayout(button_layout)
