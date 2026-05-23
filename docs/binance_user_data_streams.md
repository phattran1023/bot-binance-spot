# Binance USDⓈ-M Futures — User Data Streams (AI Ref)
> Source: https://developers.binance.com/docs/derivatives/usds-margined-futures/user-data-streams
> Retrieved: 2026-05-23

---

## INDEX

| Topic | § |
|---|---|
| ListenKey lifecycle (REST + WS API) | LIFECYCLE |
| WebSocket connection URL | CONNECT |
| Event: ACCOUNT_UPDATE (balance + position) | EV-01 |
| Event: ORDER_TRADE_UPDATE (order lifecycle) | EV-02 |
| Event: TRADE_LITE (fills only, low latency) | EV-03 |
| Event: MARGIN_CALL | EV-04 |
| Event: ACCOUNT_CONFIG_UPDATE | EV-05 |
| Event: ALGO_UPDATE | EV-06 |
| Event: CONDITIONAL_ORDER_TRIGGER_REJECT | EV-07 |
| Event: STRATEGY_UPDATE | EV-08 |
| Event: GRID_UPDATE (deprecated) | EV-09 |
| Event: listenKeyExpired | EV-10 |
| Message ordering rules | ORDERING |
| Liquidation/ADL order prefixes | LIQ_PREFIX |
| Expiry reason codes | EXPIRY_ENUM |
| ACCOUNT_UPDATE reason codes | AU_REASON |

---

## CONNECT

```
REST base:  https://fapi.binance.com
WS base:    wss://fstream.binance.com/private
WS URL:     wss://fstream.binance.com/private/ws/<listenKey>
            (or /stream?streams=<listenKey> for combined)
Lifetime:   24h (WS connection) / 60min (listenKey, renewable)
```

---

## LIFECYCLE

### REST API

| Op | Method | Path | Weight | Params | Response |
|---|---|---|---|---|---|
| Create/Renew | POST | `/fapi/v1/listenKey` | 1 | none | `{"listenKey":"..."}` |
| Keepalive | PUT | `/fapi/v1/listenKey` | 1 | none | `{"listenKey":"..."}` |
| Close | DELETE | `/fapi/v1/listenKey` | 1 | none | `{}` |

```
POST: creates new listenKey. If one already active → returns existing + extends 60min.
PUT:  extends validity by 60min. Error -1125 "listenKey does not exist" → use POST.
DELETE: invalidates listenKey immediately, stream closes.
```

### WebSocket API (over ws-fapi)

| Op | Method | Weight | Params | Response |
|---|---|---|---|---|
| Start | `userDataStream.start` | 1 | `apiKey`(req) | `result.listenKey` |
| Ping | `userDataStream.ping` | 1 | `apiKey`(req) | `result.listenKey` |
| Stop | `userDataStream.stop` | 1 | `apiKey`(req) | `result:{}` |

Key diff from REST: **no signature needed** — just pass raw `apiKey` in params.
ListenKey is implicit (tied to the WS connection) for ping/stop.

---

## ORDERING

Messages on a **single WS connection**:
- Same event type (e.g. ACCOUNT_UPDATE) → strictly ordered by both `T` and `E`
- Different event types → use `E` (event time) for cross-type ordering
- `T` = transaction time from Matching Engine
- `E` = event time when message generated
- **Recommendation:** prioritize WS user data stream over REST for orders/positions (REST may lag in volatile markets)

---

## LIQ_PREFIX

Special `clientOrderId` prefixes in ORDER_TRADE_UPDATE and TRADE_LITE:

| Prefix | Meaning |
|---|---|
| `autoclose-` | Liquidation (insufficient margin) |
| `adl_autoclose` | Auto-Deleveraging (sufficient margin) |
| `settlement_autoclose-` | Settlement for delisting/delivery |

---

## EV-01 — ACCOUNT_UPDATE

