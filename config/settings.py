"""settings.py — Backward compatibility wrapper.

File nay duoc giu lai de dam bao cac import cu nhu
`from config.settings import Config` van hoat dong.

Cac config:
  - config.api_config.ApiConfig
  - config.trading_config.TradingConfig
  - config.strategy_config.StrategyConfig
  - config.risk_config.RiskConfig
  - config.network_config.NetworkConfig
  - config.__init__.Config (tong hop)
"""

from config import Config

# Dam bao backward compatibility: tai cau hinh khi import
Config.load_config()
