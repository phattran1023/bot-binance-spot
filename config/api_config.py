"""API Configuration — BINANCE API keys & secrets"""

import os
from dotenv import load_dotenv
from config.base_config import BaseConfig

load_dotenv()


class ApiConfig(BaseConfig):
    # Binance API
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')

    # API retry settings
    API_MAX_RETRIES = 3
    API_BASE_DELAY = 1.0
    API_MAX_DELAY = 15.0
