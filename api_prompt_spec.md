# ETF Data Query System — LLM Agent API Skill Specification

> This document is for LLM Agents to reference when invoking API skills in workflows. All skill names, parameter formats, and calculation formulas are based on this document.

---

## I. System Mandatory Rules (MANDATORY — Must review before every formula generation)

### Financial Calculation Mandatory Rules

```
============================================================
  The following rules have the highest priority and must
  never be violated under any circumstances
============================================================

1. "Decline" = (current_price - low_point) / current_price
   → Denominator MUST be current_price

2. "Upside" = (high_point - current_price) / current_price
   → Denominator MUST be current_price

3. "Price Change" = (new_value - old_value) / old_value
   → Denominator is old_value/baseline

4. "QoQ" = (current_period - previous_period) / previous_period
   → Denominator is previous_period value

5. "YoY" = (current_period - same_period_last_year) / same_period_last_year

6. "Ratio" = part_value / total_value

7. Decline/Upside results output as absolute values (positive), no negative sign
============================================================
```

### Decline vs Upside Intuition

- **Decline**: "How much has the current price fallen relative to itself?" — denominator is **current price** (the benchmark is now).
- **Upside**: "How much room is left for the current price to rise?" — denominator is also **current price**.
- **Price Change**: "How much has it changed relative to the past?" — denominator is **old value**.

> Memory aid: **Decline & Upside divide by "current", Price Change divides by "before".**

---

### Common Mistakes (STRICTLY FORBIDDEN)

#### Mistake Example 1: Wrong denominator for decline formula

```
Wrong:   decline = (current_price - low_point) / low_point
         → This is the "price change" formula, NOT the "decline" formula!

Correct: decline = (current_price - low_point) / current_price
```

#### Mistake Example 2: Wrong denominator for upside formula

```
Wrong:   upside = (high_point - current_price) / high_point
Correct: upside = (high_point - current_price) / current_price
```

#### Mistake Example 3: Wrong denominator for QoQ formula

```
Wrong:   QoQ = (current - previous) / current
Correct: QoQ = (current - previous) / previous
```

#### Mistake Example 4: Decline result with negative sign

```
Wrong:   Decline = -9.52%
Correct: Decline = 9.52% (output absolute value)
```

---

## II. API Interface Description

### 2.1 Endpoints

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/query` | POST | Single-step query, invokes one skill and returns result |
| `/api/workflow` | POST | Multi-step workflow, supports multiple query skills + "merge calculation" |

### 2.2 Single Query Request Format

```json
{
  "技能名称": "查询ETF产品的当前价格",
  "ETF产品代码": "C"
}
```

### 2.3 Multi-Step Workflow Request Format

```json
{
  "步骤1": {"技能名称": "查询ETF产品的当前价格", "ETF产品代码": "C"},
  "步骤2": {"技能名称": "查询ETF产品的前期最低价格", "ETF产品代码": "C", "统计开始日期": "20260901"},
  "步骤3": {
    "技能名称": "合并计算",
    "计算公式": "(步骤1 - 步骤2) / 步骤1",
    "计算说明": "Calculate decline of product C from prior low"
  }
}
```

> In "merge calculation", you can reference previous step results using the format "步骤N".

---

## III. API Skill Catalog

---

### Category 1: Market & Trend (15 skills)

#### 1.1 Query ETF Product Current Price

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品的当前价格` |
| **Description** | Query the latest closing/real-time price of a specified ETF product |
| **Parameters** | `ETF产品代码`: string, e.g. `"C"`, `"A"` |
| **Return Value** | Current price (yuan), numeric type |
| **Prompt Calc Hint** | Used as the **denominator** for decline/upside calculations; as the **minuend (new value)** for price change calculations |
| **Common Pitfall** | When calculating decline, this value is the denominator; when calculating price change, this value is the new value in the numerator |