```
Event: ACCOUNT_UPDATE  |  Path: /private
Fires on: balance change, position change, margin type change.
NOT fired for: unfilled orders, cancelled orders.
Cross funding fee: only B[] sent (funding asset only).
Isolated funding fee: both B[] + P[] sent.
```

```json
{"e":"ACCOUNT_UPDATE","E":<ms>,"T":<ms>,
 "a":{"m":"<reason>",
      "B":[{"a":"<asset>","wb":"<wallet_bal>","cw":"<cross_wallet>","bc":"<balance_change_excl_PnL>"}],
      "P":[{"s":"<symbol>","pa":"<pos_amt>","ep":"<entry_px>","bep":"<breakeven_px>",
            "cr":"<cum_realized_pre_fee>","up":"<unrealized_PnL>",
            "mt":"isolated|cross","iw":"<isolated_wallet>","ps":"BOTH|LONG|SHORT"}]}}
// P[] only includes changed positions. pa > 0 = LONG, pa < 0 = SHORT.
```

### AU_REASON — `m` field values

```
DEPOSIT WITHDRAW ORDER FUNDING_FEE WITHDRAW_REJECT ADJUSTMENT INSURANCE_CLEAR
ADMIN_DEPOSIT ADMIN_WITHDRAW MARGIN_TRANSFER MARGIN_TYPE_CHANGE ASSET_TRANSFER
OPTIONS_PREMIUM_FEE OPTIONS_SETTLE_PROFIT AUTO_EXCHANGE
COIN_SWAP_DEPOSIT COIN_SWAP_WITHDRAW
```

---

## EV-02 — ORDER_TRADE_UPDATE

```
Event: ORDER_TRADE_UPDATE  |  Path: /private
Fires on: new order created OR order status changed.
```

```json
{"e":"ORDER_TRADE_UPDATE","E":<ms>,"T":<ms>,
 "o":{"s":"<symbol>","c":"<clientOrderId>","S":"BUY|SELL",
      "o":"LIMIT|MARKET|STOP|STOP_MARKET|TAKE_PROFIT|TAKE_PROFIT_MARKET|TRAILING_STOP_MARKET|LIQUIDATION",
      "f":"GTC|IOC|FOK|GTX","q":"<origQty>","p":"<origPrice>","ap":"<avgPrice>",
      "sp":"<stopPrice>","x":"<execType>","X":"<orderStatus>",
      "i":<orderId>,"l":"<lastFilledQty>","z":"<cumFilledQty>","L":"<lastFilledPx>",
      "N":"<commissionAsset>","n":"<commission>","T":<tradeTime>,"t":<tradeId>,
      "b":"<bidsNotional>","a":"<asksNotional>","m":<isMaker>,"R":<isReduceOnly>,
      "wt":"CONTRACT_PRICE|MARK_PRICE","ot":"<origOrderType>","ps":"LONG|SHORT|BOTH",
      "cp":<closeAll>,"AP":"<activationPx>","cr":"<callbackRate>",
      "pP":<priceProtect>,"si":0,"ss":0,"rp":"<realizedPnL>",
      "V":"<stpMode>","pm":"<priceMatch>","gtd":<goodTillDate>,"er":"<expiryReason>"}}
// sp ignore for TRAILING_STOP_MARKET. AP/cr only for TRAILING_STOP_MARKET.
// si,ss = ignore. gtd=0 unless GTD order.
```

### Execution Type `x`

```
NEW CANCELED CALCULATED EXPIRED TRADE AMENDMENT
// CALCULATED = Liquidation Execution
```

### Order Status `X`

```
NEW PARTIALLY_FILLED FILLED CANCELED EXPIRED EXPIRED_IN_MATCH
```

---

## EV-03 — TRADE_LITE

```
Event: TRADE_LITE  |  Path: /private
Fires on: TRADE execution only (fills). Lower latency than ORDER_TRADE_UPDATE.
NOT fired for: NEW, CANCELED, EXPIRED, AMENDMENT.
```

