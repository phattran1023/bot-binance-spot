# Binance USDⓈ-M Futures — Market Streams (AI Ref)
> Source: https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams
> Retrieved: 2026-05-23

---

## INDEX

| Stream | Event `e` | Path | Speed | § |
|---|---|---|---|---|
| `<s>@kline_<i>` | `kline` | `/market` | 250ms | STREAM-01 |
| `<p>_<ct>@continuousKline_<i>` | `continuous_kline` | `/market` | 250ms | STREAM-02 |
| `<s>@aggTrade` | `aggTrade` | `/market` | 100ms | STREAM-03 |
| `<s>@markPrice` | `markPriceUpdate` | `/market` | 3s | STREAM-04 |
| `<s>@markPrice@1s` | `markPriceUpdate` | `/market` | 1s | STREAM-04 |
| `!markPrice@arr` | `markPriceUpdate` | `/market` | 3s | STREAM-04A |
| `<s>@miniTicker` | `24hrMiniTicker` | `/market` | 2s | STREAM-05 |
| `!miniTicker@arr` | `24hrMiniTicker` | `/market` | 1s | STREAM-05A |
| `<s>@ticker` | `24hrTicker` | `/market` | 2s | STREAM-06 |
| `!ticker@arr` | `24hrTicker` | `/market` | 1s | STREAM-06A |
| `<s>@bookTicker` | `bookTicker` | `/public` | real-time | STREAM-07 |
| `!bookTicker` | `bookTicker` | `/public` | 5s | STREAM-07A |
| `<s>@depth<5\|10\|20>` | `depthUpdate` | `/public` | 250ms* | STREAM-08 |
| `<s>@depth` | `depthUpdate` | `/public` | 250ms* | STREAM-09 |
| `<s>@rpiDepth@500ms` | `depthUpdate` | `/public` | 500ms | STREAM-10 |
| `<s>@forceOrder` | `forceOrder` | `/market` | 1s | STREAM-11 |
| `!forceOrder@arr` | `forceOrder` | `/market` | 1s | STREAM-11A |
| `<s>@compositeIndex` | `compositeIndex` | `/market` | 1s | STREAM-12 |
| `!contractInfo` | `contractInfo` | `/market` | on-change | STREAM-13 |
| `<a>@assetIndex` | `assetIndexUpdate` | `/market` | 1s | STREAM-14 |
| `!assetIndex@arr` | `assetIndexUpdate` | `/market` | 1s | STREAM-14A |
| `tradingSession` | `EquityUpdate\|CommodityUpdate` | `/market` | 1s | STREAM-15 |

`<s>` = symbol (lowercase), `<i>` = interval, `<p>` = pair, `<ct>` = contractType, `<a>` = assetSymbol
`*` = also supports `@500ms` / `@100ms` suffix

---

## ENDPOINTS

```
LEGACY (DEAD since 2026-04-23):
  wss://fstream.binance.com/ws           → only /public streams work
  wss://fstream.binance.com/stream       → only /public streams work

CURRENT:
  wss://fstream.binance.com/public/ws|stream     → bookTicker, depth*
  wss://fstream.binance.com/market/ws|stream     → kline, aggTrade, markPrice, ticker*, forceOrder*, compositeIndex, contractInfo, assetIndex*, tradingSession
  wss://fstream.binance.com/private/ws|stream    → listenKey user data

FALLBACK (spot WS, works in VN):
  wss://stream.binance.com:9443/ws
  wss://stream.binance.com:9443/stream
```

---

## CONSTRAINTS

| Constraint | Value |
|---|---|
| Connection lifetime | 24h (expect disconnect + reconnect) |
| Server ping | every 3 min |
| Pong timeout | 10 min (disconnected if missed) |
| Incoming msg rate | 10/sec |
| Max streams/connection | 1024 |
| Symbol case | lowercase only |

---

## MSG_FORMAT

**Raw** (`/ws/{stream_name}`):
```json
{"e":"<event_type>","E":<ms>,...}  // no wrapper, stream name in URL
```

**Combined** (`/stream?streams={n1}/{n2}/...`):
```json
{"stream":"<streamName>","data":{<raw_payload>}}  // wrapped, up to 1024 names
```

**Live SUBSCRIBE** (after WS connect to `/stream`):
```json
{"method":"SUBSCRIBE","params":["btcusdt@aggTrade"],"id":1}
{"method":"UNSUBSCRIBE","params":["btcusdt@depth"],"id":2}
{"method":"LIST_SUBSCRIPTIONS","id":3}
// Response: {"result":null,"id":1}
```

**SET_PROPERTY**: `combined` (bool) — toggle wrapping per subscription.
Valid methods: `SUBSCRIBE UNSUBSCRIBE LIST_SUBSCRIPTIONS SET_PROPERTY GET_PROPERTY`

---

