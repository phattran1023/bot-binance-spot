from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                            QPushButton, QComboBox, QTableWidget,
                            QTableWidgetItem, QHeaderView, QGroupBox,
                            QFormLayout, QProgressBar, QTabWidget)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QBrush
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import numpy as np
from utils.logger import logger
from analysis.sentiment_analyzer import SentimentAnalyzer
from gui.utils import create_label, StyleSheet, add_help_button

class SentimentTab(QWidget):
    """Tab hiển thị phân tích sentiment thị trường"""
    
    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        
        # Khởi tạo sentiment analyzer nếu chưa có
        if not hasattr(self.bot_controller, 'sentiment_analyzer'):
            self.bot_controller.sentiment_analyzer = SentimentAnalyzer()
            
        self.sentiment_history = []
        self.sentiment_data = None
        self.initUI()
        
        # Cập nhật UI mỗi 5 phút
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(300000)  # 5 phút
        
        # Cập nhật lần đầu
        QTimer.singleShot(1000, self.update_data)
    
    def initUI(self):
        layout = QVBoxLayout(self)
        
        # Header with title and help button
        header_layout = QHBoxLayout()
        title_label = QLabel("Phân tích Tâm lý Thị trường")
        title_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title_label)
        
        # Thêm nút trợ giúp
        add_help_button(self, header_layout, "tabs.sentiment")
        
        layout.addLayout(header_layout)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        controls_layout.addWidget(QLabel("Symbol:"))
        self.symbol_combo = QComboBox()
        self.symbol_combo.addItems(["BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "DOGE"])
        self.symbol_combo.setCurrentText("BTC")
        self.symbol_combo.currentTextChanged.connect(self.update_data)
        controls_layout.addWidget(self.symbol_combo)
        
        controls_layout.addWidget(QLabel("Thời gian:"))
        self.time_combo = QComboBox()
        self.time_combo.addItems(["6 giờ", "12 giờ", "24 giờ", "48 giờ"])
        self.time_combo.setCurrentText("24 giờ")
        self.time_combo.currentTextChanged.connect(self.update_data)
        controls_layout.addWidget(self.time_combo)
        
        self.refresh_button = QPushButton("Làm mới")
        self.refresh_button.clicked.connect(self.update_data)
        controls_layout.addWidget(self.refresh_button)
        
        controls_layout.addStretch(1)
        
        layout.addLayout(controls_layout)
        
        # Tab widget để hiển thị các loại dữ liệu sentiment
        self.sentiment_tabs = QTabWidget()
        
        # Tab tổng quan sentiment
        self.overview_tab = QWidget()
        self.setup_overview_tab()
        self.sentiment_tabs.addTab(self.overview_tab, "Tổng quan")
        
        # Tab nguồn dữ liệu
        self.sources_tab = QWidget()
        self.setup_sources_tab()
        self.sentiment_tabs.addTab(self.sources_tab, "Nguồn dữ liệu")
        
        # Tab lịch sử
        self.history_tab = QWidget()
        self.setup_history_tab()
        self.sentiment_tabs.addTab(self.history_tab, "Lịch sử")
        
        layout.addWidget(self.sentiment_tabs)
        
        # Thanh trạng thái
        self.status_label = QLabel("Đang tải dữ liệu sentiment...")
        layout.addWidget(self.status_label)
        
    def setup_overview_tab(self):
        """Thiết lập tab tổng quan sentiment"""
        layout = QVBoxLayout(self.overview_tab)
        
        # Thông tin sentiment hiện tại
        self.create_current_sentiment_group(layout)
        
        # Biểu đồ sentiment
        self.create_sentiment_chart(layout)
    
    def setup_sources_tab(self):
        """Thiết lập tab nguồn dữ liệu"""
        layout = QVBoxLayout(self.sources_tab)
        self.create_sources_group(layout)
        
    def setup_history_tab(self):
        """Thiết lập tab lịch sử sentiment"""
        layout = QVBoxLayout(self.history_tab)
        
        # Bảng lịch sử sentiment
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(["Thời gian", "Symbol", "Điểm sentiment", "Phân loại", "Độ tin cậy"])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.history_table)
    
    def create_current_sentiment_group(self, layout):
        """Tạo nhóm hiển thị sentiment hiện tại"""
        current_group = QGroupBox("Sentiment hiện tại")
        current_layout = QFormLayout(current_group)
        
        # Tạo chỉ báo sentiment
        self.sentiment_indicator = QProgressBar()
        self.sentiment_indicator.setMinimum(-100)
        self.sentiment_indicator.setMaximum(100)
        self.sentiment_indicator.setValue(0)
        self.sentiment_indicator.setFormat("%v")
        self.sentiment_indicator.setStyleSheet(
            """
            QProgressBar {
                border: 1px solid #CCCCCC;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0.5, x2:1, y2:0.5, stop:0 #FF0000, stop:0.5 #FFFF00, stop:1 #00FF00);
            }
            """
        )
        current_layout.addRow("Chỉ báo sentiment:", self.sentiment_indicator)
        
        # Thông tin sentiment
        self.sentiment_score_label = QLabel("0.00")
        current_layout.addRow("Điểm sentiment:", self.sentiment_score_label)
        
        self.sentiment_class_label = QLabel("Trung lập")
        current_layout.addRow("Phân loại:", self.sentiment_class_label)
        
        self.sentiment_magnitude_label = QLabel("0.00")
        current_layout.addRow("Độ lớn:", self.sentiment_magnitude_label)
        
        self.sentiment_source_count_label = QLabel("0")
        current_layout.addRow("Số nguồn dữ liệu:", self.sentiment_source_count_label)
        
        self.last_update_label = QLabel("Chưa cập nhật")
        current_layout.addRow("Cập nhật lần cuối:", self.last_update_label)
        
        layout.addWidget(current_group)
    
    def create_sentiment_chart(self, layout):
        """Tạo biểu đồ sentiment"""
        chart_group = QGroupBox("Biểu đồ sentiment theo nguồn")
        chart_layout = QVBoxLayout(chart_group)
        
        # Tạo biểu đồ matplotlib
        self.figure = plt.figure(figsize=(8, 4))
        self.canvas = FigureCanvas(self.figure)
        chart_layout.addWidget(self.canvas)
        
        layout.addWidget(chart_group)
    
    def create_sources_group(self, layout):
        """Tạo bảng hiển thị các nguồn dữ liệu sentiment"""
        # Bảng dữ liệu Twitter
        twitter_group = QGroupBox("Twitter/X")
        twitter_layout = QFormLayout(twitter_group)
        
        self.twitter_score_label = QLabel("0.00")
        twitter_layout.addRow("Điểm trung bình:", self.twitter_score_label)
        
        self.twitter_count_label = QLabel("0")
        twitter_layout.addRow("Số lượng tweets:", self.twitter_count_label)
        
        self.twitter_positive_label = QLabel("0")
        twitter_layout.addRow("Positive:", self.twitter_positive_label)
        
        self.twitter_negative_label = QLabel("0")
        twitter_layout.addRow("Negative:", self.twitter_negative_label)
        
        layout.addWidget(twitter_group)
        
        # Bảng dữ liệu Reddit
        reddit_group = QGroupBox("Reddit")
        reddit_layout = QFormLayout(reddit_group)
        
        self.reddit_score_label = QLabel("0.00")
        reddit_layout.addRow("Điểm trung bình:", self.reddit_score_label)
        
        self.reddit_count_label = QLabel("0")
        reddit_layout.addRow("Số lượng submissions:", self.reddit_count_label)
        
        self.reddit_positive_label = QLabel("0")
        reddit_layout.addRow("Positive:", self.reddit_positive_label)
        
        self.reddit_negative_label = QLabel("0")
        reddit_layout.addRow("Negative:", self.reddit_negative_label)
        
        layout.addWidget(reddit_group)
        
        # Bảng dữ liệu News
        news_group = QGroupBox("Tin tức")
        news_layout = QFormLayout(news_group)
        
        self.news_score_label = QLabel("0.00")
        news_layout.addRow("Điểm trung bình:", self.news_score_label)
        
        self.news_count_label = QLabel("0")
        news_layout.addRow("Số lượng bài viết:", self.news_count_label)
        
        self.news_positive_label = QLabel("0")
        news_layout.addRow("Positive:", self.news_positive_label)
        
        self.news_negative_label = QLabel("0")
        news_layout.addRow("Negative:", self.news_negative_label)
        
        layout.addWidget(news_group)
    
    def update_data(self):
        """Cập nhật dữ liệu sentiment"""
        symbol = self.symbol_combo.currentText()
        lookback_hours = self._get_lookback_hours()
        
        # Cập nhật UI trạng thái tải
        self.set_loading_state(True)
        
        try:
            # Tạo thread để tải dữ liệu không chặn UI
            QTimer.singleShot(100, lambda: self._fetch_sentiment_data(symbol, lookback_hours))
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật dữ liệu sentiment: {e}")
            self.set_loading_state(False)
    
    def _fetch_sentiment_data(self, symbol, lookback_hours):
        """Tải dữ liệu sentiment từ analyzer"""
        try:
            self.sentiment_data = self.bot_controller.sentiment_analyzer.get_symbol_sentiment(symbol, lookback_hours)
            
            # Thêm vào lịch sử
            if self.sentiment_data:
                history_item = {
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'symbol': symbol,
                    'data': self.sentiment_data.copy()
                }
                self.sentiment_history.append(history_item)
                
                # Giới hạn lịch sử
                if len(self.sentiment_history) > 100:
                    self.sentiment_history = self.sentiment_history[-100:]
            
            # Cập nhật UI
            self.update_sentiment_ui()
        except Exception as e:
            logger.error(f"Lỗi khi tải dữ liệu sentiment: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
        finally:
            self.set_loading_state(False)
    
    def update_sentiment_ui(self):
        """Cập nhật UI với dữ liệu sentiment"""
        if not self.sentiment_data:
            self.status_label.setText("Không có dữ liệu sentiment")
            return
        
        try:
            # Cập nhật tổng quan
            score = self.sentiment_data.get('score', 0) * 100
            self.sentiment_indicator.setValue(int(score))
            self.sentiment_score_label.setText(f"{score:.2f}")
            
            # Cập nhật phân loại
            classification = self.sentiment_data.get('classification', 'neutral')
            if classification == 'positive':
                self.sentiment_class_label.setText("Tích cực")
                self.sentiment_class_label.setStyleSheet("color: green; font-weight: bold;")
            elif classification == 'negative':
                self.sentiment_class_label.setText("Tiêu cực")
                self.sentiment_class_label.setStyleSheet("color: red; font-weight: bold;")
            else:
                self.sentiment_class_label.setText("Trung lập")
                self.sentiment_class_label.setStyleSheet("color: blue; font-weight: bold;")
            
            # Cập nhật thông tin khác
            self.sentiment_magnitude_label.setText(f"{self.sentiment_data.get('magnitude', 0):.2f}")
            self.sentiment_source_count_label.setText(str(self.sentiment_data.get('source_count', 0)))
            self.last_update_label.setText(self.sentiment_data.get('timestamp', 'N/A'))
            
            # Cập nhật biểu đồ
            self.update_sentiment_chart()
            
            # Cập nhật các nguồn
            self.update_sources_info()
            
            # Cập nhật lịch sử
            self.update_history_table()
            
            # Cập nhật trạng thái
            self.status_label.setText(f"Dữ liệu cập nhật thành công lúc {datetime.now().strftime('%H:%M:%S')}")
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật UI sentiment: {e}")
            self.status_label.setText(f"Lỗi: {str(e)}")
    
    def update_sentiment_chart(self):
        """Cập nhật biểu đồ sentiment"""
        try:
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            
            # Lấy dữ liệu từ các nguồn
            sources = self.sentiment_data.get('sources', {})
            
            # Dữ liệu cho biểu đồ
            labels = ['Twitter', 'Reddit', 'News']
            scores = [
                sources.get('twitter', {}).get('score', 0) * 100,
                sources.get('reddit', {}).get('score', 0) * 100,
                sources.get('news', {}).get('score', 0) * 100
            ]
            
            # Màu dựa trên điểm số
            colors = ['green' if s > 0 else 'red' for s in scores]
            
            # Vẽ biểu đồ cột
            bars = ax.bar(labels, scores, color=colors, alpha=0.7)
            
            # Thêm giá trị lên cột
            for bar in bars:
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., 
                        height + 0.3,
                        f'{height:.1f}%',
                        ha='center', va='bottom')
            
            # Tiêu đề và trục
            ax.set_title('Sentiment Score by Source')
            ax.set_ylabel('Score (%)')
            ax.set_ylim(min(min(scores)-5, -5), max(max(scores)+5, 5))
            ax.grid(axis='y', linestyle='--', alpha=0.7)
            
            # Thêm đường tham chiếu ở 0
            ax.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            
            self.canvas.draw()
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật biểu đồ sentiment: {e}")
    
    def update_sources_info(self):
        """Cập nhật thông tin từ các nguồn dữ liệu"""
        try:
            sources = self.sentiment_data.get('sources', {})
            
            # Twitter
            twitter_data = sources.get('twitter', {})
            self.twitter_score_label.setText(f"{twitter_data.get('score', 0) * 100:.2f}")
            self.twitter_count_label.setText(str(twitter_data.get('count', 0)))
            self.twitter_positive_label.setText(str(twitter_data.get('positive', 0)))
            self.twitter_negative_label.setText(str(twitter_data.get('negative', 0)))
            
            # Reddit
            reddit_data = sources.get('reddit', {})
            self.reddit_score_label.setText(f"{reddit_data.get('score', 0) * 100:.2f}")
            self.reddit_count_label.setText(str(reddit_data.get('count', 0)))
            self.reddit_positive_label.setText(str(reddit_data.get('positive', 0)))
            self.reddit_negative_label.setText(str(reddit_data.get('negative', 0)))
            
            # News
            news_data = sources.get('news', {})
            self.news_score_label.setText(f"{news_data.get('score', 0) * 100:.2f}")
            self.news_count_label.setText(str(news_data.get('count', 0)))
            self.news_positive_label.setText(str(news_data.get('positive', 0)))
            self.news_negative_label.setText(str(news_data.get('negative', 0)))
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật thông tin nguồn: {e}")
    
    def update_history_table(self):
        """Cập nhật bảng lịch sử sentiment"""
        try:
            self.history_table.setRowCount(len(self.sentiment_history))
            
            for row, item in enumerate(reversed(self.sentiment_history)):
                timestamp = item.get('timestamp', '')
                symbol = item.get('symbol', '')
                data = item.get('data', {})
                
                score = data.get('score', 0)
                classification = data.get('classification', 'neutral')
                magnitude = data.get('magnitude', 0)
                
                # Thời gian
                self.history_table.setItem(row, 0, QTableWidgetItem(timestamp))
                
                # Symbol
                self.history_table.setItem(row, 1, QTableWidgetItem(symbol))
                
                # Điểm sentiment
                score_item = QTableWidgetItem(f"{score*100:.2f}")
                if score > 0:
                    score_item.setForeground(QBrush(QColor("green")))
                elif score < 0:
                    score_item.setForeground(QBrush(QColor("red")))
                self.history_table.setItem(row, 2, score_item)
                
                # Phân loại
                class_text = "Tích cực" if classification == 'positive' else ("Tiêu cực" if classification == 'negative' else "Trung lập")
                class_item = QTableWidgetItem(class_text)
                if classification == 'positive':
                    class_item.setForeground(QBrush(QColor("green")))
                elif classification == 'negative':
                    class_item.setForeground(QBrush(QColor("red")))
                else:
                    class_item.setForeground(QBrush(QColor("blue")))
                self.history_table.setItem(row, 3, class_item)
                
                # Độ tin cậy (magnitude)
                self.history_table.setItem(row, 4, QTableWidgetItem(f"{magnitude:.2f}"))
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật bảng lịch sử: {e}")
    
    def _get_lookback_hours(self):
        """Lấy số giờ nhìn lại từ combo box"""
        time_text = self.time_combo.currentText()
        if time_text == "6 giờ":
            return 6
        elif time_text == "12 giờ":
            return 12
        elif time_text == "48 giờ":
            return 48
        else:  # 24 giờ
            return 24
    
    def set_loading_state(self, is_loading):
        """Cập nhật trạng thái loading của UI"""
        if is_loading:
            self.status_label.setText("Đang tải dữ liệu sentiment...")
            self.refresh_button.setEnabled(False)
            # Tắt các nút khác nếu cần
        else:
            self.refresh_button.setEnabled(True)
            # Bật lại các nút khác nếu cần
