# Binance USDⓈ-M Futures — Account API (AI Ref)
> Source: https://developers.binance.com/docs/derivatives/usds-margined-futures/account/{websocket-api,rest-api}
> Retrieved: 2026-05-23
> Base: `https://fapi.binance.com` (REST) | `wss://fstream.binance.com/private` (WS)
> Rate limit: 2400 weight/min shared. Auth: HMAC/RSA/Ed25519 signed `timestamp` + `recvWindow`(opt, 5s default).

---

## INDEX

| Method/Endpoint | Type | Weight | Returns | § |
|---|---|---|---|---|
| `account.balance` | WS | 5 | [BalanceAsset] | WS-BAL |
| `v2/account.balance` | WS | 5 | [BalanceAsset] | WS-BAL2 |
| `account.status` | WS | 5 | AccountInfoV1 | WS-ACC |
| `v2/account.status` | WS | 5 | AccountInfoV2 | WS-ACC2 |
| `GET /fapi/v2/balance` | REST | 5 | [BalanceAsset] | R-BAL |
| `GET /fapi/v3/balance` | REST | 5 | [BalanceAsset] | R-BAL3 |
| `GET /fapi/v2/account` | REST | 5 | AccountInfoV1 | R-ACC |
| `GET /fapi/v3/account` | REST | 5 | AccountInfoV2 | R-ACC3 |
| `GET /fapi/v1/accountConfig` | REST | 5 | AccountConfig | R-CFG |
| `GET /fapi/v1/symbolConfig` | REST | 5 | [SymbolConfig] | R-SYM |
| `GET /fapi/v1/commissionRate` | REST | 20 | CommissionRate | R-COM |
| `GET /fapi/v1/rateLimit/order` | REST | 1 | [OrderRateLimit] | R-RATE |
| `GET /fapi/v1/leverageBracket` | REST | 1 | [LeverageBracket] | R-LEV |
| `GET /fapi/v1/multiAssetsMargin` | REST | 30 | {bool} | R-MULTI |
| `GET /fapi/v1/positionSide/dual` | REST | 30 | {bool} | R-POSMODE |
| `GET /fapi/v1/income` | REST | 30 | [IncomeEntry] | R-INC |
| `GET /fapi/v1/apiTradingStatus` | REST | 1/10 | QTIndicators | R-QT |
| `GET /fapi/v1/income/asyn` | REST | 1000 | DownloadId | R-DL1 |
| `GET /fapi/v1/income/asyn/id` | REST | 10 | DownloadLink | R-DL2 |
| `GET /fapi/v1/order/asyn` | REST | 1000 | DownloadId | R-DL3 |
| `GET /fapi/v1/order/asyn/id` | REST | 10 | DownloadLink | R-DL4 |
| `GET /fapi/v1/trade/asyn` | REST | 1000 | DownloadId | R-DL5 |
| `GET /fapi/v1/trade/asyn/id` | REST | 10 | DownloadLink | R-DL6 |
| `POST /fapi/v1/feeBurn` | REST | 1 | {code,msg} | R-BNB1 |
| `GET /fapi/v1/feeBurn` | REST | 30 | {feeBurn:bool} | R-BNB2 |

---

## SHARED_SCHEMAS

### BalanceAsset
```
{accountAlias:str, asset:str, balance:str, crossWalletBalance:str,
 crossUnPnl:str, availableBalance:str, maxWithdrawAmount:str,
 marginAvailable:bool, updateTime:long}
// All monetary values are STRING (preserve decimal precision)
```

### PositionV1 (used in account.status v1, /fapi/v2/account)
```
{symbol:str, initialMargin:str, maintMargin:str, unrealizedProfit:str,
 positionInitialMargin:str, openOrderInitialMargin:str, leverage:str,
 isolated:bool, entryPrice:str, maxNotional:str,
 bidNotional:str(ignore), askNotional:str(ignore),
 positionSide:"BOTH"|"LONG"|"SHORT", positionAmt:str, updateTime:long}
// One-way mode → only BOTH. Hedge mode → only LONG/SHORT.
```

### PositionV2 (used in v2/account.status, /fapi/v3/account)
```
{symbol:str, positionSide:"BOTH"|"LONG"|"SHORT", positionAmt:str,
 unrealizedProfit:str, isolatedMargin:str, notional:str,
 isolatedWallet:str, initialMargin:str, maintMargin:str, updateTime:long}
```

### AccountTotals (Single-Asset mode — all "only for USDT asset")
```
{totalInitialMargin:str, totalMaintMargin:str, totalWalletBalance:str,
 totalUnrealizedProfit:str, totalMarginBalance:str,
 totalPositionInitialMargin:str, totalOpenOrderInitialMargin:str,
 totalCrossWalletBalance:str, totalCrossUnPnl:str,
 availableBalance:str, maxWithdrawAmount:str}
// Multi-Assets mode: same keys but values in USD aggregate
```

---

## WS_AUTH

