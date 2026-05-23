"""API Configuration — BINANCE API keys & secrets"""

import os
from dotenv import load_dotenv
from config.base_config import BaseConfig

load_dotenv()


class ApiConfig(BaseConfig):
    # Binance API (mainnet)
    API_KEY = os.getenv('BINANCE_API_KEY')
    API_SECRET = os.getenv('BINANCE_API_SECRET')

    # Binance Testnet API
    TESTNET_API_KEY = os.getenv('BINANCE_TESTNET_API_KEY')
    TESTNET_API_SECRET = os.getenv('BINANCE_TESTNET_API_SECRET')

    # Testnet URLs
    TESTNET_FUTURES_URL = 'https://testnet.binancefuture.com'
    TESTNET_WS_FUTURES_URL = 'wss://stream.binancefuture.com'

    # User Data Stream (listenKey-based private WebSocket)
    # Doc: https://developers.binance.com/docs/derivatives/usds-margined-futures/user-data-streams
    FUTURES_PRIVATE_WS_BASE = 'wss://fstream.binance.com/private'
    LISTENKEY_KEEPALIVE_MINUTES = 45  # Renew before 60min expiry

    # Position mode — auto-detected at startup
    # ONEWAY: 1 vi the/symbol, khong can positionSide
    # HEDGE:  LONG + SHORT cung luc, bat buoc positionSide
    POSITION_MODE = 'ONEWAY'

    # API retry settings
    API_MAX_RETRIES = 3
    API_BASE_DELAY = 1.0
    API_MAX_DELAY = 15.0
