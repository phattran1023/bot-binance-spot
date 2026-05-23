# Binance USDⓈ-M Futures — General Info & Market Data REST (AI Ref)
> Source: https://developers.binance.com/docs/derivatives/usds-margined-futures/{general-info,websocket-api-general-info,common-definition,market-data/rest-api}
> Retrieved: 2026-05-23

---

## INDEX

### General Info (§GEN)

| Topic | § |
|---|---|
| REST base URLs, auth, rate limits, headers, error format, 503 handling | GEN-REST |
| WebSocket API (ws-fapi) protocol, session mgmt, Ed25519 signing | GEN-WS |
| Common enums (order types, status, side, TIF, filters...) | GEN-ENUM |

### Market Data REST Endpoints (§MD)

| # | Endpoint | Weight | § |
|---|---|---|---|
| 1 | `GET /fapi/v1/ping` | 1 | MD-01 |
| 2 | `GET /fapi/v1/time` | 1 | MD-02 |
| 3 | `GET /fapi/v1/exchangeInfo` | 1 | MD-03 |
| 4 | Delist Schedule → use exchangeInfo.deliveryDate | — | MD-04 |
| 5 | `GET /fapi/v1/depth` | 2–20 | MD-05 |
| 6 | `GET /fapi/v1/rpiDepth` | 20 | MD-06 |
| 7 | `GET /fapi/v1/trades` | 5 | MD-07 |
| 8 | `GET /fapi/v1/historicalTrades` | 20 | MD-08 |
| 9 | `GET /fapi/v1/aggTrades` | 20 | MD-09 |
| 10 | `GET /fapi/v1/klines` | 1–10 | MD-10 |
| 11 | `GET /fapi/v1/continuousKlines` | 1–10 | MD-11 |
| 12 | `GET /fapi/v1/indexPriceKlines` | 1–10 | MD-12 |
| 13 | `GET /fapi/v1/markPriceKlines` | 1–10 | MD-13 |
| 14 | `GET /fapi/v1/premiumIndexKlines` | 1–10 | MD-14 |
| 15 | `GET /fapi/v1/premiumIndex` | 1/10 | MD-15 |
| 16 | `GET /fapi/v1/fundingRate` | 0* | MD-16 |
| 17 | `GET /fapi/v1/fundingInfo` | 0* | MD-17 |
| 18 | `GET /fapi/v1/ticker/24hr` | 1/40 | MD-18 |
| 19 | `GET /fapi/v1/ticker/price` | 1/2 | MD-19 |
| 20 | `GET /fapi/v2/ticker/price` | 1/2 | MD-20 |
| 21 | `GET /fapi/v1/ticker/bookTicker` | 2/5 | MD-21 |
| 22 | `GET /futures/data/delivery-price` | 0 | MD-22 |
| 23 | `GET /fapi/v1/openInterest` | 1 | MD-23 |
| 24 | `GET /futures/data/openInterestHist` | 0 | MD-24 |
| 25 | `GET /futures/data/topLongShortPositionRatio` | 0 | MD-25 |
| 26 | `GET /futures/data/topLongShortAccountRatio` | 0 | MD-26 |
| 27 | `GET /futures/data/globalLongShortAccountRatio` | 0 | MD-27 |
| 28 | `GET /futures/data/takerlongshortRatio` | 0 | MD-28 |
| 29 | `GET /futures/data/basis` | 0 | MD-29 |
| 30 | `GET /fapi/v1/indexInfo` | 1 | MD-30 |
| 31 | `GET /fapi/v1/assetIndex` | 1/10 | MD-31 |
| 32 | `GET /fapi/v1/constituents` | 2 | MD-32 |
| 33 | `GET /fapi/v1/insuranceBalance` | 1 | MD-33 |
| 34 | `GET /fapi/v1/symbolAdlRisk` | 1 | MD-34 |
| 35 | `GET /fapi/v1/tradingSchedule` | 5 | MD-35 |

`*` = 500/5min/IP shared bucket

### Kline Weight Table (§KL-WEIGHT)

| Limit | Weight |
|---|---|
| 1–99 | 1 |
| 100–499 | 2 |
| 500–1000 | 5 |
| >1000 | 10 |

### Stats Endpoint Rate Limit (§STATS-RL)

All `/futures/data/*` endpoints (MD-24 through MD-29): **1000 req/5min/IP**, weight=0, 30-day retention, default limit=30, max limit=500.

---

