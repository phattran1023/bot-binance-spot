# Binance USDⓈ-M Futures — WebSocket API Methods (AI Ref)
> Source: https://developers.binance.com/docs/derivatives/usds-margined-futures/{market-data, trade}/websocket-api
> Retrieved: 2026-05-23
> Protocol: uses `wss://ws-fapi.binance.com/ws-fapi/v1` (see GEN-WS in binance_market_data_rest.md)

---

## INDEX

| # | Method | Category | Weight | Auth | § |
|---|---|---|---|---|---|
| 1 | `depth` | Market Data | 2–20 | NONE | MD-WS-01 |
| 2 | `ticker.price` | Market Data | 1/2 | NONE | MD-WS-02 |
| 3 | `ticker.book` | Market Data | 2/5 | NONE | MD-WS-03 |
| 4 | `order.place` | Trade | 0 | TRADE | TR-WS-01 |
| 5 | `order.modify` | Trade | 1* | TRADE | TR-WS-02 |
| 6 | `order.cancel` | Trade | 1 | TRADE | TR-WS-03 |
| 7 | `order.status` | Trade | 1 | USER_DATA | TR-WS-04 |
| 8 | `v2/account.position` | Trade | 5 | USER_DATA | TR-WS-05 |
| 9 | `account.position` | Trade | 5 | USER_DATA | TR-WS-06 |
| 10 | `algoOrder.place` | Trade | 0 | TRADE | TR-WS-07 |
| 11 | `algoOrder.cancel` | Trade | 1 | TRADE | TR-WS-08 |

`*` = order.modify: weight 0 IP, 1 on 10s order count, 1 on 1min order count.

---

## SHARED_ORDER_RESULT

All trade WS methods that return order objects share this schema (fields present vary by method):

```
{orderId:long, symbol:str, status:str, clientOrderId:str,
 price:str, avgPrice:str, origQty:str, executedQty:str,
 cumQty:str, cumQuote:str, timeInForce:str, type:str,
 reduceOnly:bool, closePosition:bool, side:"BUY"|"SELL",
 positionSide:"BOTH"|"LONG"|"SHORT",
 stopPrice:str, workingType:"CONTRACT_PRICE"|"MARK_PRICE",
 priceProtect:bool, origType:str, priceMatch:str,
 selfTradePreventionMode:str, goodTillDate:long, updateTime:long}
// Additional fields per method below.
```

## SHARED_POSITION_RESULT

```
{symbol:str, positionSide:str, positionAmt:str,
 entryPrice:str, breakEvenPrice:str, markPrice:str,
 unRealizedProfit:str, liquidationPrice:str,
 isolatedMargin:str, notional:str, marginAsset:str,
 isolatedWallet:str, initialMargin:str, maintMargin:str,
 positionInitialMargin:str, openOrderInitialMargin:str,
 adl:int, bidNotional:str, askNotional:str, updateTime:long}
```

---

## MARKET DATA WS METHODS

### MD-WS-01 — depth

```
Method: depth  |  Weight: 2(5|10|20|50) 5(100) 10(500) 20(1000)  |  Auth: NONE
Params: symbol(STRING,req), limit(INT,opt,default=500,valid=[5,10,20,50,100,500,1000])
Response: {lastUpdateId:int, E:long, T:long, bids:[[px:str,qty:str]], asks:[[px:str,qty:str]]}
// RPI excluded. For continuous monitoring use WS Market Streams <symbol>@depth<levels>.
```

### MD-WS-02 — ticker.price

```
Method: ticker.price  |  Weight: 1(symbol)/2(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response (single): {symbol:str, price:str, time:long}
Response (all):     array of above objects
```

### MD-WS-03 — ticker.book

```
Method: ticker.book  |  Weight: 2(symbol)/5(no symbol)  |  Auth: NONE
Params: symbol(STRING,opt)
Response (single): {lastUpdateId:int, symbol:str, bidPrice:str, bidQty:str, askPrice:str, askQty:str, time:long}
Response (all):     array of above objects
// RPI excluded. X-MBX-USED-WEIGHT-1M inaccurate from this endpoint.
```

---

## TRADE WS METHODS

### TR-WS-01 — order.place (New Order)

```
Method: order.place  |  Weight: 0  |  Auth: TRADE
```

**Params:**