```json
{"e":"TRADE_LITE","E":<ms>,"T":<ms>,
 "s":"<symbol>","q":"<origQty>","p":"<origPrice>",
 "m":<isMaker>,"c":"<clientOrderId>","S":"BUY|SELL",
 "L":"<lastFilledPx>","l":"<lastFilledQty>","t":<tradeId>,"i":<orderId>}
// Same LIQ_PREFIX rules apply to c field.
```

---

## EV-04 — MARGIN_CALL

```
Event: MARGIN_CALL  |  Path: /private
Fires on: position risk ratio too high.
WARNING: not for investment strategies. In volatile markets, liquidation may
         occur simultaneously with this push.
```

```json
{"e":"MARGIN_CALL","E":<ms>,
 "cw":"<crossWalletBal>",
 "p":[{"s":"<symbol>","ps":"LONG|SHORT","pa":"<posAmt>","mt":"CROSSED|ISOLATED",
       "iw":"<isolatedWallet>","mp":"<markPx>","up":"<unrealizedPnL>","mm":"<maintMargin>"}]}
// cw only pushed with crossed position margin call.
```

---

## EV-05 — ACCOUNT_CONFIG_UPDATE

```
Event: ACCOUNT_CONFIG_UPDATE  |  Path: /private
Fires on: leverage change OR multi-assets margin mode change.
```

**Leverage change:**
```json
{"e":"ACCOUNT_CONFIG_UPDATE","E":<ms>,"T":<ms>,
 "ac":{"s":"<symbol>","l":<leverage_int>}}
```

**Multi-Assets mode change:**
```json
{"e":"ACCOUNT_CONFIG_UPDATE","E":<ms>,"T":<ms>,
 "ai":{"j":<bool>}}
// ac and ai are mutually exclusive per event.
```

---

## EV-06 — ALGO_UPDATE

```
Event: ALGO_UPDATE  |  Path: /private
Fires on: new algo order created OR algo order status changed.
```

```json
{"e":"ALGO_UPDATE","E":<ms>,"T":<ms>,
 "o":{"caid":"<clientAlgoId>","aid":<algoId>,"at":"CONDITIONAL",
      "o":"STOP|STOP_MARKET|TAKE_PROFIT|TAKE_PROFIT_MARKET|TRAILING_STOP_MARKET",
      "s":"<symbol>","S":"BUY|SELL","ps":"BOTH|LONG|SHORT",
      "f":"GTC|IOC|FOK|GTD","q":"<qty>",
      "X":"NEW|CANCELED|TRIGGERING|TRIGGERED|FINISHED|REJECTED|EXPIRED",
      "ai":"<orderId_in_matchEngine>","ap":"<avgPx>","aq":"<executedQty_in_matchEngine>",
      "act":"<actualOrderType_in_matchEngine>",
      "tp":"<triggerPx>","p":"<orderPx>","V":"<stpMode>",
      "wt":"CONTRACT_PRICE|MARK_PRICE","pm":"<priceMatch>",
      "cp":<closeAll>,"pP":<priceProtect>,"R":<reduceOnly>,
      "tt":<triggerTime>,"gtd":<goodTillDate>,"rm":"<rejectReason>"}}
// ap, aq, act: only present when status=TRIGGERED or beyond.
// rm: only present when status=REJECTED.
// tt: time condition was met. gtd: 0 unless GTD order.
```

### Algo Status `X`

```
NEW          → placed in Algo Service, not yet triggered
CANCELED     → cancelled by user
TRIGGERING   → condition met, being forwarded to matching engine
TRIGGERED    → successfully placed in matching engine
FINISHED     → filled or cancelled in matching engine
REJECTED     → denied by matching engine (e.g., margin failure)
EXPIRED      → cancelled by system (e.g., closed all positions with GTE_GTC)
```

---

## EV-07 — CONDITIONAL_ORDER_TRIGGER_REJECT

```
Event: CONDITIONAL_ORDER_TRIGGER_REJECT  |  Path: /private
Fires on: triggered TP/SL order rejected by matching engine.
```