## STREAMS

### STREAM-01 — Kline

```
name:   <symbol>@kline_<interval>
path:   /market
speed:  250ms (in-progress candle)
e:      "kline"
intervals: 1s 1m 3m 5m 15m 30m 1h 2h 4h 6h 8h 12h 1d 3d 1w 1M
```

```json
{"e":"kline","E":<ms>,"s":"<symbol>",
 "k":{"t":<start_ms>,"T":<close_ms>,"s":"<symbol>","i":"<interval>",
      "f":<first_trade_id>,"L":<last_trade_id>,
      "o":"<open>","c":"<close>","h":"<high>","l":"<low>",
      "v":"<base_vol>","n":<num_trades>,"x":<is_closed_bool>,
      "q":"<quote_vol>","V":"<taker_buy_base>","Q":"<taker_buy_quote>","B":"<ignore>"}}
```
Key: `k.x == true` means candle is closed (final).

### STREAM-02 — Continuous Contract Kline

```
name:   <pair>_<contractType>@continuousKline_<interval>
path:   /market
speed:  250ms
e:      "continuous_kline"
contractType: perpetual | current_quarter | next_quarter | tradifi_perpetual
```
Fields: `"ps":"<pair>"`, `"ct":"<CONTRACT_TYPE>"`, `k.*` = same as STREAM-01.

### STREAM-03 — Aggregate Trade

```
name:   <symbol>@aggTrade
path:   /market
speed:  100ms
e:      "aggTrade"
```
```json
{"e":"aggTrade","E":<ms>,"s":"<symbol>","a":<agg_trade_id>,
 "p":"<price>","q":"<qty_incl_rpi>","nq":"<qty_excl_rpi>",
 "f":<first_id>,"l":<last_id>,"T":<trade_time_ms>,"m":<is_market_maker>}
```

### STREAM-04 / 04A — Mark Price

```
name:   <symbol>@markPrice | <symbol>@markPrice@1s | !markPrice@arr | !markPrice@arr@1s
path:   /market
speed:  3s (default) | 1s (@1s suffix)
e:      "markPriceUpdate"
```
```json
{"e":"markPriceUpdate","E":<ms>,"s":"<symbol>",
 "p":"<mark_price>","ap":"<mark_price_avg>","i":"<index_price>",
 "P":"<est_settle_price>","r":"<funding_rate>","T":<next_funding_ms>}
```
`!...@arr` variants: same fields in array, separate message for TradFi symbols.

### STREAM-05 / 05A — Mini Ticker

```
name:   <symbol>@miniTicker | !miniTicker@arr
path:   /market
speed:  2s (individual) | 1s (all-market)
e:      "24hrMiniTicker"
```
```json
{"e":"24hrMiniTicker","E":<ms>,"s":"<symbol>",
 "c":"<last>","o":"<open>","h":"<high>","l":"<low>",
 "v":"<base_vol>","q":"<quote_vol>"}
```
All-market: only changed tickers included.

### STREAM-06 / 06A — 24hr Ticker

```
name:   <symbol>@ticker | !ticker@arr
path:   /market
speed:  2s / 1s
e:      "24hrTicker"
```
```json
{"e":"24hrTicker","E":<ms>,"s":"<symbol>",
 "p":"<price_change>","P":"<change_pct>","w":"<vwap>",
 "c":"<last>","Q":"<last_qty>",
 "o":"<open>","h":"<high>","l":"<low>","v":"<base_vol>","q":"<quote_vol>",
 "O":<open_ms>,"C":<close_ms>,"F":<first_id>,"L":<last_id>,"n":<count>}
```

### STREAM-07 / 07A — Book Ticker

```
name:   <symbol>@bookTicker | !bookTicker
path:   /public
speed:  real-time (individual) | 5s (all-market)
e:      "bookTicker"
```
```json
{"e":"bookTicker","u":<update_id>,"E":<ms>,"T":<transaction_ms>,"s":"<symbol>",
 "b":"<best_bid>","B":"<best_bid_qty>","a":"<best_ask>","A":"<best_ask_qty>"}
```

### STREAM-08 — Partial Book Depth

```
name:   <symbol>@depth<5|10|20> [@500ms|@100ms]
path:   /public
speed:  250ms (default) / 500ms / 100ms
e:      "depthUpdate"
```
```json
{"e":"depthUpdate","E":<ms>,"T":<transaction_ms>,"s":"<symbol>",
 "U":<first_update>,"u":<last_update>,"pu":<prev_last_update>,
 "b":[["<px>","<qty>"],...],
 "a":[["<px>","<qty>"],...]}
```
Exactly `<levels>` entries per side. Qty `"0"` = remove level.

### STREAM-09 — Diff Book Depth