| Name | Type | Req | Notes |
|---|---|---|---|
| symbol | STRING | Y | |
| side | ENUM | Y | BUY/SELL |
| type | ENUM | Y | LIMIT/MARKET/STOP/STOP_MARKET/TAKE_PROFIT/TAKE_PROFIT_MARKET/TRAILING_STOP_MARKET |
| quantity | DECIMAL | N | Cannot with closePosition=true |
| price | DECIMAL | N | Required for LIMIT |
| timeInForce | ENUM | N | GTC/IOC/FOK/GTX/GTD |
| positionSide | ENUM | N | Default BOTH(One-way); LONG/SHORT(Hedge) |
| reduceOnly | STRING | N | "true"/"false", no in Hedge Mode |
| newClientOrderId | STRING | N | Regex: `^[\.A-Z\:/a-z0-9_-]{1,36}$` |
| stopPrice | DECIMAL | N | For STOP/TAKE_PROFIT |
| closePosition | STRING | N | "true"/"false" with STOP_MARKET/TAKE_PROFIT_MARKET |
| activationPrice | DECIMAL | N | For TRAILING_STOP_MARKET |
| callbackRate | DECIMAL | N | For TRAILING_STOP_MARKET, min 0.1 max 10 |
| workingType | ENUM | N | MARK_PRICE/CONTRACT_PRICE |
| priceProtect | STRING | N | "true"/"false" |
| newOrderRespType | ENUM | N | ACK/RESULT |
| priceMatch | ENUM | N | OPPONENT/OPPONENT_5/10/20/QUEUE/QUEUE_5/10/20; not with price |
| selfTradePreventionMode | ENUM | N | EXPIRE_TAKER/EXPIRE_MAKER/EXPIRE_BOTH |
| goodTillDate | LONG | N | Required with timeInForce=GTD |
| recvWindow | LONG | N | |
| timestamp | LONG | Y | |

**Required by order type:**
```
LIMIT:                  timeInForce + quantity + (price or priceMatch)
MARKET:                 quantity
STOP/TAKE_PROFIT:        quantity + stopPrice + (price or priceMatch)
STOP_MARKET/TAKE_PROFIT_MARKET: stopPrice
TRAILING_STOP_MARKET:    callbackRate
```

**Response:** SHARED_ORDER_RESULT + `activatePrice:str, priceRate:str` (TRAILING_STOP_MARKET only).

---

### TR-WS-02 — order.modify

```
Method: order.modify  |  Weight: 0(IP) 1(10s-orders) 1(1m-orders)  |  Auth: TRADE
```

**Params:**

| Name | Type | Req | Notes |
|---|---|---|---|
| symbol | STRING | Y | |
| side | ENUM | Y | BUY/SELL |
| quantity | DECIMAL | Y | Cannot with closePosition=true |
| price | DECIMAL | Y | Both qty and price must be sent (unlike COIN-M) |
| orderId | LONG | N | One of orderId/origClientOrderId required; orderId prevails |
| origClientOrderId | STRING | N | |
| priceMatch | ENUM | N | OPPONENT/OPPONENT_5/10/20/QUEUE/QUEUE_5/10/20; not with price |
| recvWindow | LONG | N | |
| timestamp | LONG | Y | |

**Constraints:**
- Only LIMIT order modification supported.
- Max 10000 modifications per order.
- qty <= executedQty → order cancelled.
- GTX with new price causing immediate execution → cancelled.
- PRICE_FILTER / PERCENT_PRICE / LOT_SIZE violation → rejected, order unchanged.

**Response:** SHARED_ORDER_RESULT (full updated order).

---

### TR-WS-03 — order.cancel

```
Method: order.cancel  |  Weight: 1  |  Auth: TRADE
```

**Params:**

| Name | Type | Req |
|---|---|---|
| symbol | STRING | Y |
| orderId | LONG | N (one required) |
| origClientOrderId | STRING | N (one required) |
| recvWindow | LONG | N |
| timestamp | LONG | Y |

**Response:** SHARED_ORDER_RESULT (full cancelled order with status="CANCELED"). + `activatePrice:str, priceRate:str` for TRAILING_STOP_MARKET.

---

### TR-WS-04 — order.status (Query Order)

```
Method: order.status  |  Weight: 1  |  Auth: USER_DATA
```

**Params:**

| Name | Type | Req |
|---|---|---|
| symbol | STRING | Y |
| orderId | LONG | N (one required) |
| origClientOrderId | STRING | N (one required) |
| recvWindow | LONG | N |
| timestamp | LONG | Y |

**Not found when:**
- Status CANCELED/EXPIRED + no fills + created > 3 days ago
- Created > 90 days ago

**Response:** SHARED_ORDER_RESULT + `time:long(order_time), activatePrice:str, priceRate:str`.

---

### TR-WS-05 — v2/account.position (Position Info V2)

```
Method: v2/account.position  |  Weight: 5  |  Auth: USER_DATA
Params: symbol(STRING,opt), recvWindow(LONG,opt), timestamp(LONG,req)
Response: [SHARED_POSITION_RESULT]
// Only symbols with position or open orders returned.
// One-way: single entry per symbol, positionSide=BOTH.
// Hedge: two entries per symbol (LONG + SHORT).
// Use with ACCOUNT_UPDATE user data stream for real-time accuracy.
```

