from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, 
                            QLabel, QGroupBox, QTableWidget, 
                            QTableWidgetItem, QHeaderView)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QBrush
from utils.logger import logger
from gui.adaptive.base_tab import BaseTab

class OverviewTab(BaseTab):
    """Tab hiển thị tổng quan về tham số động"""
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Thông tin chung
        self.create_general_info_group(layout)
        
        # Điều kiện thị trường gần đây
        self.create_market_conditions_group(layout)
        
        # Tham số hiện tại
        self.create_current_params_group(layout)
        
        # Thêm spacer để các widget không bị giãn quá mức
        layout.addStretch()
    
    def create_general_info_group(self, layout):
        """Tạo nhóm thông tin chung"""
        info_group = QGroupBox("Thông tin chung")
        info_layout = QFormLayout(info_group)
        
        self.status_enabled_label = QLabel("Chưa khởi tạo")
        info_layout.addRow("Trạng thái:", self.status_enabled_label)
        
        self.current_regime_label = QLabel("Chưa xác định")
        info_layout.addRow("Giai đoạn hiện tại:", self.current_regime_label)
        
        self.confidence_label = QLabel("N/A")
        info_layout.addRow("Độ tin cậy:", self.confidence_label)
        
        layout.addWidget(info_group)
    
    def create_market_conditions_group(self, layout):
        """Tạo nhóm điều kiện thị trường"""
        condition_group = QGroupBox("Điều kiện thị trường gần đây")
        condition_layout = QVBoxLayout(condition_group)
        
        self.condition_table = QTableWidget(0, 3)
        self.condition_table.setHorizontalHeaderLabels(["Thời gian", "Giai đoạn", "Độ tin cậy"])
        self.condition_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        condition_layout.addWidget(self.condition_table)
        
        layout.addWidget(condition_group)
    
    def create_current_params_group(self, layout):
        """Tạo nhóm tham số hiện tại"""
        params_group = QGroupBox("Tham số chiến lược hiện tại")
        params_layout = QFormLayout(params_group)
        
        self.params_labels = {
            'ma_short': QLabel("N/A"),
            'ma_long': QLabel("N/A"),
            'ma_trend': QLabel("N/A"),
            'rsi_period': QLabel("N/A"),
            'min_confirmation': QLabel("N/A"),
        }
        
        params_layout.addRow("MA ngắn:", self.params_labels['ma_short'])
        params_layout.addRow("MA dài:", self.params_labels['ma_long'])
        params_layout.addRow("MA xu hướng:", self.params_labels['ma_trend'])
        params_layout.addRow("Chu kỳ RSI:", self.params_labels['rsi_period'])
        params_layout.addRow("Xác nhận tối thiểu:", self.params_labels['min_confirmation'])
        
        layout.addWidget(params_group)
    
    def update_tab(self, status=None):
        """Cập nhật thông tin tab"""
        if not status:
            return
        
        try:
            # Cập nhật thông tin trạng thái
            if status.get('enabled', False):
                self.status_enabled_label.setText("Đã bật")
                self.status_enabled_label.setStyleSheet("color: green; font-weight: bold;")
            else:
                self.status_enabled_label.setText("Đã tắt")
                self.status_enabled_label.setStyleSheet("color: red;")
            
            # Cập nhật thông tin giai đoạn hiện tại
            current_regime = status.get('current_regime', {}) or {}
            regime_name = current_regime.get('regime_name', 'Chưa xác định')
            
            if regime_name and regime_name != 'Chưa xác định':
                self.current_regime_label.setText(regime_name)
                self.current_regime_label.setStyleSheet("font-weight: bold;")
            else:
                self.current_regime_label.setText("Chưa xác định")
            
            # Cập nhật tham số hiện tại
            params = current_regime.get('parameters', {}) or {}
            if params:
                self.params_labels['ma_short'].setText(str(params.get('ma_short', 'N/A')))
                self.params_labels['ma_long'].setText(str(params.get('ma_long', 'N/A')))
                self.params_labels['ma_trend'].setText(str(params.get('ma_trend', 'N/A')))
                self.params_labels['rsi_period'].setText(str(params.get('rsi_period', 'N/A')))
                self.params_labels['min_confirmation'].setText(str(params.get('min_confirmation', 'N/A')))
            
            # Cập nhật bảng điều kiện thị trường gần đây
            self.update_conditions_table(status)
            
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tab Tổng quan: {e}")
    
    def update_conditions_table(self, status):
        """Cập nhật bảng điều kiện thị trường"""
        market_conditions = status.get('market_conditions', [])
        self.condition_table.setRowCount(len(market_conditions))
        
        for i, condition in enumerate(reversed(market_conditions)):
            # Thời gian
            self.condition_table.setItem(i, 0, QTableWidgetItem(condition.get('timestamp', '')))
            
            # Giai đoạn
            self.condition_table.setItem(i, 1, QTableWidgetItem(condition.get('regime_name', 'Unknown')))
            
            # Độ tin cậy
            confidence = condition.get('confidence', 0)
            confidence_item = QTableWidgetItem(f"{confidence:.2f}")
            
            if confidence > 0.7:
                confidence_item.setBackground(QBrush(QColor(200, 255, 200)))  # Xanh lá nhạt
            elif confidence > 0.5:
                confidence_item.setBackground(QBrush(QColor(255, 255, 200)))  # Vàng nhạt
            else:
                confidence_item.setBackground(QBrush(QColor(255, 200, 200)))  # Đỏ nhạt
            
            self.condition_table.setItem(i, 2, confidence_item)
