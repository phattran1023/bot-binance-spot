"""Base Config class — cung cấp phương thức load/save chung cho tất cả sub-configs"""

import json
import os


class BaseConfig:
    """Base class cho tất cả config modules.
    Cung cấp phương thức load_all() và to_dict().
    """

    @classmethod
    def load_all(cls):
        """Load tất cả cài đặt từ file user_settings.json (nếu tồn tại)"""
        try:
            config_file = 'config/user_settings.json'
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
                return config_data
        except Exception as e:
            print(f"Khong the tai cau hinh: {e}")
        return {}

    @classmethod
    def to_dict(cls):
        """Chuyen doi tat ca thuoc tinh class thanh dict"""
        return {
            key: value
            for key, value in vars(cls).items()
            if not key.startswith('_') and not callable(value)
        }