```
name:   <symbol>@depth [@500ms|@100ms]
path:   /public
speed:  250ms / 500ms / 100ms
e:      "depthUpdate"
```
Same payload as STREAM-08. Sync algorithm:
```
1. GET /fapi/v1/depth?symbol=<S>&limit=1000  → snapshot {lastUpdateId, bids, asks}
2. Buffer WS events during REST fetch
3. Drop buffered events where u < snapshot.lastUpdateId
4. First valid: U <= lastUpdateId AND u >= lastUpdateId
5. Next valid: pu == prev.u
6. If gap → re-fetch from step 1
7. Apply each [px, qty] entry: qty "0" = delete level, else upsert
```

### STREAM-10 — RPI Diff Book Depth

```
name:   <symbol>@rpiDepth@500ms
path:   /public
speed:  500ms (fixed)
e:      "depthUpdate"
```
Same as STREAM-09 plus RPI (Retail Price Improvement) orders.
Qty `"0"` may = filled/cancelled OR RPI qty hidden by crossing.

### STREAM-11 / 11A — Liquidation Order

```
name:   <symbol>@forceOrder | !forceOrder@arr
path:   /market
speed:  1s (largest per symbol only)
e:      "forceOrder"
```
```json
{"e":"forceOrder","E":<ms>,
 "o":{"s":"<symbol>","S":"<BUY|SELL>","o":"LIMIT","f":"IOC",
      "q":"<qty>","p":"<price>","ap":"<avg_price>","X":"FILLED",
      "l":"<last_filled>","z":"<cum_filled>","T":<ms>}}
```
No event emitted if no liquidation in the 1s window.

### STREAM-12 — Composite Index

```
name:   <symbol>@compositeIndex
path:   /market
speed:  1s
e:      "compositeIndex"
```
```json
{"e":"compositeIndex","E":<ms>,"s":"<symbol>","p":"<index_price>","C":"baseAsset",
 "c":[{"b":"<base>","q":"<quote>","w":"<weight_qty>","W":"<weight_pct>","i":"<component_price>"}]}
```

### STREAM-13 — Contract Info

```
name:   !contractInfo
path:   /market
speed:  real-time (on listing/settlement/bracket change)
e:      "contractInfo"
```
```json
{"e":"contractInfo","E":<ms>,"s":"<symbol>",
 "ps":"<pair>","ct":"<PERPETUAL|...>","dt":<ms>,"ot":<ms>,"cs":"TRADING",
 "bks":[{"bs":1,"bnf":<int>,"bnc":<int>,"mmr":<ratio>,"cf":<ratio>,"mi":<int>,"ma":<int>}]}
```
`bks` only present on bracket updates.

### STREAM-14 / 14A — Multi-Assets Mode Asset Index

```
name:   <assetSymbol>@assetIndex | !assetIndex@arr
path:   /market
speed:  1s
e:      "assetIndexUpdate"
```
```json
{"e":"assetIndexUpdate","E":<ms>,"s":"<asset>","i":"<index>",
 "b":"<bid_buf>","a":"<ask_buf>","B":"<bid_rate>","A":"<ask_rate>",
 "q":"<autoex_bid_buf>","g":"<autoex_ask_buf>","Q":"<autoex_bid_rate>","G":"<autoex_ask_rate>"}
```

### STREAM-15 — Trading Session

```
name:   tradingSession
path:   /market
speed:  1s
e:      "EquityUpdate" | "CommodityUpdate"
```
```json
{"e":"<EquityUpdate|CommodityUpdate>","E":<ms>,"t":<ms>,"T":<ms>,"S":"<session>"}
```
Equity sessions: PRE_MARKET REGULAR AFTER_MARKET OVERNIGHT NO_TRADING
Commodity sessions: REGULAR NO_TRADING

---

## EVENT→STREAM_MAP

```
kline                          → STREAM-01
continuous_kline               → STREAM-02
aggTrade                       → STREAM-03
markPriceUpdate                → STREAM-04/04A
24hrMiniTicker                 → STREAM-05/05A
24hrTicker                     → STREAM-06/06A
bookTicker                     → STREAM-07/07A
depthUpdate                    → STREAM-08/09/10
forceOrder                     → STREAM-11/11A
compositeIndex                 → STREAM-12
contractInfo                   → STREAM-13
assetIndexUpdate               → STREAM-14/14A
EquityUpdate|CommodityUpdate   → STREAM-15
```

## PATH→STREAMS_MAP

```
/public  → bookTicker, !bookTicker, depth<5|10|20>, depth, rpiDepth
/market  → kline, continuousKline, aggTrade, markPrice, miniTicker, ticker,
           forceOrder, compositeIndex, contractInfo, assetIndex, tradingSession
/private → listenKey user data (not covered here)
```

## KLINE_INTERVALS

```
1s 1m 3m 5m 15m 30m 1h 2h 4h 6h 8h 12h 1d 3d 1w 1M
```