### TR-WS-06 — account.position (Position Info v1)

```
Method: account.position  |  Weight: 5  |  Auth: USER_DATA
Params: symbol(STRING,opt), recvWindow(LONG,opt), timestamp(LONG,req)
```

**Response (v1 vs v2 diff):** V1 adds these fields not in V2:
```
{marginType:"isolated"|"cross", isAutoAddMargin:"true"|"false",
 leverage:str, maxNotionalValue:str}
```
V1 does NOT include: `adl, bidNotional, askNotional, positionInitialMargin, openOrderInitialMargin`.

**One-way:** single entry with `positionSide: "BOTH"`. **Hedge:** two entries (LONG + SHORT).

---

### TR-WS-07 — algoOrder.place (New Algo Order)

```
Method: algoOrder.place  |  Weight: 0  |  Auth: TRADE
```

**Params:**

| Name | Type | Req | Notes |
|---|---|---|---|
| algoType | ENUM | Y | Only `CONDITIONAL` supported |
| symbol | STRING | Y | |
| side | ENUM | Y | BUY/SELL |
| type | ENUM | Y | STOP_MARKET/TAKE_PROFIT_MARKET/STOP/TAKE_PROFIT/TRAILING_STOP_MARKET |
| quantity | DECIMAL | N | Not with closePosition=true |
| price | DECIMAL | N | Limit price |
| triggerPrice | DECIMAL | N | Trigger price for conditional order |
| timeInForce | ENUM | N | GTC(default)/IOC/FOK/GTD |
| positionSide | ENUM | N | Default BOTH; must send in Hedge Mode |
| workingType | ENUM | N | MARK_PRICE/CONTRACT_PRICE; default CONTRACT_PRICE |
| priceMatch | ENUM | N | OPPONENT/OPPONENT_5/10/20/QUEUE/QUEUE_5/10/20; not with price |
| closePosition | STRING | N | "true"/"false" with STOP_MARKET/TAKE_PROFIT_MARKET |
| priceProtect | STRING | N | "true"/"false"; limits mark↔contract gap at trigger |
| reduceOnly | STRING | N | "true"/"false"; no in Hedge Mode; no with closePosition |
| activatePrice | DECIMAL | N | For TRAILING_STOP_MARKET; defaults to latest price |
| callbackRate | DECIMAL | N | For TRAILING_STOP_MARKET; min 0.1, max 10 (1=1%) |
| clientAlgoId | STRING | N | Auto-generated if not sent; regex: `^[\.A-Z\:/a-z0-9_-]{1,36}$` |
| newOrderRespType | ENUM | N | ACK(default)/RESULT |
| selfTradePreventionMode | ENUM | N | EXPIRE_TAKER/EXPIRE_MAKER/EXPIRE_BOTH |
| goodTillDate | LONG | N | Required with GTD; >now+600s; <253402300799000 |
| recvWindow | LONG | N | |
| timestamp | LONG | Y | |

**Trigger rules:**
```
STOP/STOP_MARKET:        BUY: latest >= triggerPrice  SELL: latest <= triggerPrice
TAKE_PROFIT/*_MARKET:    BUY: latest <= triggerPrice  SELL: latest >= triggerPrice
TRAILING_STOP_MARKET:    BUY: lowest >= activatePrice AND latest >= lowest*(1+callbackRate)
                         SELL: highest >= activatePrice AND latest <= highest*(1-callbackRate)
Error -2021: "Order would immediately trigger." →
  BUY: activatePrice must be < latest price. SELL: activatePrice must be > latest price.
```

**Response:** `{algoId:long, clientAlgoId:str, algoType:"CONDITIONAL", orderType:str, symbol:str, side:str, positionSide:str, timeInForce:str, quantity:str, algoStatus:str, triggerPrice:str, price:str, icebergQuantity:null, selfTradePreventionMode:str, workingType:str, priceMatch:str, closePosition:bool, priceProtect:bool, reduceOnly:bool, createTime:long, updateTime:long, triggerTime:long, goodTillDate:long}`

---

### TR-WS-08 — algoOrder.cancel

```
Method: algoOrder.cancel  |  Weight: 1  |  Auth: TRADE
```

**Params:**

| Name | Type | Req |
|---|---|---|
| algoId | LONG | N (one required) |
| clientAlgoId | STRING | N (one required) |
| recvWindow | LONG | N |
| timestamp | LONG | Y |

**Response:** `{algoId:long, clientAlgoId:str, code:"200", msg:"success"}`

---

## ORDER_STATUS_ENUM

```
NEW PARTIALLY_FILLED FILLED CANCELED REJECTED EXPIRED EXPIRED_IN_MATCH
```

## ALGO_STATUS_ENUM (from response examples)

```
NEW — algo order placed but not yet triggered
```
