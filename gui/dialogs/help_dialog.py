from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
                            QTabWidget, QScrollArea, QWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon

# Trì hoãn import để tránh import circular
def get_text_provider():
    from utils.text_provider import text_provider
    return text_provider

class HelpDialog(QDialog):
    def __init__(self, section, parent=None):
        super().__init__(parent)
        self.section = section
        self.initUI()
    
    def initUI(self):
        # Lấy text provider một cách an toàn
        text_provider = get_text_provider()
        
        # Lấy nội dung trợ giúp
        title = text_provider.get_text(f"{self.section}.title", "Trợ giúp")
        description = text_provider.get_text(f"{self.section}.description", "")
        
        # Thiết lập dialog
        self.setWindowTitle(title)
        self.setMinimumWidth(500)
        self.setMinimumHeight(300)
        
        layout = QVBoxLayout(self)
        
        # Tạo nhãn tiêu đề
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        layout.addWidget(title_label)
        
        # Tạo nhãn mô tả
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        layout.addWidget(desc_label)
        
        # Khu vực cuộn cho nội dung chi tiết
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        # Thêm các thông tin chi tiết từ các phần con (nếu có)
        section_parts = [k for k in text_provider.texts.get(self.section.split('.')[0], {}).get(self.section.split('.')[1], {}).keys() 
                        if k not in ["title", "description"]]
        
        for part in section_parts:
            part_text = text_provider.get_text(f"{self.section}.{part}", "")
            if part_text:
                part_label = QLabel(f"<b>{part.replace('_', ' ').title()}:</b> {part_text}")
                part_label.setWordWrap(True)
                part_label.setTextFormat(Qt.RichText)
                scroll_layout.addWidget(part_label)
                scroll_layout.addSpacing(10)
        
        scroll_content.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_content)
        layout.addWidget(scroll_area)
        
        # Nút đóng
        close_btn = QPushButton("Đóng")
        close_btn.clicked.connect(self.accept)
        close_btn_layout = QHBoxLayout()
        close_btn_layout.addStretch()
        close_btn_layout.addWidget(close_btn)
        layout.addLayout(close_btn_layout)

class MainHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.initUI()
    
    def initUI(self):
        # Lấy text provider một cách an toàn
        text_provider = get_text_provider()
        
        # Thiết lập dialog
        self.setWindowTitle("Trợ giúp - Bot Trading")
        self.setMinimumWidth(700)
        self.setMinimumHeight(500)
        
        layout = QVBoxLayout(self)
        
        # Tạo tab widget
        tabs = QTabWidget()
        
        # Tab Giới thiệu
        intro_tab = QWidget()
        intro_layout = QVBoxLayout(intro_tab)
        
        intro_title = QLabel(text_provider.get_text("main.title", "Bot Trading"))
        intro_title_font = QFont()
        intro_title_font.setPointSize(16)
        intro_title_font.setBold(True)
        intro_title.setFont(intro_title_font)
        intro_layout.addWidget(intro_title)
        
        intro_desc = QLabel(text_provider.get_text("main.description", ""))
        intro_desc.setWordWrap(True)
        intro_layout.addWidget(intro_desc)
        
        disclaimer = QLabel(text_provider.get_text("main.disclaimer", ""))
        disclaimer.setStyleSheet("color: red;")
        disclaimer.setWordWrap(True)
        intro_layout.addWidget(disclaimer)
        intro_layout.addStretch()
        
        # Tab Các tab chức năng
        tabs_tab = QWidget()
        tabs_layout = QVBoxLayout(tabs_tab)
        
        for tab_key in ["market", "chart", "positions", "signals", "settings"]:
            tab_title = text_provider.get_text(f"tabs.{tab_key}.title", tab_key.title())
            tab_desc = text_provider.get_text(f"tabs.{tab_key}.description", "")
            
            tab_group = QLabel(f"<h3>{tab_title}</h3>")
            tabs_layout.addWidget(tab_group)
            
            tab_desc_label = QLabel(tab_desc)
            tab_desc_label.setWordWrap(True)
            tabs_layout.addWidget(tab_desc_label)
            
            # Thêm các phần chi tiết
            section_parts = [k for k in text_provider.texts.get("tabs", {}).get(tab_key, {}).keys() 
                            if k not in ["title", "description"]]
            
            for part in section_parts:
                part_text = text_provider.get_text(f"tabs.{tab_key}.{part}", "")
                if part_text:
                    part_label = QLabel(f"<b>{part.replace('_', ' ').title()}:</b> {part_text}")
                    part_label.setWordWrap(True)
                    part_label.setTextFormat(Qt.RichText)
                    tabs_layout.addWidget(part_label)
            
            tabs_layout.addSpacing(20)
        
        tabs_scroll = QScrollArea()
        tabs_scroll.setWidgetResizable(True)
        tabs_scroll.setWidget(tabs_tab)
        
        # Tab Chiến lược
        strategy_tab = QWidget()
        strategy_layout = QVBoxLayout(strategy_tab)
        
        for strategy_key in ["moving_average", "rsi"]:
            strategy_title = text_provider.get_text(f"strategies.{strategy_key}.title", strategy_key.title())
            strategy_desc = text_provider.get_text(f"strategies.{strategy_key}.description", "")
            
            strategy_group = QLabel(f"<h3>{strategy_title}</h3>")
            strategy_layout.addWidget(strategy_group)
            
            strategy_desc_label = QLabel(strategy_desc)
            strategy_desc_label.setWordWrap(True)
            strategy_layout.addWidget(strategy_desc_label)
            
            # Thêm các phần chi tiết
            for part in ["buy_signal", "sell_signal", "parameters"]:
                part_text = text_provider.get_text(f"strategies.{strategy_key}.{part}", "")
                if part_text:
                    part_label = QLabel(f"<b>{part.replace('_', ' ').title()}:</b> {part_text}")
                    part_label.setWordWrap(True)
                    part_label.setTextFormat(Qt.RichText)
                    strategy_layout.addWidget(part_label)
            
            strategy_layout.addSpacing(20)
            
        strategy_scroll = QScrollArea()
        strategy_scroll.setWidgetResizable(True)
        strategy_scroll.setWidget(strategy_tab)
        
        # Thêm tab
        tabs.addTab(intro_tab, "Giới thiệu")
        tabs.addTab(tabs_scroll, "Các tab chức năng")
        tabs.addTab(strategy_scroll, "Chiến lược")
        
        layout.addWidget(tabs)
        
        # Nút đóng
        close_btn = QPushButton("Đóng")
        close_btn.clicked.connect(self.accept)
        close_btn_layout = QHBoxLayout()
        close_btn_layout.addStretch()
        close_btn_layout.addWidget(close_btn)
        layout.addLayout(close_btn_layout)