## GEN-REST — REST API General Info

```
Base URL:      https://fapi.binance.com (prod) | https://demo-fapi.binance.com (testnet)
Auth header:   X-MBX-APIKEY: <key>
Sign method:   HMAC-SHA256 / RSA PKCS#8 (RSASSA-PKCS1-v1_5+SHA256) / Ed25519
Sign params:   Sort all params alphabetically, concat as key=value&... , HMAC sign, append as &signature=...
               signature is case-insensitive. timestamp required. recvWindow default=5000ms (recommend ≤5000).
Validation:    serverTime - timestamp <= recvWindow  AND  timestamp < serverTime + 1000
Params:        GET → query string. POST/PUT/DELETE → query string or body (application/x-www-form-urlencoded).
               Mix allowed; query string wins on conflict.
Response:      JSON. Data ascending order. All timestamps in ms UTC.
               All numeric monetary values as STRING.

Security types:
  NONE=public, MARKET_DATA=API-Key, USER_STREAM=API-Key, TRADE=signed, USER_DATA=signed

HTTP errors:
  4XX=client error, 403=WAF, 408=backend timeout, 429=rate limit, 418=IP banned (2min→3days scale), 5XX=Binance side

503 variants:
  "Unknown error, please check your request or try again later." → UNKNOWN (may have succeeded). May/may not count toward RL.
  "Service Unavailable." → 100% failure. Retry exponential backoff 200→400→800ms, max 3-5. NOT counted.
  "Request throttled by system-level protection..." (-1008) → 100% failure. Backoff + reduce concurrency. NOT counted.
     -1008 applies to: POST /fapi/v1/order, batchOrders, order/test
     Reduce-only exempt (closePosition=true, or BOTH+reduceOnly, or LONG+SELL, or SHORT+BUY)

Rate limits:
  IP-based (not API-key based).
  Headers: X-MBX-USED-WEIGHT-(intervalNum)(intervalLetter), X-MBX-ORDER-COUNT-...
  Default: REQUEST_WEIGHT 2400/min, ORDERS 1200/min.
  Rejected orders may NOT return ORDER-COUNT headers.

SDK: pip install binance-sdk-derivatives-trading-usds-futures
Error format: {"code": -1121, "msg": "Invalid symbol."}
```

---

## GEN-WS — WebSocket API General Info

```
Endpoint:       wss://ws-fapi.binance.com/ws-fapi/v1 (prod)
                wss://testnet.binancefuture.com/ws-fapi/v1 (testnet)
Connection:     Max 24h lifetime. Ping every 3min. Pong within 10min.
                Ping/pong rate limit: 5/sec.
HS cost:        5 weight per handshake.
Data rules:     INT params as JSON integers. DECIMAL params as JSON strings.
                All timestamps ms UTC. Case-sensitive field names.

Request format (text frame):
  {"id":<any>,"method":"<method>","params":{"apiKey":"...","timestamp":<ms>,"signature":"..."}}
  id echoed back. Method may have version prefix e.g. "v3/order.place".

Response format:
  {"id":<echoed>,"status":200|400|401,"result":{...},"error":{"code":-1102,"msg":"..."},"rateLimits":[...]}

rateLimits visibility: ?returnRateLimits=true|false in WS URL or per-request param.

Session auth (Ed25519 only):
  session.logon     (weight 2) → authenticate key. Params: apiKey,signature,timestamp,recvWindow(opt)
  session.status    (weight 2) → returns apiKey,authorizedSince,connectedSince,returnRateLimits,serverTime
  session.logout    (weight 2) → forget key, connection stays open
  After logon: omit apiKey+signature from subsequent requests.
  Override: include apiKey+signature explicitly per-request to use different key.
  Key revoked mid-session → next request gets 401, code:-2015, id:null.

Ed25519 signing: Sort params alphabetically, join &, sign with Ed25519 private key (PEM), base64 encode.
```

---

## GEN-ENUM — Common Definitions

