from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QLabel, QPushButton, QHBoxLayout
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt
from utils.text_provider import text_provider

class HelpDialog(QDialog):
    def __init__(self, help_section, parent=None):
        super().__init__(parent)
        self.help_section = help_section
        self.setupUI()
        
    def setupUI(self):
        self.setWindowTitle("Trợ giúp")
        self.setMinimumSize(500, 300)
        
        layout = QVBoxLayout(self)
        
        # Get help text from text provider
        help_title = text_provider.get_text(f"{self.help_section}.title", "Trợ giúp")
        help_description = text_provider.get_text(f"{self.help_section}.description", "Không có thông tin trợ giúp nào.")
        
        # Title
        title_label = QLabel(help_title)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # Add text edit for detailed help
        help_text = QTextEdit()
        help_text.setReadOnly(True)
        
        # Combine all help text
        # Đơn giản hóa cách xử lý dữ liệu để tránh lỗi không tìm thấy các trường _title
        full_help_text = help_description + "\n\n"
        
        # SLTP Help có các trường bổ sung để hiển thị
        if self.help_section == 'sltp_help':
            for field in ['stop_loss_explanation', 'take_profit_explanation', 'calculation', 
                         'auto_mode', 'demo_note', 'live_note', 'settings_tip']:
                field_text = text_provider.get_text(f"{self.help_section}.{field}", "")
                if field_text:
                    # Tạo tiêu đề từ tên trường
                    title = field.replace('_', ' ').title()
                    full_help_text += f"<b>{title}</b><br>{field_text}<br><br>"
                    
        elif self.help_section == 'trailing_stop_help':
            for field in ['how_it_works', 'benefits', 'implementation', 'example']:
                field_text = text_provider.get_text(f"{self.help_section}.{field}", "")
                if field_text:
                    # Tạo tiêu đề từ tên trường
                    title = field.replace('_', ' ').title()
                    full_help_text += f"<b>{title}</b><br>{field_text}<br><br>"
        
        # Set the rich text
        help_text.setHtml(full_help_text.replace("\n", "<br>"))
        
        layout.addWidget(help_text)
        
        # Add close button
        button_layout = QHBoxLayout()
        close_button = QPushButton("Đóng")
        close_button.clicked.connect(self.accept)
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        
        layout.addLayout(button_layout)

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
