"""Network Configuration — retry, timeout settings"""

from config.base_config import BaseConfig


class NetworkConfig(BaseConfig):
    # API retry
    API_MAX_RETRIES = 3
    API_BASE_DELAY = 1.0
    API_MAX_DELAY = 15.0