```
symbolType:         FUTURE
contractType:       PERPETUAL CURRENT_MONTH NEXT_MONTH CURRENT_QUARTER NEXT_QUARTER PERPETUAL_DELIVERING
contractStatus:     PENDING_TRADING TRADING PRE_DELIVERING DELIVERING DELIVERED PRE_SETTLE SETTLING CLOSE
orderStatus:        NEW PARTIALLY_FILLED FILLED CANCELED REJECTED EXPIRED EXPIRED_IN_MATCH
orderType:          LIMIT MARKET STOP STOP_MARKET TAKE_PROFIT TAKE_PROFIT_MARKET TRAILING_STOP_MARKET
side:               BUY SELL
positionSide:       BOTH LONG SHORT
timeInForce:        GTC(1yr) IOC FOK GTX(Post Only) GTD(Good Till Date) RPI(Retail Price Improvement)
workingType:        MARK_PRICE CONTRACT_PRICE
newOrderRespType:   ACK RESULT
selfTradePreventionMode: EXPIRE_TAKER EXPIRE_BOTH EXPIRE_MAKER
priceMatch:         NONE OPPONENT OPPONENT_5 OPPONENT_10 OPPONENT_20 QUEUE QUEUE_5 QUEUE_10 QUEUE_20

klineIntervals:     1s 1m 3m 5m 15m 30m 1h 2h 4h 6h 8h 12h 1d 3d 1w 1M

Filters (from /fapi/v1/exchangeInfo):
  PRICE_FILTER:       minPrice maxPrice tickSize
  LOT_SIZE:           minQty maxQty stepSize
  MARKET_LOT_SIZE:    minQty maxQty stepSize (for MARKET orders)
  MAX_NUM_ORDERS:     limit (max open orders, both normal+algo, typically 200)
  MAX_NUM_ALGO_ORDERS: limit (max algo orders, typically 100)
  MIN_NOTIONAL:       notional (min = price * qty; for MARKET uses markPrice)
  PERCENT_PRICE:      multiplierUp multiplierDown multiplierDecimal
                      BUY:  price ≤ markPrice * multiplierUp
                      SELL: price ≥ markPrice * multiplierDown

rateLimitType:       REQUEST_WEIGHT ORDERS
interval:            MINUTE SECOND
```

---

## MARKET DATA REST ENDPOINTS

### MD-01 — Ping

```
GET /fapi/v1/ping  |  Weight: 1  |  Auth: NONE
Response: {}
```

### MD-02 — Server Time

```
GET /fapi/v1/time  |  Weight: 1  |  Auth: NONE
Response: {"serverTime":<ms>}
```

### MD-03 — Exchange Information

```
GET /fapi/v1/exchangeInfo  |  Weight: 1  |  Auth: NONE
Response: {
  exchangeFilters:[], rateLimits:[...], serverTime:<ms>(ignore),
  timezone:"UTC", assets:[...], symbols:[...]
}
rateLimits[]: {interval:"MINUTE",intervalNum:1,limit:N,rateLimitType:"REQUEST_WEIGHT"|"ORDERS"}
assets[]: {asset:str, marginAvailable:bool, autoAssetExchange:str|null}
symbols[]: {
  symbol:str, pair:str, contractType:str, deliveryDate:long, onboardDate:long,
  status:str, maintMarginPercent:str(ignore), requiredMarginPercent:str(ignore),
  baseAsset:str, quoteAsset:str, marginAsset:str,
  pricePrecision:int(→use tickSize), quantityPrecision:int(→use stepSize),
  baseAssetPrecision:int, quotePrecision:int,
  underlyingType:str, underlyingSubType:[str], settlePlan:int,
  triggerProtect:str, filters:[...], orderTypes:[...], timeInForce:[...],
  liquidationFee:str, marketTakeBound:str
}
```

### MD-04 — Delist Schedule

```
NOT a standalone endpoint. Use MD-03 exchangeInfo → symbols[n].deliveryDate.
After delist announcement, deliveryDate is updated to delisting time.
```

### MD-05 — Order Book

```
GET /fapi/v1/depth  |  Weight: 2(5|10|20|50) 5(100) 10(500) 20(1000)  |  Auth: NONE
Params: symbol(STRING,req), limit(INT,opt,default=500,valid=[5,10,20,50,100,500,1000])
Response: {lastUpdateId:int, E:long, T:long, bids:[[price:str,qty:str],...], asks:[[price:str,qty:str],...]}
// RPI orders excluded. bids sorted desc, asks sorted asc.
```

### MD-06 — RPI Order Book

```
GET /fapi/v1/rpiDepth  |  Weight: 20  |  Auth: NONE
Params: symbol(STRING,req), limit(INT,opt,default=1000,valid=[1000])
Response: same structure as MD-05.
// Includes RPI orders aggregated. Crossed price levels hidden.
```

### MD-07 — Recent Trades

