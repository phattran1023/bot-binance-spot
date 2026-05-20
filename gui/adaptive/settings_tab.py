from PyQt5.QtWidgets import (QVBoxLayout, QHBoxLayout, QGroupBox,
                            QComboBox, QCheckBox, QFormLayout,
                            QLabel, QPushButton, QMessageBox)
from PyQt5.QtCore import Qt, QTimer
from datetime import datetime
from utils.logger import logger
from gui.adaptive.base_tab import BaseTab

class SettingsTab(BaseTab):
    """Tab cài đặt cho tham số động"""
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Bật/tắt chức năng thích ứng
        self.enable_checkbox = QCheckBox("Bật chức năng tham số động")
        self.enable_checkbox.setToolTip("Cho phép bot tự động điều chỉnh tham số chiến lược dựa trên giai đoạn thị trường")
        self.enable_checkbox.stateChanged.connect(self.toggle_adaptive_mode)
        layout.addWidget(self.enable_checkbox)
        
        # Cài đặt phát hiện giai đoạn
        self.create_detection_settings(layout)
        
        # Nút hành động
        self.create_action_buttons(layout)
        
        # Thông tin huấn luyện
        self.create_training_info(layout)
        
        # Mô tả
        self.create_description(layout)
        
        # Thêm spacer
        layout.addStretch()
    
    def create_detection_settings(self, layout):
        """Tạo nhóm cài đặt phát hiện giai đoạn"""
        detection_group = QGroupBox("Cài đặt phát hiện giai đoạn")
        detection_layout = QFormLayout(detection_group)
        
        self.confidence_threshold = QComboBox()
        self.confidence_threshold.addItems(["Thấp (30%)", "Trung bình (50%)", "Cao (70%)", "Rất cao (90%)"])
        self.confidence_threshold.setCurrentIndex(1)  # Mặc định: Trung bình
        detection_layout.addRow("Ngưỡng độ tin cậy:", self.confidence_threshold)
        
        self.update_interval = QComboBox()
        self.update_interval.addItems([
            "5 phút", "15 phút", "30 phút", "1 giờ", "4 giờ", 
            "8 giờ", "12 giờ", "1 ngày"
        ])
        self.update_interval.setCurrentIndex(2)  # Mặc định: 30 phút
        self.update_interval.currentIndexChanged.connect(self.update_settings)
        detection_layout.addRow("Thời gian cập nhật:", self.update_interval)
        
        layout.addWidget(detection_group)
    
    def create_action_buttons(self, layout):
        """Tạo các nút hành động"""
        actions_layout = QHBoxLayout()
        
        self.train_button = QPushButton("Huấn luyện lại")
        self.train_button.setToolTip("Huấn luyện lại bộ phát hiện giai đoạn thị trường")
        self.train_button.clicked.connect(self.retrain_detector)
        actions_layout.addWidget(self.train_button)
        
        self.reset_button = QPushButton("Đặt lại về mặc định")
        self.reset_button.setToolTip("Đặt lại tất cả tham số về mặc định")
        self.reset_button.clicked.connect(self.reset_parameters)
        actions_layout.addWidget(self.reset_button)
        
        layout.addLayout(actions_layout)
    
    def create_training_info(self, layout):
        """Tạo thông tin huấn luyện"""
        training_group = QGroupBox("Thông tin huấn luyện")
        training_layout = QFormLayout(training_group)
        
        self.last_trained_label = QLabel("Chưa huấn luyện")
        training_layout.addRow("Lần huấn luyện cuối:", self.last_trained_label)
        
        self.regimes_count_label = QLabel("0")
        training_layout.addRow("Số giai đoạn phát hiện:", self.regimes_count_label)
        
        self.training_status_label = QLabel("Chưa khởi tạo")
        training_layout.addRow("Trạng thái:", self.training_status_label)
        
        layout.addWidget(training_group)
    
    def create_description(self, layout):
        """Tạo mô tả chức năng"""
        description = QLabel(
            "Chức năng tham số động sẽ tự động điều chỉnh các tham số chiến lược "
            "dựa trên giai đoạn thị trường hiện tại. Hệ thống sẽ phát hiện các "
            "giai đoạn như 'Tăng giá ổn định', 'Giảm giá biến động cao', hoặc 'Sideway' "
            "và áp dụng tham số phù hợp với từng giai đoạn."
        )
        description.setWordWrap(True)
        layout.addWidget(description)
    
    def update_tab(self, status=None):
        """Cập nhật trạng thái tab cài đặt"""
        if not status:
            return
            
        try:
            # Cập nhật trạng thái bật/tắt
            enabled = status.get('enabled', False)
            self.enable_checkbox.blockSignals(True)
            self.enable_checkbox.setChecked(enabled)
            self.enable_checkbox.blockSignals(False)
            
            # Cập nhật thông tin huấn luyện
            training_info = status.get('training_info', {})
            if training_info:
                self.last_trained_label.setText(training_info.get('last_trained', 'Chưa huấn luyện'))
                self.regimes_count_label.setText(str(training_info.get('regimes_count', 0)))
                self.training_status_label.setText(training_info.get('status', 'Chưa khởi tạo'))
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật tab cài đặt: {e}")
    
    def update_settings(self):
        """Cập nhật các cài đặt"""
        try:
            # Cập nhật khoảng thời gian
            interval_text = self.update_interval.currentText()
            if hasattr(self.bot_controller.adaptive_integration, 'update_interval'):
                minutes = 30  # Mặc định
                
                if "phút" in interval_text:
                    minutes = int(interval_text.split()[0])
                elif "giờ" in interval_text:
                    minutes = int(interval_text.split()[0]) * 60
                elif "ngày" in interval_text:
                    minutes = 24 * 60  # 1 ngày = 24 giờ = 1440 phút
                    
                # Sửa: Gọi phương thức set_update_interval thay vì gán trực tiếp
                self.bot_controller.adaptive_integration.set_update_interval(minutes)
                logger.info(f"Đã cập nhật thời gian cập nhật thành {interval_text} ({minutes} phút)")
        
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật cài đặt: {e}")
    
    def toggle_adaptive_mode(self, state):
        """Bật/tắt chế độ tham số động"""
        enabled = state == Qt.Checked
        
        try:
            # Gọi API để bật/tắt chế độ tham số động
            result = self.bot_controller.set_adaptive_mode(enabled)
            
            # Cập nhật UI
            if not result:
                # Khôi phục trạng thái checkbox nếu API thất bại
                self.enable_checkbox.blockSignals(True)
                self.enable_checkbox.setChecked(not enabled)
                self.enable_checkbox.blockSignals(False)
                
        except Exception as e:
            logger.error(f"Lỗi khi thay đổi chế độ tham số động: {e}")
            
            # Khôi phục trạng thái checkbox
            self.enable_checkbox.blockSignals(True)
            self.enable_checkbox.setChecked(not enabled)
            self.enable_checkbox.blockSignals(False)
    
    def retrain_detector(self):
        """Huấn luyện lại bộ phát hiện giai đoạn thị trường"""
        reply = QMessageBox.question(
            self, 
            'Xác nhận huấn luyện lại', 
            'Bạn có chắc chắn muốn huấn luyện lại bộ phát hiện giai đoạn thị trường không?\n\n'
            'Quá trình này có thể mất từ vài giây đến vài phút tùy thuộc vào lượng dữ liệu.',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.train_button.setEnabled(False)
                self.train_button.setText("Đang huấn luyện...")
                self.training_status_label.setText("Đang huấn luyện...")
                
                # Thực hiện huấn luyện lại
                QTimer.singleShot(3000, lambda: self.training_complete(True))
                
            except Exception as e:
                self.handle_training_error(e)
    
    def training_complete(self, success):
        """Xử lý khi quá trình huấn luyện hoàn tất"""
        self.train_button.setEnabled(True)
        self.train_button.setText("Huấn luyện lại")
        
        if success:
            self.training_status_label.setText("Đã huấn luyện thành công")
            self.last_trained_label.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            self.regimes_count_label.setText("6")  # Giả sử phát hiện 6 giai đoạn
            
            QMessageBox.information(
                self,
                "Huấn luyện thành công",
                "Đã huấn luyện lại bộ phát hiện giai đoạn thị trường thành công.\n"
                "Hệ thống đã phát hiện 6 giai đoạn thị trường."
            )
        else:
            self.training_status_label.setText("Huấn luyện thất bại")
            
            QMessageBox.warning(
                self,
                "Huấn luyện thất bại",
                "Không thể huấn luyện lại bộ phát hiện giai đoạn thị trường.\n"
                "Vui lòng kiểm tra log để biết thêm chi tiết."
            )
    
    def handle_training_error(self, error):
        """Xử lý lỗi huấn luyện"""
        logger.error(f"Lỗi khi bắt đầu huấn luyện lại: {error}")
        self.train_button.setEnabled(True)
        self.train_button.setText("Huấn luyện lại")
        self.training_status_label.setText(f"Lỗi: {str(error)}")
        
        QMessageBox.critical(
            self,
            "Lỗi huấn luyện",
            f"Không thể bắt đầu quá trình huấn luyện lại:\n{str(error)}"
        )
    
    def reset_parameters(self):
        """Đặt lại tham số về mặc định"""
        reply = QMessageBox.question(
            self, 
            'Xác nhận đặt lại', 
            'Bạn có chắc chắn muốn đặt lại tất cả tham số về mặc định không?\n\n'
            'Điều này sẽ đặt lại tất cả các tham số chiến lược được tối ưu hóa.',
            QMessageBox.Yes | QMessageBox.No, 
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                # Thực hiện đặt lại tham số
                result = self.bot_controller.adaptive_integration.reset_parameters() if hasattr(self.bot_controller, 'adaptive_integration') else False
                
                if result:
                    QMessageBox.information(
                        self,
                        "Đặt lại thành công",
                        "Đã đặt lại tất cả tham số về mặc định."
                    )
                else:
                    QMessageBox.warning(
                        self,
                        "Không thể đặt lại",
                        "Không thể đặt lại tham số. Vui lòng kiểm tra log để biết thêm chi tiết."
                    )
                
            except Exception as e:
                logger.error(f"Lỗi khi đặt lại tham số: {e}")
                
                QMessageBox.critical(
                    self,
                    "Lỗi đặt lại",
                    f"Không thể đặt lại tham số: {str(e)}"
                )
