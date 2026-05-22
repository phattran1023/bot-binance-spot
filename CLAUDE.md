# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Automated cryptocurrency trading bot for Binance with a PyQt5 desktop GUI. Optimized for scalping (tight stop loss 0.5%, take profit 1.5%, trailing stop 0.3%). All code, comments, and UI text are in **Vietnamese**.

## Commands

```powershell
# Activate virtual environment
.\venv\Scripts\activate

# Run the app (either entry point works)
python main.py
python gui_app.py

# Build to single EXE with PyInstaller
python build_exe.py

# Fix numpy/scikit-learn version conflicts
python fix_packages.py

# Install dependencies (from requirements.txt)
pip install -r requirements.txt
```

There are **no tests** and **no linter/formatter** configured.

## Architecture

```
main.py / gui_app.py
  └─ BotController (bot_controller.py) — central orchestrator, owns the main loop
       ├─ BotState (core_controller/bot_state.py) — thread-safe state, signals deque
       ├─ TradingEngine (core_controller/trading_engine.py) — processes WebSocket klines, runs strategy, executes signals
       ├─ ConfigManager (core_controller/config_manager.py) — provides strategy params to other modules
       ├─ MarketController → MarketData (data/market_data.py) + BinanceWebsocket (data/websocket_client.py)
       ├─ TradeController → TradeExecutor (trading/executor.py) + TradeTracker (trading/trade_tracker.py)
       ├─ PositionController → PositionManager (trading/position_manager.py)
       ├─ EnhancedStrategy (strategies/enhanced_strategy.py) — combined MA/RSI/MACD/Bollinger/volume/candlestick analysis
       ├─ AdaptiveIntegration (adaptive/adaptive_integration.py) — regime detection, strategy switching
       ├─ TimingOptimizer (adaptive/timing_optimizer.py) — optimal trade timing, position size factors
       └─ AdvancedAnalyzer (analysis/advanced_analyzer.py) — aggregates market/risk/regime/timing analysis
```

**GUI** (`gui/main_window.py`): 7 tabs — Market, Chart, Signals, Settings, Positions, Adaptive, Sentiment. Uses pyqtgraph for charts.

**Config** (`config/`): Modular config split by domain (api, trading, strategy, risk, adaptive, sentiment, network). The `Config` class in `config/__init__.py` aggregates all of them for backward compatibility.

**Strategies** (`strategies/`): Factory pattern. `EnhancedStrategy` is the primary one. Supports multi-timeframe analysis (15m/1h/4h/1d), genetic algorithm parameter optimization, and backtesting.

**Adaptive** (`adaptive/`): ML-based market regime detection (scikit-learn), automatic strategy switching per regime, dynamic parameter adjustment.

## Key patterns and gotchas

- **Demo vs Live mode**: Controlled by `TradingConfig.mode`. In demo mode, `TradeExecutor` returns fake order responses instead of placing real Binance orders. `config/user_settings.json` persists the mode setting.
- **API keys**: Stored in `.env` (plaintext) and `config.json` (encrypted via `crypto_utils.py`). The `.env` file must exist at the root.
- **Thread safety**: `BotState` uses a `threading.Lock` for state transitions and the signals deque. WebSocket callbacks run on a separate thread.
- **Timing optimizer**: Enabled/disabled via `timing_optimization.json`. Adjusts position sizes based on time-of-day analysis.
- **No TA-Lib**: All technical indicators (SMA, EMA, RSI, MACD, BBANDS) are implemented from scratch in `utils/technical_indicators.py` using numpy/pandas.
- **API retry**: `utils/api_retry.py` provides an `@api_retry` decorator with exponential backoff for Binance API calls.
- **Python version**: Project targets Python <3.10 but the current venv uses 3.12. Dependency versions are pinned tightly (numpy==1.23.5, scikit-learn==1.0.2) and may conflict on newer Python versions — `fix_packages.py` exists to resolve this.
