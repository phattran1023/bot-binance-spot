from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                            QComboBox, QSlider, QSpinBox, QGroupBox, QPushButton,
                            QMessageBox)
from PyQt5.QtCore import Qt
from utils.logger import logger


class FuturesSettingsWidget(QWidget):
    """Widget cau hinh Futures — mode, leverage, margin type"""

    def __init__(self, bot_controller):
        super().__init__()
        self.bot_controller = bot_controller
        self.initUI()
        self.load_config()

    def initUI(self):
        layout = QVBoxLayout(self)

        # --- Trading Mode ---
        mode_group = QGroupBox("Che do giao dich")
        mode_layout = QVBoxLayout(mode_group)

        mode_row = QHBoxLayout()
        mode_row.addWidget(QLabel("Che do:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(['spot', 'futures'])
        self.mode_combo.currentTextChanged.connect(self._on_mode_changed)
        mode_row.addWidget(self.mode_combo)
        mode_row.addStretch()
        mode_layout.addLayout(mode_row)

        mode_layout.addWidget(QLabel(
            "Spot: Giao dich truc tiep bang USDT. Don bay 1x.\n"
            "Futures: Giao dich hop dong tuong lai. Ho tro LONG/SHORT, don bay den 125x."
        ))
        layout.addWidget(mode_group)

        # --- Leverage ---
        lev_group = QGroupBox("Don bay (Futures)")
        lev_layout = QVBoxLayout(lev_group)

        lev_row = QHBoxLayout()
        lev_row.addWidget(QLabel("Don bay:"))

        self.leverage_slider = QSlider(Qt.Horizontal)
        self.leverage_slider.setRange(1, 125)
        self.leverage_slider.setValue(5)
        self.leverage_slider.setTickPosition(QSlider.TicksBelow)
        self.leverage_slider.setTickInterval(10)
        self.leverage_slider.valueChanged.connect(self._on_leverage_slider_changed)
        lev_row.addWidget(self.leverage_slider)

        self.leverage_spin = QSpinBox()
        self.leverage_spin.setRange(1, 125)
        self.leverage_spin.setValue(5)
        self.leverage_spin.valueChanged.connect(self._on_leverage_spin_changed)
        lev_row.addWidget(self.leverage_spin)

        self.leverage_label = QLabel("5x")
        lev_row.addWidget(self.leverage_label)
        lev_layout.addLayout(lev_row)

        lev_layout.addWidget(QLabel(
            "Don bay cao = loi nhuan cao nhung rui ro lon.\n"
            "Khuyen nghi: 3-5x cho scalping an toan."
        ))
        layout.addWidget(lev_group)

        # --- Margin Type ---
        margin_group = QGroupBox("Loai Margin (Futures)")
        margin_layout = QVBoxLayout(margin_group)

        margin_row = QHBoxLayout()
        margin_row.addWidget(QLabel("Loai margin:"))
        self.margin_combo = QComboBox()
        self.margin_combo.addItems(['ISOLATED', 'CROSSED'])
        margin_row.addWidget(self.margin_combo)
        margin_row.addStretch()
        margin_layout.addLayout(margin_row)

        margin_layout.addWidget(QLabel(
            "ISOLATED: Rui ro gioi han trong margin cua cap giao dich.\n"
            "CROSSED: Su dung toan bo so du lam margin. Rui ro cao hon."
        ))
        layout.addWidget(margin_group)

        # --- Save button ---
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("Luu cau hinh Futures")
        self.save_btn.clicked.connect(self.save_config)
        btn_layout.addStretch()
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()

    def _on_mode_changed(self, text):
        is_futures = text == 'futures'
        self.leverage_slider.setEnabled(is_futures)
        self.leverage_spin.setEnabled(is_futures)
        self.margin_combo.setEnabled(is_futures)

    def _on_leverage_slider_changed(self, value):
        self.leverage_spin.blockSignals(True)
        self.leverage_spin.setValue(value)
        self.leverage_spin.blockSignals(False)
        self.leverage_label.setText(f"{value}x")

    def _on_leverage_spin_changed(self, value):
        self.leverage_slider.blockSignals(True)
        self.leverage_slider.setValue(value)
        self.leverage_slider.blockSignals(False)
        self.leverage_label.setText(f"{value}x")

    def load_config(self):
        try:
            config = self.bot_controller.get_futures_config()
            mode = config.get('trading_mode', 'spot')
            self.mode_combo.setCurrentText(mode)
            self.leverage_slider.setValue(config.get('leverage', 5))
            self.margin_combo.setCurrentText(config.get('margin_type', 'ISOLATED'))
            self._on_mode_changed(mode)
        except Exception as e:
            logger.error(f"Loi load futures config: {e}")

    def save_config(self):
        try:
            mode = self.mode_combo.currentText()
            leverage = self.leverage_spin.value()
            margin_type = self.margin_combo.currentText()

            if mode == 'futures':
                reply = QMessageBox.question(
                    self, "Xac nhan Futures",
                    f"Chuyen sang che do Futures voi:\n"
                    f"- Don bay: {leverage}x\n"
                    f"- Margin: {margin_type}\n\n"
                    f"Bot se can duoc khoi dong lai de ap dung thay doi.\n"
                    f"Tiep tuc?",
                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No
                )
                if reply != QMessageBox.Yes:
                    return

            self.bot_controller.save_futures_config(mode, leverage, margin_type)
            QMessageBox.information(self, "Thanh cong",
                                    f"Da luu cau hinh Futures.\n"
                                    f"Vui long khoi dong lai bot de ap dung thay doi.")
        except Exception as e:
            logger.error(f"Loi save futures config: {e}")
            QMessageBox.critical(self, "Loi", f"Khong the luu cau hinh: {e}")