```
GET /fapi/v1/trades  |  Weight: 5  |  Auth: NONE
Params: symbol(STRING,req), limit(INT,opt,default=500,max=1000)
Response: [{id:int, price:str, qty:str, quoteQty:str, time:long, isBuyerMaker:bool, isRPITrade:bool}]
// Only market fills. No insurance/ADL trades.
```

### MD-08 — Old Trades Lookup

```
GET /fapi/v1/historicalTrades  |  Weight: 20  |  Auth: MARKET_DATA
Params: symbol(STRING,req), limit(INT,opt,default=100,max=500), fromId(LONG,opt)
Response: same fields as MD-07.
// Data within last 1 month only.
```

### MD-09 — Compressed Aggregate Trades

```
GET /fapi/v1/aggTrades  |  Weight: 20  |  Auth: NONE
Params: symbol(STRING,req), fromId(LONG,opt), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1000)
Rules: max lookback 24h. startTime↔endTime gap ≤ 1h. Don't mix fromId+startTime/endTime.
Response: [{a:int(aggId), p:str(price), q:str(qty), f:int(firstId), l:int(lastId), T:long(ms), m:bool(buyerMaker)}]
// Trades at same price+side within 100ms are aggregated. RPI included without tag.
```

### MD-10 — Kline/Candlestick

```
GET /fapi/v1/klines  |  Weight: see §KL-WEIGHT  |  Auth: NONE
Params: symbol(STRING,req), interval(ENUM,req), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1500)
Response: [[openTime:long, open:str, high:str, low:str, close:str, volume:str,
           closeTime:long, quoteVol:str, numTrades:int, takerBuyBase:str, takerBuyQuote:str, ignore:str]]
// Index: 0=openTime 1=open 2=high 3=low 4=close 5=vol 6=closeTime 7=quoteVol 8=trades 9=takerBase 10=takerQuote 11=ignore
```

### MD-11 — Continuous Contract Kline

```
GET /fapi/v1/continuousKlines  |  Weight: see §KL-WEIGHT  |  Auth: NONE
Params: pair(STRING,req), contractType(ENUM,req:PERPETUAL|CURRENT_QUARTER|NEXT_QUARTER|TRADIFI_PERPETUAL),
        interval(ENUM,req), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1500)
Response: same 12-element array format as MD-10.
```

### MD-12 — Index Price Kline

```
GET /fapi/v1/indexPriceKlines  |  Weight: see §KL-WEIGHT  |  Auth: NONE
Params: pair(STRING,req), interval(ENUM,req), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1500)
Response: same 12-element array. Indices 0–4 + 6 = meaningful; indices 5,7,8,9,10,11 = ignore.
// Fields: openTime, open, high, low, close, (ignore), closeTime, (5× ignore)
```

### MD-13 — Mark Price Kline

```
GET /fapi/v1/markPriceKlines  |  Weight: see §KL-WEIGHT  |  Auth: NONE
Params: symbol(STRING,req), interval(ENUM,req), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1500)
Response: same 12-element array. Indices 0–4 + 6 = meaningful; indices 5,7,8,9,10,11 = ignore.
```

### MD-14 — Premium Index Kline

```
GET /fapi/v1/premiumIndexKlines  |  Weight: see §KL-WEIGHT  |  Auth: NONE
Params: symbol(STRING,req), interval(ENUM,req), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=500,max=1500)
Response: same 12-element array. Indices 0–4 + 6 = meaningful; indices 5,7,8,9,10,11 = ignore.
// Premium index = mark price - index price.
```

### MD-15 — Mark Price

```
GET /fapi/v1/premiumIndex  |  Weight: 1(symbol)/10(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response (single): {symbol:str, markPrice:str, indexPrice:str, estimatedSettlePrice:str,
                    lastFundingRate:str, interestRate:str, nextFundingTime:long, time:long}
Response (all): array of above objects.
// estimatedSettlePrice useful only last hour before settlement.
```

### MD-16 — Funding Rate History

```
GET /fapi/v1/fundingRate  |  Weight: 0  |  Rate limit: 500/5min/IP (shared with MD-17)  |  Auth: NONE
Params: symbol(STRING,opt), startTime(LONG,opt), endTime(LONG,opt), limit(INT,opt,default=100,max=1000)
Default (no startTime/endTime): most recent 200 records. Ascending order.
Response: [{symbol:str, fundingRate:str, fundingTime:long, markPrice:str}]
```

### MD-17 — Funding Info

