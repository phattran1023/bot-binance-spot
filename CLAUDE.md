# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the GUI trading bot
python gui_app.py
# or
python main.py

# Build Windows exe
python build_exe.py

# Syntax-check a file after editing
python -c "import py_compile; py_compile.compile('path/file.py', doraise=True)"
```

No test suite, linter, or CI exists in this project. Python version: `>=3.8,<3.10`.

## Architecture

**Entry** → `gui_app.py` or `main.py` → creates `QApplication` → `BotController` → `MainWindow`.

**`BotController`** (`bot_controller.py`) is the orchestrator. It owns everything: `BotState`, `TradingEngine`, `ConfigManager`, `DailyLossTracker`, sub-controllers, strategy, and both WebSocket connections. The main loop runs in a daemon thread (`_run_bot()`), sleeping in 1s increments for responsive stop.

### Configuration

`Config` class in `config/__init__.py` aggregates all settings from sub-config modules as class-level attributes. At import, `Config.load_config()` overlays `config/user_settings.json` overrides. `Config.update_config(key, value)` persists back to JSON. Modules import via `from config import Config` (or legacy `from config.settings import Config`). Sub-configs: `api_config.py`, `trading_config.py`, `strategy_config.py`, `risk_config.py`, `network_config.py`.

### Threads

| Thread | Component | Purpose |
|---|---|---|
| Main | `BotController._run_bot()` | Orchestration loop (10 x 1s) |
| Market WS | `BinanceWebsocket` | Kline stream `wss://fstream.binance.com/market/ws` |
| User Data WS | `UserDataStreamClient` | Private stream `wss://fstream.binance.com/private/ws/<listenKey>` |
| Keepalive | `UserDataStreamClient` | Renew listenKey every 45 min via REST PUT |

Thread safety: `PositionManager` uses `threading.RLock()`. All position mutations from WS callbacks must hold this lock. `BotState` uses `threading.Lock()` for signal history.

### Two WebSocket Connections

1. **Market (kline)**: `BinanceWebsocket` — public, no auth. Tries `/market/ws` first, falls back to spot WS. Stream name: `{symbol_lower}@kline_{interval}`. Message → `TradingEngine.process_kline_message()`.

2. **User Data Stream**: `UserDataStreamClient` — private, listenKey-based auth. Created via `POST /fapi/v1/listenKey`, renewed every 45min. Dispatches 6 event types to `TradingEngine.process_userdata_message()`:
   - `ACCOUNT_UPDATE` → incremental balance + position sync
   - `ORDER_TRADE_UPDATE` → fill detection (including SL/TP), order lifecycle tracking
   - `TRADE_LITE` → low-latency fills
   - `MARGIN_CALL` → emergency warning
   - `ACCOUNT_CONFIG_UPDATE` → leverage/margin mode change detection
   - `listenKeyExpired` → auto-reconnect

REST polling remains as fallback (reduced to 60s intervals when user data WS is active).

### Strategy Pattern

`strategies/strategy_factory.py` → `StrategyFactory.create_strategy(name, market_data, executor, **kwargs)`. All strategies extend `BaseStrategy` (abstract `analyze(symbol, interval)` method). The main scalping strategy is `EnhancedStrategy` — MA crossover (5/13), RSI (35/65), MACD (12/26/9), Bollinger Bands (20/2.0), VWAP, volume, candlestick patterns. Thread-safe with internal lock.

### Position Management

`Position` supports both LONG and SHORT directions. Key fields: `direction` (LONG/SHORT), `entry_price`, `quantity`, `stop_loss`, `take_profit`, `trailing_stop`, `sl_order_id`, `tp_order_id`. PnL calculation inverts for SHORT positions.

`PositionManager` handles full lifecycle: create, update (with SL/TP/trailing check), close (with Binance order placement + SL/TP cancellation), sync with Binance. SL/TP orders placed as Binance STOP_MARKET / TAKE_PROFIT_MARKET.

### API Patterns

- **`_request_with_time_sync(client, method_name, *args, **kwargs)`** — wraps any Binance client call. On `-1021` timestamp error, syncs clock and retries once. Used via `_execute_binance_request()` in `TradeExecutor`.
- **`@api_retry(retries=N)`** — exponential backoff with jitter, retries on Binance error codes `[-1000, -1001, -1002, -1007, -1013, -1021, -1022, -1111]` and HTTP 429/5xx.
- **Futures/Spot dispatch**: `TradeExecutor._method(spot_name)` returns `futures_{spot_name}` or `{spot_name}` based on `Config.TRADING_MODE`. TradingEngine and TradeController have `_is_futures()` helpers.

### Logging

Custom `Logger` in `utils/logger.py` with colorized console (DEBUG=cyan, IMPORTANT=green, ERROR=red) and file logging to `logs/<date>.log`. Custom level `IMPORTANT` (35) for key events (SL fills, TP fills, trade execution).

### Vietnamese Codebase

All comments, log messages, variable names, and UI text are in Vietnamese. This includes method names in some controllers. The Binance documentation in `docs/` is the exception — those are AI-optimized reference files in a compact notation designed for grep/read efficiency in future sessions.

### Binance Docs Reference (docs/)

Five AI-optimized reference files compiled from official Binance USDⓈ-M Futures docs:
- `binance_market_data_rest.md` — General info, enums, 35 REST market data endpoints
- `binance_market_streams.md` — 15 push stream types with payload schemas
- `binance_account_api.md` — 25 account REST + WebSocket API endpoints
- `binance_ws_api_methods.md` — 11 WebSocket API methods (market data + trade)
- `binance_user_data_streams.md` — 10 event types, listenKey lifecycle