#### 1.2 Query ETF Product Prior High Price

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品的前期最高价格` |
| **Description** | Query the highest price of a specified ETF product within the statistical interval |
| **Parameters** | `ETF产品代码`: string, e.g. `"C"` |
| **Return Value** | Prior highest price (yuan), numeric type |
| **Prompt Calc Hint** | Used for upside calculation: upside = (prior_high - current_price) / **current_price** |
| **Common Pitfall** | Upside denominator is **current_price**, NOT the high price |

#### 1.3 Query ETF Product Prior Low Price

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品的前期最低价格` |
| **Description** | Query the lowest price of a specified ETF product after a specified start date |
| **Parameters** | `ETF产品代码`: string, e.g. `"C"`; `统计开始日期`: string, format `"YYYYMMDD"`, e.g. `"20260901"` |
| **Return Value** | Prior lowest price (yuan), numeric type |
| **Prompt Calc Hint** | Used for decline calculation: decline = (current_price - prior_low) / **current_price** |
| **Common Pitfall** | **CORE PITFALL**: Decline denominator is **current_price** (Step A), NOT the low point (Step B)! Formula is `(StepA - StepB) / StepA` |

#### 1.4 Query ETF Product Price Change

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品涨跌幅` |
| **Description** | Query the price change of a specified ETF product over a specified number of days |
| **Parameters** | `ETF产品代码`: string; `统计天数`: integer, e.g. `5`, `20`, `60` |
| **Return Value** | Price change percentage (%), positive = up, negative = down |
| **Prompt Calc Hint** | Returns result directly, typically no merge calculation needed |
| **Common Pitfall** | Note that "price change", "decline", and "upside" are different concepts with different formulas |

#### 1.5 Query ETF Product Max Drawdown

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品最大回撤` |
| **Description** | Query the maximum drawdown of a specified ETF product after a specified start date |
| **Parameters** | `ETF产品代码`: string; `统计开始日期`: string, format `"YYYYMMDD"` |
| **Return Value** | Max drawdown percentage (%), positive value |
| **Prompt Calc Hint** | Returns result directly |
| **Common Pitfall** | Max drawdown itself is already an absolute value, no need to take absolute value again |

#### 1.6 Query ETF Product Upside from Prior High

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品距离前期最高点涨幅` |
| **Description** | Query the upside of ETF product's current price from prior high (returns pre-calculated result) |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Upside percentage (%), absolute value |
| **Prompt Calc Hint** | Built-in formula (high - current) / current, returns directly |
| **Common Pitfall** | No need to use merge calculation to recalculate |

#### 1.7 Query ETF Product Decline from Prior Low

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品距离前期最低点跌幅` |
| **Description** | Query the decline of ETF product's current price from prior low (returns pre-calculated result) |
| **Parameters** | `ETF产品代码`: string; `统计开始日期`: string, format `"YYYYMMDD"` |
| **Return Value** | Decline percentage (%), absolute value |
| **Prompt Calc Hint** | Built-in formula (current - low) / current, returns directly |
| **Common Pitfall** | If this skill is available, prefer it over manual merge calculation to avoid formula errors |

#### 1.8 Query ETF Product Consecutive Up Days

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品已连涨天数` |
| **Description** | Query the number of consecutive days the ETF product has been rising as of today |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Number of days (integer) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 1.9 Query ETF Product Consecutive Up Cumulative Gain

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品连涨累计涨幅` |
| **Description** | Query the cumulative gain during the current consecutive up streak |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Cumulative gain percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 1.10 Query ETF Product Consecutive Down Days

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品已连跌天数` |
| **Description** | Query the number of consecutive days the ETF product has been falling as of today |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Number of days (integer) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 1.11 Query ETF Product Consecutive Down Cumulative Decline

| Item | Content |
|---|--------------------|
| **Skill Name** | `查询ETF产品连跌累计跌幅` |
| **Description** | Query the cumulative decline during the current consecutive down streak |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Cumulative decline percentage (%), positive value |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 1.12 Query ETF Product Recent New High Count

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品近期创新高次数` |
| **Description** | Query the number of times the ETF product has hit new historical highs within specified days |
| **Parameters** | `ETF产品代码`: string; `统计天数`: integer |
| **Return Value** | Count (integer) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 1.13 Query ETF Product Moving Average

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品移动平均线` |
| **Description** | Query the moving average price of the ETF product for specified days |
| **Parameters** | `ETF产品代码`: string; `均线天数`: integer, e.g. `5`, `10`, `20`, `60`, `120`, `250` |
| **Return Value** | Moving average price (yuan) |
| **Prompt Calc Hint** | Can compare with current price to determine position relative to MA |
| **Common Pitfall** | None |

#### 1.14 Query Index Moving Average

| Item | Content |
|---|---|
| **Skill Name** | `查询指数移动平均值` |
| **Description** | Query the moving average of an index (not ETF) |
| **Parameters** | `指数代码`: string; `均线天数`: integer |
| **Return Value** | Moving average value (points) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | Note the distinction between ETF product codes and index codes |

#### 1.15 Query ETF Product Net Subscription Shares

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF产品净申购份额` |
| **Description** | Query the net subscription shares of the ETF product (subscription - redemption) |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Net subscription shares (units), positive = net subscription, negative = net redemption |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 2: Scale & Capital Flow (8 skills)