```
GET /fapi/v1/fundingInfo  |  Weight: 0  |  Rate limit: 500/5min/IP (shared with MD-16)  |  Auth: NONE
Params: none.
Response: [{symbol:str, adjustedFundingRateCap:str, adjustedFundingRateFloor:str,
           fundingIntervalHours:int, disclaimer:bool(ignore)}]
// Only symbols with cap/floor/interval adjustments.
```

### MD-18 — 24hr Ticker

```
GET /fapi/v1/ticker/24hr  |  Weight: 1(symbol)/40(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response: {symbol:str, priceChange:str, priceChangePercent:str, weightedAvgPrice:str,
          lastPrice:str, lastQty:str, openPrice:str, highPrice:str, lowPrice:str,
          volume:str, quoteVolume:str, openTime:long, closeTime:long,
          firstId:int, lastId:int, count:int}
// Rolling 24h window. Careful: weight 40 without symbol!
```

### MD-19 — Symbol Price Ticker (Deprecated)

```
GET /fapi/v1/ticker/price  |  Weight: 1(symbol)/2(no symbol)  |  Auth: NONE  |  DEPRECATED
Params: symbol(STRING,opt)
Response: {symbol:str, price:str, time:long}
```

### MD-20 — Symbol Price Ticker V2

```
GET /fapi/v2/ticker/price  |  Weight: 1(symbol)/2(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response: {symbol:str, price:str, time:long}
// Note: X-MBX-USED-WEIGHT-1M header inaccurate from this endpoint, ignore.
```

### MD-21 — Symbol Order Book Ticker

```
GET /fapi/v1/ticker/bookTicker  |  Weight: 2(symbol)/5(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response: {symbol:str, bidPrice:str, bidQty:str, askPrice:str, askQty:str, time:long}
// RPI excluded. X-MBX-USED-WEIGHT-1M inaccurate.
```

### MD-22 — Delivery Price

```
GET /futures/data/delivery-price  |  Weight: 0  |  Auth: NONE
Params: pair(STRING,req)
Response: [{deliveryTime:long, deliveryPrice:str}]
```

### MD-23 — Open Interest

```
GET /fapi/v1/openInterest  |  Weight: 1  |  Auth: NONE
Params: symbol(STRING,req)
Response: {openInterest:str, symbol:str, time:long}
```

### MD-24 — Open Interest Statistics

```
GET /futures/data/openInterestHist  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: symbol(STRING,req), period(ENUM,req:"5m"|"15m"|"30m"|"1h"|"2h"|"4h"|"6h"|"12h"|"1d"),
        limit(LONG,opt,default=30,max=500), startTime(LONG,opt), endTime(LONG,opt)
Response: [{symbol:str, sumOpenInterest:str, sumOpenInterestValue:str,
           CMCCirculatingSupply:str, timestamp:str}]
```

### MD-25 — Top Trader Long/Short Position Ratio

```
GET /futures/data/topLongShortPositionRatio  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: symbol(STRING,req), period(ENUM,req), limit(LONG,opt), startTime(LONG,opt), endTime(LONG,opt)
Response: [{symbol:str, longShortRatio:str, longAccount:str, shortAccount:str, timestamp:str}]
// Top 20% users by margin balance. Long% = longPositions/totalPositions.
```

### MD-26 — Top Trader Long/Short Account Ratio

```
GET /futures/data/topLongShortAccountRatio  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: symbol(STRING,req), period(ENUM,req), limit(LONG,opt), startTime(LONG,opt), endTime(LONG,opt)
Response: [{symbol:str, longShortRatio:str, longAccount:str, shortAccount:str, timestamp:str}]
// Top 20% by margin balance, each account counted once. Long% = netLongAccounts/totalAccountsWithPositions.
```

### MD-27 — Global Long/Short Account Ratio

```
GET /futures/data/globalLongShortAccountRatio  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: symbol(STRING,req), period(ENUM,req), limit(LONG,opt), startTime(LONG,opt), endTime(LONG,opt)
Response: [{symbol:str, longShortRatio:str, longAccount:str, shortAccount:str, timestamp:str}]
// All traders (not just top). Same field structure as MD-25/MD-26.
```

### MD-28 — Taker Buy/Sell Volume

```
GET /futures/data/takerlongshortRatio  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: symbol(STRING,req), period(ENUM,req), limit(LONG,opt), startTime(LONG,opt), endTime(LONG,opt)
Response: [{buySellRatio:str, buyVol:str, sellVol:str, timestamp:str}]
```