```json
{"e":"CONDITIONAL_ORDER_TRIGGER_REJECT","E":<ms>,"T":<ms>,
 "or":{"s":"<symbol>","i":<orderId>,"r":"<rejectReason>"}}
// Example reason: "Due to the order could not be filled immediately,
//  the FOK order has been rejected. The order will not be recorded
//  in the order history"
```

---

## EV-08 — STRATEGY_UPDATE

```
Event: STRATEGY_UPDATE  |  Path: /private
Fires on: strategy created/cancelled/expired/etc.
```

```json
{"e":"STRATEGY_UPDATE","E":<ms>,"T":<ms>,
 "su":{"si":<strategyId>,"st":"GRID","ss":"NEW|WORKING|CANCELLED|EXPIRED",
       "s":"<symbol>","ut":<updateTime>,"c":<opCode>}}
```

### STRATEGY opCode `c`

```
8001 = params updated           8002 = user cancelled
8003 = user placed/cancelled order  8004 = stop limit reached
8005 = user position liquidated     8006 = max open order limit reached
8007 = new grid order           8008 = margin not enough
8009 = price out of bounds      8010 = market closed/paused
8011 = close position failed (unable to fill)
8012 = exceeded max notional at current leverage
8013 = grid expired (KYC/jurisdiction)
8014 = violated Quantitative Rules → stopped
8015 = user position empty or liquidated
```

---

## EV-09 — GRID_UPDATE (Deprecated)

```
Event: GRID_UPDATE  |  Path: /private  |  Status: DEPRECATED
Fires on: grid sub-order filled or partially filled.
```

```json
{"e":"GRID_UPDATE","E":<ms>,"T":<ms>,
 "gu":{"si":<strategyId>,"st":"GRID","ss":"<status>","s":"<symbol>",
       "r":"<realizedPnL>","up":"<unmatchedAvgPx>","uq":"<unmatchedQty>",
       "uf":"<unmatchedFee>","mp":"<matchedPnL>","ut":<updateTime>}}
```

---

## EV-10 — listenKeyExpired

```
Event: listenKeyExpired  |  Path: /private
Fires on: valid listenKey in connection expired.
NOT related to WebSocket disconnection.
After this: no more events until new listenKey used.
```

```json
{"e":"listenKeyExpired","E":<ms>,"listenKey":"<expired_key>"}
```

---

## EXPIRY_ENUM

From ORDER_TRADE_UPDATE `o.er` field:

| Code | Meaning |
|---|---|
| 0 | None (default) |
| 1 | Expired to prevent self-trade |
| 2 | IOC — remaining qty cancelled |
| 3 | IOC — remaining cancelled to prevent self-trade |
| 4 | Cancelled: knocked out by higher priority RO (market) order or would open reversed position |
| 5 | Expired: account liquidated |
| 6 | Expired: GTE condition unsatisfied |
| 7 | Cancelled: symbol delisted |
| 8 | Initial order expired after stop order triggered |
| 9 | MARKET order — remaining qty cancelled |

## EVENT_QUICKREF

| Event `e` | Fires On | § |
|---|---|---|
| `ACCOUNT_UPDATE` | Balance/position/margin change | EV-01 |
| `ORDER_TRADE_UPDATE` | Order created or status changed | EV-02 |
| `TRADE_LITE` | Trade fills only (faster, fewer fields) | EV-03 |
| `MARGIN_CALL` | Position risk ratio too high | EV-04 |
| `ACCOUNT_CONFIG_UPDATE` | Leverage or multi-assets mode changed | EV-05 |
| `ALGO_UPDATE` | Algo order created/status changed | EV-06 |
| `CONDITIONAL_ORDER_TRIGGER_REJECT` | TP/SL triggered but rejected | EV-07 |
| `STRATEGY_UPDATE` | Strategy lifecycle event | EV-08 |
| `GRID_UPDATE` | Grid sub-order fill (DEPRECATED) | EV-09 |
| `listenKeyExpired` | listenKey expired | EV-10 |
