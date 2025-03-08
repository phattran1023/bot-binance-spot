from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                           QLabel, QComboBox, QGroupBox, QFormLayout)
from utils.logger import logger
from gui.adaptive.base_tab import BaseTab

class RegimesTab(BaseTab):
    """Tab hiển thị thông tin giai đoạn thị trường"""
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Chọn giai đoạn
        self.create_regime_selector(layout)
        
        # Thông tin giai đoạn
        self.create_regime_info_box(layout)
        
        # Tham số cho giai đoạn
        self.create_regime_params_box(layout)
        
        # Thêm spacer
        layout.addStretch()
    
    def create_regime_selector(self, layout):
        """Tạo phần chọn giai đoạn"""
        select_layout = QHBoxLayout()
        select_layout.addWidget(QLabel("Chọn giai đoạn:"))
        
        self.regime_combo = QComboBox()
        self.regime_combo.addItem("Đang tải...")
        self.regime_combo.currentIndexChanged.connect(self.update_regime_info)
        select_layout.addWidget(self.regime_combo)
        
        select_layout.addStretch()
        layout.addLayout(select_layout)
    
    def create_regime_info_box(self, layout):
        """Tạo hộp thông tin giai đoạn"""
        self.regime_info_box = QGroupBox("Thông tin giai đoạn")
        regime_info_layout = QVBoxLayout(self.regime_info_box)
        
        self.regime_description = QLabel("Chọn một giai đoạn thị trường để xem thông tin chi tiết")
        self.regime_description.setWordWrap(True)
        regime_info_layout.addWidget(self.regime_description)
        
        layout.addWidget(self.regime_info_box)
    
    def create_regime_params_box(self, layout):
        """Tạo hộp tham số cho giai đoạn"""
        self.regime_params_box = QGroupBox("Tham số tối ưu cho giai đoạn")
        regime_params_layout = QFormLayout(self.regime_params_box)
        
        # Tham số Moving Average
        regime_params_layout.addRow(QLabel("Moving Average:"))
        self.regime_ma_short = QLabel("N/A")
        regime_params_layout.addRow("MA ngắn:", self.regime_ma_short)
        self.regime_ma_long = QLabel("N/A")
        regime_params_layout.addRow("MA dài:", self.regime_ma_long)
        
        # Tham số RSI
        regime_params_layout.addRow(QLabel("RSI:"))
        self.regime_rsi_period = QLabel("N/A")
        regime_params_layout.addRow("Chu kỳ RSI:", self.regime_rsi_period)
        self.regime_rsi_overbought = QLabel("N/A")
        regime_params_layout.addRow("Quá mua:", self.regime_rsi_overbought)
        self.regime_rsi_oversold = QLabel("N/A")
        regime_params_layout.addRow("Quá bán:", self.regime_rsi_oversold)
        
        # Tham số quản lý rủi ro
        regime_params_layout.addRow(QLabel("Quản lý rủi ro:"))
        self.regime_sl = QLabel("N/A")
        regime_params_layout.addRow("Stop Loss:", self.regime_sl)
        self.regime_tp = QLabel("N/A")
        regime_params_layout.addRow("Take Profit:", self.regime_tp)
        
        layout.addWidget(self.regime_params_box)
    
    def update_tab(self, data=None):
        """Cập nhật danh sách giai đoạn"""
        self.update_regime_combo(data)
    
    def update_regime_combo(self, status=None):
        """Cập nhật combo box chọn giai đoạn"""
        try:
            # Lấy thông tin về các giai đoạn từ status thay vì hardcode
            if status and 'available_regimes' in status:
                regimes = status['available_regimes']
            else:
                # Lấy thông tin giai đoạn từ bot controller
                status = self.bot_controller.get_adaptive_status()
                regimes = status.get('available_regimes', [])
                
                # Nếu không có dữ liệu từ controller, sử dụng danh sách mặc định
                if not regimes:
                    regimes = [
                        "Tăng giá ổn định",
                        "Tăng giá biến động cao",
                        "Giảm giá ổn định",
                        "Giảm giá biến động cao",
                        "Sideway biến động thấp",
                        "Sideway biến động cao"
                    ]
            
            # Lưu lại item hiện tại nếu có
            current_text = self.regime_combo.currentText() if self.regime_combo.count() > 0 else None
            
            # Cập nhật combo box
            self.regime_combo.clear()
            self.regime_combo.addItems(regimes)
            
            # Khôi phục lựa chọn trước đó nếu có
            if current_text and current_text in regimes:
                index = regimes.index(current_text)
                self.regime_combo.setCurrentIndex(index)
            
            # Chọn giai đoạn hiện tại nếu có trong status
            if status and 'current_regime' in status and status['current_regime']:
                current_regime_name = status['current_regime'].get('regime_name', '')
                if current_regime_name in regimes:
                    self.regime_combo.setCurrentText(current_regime_name)
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật combo box giai đoạn: {e}")
            self.regime_combo.clear()
            self.regime_combo.addItem("Lỗi tải dữ liệu")
    
    def update_regime_info(self, index):
        """Cập nhật thông tin về giai đoạn thị trường khi chọn trong combo box"""
        try:
            regime_name = self.regime_combo.currentText()
            
            # Lấy dữ liệu từ bot controller
            status = self.bot_controller.get_adaptive_status()
            regime_data = {}
            
            # Tìm thông tin giai đoạn từ dữ liệu bot controller
            if status and 'regimes_data' in status:
                for regime in status.get('regimes_data', []):
                    if regime.get('regime_name') == regime_name:
                        regime_data = regime
                        break
            
            # Nếu không có dữ liệu thực từ controller, sử dụng dữ liệu mặc định
            if not regime_data:
                descriptions = self.get_regime_descriptions()
                params = self.get_regime_params()
                
                # Cập nhật mô tả giai đoạn
                if regime_name in descriptions:
                    self.regime_description.setText(descriptions[regime_name])
                else:
                    self.regime_description.setText("Không có thông tin mô tả cho giai đoạn này.")
                    
                # Cập nhật thông tin tham số
                if regime_name in params:
                    param_data = params[regime_name]
                    self.update_param_labels(param_data)
                else:
                    self.clear_param_labels()
            else:
                # Sử dụng dữ liệu từ controller
                self.regime_description.setText(regime_data.get('description', 'Không có mô tả chi tiết.'))
                self.update_param_labels(regime_data.get('parameters', {}))
                
        except Exception as e:
            logger.error(f"Lỗi khi cập nhật thông tin giai đoạn: {e}")
            self.regime_description.setText(f"Lỗi: {str(e)}")
    
    def get_regime_descriptions(self):
        """Lấy mô tả cho các giai đoạn thị trường"""
        return {
            "Tăng giá ổn định": "Thị trường đang tăng giá một cách ổn định, với biến động thấp và xu hướng tăng rõ ràng. Thích hợp cho các giao dịch mua và nắm giữ.",
            "Tăng giá biến động cao": "Thị trường tăng giá mạnh nhưng có biến động cao. Cần thận trọng với các pullbacks và stop loss rộng hơn.",
            "Giảm giá ổn định": "Thị trường đang trong xu hướng giảm rõ ràng, với biến động thấp. Thích hợp cho các giao dịch bán short hoặc đứng ngoài thị trường.",
            "Giảm giá biến động cao": "Thị trường giảm mạnh với biến động lớn, thường là các đợt bán tháo hoặc panic selling. Rủi ro cao khi giao dịch.",
            "Sideway biến động thấp": "Thị trường đi ngang với biến động thấp. Phù hợp cho các chiến lược giao dịch range-bound.",
            "Sideway biến động cao": "Thị trường thiếu xu hướng rõ rệt nhưng có biến động cao. Thích hợp cho các chiến lược scalping."
        }
    
    def get_regime_params(self):
        """Lấy tham số tối ưu cho từng giai đoạn"""
        return {
            "Tăng giá ổn định": {
                "ma_short": 8, "ma_long": 21, "ma_trend": 50, 
                "rsi_period": 14, "rsi_overbought": 75, "rsi_oversold": 30,
                "stop_loss": "1.5%", "take_profit": "3.0%"
            },
            "Tăng giá biến động cao": {
                "ma_short": 10, "ma_long": 25, "ma_trend": 50,
                "rsi_period": 14, "rsi_overbought": 80, "rsi_oversold": 40,
                "stop_loss": "2.5%", "take_profit": "5.0%"
            },
            "Giảm giá ổn định": {
                "ma_short": 7, "ma_long": 18, "ma_trend": 45,
                "rsi_period": 12, "rsi_overbought": 60, "rsi_oversold": 25,
                "stop_loss": "1.5%", "take_profit": "3.0%"
            },
            "Giảm giá biến động cao": {
                "ma_short": 6, "ma_long": 15, "ma_trend": 40,
                "rsi_period": 10, "rsi_overbought": 60, "rsi_oversold": 20,
                "stop_loss": "3.0%", "take_profit": "6.0%"
            },
            "Sideway biến động thấp": {
                "ma_short": 5, "ma_long": 15, "ma_trend": 30,
                "rsi_period": 10, "rsi_overbought": 65, "rsi_oversold": 35,
                "stop_loss": "1.2%", "take_profit": "2.0%"
            },
            "Sideway biến động cao": {
                "ma_short": 4, "ma_long": 12, "ma_trend": 25,
                "rsi_period": 7, "rsi_overbought": 70, "rsi_oversold": 30,
                "stop_loss": "2.0%", "take_profit": "3.5%"
            }
        }
    
    def update_param_labels(self, param_data):
        """Cập nhật các nhãn tham số với dữ liệu mới"""
        self.regime_ma_short.setText(str(param_data.get("ma_short", "N/A")))
        self.regime_ma_long.setText(str(param_data.get("ma_long", "N/A")))
        self.regime_rsi_period.setText(str(param_data.get("rsi_period", "N/A")))
        self.regime_rsi_overbought.setText(str(param_data.get("rsi_overbought", "N/A")))
        self.regime_rsi_oversold.setText(str(param_data.get("rsi_oversold", "N/A")))
        self.regime_sl.setText(str(param_data.get("stop_loss", "N/A")))
        self.regime_tp.setText(str(param_data.get("take_profit", "N/A")))
    
    def clear_param_labels(self):
        """Xóa thông tin tham số khi không có dữ liệu"""
        for label in [self.regime_ma_short, self.regime_ma_long, self.regime_rsi_period,
                     self.regime_rsi_overbought, self.regime_rsi_oversold,
                     self.regime_sl, self.regime_tp]:
            label.setText("N/A")
