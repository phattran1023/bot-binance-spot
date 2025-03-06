import json
import os
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QScrollArea, QWidget, QTextBrowser, QTextEdit, QHBoxLayout
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from utils.text_provider import text_provider

class HelpDialog(QDialog):
    """Dialog hiển thị nội dung trợ giúp từ file JSON"""
    
    def __init__(self, help_key, parent=None):
        """
        Khởi tạo dialog trợ giúp
        
        Parameters:
        -----------
        help_key : str
            Key trong file help_texts.json để lấy nội dung trợ giúp
            Ví dụ: "tabs.adaptive" sẽ lấy nội dung từ help_texts["tabs"]["adaptive"]
        parent : QWidget
            Widget cha
        """
        super().__init__(parent)
        self.help_key = help_key
        self.help_data = self.load_help_data(help_key)
        self.initUI()
        
    def load_help_data(self, key):
        """
        Tải dữ liệu trợ giúp từ file JSON dựa trên key
        
        Parameters:
        -----------
        key : str
            Đường dẫn đến dữ liệu, phân tách bằng dấu chấm
            Ví dụ: "tabs.adaptive" sẽ lấy help_texts["tabs"]["adaptive"]
            
        Returns:
        --------
        dict
            Dữ liệu trợ giúp, hoặc None nếu không tìm thấy
        """
        try:
            # Tải file JSON
            json_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'resources', 'help_texts.json')
            
            if not os.path.exists(json_path):
                return {"title": "Không tìm thấy file trợ giúp", "description": "File help_texts.json không tồn tại."}
            
            with open(json_path, 'r', encoding='utf-8') as f:
                help_texts = json.load(f)
            
            # Phân tích key và truy cập dữ liệu
            keys = key.split('.')
            data = help_texts
            
            for k in keys:
                if k in data:
                    data = data[k]
                else:
                    return {"title": "Không tìm thấy nội dung", "description": f"Không tìm thấy nội dung trợ giúp cho key '{key}'."}
            
            return data
            
        except Exception as e:
            return {"title": "Lỗi tải nội dung trợ giúp", "description": f"Lỗi: {str(e)}"}
    
    def initUI(self):
        """Khởi tạo giao diện dialog"""
        # Đặt các thuộc tính cơ bản của dialog
        self.setWindowTitle("Trợ giúp")
        self.setMinimumSize(700, 500)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        
        # Layout chính
        layout = QVBoxLayout(self)
        
        # Tạo nội dung HTML từ dữ liệu trợ giúp
        html_content = self.create_html_content()
        
        # Hiển thị nội dung HTML
        text_browser = QTextBrowser()
        text_browser.setHtml(html_content)
        text_browser.setOpenExternalLinks(True)
        layout.addWidget(text_browser)
        
        # Nút đóng
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        close_button = QPushButton("Đóng")
        close_button.clicked.connect(self.accept)
        close_button.setFixedWidth(100)
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)
        
    def create_html_content(self):
        """
        Tạo nội dung HTML đầy đủ từ dữ liệu trợ giúp
        
        Returns:
        --------
        str
            Nội dung HTML
        """
        # Khởi tạo văn bản HTML với CSS cơ bản
        html_content = """
        <html>
        <head>
        <style>
            body { font-family: Arial, sans-serif; line-height: 1.5; }
            h1 { color: #2c3e50; font-size: 24px; margin-bottom: 15px; }
            h2 { color: #3498db; font-size: 20px; margin-top: 25px; margin-bottom: 10px; }
            h3 { color: #2980b9; font-size: 16px; margin-top: 15px; }
            p { margin: 8px 0; }
            ul { margin-top: 5px; margin-bottom: 15px; }
            li { margin-bottom: 5px; }
            .benefit { background-color: #e8f4fc; padding: 8px; border-left: 4px solid #3498db; margin: 10px 0; }
            .warning { background-color: #fff5e6; padding: 8px; border-left: 4px solid #e67e22; margin: 10px 0; }
            .note { background-color: #f8f9fa; padding: 8px; border-left: 4px solid #7f8c8d; margin: 10px 0; font-style: italic; }
        </style>
        </head>
        <body>
        """
        
        # Thêm tiêu đề
        title = self.help_data.get("title", "Trợ giúp")
        html_content += f"<h1>{title}</h1>"
        
        # Thêm mô tả chính
        description = self.help_data.get("description", "")
        if description:
            html_content += f"<p>{description}</p>"
            
        # Thêm phần giới thiệu nếu có
        introduction = self.help_data.get("introduction", "")
        if introduction:
            html_content += f"<p>{introduction}</p>"
            
        # Thêm thông tin về các tab nếu có
        for tab_key in ["overview_tab", "history_tab", "regimes_tab", "settings_tab"]:
            tab_info = self.help_data.get(tab_key, "")
            if tab_info:
                tab_name = tab_key.replace("_tab", "").capitalize()
                html_content += f"<p><strong>Tab {tab_name}:</strong> {tab_info}</p>"
                
        # Thêm phần hướng dẫn sử dụng nếu có
        usage = self.help_data.get("usage", {})
        if usage:
            html_content += f"<h2>{usage.get('title', 'Cách sử dụng')}</h2>"
            html_content += "<ol>"
            for i in range(1, 10):  # Giả định tối đa 10 bước
                step_key = f"step{i}"
                if step_key in usage:
                    html_content += f"<li>{usage[step_key]}</li>"
            html_content += "</ol>"
            
        # Thêm phần vấn đề thường gặp
        common_issues = self.help_data.get("common_issues", {})
        if common_issues:
            html_content += f"<h2>{common_issues.get('title', 'Xử lý vấn đề thường gặp')}</h2>"
            
            # Vấn đề 1: Không đủ dữ liệu
            no_data = common_issues.get("no_data", {})
            if no_data:
                html_content += f"<h3>{no_data.get('title', 'Không đủ dữ liệu')}</h3>"
                html_content += f"<p>{no_data.get('description', '')}</p>"
                
                html_content += "<ul>"
                for i in range(1, 10):
                    step_key = f"step{i}"
                    if step_key in no_data:
                        html_content += f"<li>{no_data[step_key]}</li>"
                html_content += "</ul>"
                
            # Vấn đề 2: Chưa được khởi tạo
            not_initialized = common_issues.get("not_initialized", {})
            if not_initialized:
                html_content += f"<h3>{not_initialized.get('title', 'Chức năng chưa được khởi tạo')}</h3>"
                html_content += f"<p>{not_initialized.get('description', '')}</p>"
                
                html_content += "<ul>"
                for i in range(1, 10):
                    step_key = f"step{i}"
                    if step_key in not_initialized:
                        html_content += f"<li>{not_initialized[step_key]}</li>"
                html_content += "</ul>"
                
        # Thêm phần lợi ích
        benefits = self.help_data.get("benefits", {})
        if benefits:
            html_content += f"<h2>{benefits.get('title', 'Lợi ích')}</h2>"
            html_content += "<div class='benefit'><ul>"
            
            for i in range(1, 10):
                benefit_key = f"point{i}"
                if benefit_key in benefits:
                    html_content += f"<li>{benefits[benefit_key]}</li>"
                    
            html_content += "</ul></div>"
            
        # Thêm ghi chú cuối cùng
        notes = self.help_data.get("notes", "")
        if notes:
            html_content += f"<div class='note'>{notes}</div>"
            
        html_content += """
        </body>
        </html>
        """
        
        return html_content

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