### MD-29 — Basis

```
GET /futures/data/basis  |  Weight: 0  |  RL: see §STATS-RL  |  Auth: NONE
Params: pair(STRING,req), contractType(ENUM,req:CURRENT_QUARTER|NEXT_QUARTER|PERPETUAL),
        period(ENUM,req), limit(LONG,opt), startTime(LONG,opt), endTime(LONG,opt)
Response: [{indexPrice:str, contractType:str, basisRate:str, futuresPrice:str,
           annualizedBasisRate:str, basis:str, pair:str, timestamp:long}]
// basis = futuresPrice - indexPrice. basisRate = basis / indexPrice.
```

### MD-30 — Composite Index Info

```
GET /fapi/v1/indexInfo  |  Weight: 1  |  Auth: NONE
Params: symbol(STRING,opt)  // only for composite index symbols (e.g. DEFIUSDT)
Response: [{symbol:str, time:long, component:str,
           baseAssetList:[{baseAsset:str, quoteAsset:str, weightInQuantity:str, weightInPercentage:str}]}]
```

### MD-31 — Multi-Assets Mode Asset Index

```
GET /fapi/v1/assetIndex  |  Weight: 1(symbol)/10(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response: {symbol:str, time:long, index:str,
          bidBuffer:str, askBuffer:str, bidRate:str, askRate:str,
          autoExchangeBidBuffer:str, autoExchangeAskBuffer:str,
          autoExchangeBidRate:str, autoExchangeAskRate:str}
// bidRate = index * (1 - bidBuffer). askRate = index * (1 + askBuffer).
// autoExchange* = lower buffer for auto-exchange liquidation.
```

### MD-32 — Index Constituents

```
GET /fapi/v1/constituents  |  Weight: 2  |  Auth: NONE
Params: symbol(STRING,req)
Response: {symbol:str, time:long,
          constituents:[{exchange:str, symbol:str, price:str, weight:str}]}
// TradFi perp constituents: price = "-1" (hidden).
```

### MD-33 — Insurance Fund Balance

```
GET /fapi/v1/insuranceBalance  |  Weight: 1  |  Auth: NONE
Params: symbol(STRING,opt)
Response (with symbol): {symbols:[str], assets:[{asset:str, marginBalance:str, updateTime:long}]}
Response (no symbol): array of above objects.
```

### MD-34 — ADL Risk Rating

```
GET /fapi/v1/symbolAdlRisk  |  Weight: 1  |  Auth: NONE
Params: symbol(STRING,opt)
Response: [{symbol:str, adlRisk:"low"|"medium"|"high", updateTime:long}]
// Updated every 30 min. Factors: insurance fund, position concentration, depth,
// volatility, avg leverage, unrealized PnL, margin utilization.
```

### MD-35 — Trading Schedule

```
GET /fapi/v1/tradingSchedule  |  Weight: 5  |  Auth: NONE
Params: none.
Response: {updateTime:long,
          marketSchedules:{
            EQUITY:{sessions:[{startTime:long,endTime:long,type:str}]},
            COMMODITY:{sessions:[{startTime:long,endTime:long,type:str}]}
          }}
Equity types: PRE_MARKET REGULAR AFTER_MARKET OVERNIGHT NO_TRADING
Commodity types: REGULAR NO_TRADING
// Covers 1 week from day before query. For TradFi Perps underlying assets.
```

---

## DEPTH_WEIGHT_TABLE

| Limit | Weight |
|---|---|
| 5, 10, 20, 50 | 2 |
| 100 | 5 |
| 500 | 10 |
| 1000 | 20 |

## TICKER_WEIGHT_TABLE

| Endpoint | With symbol | Without symbol |
|---|---|---|
| MD-18 (24hr) | 1 | 40 |
| MD-19 (price v1) | 1 | 2 |
| MD-20 (price v2) | 1 | 2 |
| MD-21 (bookTicker) | 2 | 5 |

## STATS_ENDPOINTS_SHARED_SCHEMA

```
All /futures/data/* endpoints (MD-24 through MD-29):
  IP rate limit: 1000 req/5min
  Weight: 0
  Data retention: 30 days
  Default limit: 30, max: 500
  period param: "5m"|"15m"|"30m"|"1h"|"2h"|"4h"|"6h"|"12h"|"1d"
  No startTime/endTime → most recent data returned
```