Account WebSocket API uses request/response over WS (unlike Market push streams):
```json
// Request:
{"id":"<uuid>","method":"<method>","params":{"apiKey":"...","timestamp":<ms>,"signature":"..."}}
// Response:
{"id":"<uuid>","status":200,"result":{...},"rateLimits":[{...}]}
```

---

## WS-BAL — account.balance

```
Method: account.balance  |  Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: [BalanceAsset]
```

## WS-BAL2 — v2/account.balance

```
Method: v2/account.balance  |  Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: [BalanceAsset]  // Same structure as WS-BAL
```

---

## WS-ACC — account.status (v1)

```
Method: account.status  |  Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: {
  // --- Config block (v1 only) ---
  feeTier:int, canTrade:bool, canDeposit:bool, canWithdraw:bool,
  updateTime:long(reserved,ignore), multiAssetsMargin:bool, tradeGroupId:int,
  // --- AccountTotals (see SHARED_SCHEMAS) ---
  ...AccountTotals,
  // --- Per-asset ---
  assets:[{asset:str, walletBalance:str, unrealizedProfit:str, marginBalance:str,
           maintMargin:str, initialMargin:str, positionInitialMargin:str,
           openOrderInitialMargin:str, crossWalletBalance:str, crossUnPnl:str,
           availableBalance:str, maxWithdrawAmount:str, marginAvailable:bool, updateTime:long}],
  // --- Per-position ---
  positions:[PositionV1]
}
Multi-Assets: multiAssetsMargin=true, all total* in USD, assets[].availableBalance shows global USD.
```

## WS-ACC2 — v2/account.status (v2)

```
Method: v2/account.status  |  Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response (simplified — NO feeTier/canTrade/canDeposit/canWithdraw/updateTime/multiAssetsMargin/tradeGroupId):
  { ...AccountTotals, assets:[...], positions:[PositionV2] }
```

---

## R-BAL — GET /fapi/v2/balance

```
Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: [BalanceAsset]
```

## R-BAL3 — GET /fapi/v3/balance

```
Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: [BalanceAsset]  // Same as R-BAL
```

---

## R-ACC — GET /fapi/v2/account

```
Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: same as WS-ACC (full AccountInfoV1: config + totals + assets[] + positions[PositionV1])
```

## R-ACC3 — GET /fapi/v3/account

```
Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: same as WS-ACC2 (AccountInfoV2: totals + assets[] + positions[PositionV2])
```

---

## R-CFG — GET /fapi/v1/accountConfig

```
Weight: 5  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: {
  feeTier:int, canTrade:bool, canDeposit:bool, canWithdraw:bool,
  dualSidePosition:bool, updateTime:int(ignore),
  multiAssetsMargin:bool, tradeGroupId:int
}
// dualSidePosition: true=Hedge, false=One-way
// tradeGroupId: -1 = no group
```

## R-SYM — GET /fapi/v1/symbolConfig

```
Weight: 5  |  Params: symbol(STRING,opt), timestamp(LONG,req), recvWindow(LONG,opt)
Response: [{symbol:str, marginType:"CROSSED"|"ISOLATED",
           isAutoAddMargin:bool, leverage:int, maxNotionalValue:str}]
// Without symbol → all configured symbols. With symbol → filtered array.
```

---

## R-COM — GET /fapi/v1/commissionRate

```
Weight: 20  |  Params: symbol(STRING,req), timestamp(LONG,req), recvWindow(LONG,opt)
Response: {symbol:str, makerCommissionRate:str, takerCommissionRate:str, rpiCommissionRate:str}
// "0.0002" = 0.02%. rpi = Retail Price Improvement rate.
```

## R-RATE — GET /fapi/v1/rateLimit/order

```
Weight: 1  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: [{rateLimitType:"ORDERS", interval:"SECOND"|"MINUTE",
           intervalNum:int, limit:int}]
// Returns user's ORDER placement limits (not API weight limits).
// Typical: 10000/10s + 20000/24h
```

---

## R-LEV — GET /fapi/v1/leverageBracket

```
Weight: 1  |  Params: symbol(STRING,opt), timestamp(LONG,req), recvWindow(LONG,opt)
Response (no symbol → array, with symbol → single object):
  {symbol:str, notionalCoef:float?,  // notionalCoef only if individually adjusted
   brackets:[{bracket:int, initialLeverage:int, notionalCap:num,
              notionalFloor:num, maintMarginRatio:float, cum:float}]}
```

## R-MULTI — GET /fapi/v1/multiAssetsMargin

```
Weight: 30  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: {multiAssetsMargin:bool}
```

## R-POSMODE — GET /fapi/v1/positionSide/dual

```
Weight: 30  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: {dualSidePosition:bool}  // true=Hedge, false=One-way. Global.
```

---

## R-INC — GET /fapi/v1/income

