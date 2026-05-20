from PyQt5.QtWidgets import (QVBoxLayout, QPushButton, QTableWidget, 
                            QTableWidgetItem, QHeaderView)
from PyQt5.QtGui import QColor, QBrush
from utils.logger import logger
from gui.adaptive.base_tab import BaseTab

class HistoryTab(BaseTab):
    """Tab hiển thị lịch sử thay đổi tham số"""
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Bảng lịch sử thay đổi
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(["Thời gian", "Giai đoạn", "Chiến lược", "Độ tin cậy", "Tham số"])
        self.history_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)  # Tham số chiếm nhiều chỗ hơn
        layout.addWidget(self.history_table)
        
        # Nút làm mới
        refresh_button = QPushButton("Làm mới dữ liệu")
        refresh_button.clicked.connect(self.update_tab)
        layout.addWidget(refresh_button)
    
    def update_tab(self, data=None):
        """Cập nhật lịch sử thay đổi"""
        try:
            history_items = self.bot_controller.get_regime_history()
            
            self.history_table.setRowCount(len(history_items))
            
            for i, item in enumerate(history_items):
                # Thời gian
                self.history_table.setItem(i, 0, QTableWidgetItem(item.get('timestamp', '')))
                
                # Giai đoạn
                regime_name = item.get('regime_name', f"Giai đoạn {item.get('regime_id', '?')}")
                self.history_table.setItem(i, 1, QTableWidgetItem(regime_name))
                
                # Chiến lược
                strategy_name = item.get('new_strategy', 'Unknown')
                self.history_table.setItem(i, 2, QTableWidgetItem(strategy_name))
                
                # Độ tin cậy
                confidence = item.get('confidence', 0)
                confidence_item = QTableWidgetItem(f"{confidence:.2f}")
                
                if confidence > 0.7:
                    confidence_item.setBackground(QBrush(QColor(200, 255, 200)))  # Xanh lá nhạt
                elif confidence > 0.5:
                    confidence_item.setBackground(QBrush(QColor(255, 255, 200)))  # Vàng nhạt
                else:
                    confidence_item.setBackground(QBrush(QColor(255, 200, 200)))  # Đỏ nhạt
                    
                self.history_table.setItem(i, 3, confidence_item)
                
                # Tham số
                params = item.get('new_params', {})
                if params:
                    params_text = ", ".join([f"{k}={v}" for k, v in params.items()][:3])  # Hiển thị tối đa 3 tham số
                    if len(params) > 3:
                        params_text += f"... (+{len(params)-3} tham số khác)"
                else:
                    params_text = "Không có thông tin"
                    
                self.history_table.setItem(i, 4, QTableWidgetItem(params_text))
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tab lịch sử: {e}")