#### 2.1 Query ETF Scale

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF规模` |
| **Description** | Query the latest scale of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Scale (100 million yuan) |
| **Prompt Calc Hint** | Can be used as denominator (total) for ratio calculations |
| **Common Pitfall** | Note the unit is "100 million yuan" |

#### 2.2 Query ETF Turnover Amount

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF成交金额` |
| **Description** | Query the latest trading day turnover amount of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Turnover amount (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 2.3 Query ETF Turnover Amount QoQ

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF成交金额环比` |
| **Description** | Query the QoQ change of ETF turnover amount |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | QoQ change percentage (%) |
| **Prompt Calc Hint** | Returns pre-calculated QoQ, no manual calculation needed |
| **Common Pitfall** | If manual calculation is needed, formula is (current - previous) / previous, denominator is **previous** |

#### 2.4 Query ETF Premium Rate

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF溢价率` |
| **Description** | Query the current premium rate of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Premium rate percentage (%), positive = premium, negative = discount |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 2.5 Query ETF Premium Rate Change

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF溢价率变化` |
| **Description** | Query the change in ETF premium rate compared to the previous trading day |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Premium rate change (percentage points) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | Note the return is percentage point change, not percentage change |

#### 2.6 Query ETF Turnover Rate

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF换手率` |
| **Description** | Query the turnover rate of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Turnover rate percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 2.7 Query ETF Holder Count

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF持有人数` |
| **Description** | Query the total number of ETF product holders |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Holder count (persons/accounts) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 2.8 Query ETF Net Subscription Shares (Capital Flow)

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF净申购份额` |
| **Description** | Query the net subscription shares of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Net subscription shares (units) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | Same as the identically named skill in the Market category |

---

### Category 3: Margin Trading (8 skills)

#### 3.1 Query ETF Margin Balance

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF融资余额` |
| **Description** | Query the margin balance of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Margin balance (100 million yuan) |
| **Prompt Calc Hint** | Can be used for ratio, QoQ, and other subsequent calculations |
| **Common Pitfall** | None |

#### 3.2 Query ETF Margin to Scale Ratio

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF融资占规模比例` |
| **Description** | Query the ratio of ETF margin balance to product scale |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly, no manual ratio calculation needed |
| **Common Pitfall** | None |

#### 3.3 Query ETF Margin Balance Change

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF融资余额变化` |
| **Description** | Query the absolute change in ETF margin balance compared to previous period |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Change amount (100 million yuan), positive = increase |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | This is absolute change amount, not change rate |

#### 3.4 Query ETF Margin Balance Growth

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF融资余额增幅` |
| **Description** | Query the growth percentage of ETF margin balance |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Growth percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 3.5 Query Index Component Margin Balance

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分融资余额` |
| **Description** | Query the total margin balance of index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Total margin balance (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | Note using index code, not ETF product code |

#### 3.6 Query Index Component Margin to Market Cap Ratio

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分融资占流通市值比例` |
| **Description** | Query the ratio of index constituent stock margin balance to circulating market cap |
| **Parameters** | `指数代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 3.7 Query Index Component Margin Balance Change

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分融资余额变化` |
| **Description** | Query the change in index constituent stock margin balance |
| **Parameters** | `指数代码`: string |
| **Return Value** | Change amount (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 3.8 Query Index Component Margin Balance Growth

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分融资余额增幅` |
| **Description** | Query the growth of index constituent stock margin balance |
| **Parameters** | `指数代码`: string |
| **Return Value** | Growth percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 4: Performance Tracking (6 skills)

#### 4.1 Query ETF Tracking Error

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF跟踪误差` |
| **Description** | Query the tracking error of the ETF product against its benchmark index |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Tracking error (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 4.2 Query ETF Excess Return

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF超额收益` |
| **Description** | Query the excess return of the ETF product relative to its benchmark index |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Excess return (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 4.3 Query ETF Dividend Count (1Y)

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF近1年分红次数` |
| **Description** | Query the number of dividend distributions in the past year |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Dividend count (times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 4.4 Query ETF Annualized Dividend Rate (1Y)

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF近1年年化分红率` |
| **Description** | Query the annualized dividend rate of the ETF product over the past year |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Annualized dividend rate (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 4.5 Query ETF Annualized Return

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF年化收益率` |
| **Description** | Query the annualized return of the ETF product |
| **Parameters** | `ETF产品代码`: string; `年限`: integer (1/3/5) |
| **Return Value** | Annualized return (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 4.6 Query ETF Tracking Index

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF跟踪指数` |
| **Description** | Query the index information that the ETF product tracks |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Index name and code |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 5: Valuation & Fundamentals (18 skills)

#### 5.1 Query Index PE

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PE` |
| **Description** | Query the current P/E ratio of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | PE value (times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | Note using index code |

#### 5.2 Query Index PE 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PE近5年分位` |
| **Description** | Query the percentile rank of index PE over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%), 0% = lowest, 100% = highest |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.3 Query Index PB

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PB` |
| **Description** | Query the current P/B ratio of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | PB value (times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.4 Query Index PB 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PB近5年分位` |
| **Description** | Query the percentile rank of index PB over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.5 Query Index PS

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PS` |
| **Description** | Query the current P/S ratio of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | PS value (times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.6 Query Index PS 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PS近5年分位` |
| **Description** | Query the percentile rank of index PS over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.7 Query Index PEG

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PEG` |
| **Description** | Query the index PEG (PE / earnings growth rate) |
| **Parameters** | `指数代码`: string |
| **Return Value** | PEG value |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | PEG < 1 is typically considered undervalued |

#### 5.8 Query Index PEG 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数PEG近5年分位` |
| **Description** | Query the percentile rank of index PEG over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.9 Query Index ROE

| Item | Content |
|---|---|
| **Skill Name** | `查询指数ROE` |
| **Description** | Query the index Return on Equity |
| **Parameters** | `指数代码`: string |
| **Return Value** | ROE percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.10 Query Index ROE 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数ROE近5年分位` |
| **Description** | Query the percentile rank of index ROE over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.11 Query Index Dividend Yield

| Item | Content |
|---|---|
| **Skill Name** | `查询指数股息率TTM` |
| **Description** | Query the current dividend yield of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Dividend yield percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.12 Query Index Dividend Yield 5-Year Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数股息率分位数` |
| **Description** | Query the percentile rank of index dividend yield over the past 5 years |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.13 Query Index Net Profit

| Item | Content |
|---|---|
| **Skill Name** | `查询指数归母净利润` |
| **Description** | Query the total net profit attributable to parent company of index constituents |
| **Parameters** | `指数代码`: string |
| **Return Value** | Net profit (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.14 Query Index Net Profit QoQ

| Item | Content |
|---|---|
| **Skill Name** | `查询指数归母净利润环比` |
| **Description** | Query the QoQ change of index net profit |
| **Parameters** | `指数代码`: string |
| **Return Value** | QoQ percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | QoQ formula: (current - previous) / previous |

#### 5.15 Query Index Net Profit as % of A-Share Market

| Item | Content |
|---|---|
| **Skill Name** | `查询指数归母净利润占A股比例` |
| **Description** | Query the ratio of index net profit to total A-share market |
| **Parameters** | `指数代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.16 Query Index Forecast Net Profit (Current Year)

| Item | Content |
|---|---|
| **Skill Name** | `查询指数本年预测净利润` |
| **Description** | Query the consensus forecast net profit of index constituents for the current year |
| **Parameters** | `指数代码`: string |
| **Return Value** | Forecast net profit (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 5.17 Query Index Forecast Net Profit YoY

| Item | Content |
|---|---|
| **Skill Name** | `查询指数本年预测净利润同比` |
| **Description** | Query the YoY change of index forecast net profit |
| **Parameters** | `指数代码`: string |
| **Return Value** | YoY percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | YoY formula: (current - same_period_last_year) / same_period_last_year |

#### 5.18 Query Index Forecast Net Profit MoM Change

| Item | Content |
|---|---|
| **Skill Name** | `查询指数本年预测净利润较上月变动` |
| **Description** | Query the month-over-month change of index forecast net profit |
| **Parameters** | `指数代码`: string |
| **Return Value** | Change amount (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 6: Holding Structure (10 skills)

#### 6.1 Query ETF National Team Holding Ratio

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF国家队持仓占比` |
| **Description** | Query the holding ratio of national team (Huijin, etc.) in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Holding ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.2 Query ETF National Team Holding Amount

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF国家队持仓金额` |
| **Description** | Query the holding amount of national team in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Holding amount (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.3 Query ETF Institutional Holding Ratio

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF机构持仓占比` |
| **Description** | Query the institutional investor holding ratio of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Institutional holding ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.4 Query ETF Top 10 Holdings

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF前十大持仓` |
| **Description** | Query the top 10 heavy-weighted holdings of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | **Multi-row data**, each row contains: stock name, holding weight (%), etc. |
| **Prompt Calc Hint** | Returns a list; note that merge calculations need to specify specific rows |
| **Common Pitfall** | This skill returns multi-row data, not a single value; needs special handling in merge calculations |

#### 6.5 Query ETF Industry Weight Distribution

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF行业权重分布` |
| **Description** | Query the industry weight distribution of the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | **Multi-row data**, each row contains: industry name, weight (%) |
| **Prompt Calc Hint** | Returns list data |
| **Common Pitfall** | Returns multi-row data |

#### 6.6 Query ETF Fund Holding Analysis

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF基金持仓分析` |
| **Description** | Query comprehensive holding analysis information of the ETF fund |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Holding analysis data |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.7 Query Index Public Fund Holding Market Value

| Item | Content |
|---|---|
| **Skill Name** | `查询指数公募持仓市值` |
| **Description** | Query the market value of public fund holdings in index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Holding market value (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.8 Query Index Public Fund Holding Ratio

| Item | Content |
|---|-------------------|
| **Skill Name** | `查询指数成分公募持仓市值占比` |
| **Description** | Query the holding ratio of public funds in index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Holding ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.9 Query Index Public Fund Holding Percentile

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分公募持仓市值占比分位` |
| **Description** | Query the historical percentile rank of public fund holding ratio in index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Percentile percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 6.10 Query Index Public Fund Holding Change

| Item | Content |
|---|---------------------|
| **Skill Name** | `查询指数公募持仓变化` |
| **Description** | Query the change in public fund holdings of index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Change amount or rate |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 7: Constituent Stock Behavior (15 skills)

#### 7.1 Query Index Component Market Cap

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分市值` |
| **Description** | Query the total market cap of index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Market cap (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.2 Query Index Component Market Cap as % of A-Share

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分市值占A股比例` |
| **Description** | Query the ratio of index constituent market cap to total A-share market |
| **Parameters** | `指数代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.3 Query Index Component Average Market Cap

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分股平均市值` |
| **Description** | Query the average market cap of index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Average market cap (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.4 Query Index Component Turnover Amount

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分成交金额` |
| **Description** | Query the total turnover amount of index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Turnover amount (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.5 Query Index Component Turnover as % of A-Share

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分成交金额占A股比例` |
| **Description** | Query the ratio of index constituent turnover to total A-share market |
| **Parameters** | `指数代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.6 Query Index Component Turnover QoQ

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分成交金额占A股比例环比` |
| **Description** | Query the QoQ change of index constituent turnover ratio |
| **Parameters** | `指数代码`: string |
| **Return Value** | QoQ percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.7 Query Index Component New High Ratio

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分股新高占比` |
| **Description** | Query the ratio of index constituent stocks hitting new highs |
| **Parameters** | `指数代码`: string |
| **Return Value** | Ratio percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.8 Query Index Component Top 10 Concentration

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分前十大集中度` |
| **Description** | Query the weight concentration of the top 10 index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Concentration percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.9 Query Index Component Unlisted ETF Scale

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分已成立未上市ETF规模合计` |
| **Description** | Query the total scale of established but unlisted ETFs tracking this index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Scale (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.10 Query Index Component Institutional Research Count

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分机构调研次数` |
| **Description** | Query the total number of institutional research visits to index constituent stocks |
| **Parameters** | `指数代码`: string |
| **Return Value** | Research count (times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.11 Query Index Component Institutional Research Participants

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分机构调研参与方人次` |
| **Description** | Query the total number of participant visits in institutional research |
| **Parameters** | `指数代码`: string |
| **Return Value** | Participant count (person-times) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.12 Query Index Component Institutional Research QoQ

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分机构调研次数环比` |
| **Description** | Query the QoQ change of institutional research count |
| **Parameters** | `指数代码`: string |
| **Return Value** | QoQ percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.13 Query Index Tracking ETF Count

| Item | Content |
|---|---|
| **Skill Name** | `查询指数跟踪ETF产品数量` |
| **Description** | Query the total number of ETF products tracking this index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Product count (units) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.14 Query Index Tracking ETF Total Scale

| Item | Content |
|---|---|
| **Skill Name** | `查询指数跟踪ETF规模合计` |
| **Description** | Query the total scale of all ETFs tracking this index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Total scale (100 million yuan) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 7.15 Query Index Tracking ETF Net Subscription Total

| Item | Content |
|---|---|
| **Skill Name** | `查询指数跟踪ETF净申购合计` |
| **Description** | Query the total net subscription shares of all ETFs tracking this index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Net subscription total (units) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 8: Customer Behavior (7 skills)

#### 8.1 Query ETF New Position Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF建仓客户数` |
| **Description** | Query the number of customers who have newly built positions in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.2 Query ETF Adding Position Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF加仓客户数` |
| **Description** | Query the number of customers who have added to their positions in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.3 Query ETF Reducing Position Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF减仓客户数` |
| **Description** | Query the number of customers who have reduced their positions in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.4 Query ETF Liquidating Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF清仓客户数` |
| **Description** | Query the number of customers who have fully liquidated their positions in the ETF product |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.5 Query ETF Favorited Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF自选客户数` |
| **Description** | Query the total number of customers who have added this ETF to their favorites |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.6 Query ETF New Favorited Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF新增自选客户数` |
| **Description** | Query the number of customers who newly added this ETF to their favorites |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | New customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 8.7 Query ETF Search Customers

| Item | Content |
|---|---|
| **Skill Name** | `查询ETF搜索客户数` |
| **Description** | Query the number of customers who searched for this ETF |
| **Parameters** | `ETF产品代码`: string |
| **Return Value** | Customer count (persons) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

### Category 9: Technical Indicators (10 skills)

#### 9.1 Query Index Volume-Price Indicator — BIAS

| Item | Content |
|---|---|
| **Skill Name** | `查询指数量价指标_乖离率` |
| **Description** | Query the BIAS deviation rate indicator of the index |
| **Parameters** | `指数代码`: string; `均线天数`: integer (optional) |
| **Return Value** | Deviation rate percentage (%), positive = price above MA, negative = below |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.2 Query Index Volume-Price Consecutive Indicator — N-Day Extreme

| Item | Content |
|---|---|
| **Skill Name** | `查询指数量价连续指标_创最近N天最值` |
| **Description** | Query whether the index has hit a new N-day high or low |
| **Parameters** | `指数代码`: string; `统计天数`: integer |
| **Return Value** | New high/low judgment result |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.3 Query Index Volume-Price Indicator — Same Direction

| Item | Content |
|---|---|
| **Skill Name** | `查询指数量价指标_同向涨跌` |
| **Description** | Query whether the index volume and price move in the same direction (volume-price concurrence/divergence) |
| **Parameters** | `指数代码`: string |
| **Return Value** | Volume-price relationship description |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.4 Query Index Volume-Price Indicator — MA Change Rate

| Item | Content |
|---|---|
| **Skill Name** | `查询指数量价指标_均线变化率` |
| **Description** | Query the change rate of the index moving average |
| **Parameters** | `指数代码`: string; `均线天数`: integer |
| **Return Value** | Change rate percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.5 Query Index MA Change Rate

| Item | Content |
|---|---|
| **Skill Name** | `查询指数均线变化率` |
| **Description** | Query the index MA change rate (similar to 9.4, slightly different use case) |
| **Parameters** | `指数代码`: string; `均线天数`: integer |
| **Return Value** | Change rate percentage (%) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.6 Query Index Technical Indicator — MACD

| Item | Content |
|---|---|
| **Skill Name** | `查询指数技术指标_MACD` |
| **Description** | Query the MACD technical indicator of the index (DIF, DEA, MACD bar) |
| **Parameters** | `指数代码`: string |
| **Return Value** | MACD related values (DIF line, DEA line, MACD bar value) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.7 Query Index Technical Indicator — KDJ

| Item | Content |
|---|---|
| **Skill Name** | `查询指数技术指标_KDJ` |
| **Description** | Query the KDJ stochastic oscillator of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | K value, D value, J value |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.8 Query Index Technical Indicator — BOLL

| Item | Content |
|---|---|
| **Skill Name** | `查询指数技术指标_BOLL` |
| **Description** | Query the Bollinger Bands indicator of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | Upper band, middle band, lower band values |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

#### 9.9 Query Index Technical Indicator — RSI

| Item | Content |
|---|---|
| **Skill Name** | `查询指数技术指标_RSI` |
| **Description** | Query the RSI (Relative Strength Index) of the index |
| **Parameters** | `指数代码`: string |
| **Return Value** | RSI value (0-100) |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | RSI > 70 typically overbought, RSI < 30 typically oversold |

#### 9.10 Query Index Component Weight Composite Indicator

| Item | Content |
|---|---|
| **Skill Name** | `查询指数成分股权重合成指标` |
| **Description** | Query the composite indicator synthesized from constituent stock weights |
| **Parameters** | `指数代码`: string |
| **Return Value** | Composite indicator value |
| **Prompt Calc Hint** | Returns directly |
| **Common Pitfall** | None |

---

## IV. Multi-Step Workflow Examples

### Example 1: Decline Calculation (Core Correction Example)

**User Need**: Calculate the decline of product C from the prior low since September 1st

```json
{
  "步骤1": {
    "技能名称": "查询ETF产品的当前价格",
    "ETF产品代码": "C"
  },
  "步骤2": {
    "技能名称": "查询ETF产品的前期最低价格",
    "ETF产品代码": "C",
    "统计开始日期": "20260901"
  },
  "步骤3": {
    "技能名称": "合并计算",
    "计算公式": "(步骤1 - 步骤2) / 步骤1",
    "计算说明": "Calculate decline of product C from prior low"
  }
}
```

> **Note: The denominator for decline is Step 1 (current price), NOT Step 2 (low point)!**
>
> - Correct: `(Step1 - Step2) / Step1` — denominator is current price
> - Wrong: `(Step1 - Step2) / Step2` — this is price change, not decline

**Alternative (recommended to avoid formula errors)**:

```json
{
  "步骤1": {
    "技能名称": "查询ETF产品距离前期最低点跌幅",
    "ETF产品代码": "C",
    "统计开始日期": "20260901"
  }
}
```

> If the system provides a skill that directly queries decline, prefer using it to avoid manual calculation errors.

---

### Example 2: Upside Calculation

**User Need**: Calculate how much upside room product A has from its prior high

```json
{
  "步骤1": {
    "技能名称": "查询ETF产品的前期最高价格",
    "ETF产品代码": "A"
  },
  "步骤2": {
    "技能名称": "查询ETF产品的当前价格",
    "ETF产品代码": "A"
  },
  "步骤3": {
    "技能名称": "合并计算",
    "计算公式": "(步骤1 - 步骤2) / 步骤2",
    "计算说明": "Calculate upside potential of product A from prior high"
  }
}
```

> **Note: The denominator for upside is Step 2 (current price), NOT Step 1 (high point)!**
>
> - Correct: `(Step1 - Step2) / Step2` — Step1=high, Step2=current, denominator is current price
> - Wrong: `(Step1 - Step2) / Step1` — denominator used high, which is wrong

---

### Example 3: Valuation + Performance Composite Query

**User Need**: Query the PE valuation and its historical percentile for an index, and check earnings forecast

```json
{
  "步骤1": {
    "技能名称": "查询指数PE",
    "指数代码": "000300"
  },
  "步骤2": {
    "技能名称": "查询指数PE近5年分位",
    "指数代码": "000300"
  },
  "步骤3": {
    "技能名称": "查询指数本年预测净利润同比",
    "指数代码": "000300"
  }
}
```

---

### Example 4: Holding Analysis + QoQ Change

**User Need**: View institutional holding ratio of product C and QoQ change in turnover amount

```json
{
  "步骤1": {
    "技能名称": "查询ETF机构持仓占比",
    "ETF产品代码": "C"
  },
  "步骤2": {
    "技能名称": "查询ETF成交金额",
    "ETF产品代码": "C"
  },
  "步骤3": {
    "技能名称": "查询ETF成交金额环比",
    "ETF产品代码": "C"
  }
}
```

---

### Example 5: Technical Indicator Comprehensive Query

**User Need**: View MACD, RSI, and Bollinger Bands for CSI 300 Index

```json
{
  "步骤1": {
    "技能名称": "查询指数技术指标_MACD",
    "指数代码": "000300"
  },
  "步骤2": {
    "技能名称": "查询指数技术指标_RSI",
    "指数代码": "000300"
  },
  "步骤3": {
    "技能名称": "查询指数技术指标_BOLL",
    "指数代码": "000300"
  }
}
```

---

### Example 6: Manual Margin Balance to Scale Ratio Calculation

**User Need**: Calculate the ratio of product C's margin balance to product scale

```json
{
  "步骤1": {
    "技能名称": "查询ETF融资余额",
    "ETF产品代码": "C"
  },
  "步骤2": {
    "技能名称": "查询ETF规模",
    "ETF产品代码": "C"
  },
  "步骤3": {
    "技能名称": "合并计算",
    "计算公式": "步骤1 / 步骤2",
    "计算说明": "Calculate margin balance to scale ratio"
  }
}
```

---

## V. Merge Calculation Formula Reference

### Formula Quick Reference Table

| Calculation Type | Correct Formula | Step Meaning | Wrong Formula (Forbidden!) | Error Reason |
|---|---|---|---|---|
| **Decline** | `(StepA - StepB) / StepA` | A=current, B=low | `(StepA - StepB) / StepB` | Denominator used low, calculates price change instead |
| **Upside** | `(StepA - StepB) / StepB` | A=high, B=current | `(StepA - StepB) / StepA` | Denominator used high |
| **Price Change** | `(new - old) / old` | new=current, old=past | — | — |
| **QoQ** | `(current - previous) / previous` | — | `(current - previous) / current` | Denominator used current |
| **YoY** | `(current - last_year) / last_year` | — | `(current - last_year) / current` | Denominator used current |
| **Ratio** | `part / total` | — | — | — |

### Denominator Decision Tree

```
What is the user asking about?
|
+-- "Decline" (how much has it fallen from the low)
|   +-- Denominator = current price (larger value)
|
+-- "Upside" (how much room to rise to the high)
|   +-- Denominator = current price (smaller value)
|
+-- "Price Change" (how much has it changed vs past)
|   +-- Denominator = old value / baseline
|
+-- "QoQ" (how much has it changed vs previous period)
|   +-- Denominator = previous period value
|
+-- "YoY" (how much has it changed vs last year)
|   +-- Denominator = last year same period value
|
+-- "Ratio" (what portion of the total)
    +-- Direct division: part / total
```

---

## VI. Self-Check Checklist (Must Verify Before Generating Workflow)

Before generating any workflow containing "merge calculation", the Agent must check against:

- [ ] 1. Am I calculating "decline" or "price change"? The formulas are different!
- [ ] 2. Which step is the denominator? Does it match the formula reference table above?
- [ ] 3. If this is decline, is the denominator the step corresponding to **current price**?
- [ ] 4. If this is upside, is the denominator the step corresponding to **current price**?
- [ ] 5. If QoQ/YoY, is the denominator the step corresponding to **old value / previous / last year**?
- [ ] 6. Does the result need to be absolute value (decline and upside need positive output)?
- [ ] 7. Is there a skill available that returns the result directly, avoiding manual calculation?

---

## VII. Terminology Reference

| Term (CN) | Term (EN) | Description |
|---|---|---|
| 跌幅 | Decline Rate | (current - low) / current, benchmarked to current price |
| 涨幅 | Upside Potential | (high - current) / current, benchmarked to current price |
| 涨跌幅 | Price Change | (new - old) / old, benchmarked to old value |
| 最大回撤 | Max Drawdown | Maximum decline within an interval |
| 环比 | QoQ / MoM | Compared to previous period |
| 同比 | YoY | Compared to same period last year |
| 溢价率 | Premium Rate | (market_price - NAV) / NAV |
| 乖离率 | BIAS | (price - MA) / MA |
| PE | Price-to-Earnings | P/E ratio |
| PB | Price-to-Book | P/B ratio |
| PS | Price-to-Sales | P/S ratio |
| PEG | PE-to-Growth | PE / earnings growth rate |
| ROE | Return on Equity | Return on equity |
| MACD | Moving Average Convergence Divergence | - |
| KDJ | Stochastic Oscillator | - |
| BOLL | Bollinger Bands | - |
| RSI | Relative Strength Index | - |

---

> **Document Version**: v1.0
> **Last Updated**: 2026-03-31
> **Core Reminder**: Decline denominator = current price, Upside denominator = current price, Price Change denominator = old value.
>
> **Author**: ALIENWARE