```
Weight: 30  |  Params: timestamp(LONG,req),
  symbol(STRING,opt), incomeType(ENUM,opt),
  startTime(LONG,opt), endTime(LONG,opt),
  page(INT,opt), limit(INT,opt,default=100,max=1000),
  recvWindow(LONG,opt)
Defaults: no startTime/endTime → last 7 days. Data retention: 3 months.
Response: [{symbol:str, incomeType:str, income:str, asset:str,
           info:str, time:long, tranId:long, tradeId:str}]
// tranId unique per incomeType per user.
incomeType enum:
  TRANSFER WELCOME_BONUS REALIZED_PNL FUNDING_FEE COMMISSION INSURANCE_CLEAR
  REFERRAL_KICKBACK COMMISSION_REBATE API_REBATE CONTEST_REWARD
  CROSS_COLLATERAL_TRANSFER OPTIONS_PREMIUM_FEE OPTIONS_SETTLE_PROFIT
  INTERNAL_TRANSFER AUTO_EXCHANGE DELIVERED_SETTELMENT
  COIN_SWAP_DEPOSIT COIN_SWAP_WITHDRAW POSITION_LIMIT_INCREASE_FEE
  STRATEGY_UMFUTURES_TRANSFER FEE_RETURN BFUSD_REWARD
```

---

## R-QT — GET /fapi/v1/apiTradingStatus

```
Weight: 1(symbol) | 10(no symbol)
Params: symbol(STRING,opt), timestamp(LONG,req), recvWindow(LONG,opt)
Response: {
  indicators:{
    "<SYMBOL>":[{isLocked:bool, plannedRecoverTime:long,
                 indicator:"UFR"|"IFER"|"GCR"|"DR",
                 value:float, triggerValue:float}]
    // OR:
    "ACCOUNT":[{indicator:"TMV", value:float, triggerValue:float,
                plannedRecoverTime:long, isLocked:bool}]
  },
  updateTime:long
}
Indicators: UFR=UnfilledRatio IFER=IOCFOKExpiration GCR=GTCCancellation DR=DustRatio TMV=TooManyViolations
```

---

## DOWNLOADS — Async CSV Export (2-step)

**Monthly caps shared with Binance front-end download page.**

### Step 1 — Get Download ID

| Endpoint | Path | Weight | Limit/mo | Max Range |
|---|---|---|---|---|
| Income(transaction) | `GET /fapi/v1/income/asyn` | 1000 | 5 | ≤1yr |
| Order History | `GET /fapi/v1/order/asyn` | 1000 | 10 | ≤1yr |
| Trade History | `GET /fapi/v1/trade/asyn` | 1000 | 5 | ≤1yr |

```
Params: startTime(LONG,req), endTime(LONG,req), timestamp(LONG,req), recvWindow(LONG,opt)
Response: {avgCostTimestampOfLast30d:long, downloadId:str}
```

### Step 2 — Get Download Link

| Endpoint | Path | Weight |
|---|---|---|
| Income | `GET /fapi/v1/income/asyn/id` | 10 |
| Orders | `GET /fapi/v1/order/asyn/id` | 10 |
| Trades | `GET /fapi/v1/trade/asyn/id` | 10 |

```
Params: downloadId(STRING,req), timestamp(LONG,req), recvWindow(LONG,opt)
Response processing: {downloadId:str, status:"processing", url:"", notified:false, expirationTimestamp:-1, isExpired:null}
Response completed:  {downloadId:str, status:"completed", url:str, notified:bool(ignore), expirationTimestamp:long, isExpired:null?}
// Poll until status=="completed". Link expires after 7 days.
```

---

## BNB-BURN

### R-BNB1 — POST /fapi/v1/feeBurn (Toggle)

```
Weight: 1  |  Security: TRADE
Params: feeBurn(STRING,req:"true"|"false"), timestamp(LONG,req), recvWindow(LONG,opt)
Response: {code:200, msg:"success"}
// Applies globally to ALL symbols.
```

### R-BNB2 — GET /fapi/v1/feeBurn (Status)

```
Weight: 30  |  Params: timestamp(LONG,req), recvWindow(LONG,opt)
Response: {feeBurn:bool}  // true=FeeDiscountOn, false=FeeDiscountOff
```

---

## REDIRECT

These doc pages point to Wallet API (no standalone futures endpoint):
- New Future Account Transfer → [User Universal Transfer](https://developers.binance.com/docs/wallet/asset/user-universal-transfer)
- Get Future Account Transaction History List → [Query User Universal Transfer](https://developers.binance.com/docs/wallet/asset/query-user-universal-transfer)

---

## VERSION_DIFFS

| Feature | V1 (account.status, /fapi/v2/account) | V2 (v2/account.status, /fapi/v3/account) |
|---|---|---|
| Config fields (feeTier,canTrade,...) | YES | NO |
| multiAssetsMargin flag | YES | NO |
| Position.leverage | YES | NO |
| Position.isolated | YES | NO |
| Position.entryPrice | YES | NO |
| Position max/bid/ask notional | YES | NO |
| Position.isolatedMargin/notional/isolatedWallet | NO | YES |
| Response size | Larger | Smaller |
