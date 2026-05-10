-------------------------------------------------------------------
-- ETF Data Query API - Complete Database Initialization Script
-- Includes: 16 base tables + API metadata table + 90+ skill definitions + test data
-------------------------------------------------------------------

-- ======================== Part 1: Metadata Tables ========================

DROP TABLE IF EXISTS api_metadata CASCADE;

CREATE TABLE api_metadata (
    api_id    SERIAL PRIMARY KEY,
    api_name  VARCHAR(200) NOT NULL UNIQUE,
    api_comment TEXT,
    api_type  VARCHAR(50) DEFAULT 'sql',
    api_sql   TEXT NOT NULL,
    agent     VARCHAR(50) DEFAULT '通用'
);

-- For existing DB upgrades (safe to run; errors on existing columns can be ignored)
-- ALTER TABLE api_metadata ADD COLUMN agent VARCHAR(50) DEFAULT 'common';

-- ======================== Call Log Table ========================

CREATE TABLE IF NOT EXISTS api_call_log (
    log_id     SERIAL PRIMARY KEY,
    call_time  TIMESTAMP DEFAULT NOW(),
    api_name   VARCHAR(200),
    params     TEXT,
    source_ip  VARCHAR(50)
);

-- User questions that don't match any skill (for later manual skill configuration)
CREATE TABLE IF NOT EXISTS unhandled_user_question (
    id            SERIAL PRIMARY KEY,
    created_at    TIMESTAMPTZ DEFAULT NOW(),
    username      VARCHAR(100) NOT NULL,
    user_question TEXT NOT NULL,
    chat_history  JSONB NOT NULL,
    asked_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_ip     VARCHAR(64),
    extra         JSONB
);
-- 已有数据库升级用（字段已存在时会报错可忽略）
-- ALTER TABLE unhandled_user_question ADD COLUMN username VARCHAR(100);
-- ALTER TABLE unhandled_user_question ADD COLUMN chat_history JSONB;
-- ALTER TABLE unhandled_user_question ADD COLUMN asked_at TIMESTAMPTZ DEFAULT NOW();
CREATE INDEX IF NOT EXISTS idx_unhandled_user_question_created_at
    ON unhandled_user_question (created_at DESC);

-- ======================== Part 2: DWD Base Data Tables ========================

CREATE SCHEMA IF NOT EXISTS dwd;

-- 2.1 Legacy tables (kept for compatibility)
CREATE TABLE IF NOT EXISTS dwd.table1 (
    stock     VARCHAR(50),
    init_date VARCHAR(50),
    price     NUMERIC
);

CREATE TABLE IF NOT EXISTS dwd.table2 (
    stock VARCHAR(50),
    price NUMERIC
);

-- 2.2 ETF日行情
CREATE TABLE IF NOT EXISTS dwd.etf_daily (
    stock         VARCHAR(50),
    trade_date    VARCHAR(20),
    open_price    NUMERIC,
    high          NUMERIC,
    low           NUMERIC,
    close_price   NUMERIC,
    volume        NUMERIC,
    amount        NUMERIC,
    turnover_rate NUMERIC
);

-- 2.3 ETF净值与溢价
CREATE TABLE IF NOT EXISTS dwd.etf_nav (
    stock        VARCHAR(50),
    trade_date   VARCHAR(20),
    nav          NUMERIC,
    premium_rate NUMERIC
);

-- 2.4 ETF规模
CREATE TABLE IF NOT EXISTS dwd.etf_scale (
    stock       VARCHAR(50),
    trade_date  VARCHAR(20),
    total_share NUMERIC,
    net_asset   NUMERIC,
    purchase    NUMERIC,
    redeem      NUMERIC
);

-- 2.5 ETF融资融券
CREATE TABLE IF NOT EXISTS dwd.etf_finance (
    stock          VARCHAR(50),
    trade_date     VARCHAR(20),
    margin_balance NUMERIC,
    margin_ratio   NUMERIC
);

-- 2.6 ETF分红
CREATE TABLE IF NOT EXISTS dwd.etf_dividend (
    stock             VARCHAR(50),
    ex_date           VARCHAR(20),
    dividend_per_unit NUMERIC
);

-- 2.7 ETF持有人结构
CREATE TABLE IF NOT EXISTS dwd.etf_holder (
    stock               VARCHAR(50),
    report_date         VARCHAR(20),
    holder_count        INTEGER,
    inst_ratio          NUMERIC,
    national_team_ratio NUMERIC,
    national_team_amount NUMERIC
);

-- 2.8 ETF持仓明细
CREATE TABLE IF NOT EXISTS dwd.etf_holding (
    stock         VARCHAR(50),
    report_date   VARCHAR(20),
    holding_stock VARCHAR(50),
    holding_name  VARCHAR(100),
    weight        NUMERIC,
    industry      VARCHAR(50),
    style         VARCHAR(50)
);

-- 2.9 ETF客户行为
CREATE TABLE IF NOT EXISTS dwd.etf_customer (
    stock         VARCHAR(50),
    trade_date    VARCHAR(20),
    build_count   INTEGER,
    add_count     INTEGER,
    reduce_count  INTEGER,
    clear_count   INTEGER,
    fav_count     INTEGER,
    new_fav_count INTEGER,
    search_count  INTEGER
);

-- 2.10 指数估值
CREATE TABLE IF NOT EXISTS dwd.idx_valuation (
    index_code        VARCHAR(50),
    trade_date        VARCHAR(20),
    pe                NUMERIC,
    pb                NUMERIC,
    ps                NUMERIC,
    peg               NUMERIC,
    roe               NUMERIC,
    dividend_yield_ttm NUMERIC,
    pe_pct5y          NUMERIC,
    pb_pct5y          NUMERIC,
    ps_pct5y          NUMERIC,
    peg_pct5y         NUMERIC,
    roe_pct5y         NUMERIC,
    dy_pct5y          NUMERIC
);

-- 2.11 指数基本面
CREATE TABLE IF NOT EXISTS dwd.idx_fundamental (
    index_code          VARCHAR(50),
    report_date         VARCHAR(20),
    net_profit          NUMERIC,
    net_profit_qoq      NUMERIC,
    net_profit_a_ratio   NUMERIC,
    forecast_profit     NUMERIC,
    forecast_yoy        NUMERIC,
    forecast_mom_change NUMERIC
);

-- 2.12 指数成分股
CREATE TABLE IF NOT EXISTS dwd.idx_component (
    index_code VARCHAR(50),
    trade_date VARCHAR(20),
    stock_code VARCHAR(50),
    weight     NUMERIC
);

-- 2.13 指数成分股统计
CREATE TABLE IF NOT EXISTS dwd.idx_component_stat (
    index_code         VARCHAR(50),
    trade_date         VARCHAR(20),
    total_mv           NUMERIC,
    mv_a_ratio         NUMERIC,
    avg_mv             NUMERIC,
    amount             NUMERIC,
    amount_a_ratio     NUMERIC,
    amount_a_ratio_qoq NUMERIC,
    new_high_ratio     NUMERIC,
    top10_concentration NUMERIC,
    margin_balance     NUMERIC,
    margin_mv_ratio    NUMERIC,
    margin_change      NUMERIC,
    margin_growth      NUMERIC,
    research_count     INTEGER,
    research_people    INTEGER,
    research_qoq       NUMERIC,
    unlisted_etf_scale NUMERIC
);

-- 2.14 指数跟踪ETF
CREATE TABLE IF NOT EXISTS dwd.idx_tracking (
    index_code   VARCHAR(50),
    trade_date   VARCHAR(20),
    etf_count    INTEGER,
    total_scale  NUMERIC,
    net_purchase NUMERIC
);

-- 2.15 指数公募持仓
CREATE TABLE IF NOT EXISTS dwd.idx_fund_holding (
    index_code       VARCHAR(50),
    report_date      VARCHAR(20),
    holding_mv       NUMERIC,
    holding_ratio    NUMERIC,
    holding_pct_rank NUMERIC
);

-- 2.16 ETF跟踪质量
CREATE TABLE IF NOT EXISTS dwd.etf_tracking (
    stock                VARCHAR(50),
    trade_date           VARCHAR(20),
    tracking_error       NUMERIC,
    excess_return        NUMERIC,
    annual_return_1y     NUMERIC,
    annual_return_3y     NUMERIC,
    annual_return_5y     NUMERIC,
    dividend_count_1y    INTEGER,
    annual_dividend_rate_1y NUMERIC
);

-- 2.17 ETF/指数风格分析
CREATE TABLE IF NOT EXISTS dwd.etf_style (
    stock       VARCHAR(50),
    report_date VARCHAR(20),
    style_type  VARCHAR(50),
    style_data  JSONB
);


-- ======================== Part 3: API Metadata (90+ skill definitions) ========================

-- -------- Category 1: Market & Trend (api_id 1-15) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(1, '查询ETF产品的当前价格',
 '参数1：ETF产品代码，格式形如"A/B/C"',
 'sql',
 'SELECT price FROM dwd.table1 WHERE stock=$1 ORDER BY init_date DESC LIMIT 1'),

(2, '查询ETF产品的前期最高价格',
 '参数1：ETF产品代码',
 'sql',
 'SELECT price FROM dwd.table2 WHERE stock=$1'),

(3, '查询ETF产品的前期最低价格',
 '参数1：ETF产品代码，参数2：统计开始日期(如20260901)',
 'sql',
 'SELECT min(price) AS min_price FROM dwd.table1 WHERE stock=$1 AND init_date>=$2'),

(4, '查询ETF产品涨跌幅',
 '参数1：ETF产品代码，参数2：统计天数N。返回近N日涨跌幅',
 'sql',
 'SELECT (t1.close_price - t2.close_price) / t2.close_price AS change_rate
  FROM (SELECT close_price FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT close_price FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1 OFFSET $2) t2'),

(5, '查询ETF产品最大回撤',
 '参数1：ETF产品代码，参数2：统计开始日期。返回区间最大回撤比例',
 'sql',
 'SELECT ROUND(1.0 - MIN(close_price) / MAX(max_so_far), 6) AS max_drawdown
  FROM (SELECT close_price, MAX(close_price) OVER (ORDER BY trade_date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS max_so_far
        FROM dwd.etf_daily WHERE stock=$1 AND trade_date>=$2) sub'),

(6, '查询ETF产品距离前期最高点涨幅',
 '参数1：ETF产品代码。返回(前期最高-当前价)/当前价',
 'sql',
 'SELECT ROUND((t2.price - t1.close_price) / t1.close_price, 6) AS upside
  FROM (SELECT close_price FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT price FROM dwd.table2 WHERE stock=$1) t2'),

(7, '查询ETF产品距离前期最低点跌幅',
 '参数1：ETF产品代码，参数2：统计开始日期。返回(当前价-前期最低)/当前价',
 'sql',
 'SELECT ROUND((t1.close_price - t2.min_p) / t1.close_price, 6) AS decline
  FROM (SELECT close_price FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT MIN(close_price) AS min_p FROM dwd.etf_daily WHERE stock=$1 AND trade_date>=$2) t2'),

(8, '查询ETF产品已连涨天数',
 '参数1：ETF产品代码。从最近交易日向前统计连续上涨天数',
 'sql',
 'WITH ranked AS (
    SELECT trade_date, close_price,
           LAG(close_price) OVER (ORDER BY trade_date) AS prev_close
    FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC
  )
  SELECT COUNT(*) AS consecutive_up_days
  FROM (SELECT *, ROW_NUMBER() OVER (ORDER BY trade_date DESC) AS rn FROM ranked WHERE close_price > prev_close) sub
  WHERE rn = (SELECT COUNT(*) FROM ranked r2
              WHERE r2.trade_date >= sub.trade_date AND r2.close_price > r2.prev_close)'),

(9, '查询ETF产品连涨累计涨幅',
 '参数1：ETF产品代码。连涨期间的累计涨幅',
 'sql',
 'WITH daily AS (
    SELECT trade_date, close_price,
           LAG(close_price) OVER (ORDER BY trade_date) AS prev_close
    FROM dwd.etf_daily WHERE stock=$1
  ), streak AS (
    SELECT *, SUM(CASE WHEN close_price <= prev_close THEN 1 ELSE 0 END) OVER (ORDER BY trade_date DESC) AS grp
    FROM daily
  )
  SELECT ROUND((MAX(close_price) - MIN(prev_close)) / MIN(prev_close), 6) AS cum_gain
  FROM streak WHERE grp = 0 AND prev_close IS NOT NULL'),

(10, '查询ETF产品已连跌天数',
 '参数1：ETF产品代码',
 'sql',
 'WITH ranked AS (
    SELECT trade_date, close_price,
           LAG(close_price) OVER (ORDER BY trade_date) AS prev_close
    FROM dwd.etf_daily WHERE stock=$1
  ), streak AS (
    SELECT *, SUM(CASE WHEN close_price >= prev_close THEN 1 ELSE 0 END) OVER (ORDER BY trade_date DESC) AS grp
    FROM ranked WHERE prev_close IS NOT NULL
  )
  SELECT COUNT(*) AS consecutive_down_days FROM streak WHERE grp = 0'),

(11, '查询ETF产品连跌累计跌幅',
 '参数1：ETF产品代码。连跌期间的累计跌幅(正数)',
 'sql',
 'WITH daily AS (
    SELECT trade_date, close_price,
           LAG(close_price) OVER (ORDER BY trade_date) AS prev_close
    FROM dwd.etf_daily WHERE stock=$1
  ), streak AS (
    SELECT *, SUM(CASE WHEN close_price >= prev_close THEN 1 ELSE 0 END) OVER (ORDER BY trade_date DESC) AS grp
    FROM daily WHERE prev_close IS NOT NULL
  )
  SELECT ROUND(ABS((MIN(close_price) - MAX(prev_close)) / MAX(prev_close)), 6) AS cum_decline
  FROM streak WHERE grp = 0'),

(12, '查询ETF产品近期创新高次数',
 '参数1：ETF产品代码，参数2：统计天数N',
 'sql',
 'WITH recent AS (
    SELECT close_price, MAX(close_price) OVER (ORDER BY trade_date ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING) AS prev_max
    FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT $2
  )
  SELECT COUNT(*) AS new_high_count FROM recent WHERE close_price > prev_max'),

(13, '查询ETF产品移动平均线',
 '参数1：ETF产品代码，参数2：均线天数(如5/10/20/60)',
 'indicator',
 '{"indicator":"MA","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(14, '查询指数移动平均值',
 '参数1：指数代码，参数2：均线天数',
 'indicator',
 '{"indicator":"MA","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(15, '查询ETF产品净申购份额',
 '参数1：ETF产品代码。返回最新净申购份额(申购-赎回)',
 'sql',
 'SELECT (purchase - redeem) AS net_purchase FROM dwd.etf_scale WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 2: Scale & Capital Flow (api_id 16-23) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(16, '查询ETF规模',
 '参数1：ETF产品代码。返回最新净资产规模(亿元)',
 'sql',
 'SELECT net_asset FROM dwd.etf_scale WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(17, '查询ETF成交金额',
 '参数1：ETF产品代码。返回最新日成交金额',
 'sql',
 'SELECT amount FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(18, '查询ETF成交金额环比',
 '参数1：ETF产品代码。返回最近两日成交金额环比变化率',
 'sql',
 'SELECT ROUND((t1.amount - t2.amount) / t2.amount, 6) AS amount_qoq
  FROM (SELECT amount FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT amount FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1 OFFSET 1) t2'),

(19, '查询ETF溢价率',
 '参数1：ETF产品代码。返回最新溢价率',
 'sql',
 'SELECT premium_rate FROM dwd.etf_nav WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(20, '查询ETF溢价率变化',
 '参数1：ETF产品代码。返回溢价率较前日变化',
 'sql',
 'SELECT ROUND(t1.premium_rate - t2.premium_rate, 6) AS premium_change
  FROM (SELECT premium_rate FROM dwd.etf_nav WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT premium_rate FROM dwd.etf_nav WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1 OFFSET 1) t2'),

(21, '查询ETF换手率',
 '参数1：ETF产品代码。返回最新换手率',
 'sql',
 'SELECT turnover_rate FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(22, '查询ETF持有人数',
 '参数1：ETF产品代码。返回最新持有人数量',
 'sql',
 'SELECT holder_count FROM dwd.etf_holder WHERE stock=$1 ORDER BY report_date DESC LIMIT 1'),

(23, '查询ETF净申购份额_规模',
 '参数1：ETF产品代码。返回最新申购和赎回份额明细',
 'sql',
 'SELECT purchase, redeem, (purchase - redeem) AS net_purchase FROM dwd.etf_scale WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 3: Margin Trading (api_id 24-31) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(24, '查询ETF融资余额',
 '参数1：ETF产品代码',
 'sql',
 'SELECT margin_balance FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(25, '查询ETF融资占规模比例',
 '参数1：ETF产品代码',
 'sql',
 'SELECT margin_ratio FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(26, '查询ETF融资余额变化',
 '参数1：ETF产品代码。返回最近两日融资余额变化',
 'sql',
 'SELECT ROUND(t1.margin_balance - t2.margin_balance, 4) AS margin_change
  FROM (SELECT margin_balance FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT margin_balance FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1 OFFSET 1) t2'),

(27, '查询ETF融资余额增幅',
 '参数1：ETF产品代码。返回融资余额环比增幅',
 'sql',
 'SELECT ROUND((t1.margin_balance - t2.margin_balance) / t2.margin_balance, 6) AS margin_growth
  FROM (SELECT margin_balance FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1) t1,
       (SELECT margin_balance FROM dwd.etf_finance WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1 OFFSET 1) t2'),

(28, '查询指数成分融资余额',
 '参数1：指数代码',
 'sql',
 'SELECT margin_balance FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(29, '查询指数成分融资占流通市值比例',
 '参数1：指数代码',
 'sql',
 'SELECT margin_mv_ratio FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(30, '查询指数成分融资余额变化',
 '参数1：指数代码',
 'sql',
 'SELECT margin_change FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(31, '查询指数成分融资余额增幅',
 '参数1：指数代码',
 'sql',
 'SELECT margin_growth FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 4: Performance Tracking (api_id 32-37) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(32, '查询ETF跟踪误差',
 '参数1：ETF产品代码',
 'sql',
 'SELECT tracking_error FROM dwd.etf_tracking WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(33, '查询ETF超额收益',
 '参数1：ETF产品代码',
 'sql',
 'SELECT excess_return FROM dwd.etf_tracking WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(34, '查询ETF近1年分红次数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT dividend_count_1y FROM dwd.etf_tracking WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(35, '查询ETF近1年年化分红率',
 '参数1：ETF产品代码',
 'sql',
 'SELECT annual_dividend_rate_1y FROM dwd.etf_tracking WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(36, '查询ETF年化收益率',
 '参数1：ETF产品代码，参数2：年限(1/3/5)',
 'sql',
 'SELECT CASE WHEN $2=''1'' THEN annual_return_1y WHEN $2=''3'' THEN annual_return_3y WHEN $2=''5'' THEN annual_return_5y END AS annual_return
  FROM dwd.etf_tracking WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(37, '查询ETF分红明细',
 '参数1：ETF产品代码。返回分红记录列表',
 'sql',
 'SELECT ex_date, dividend_per_unit FROM dwd.etf_dividend WHERE stock=$1 ORDER BY ex_date DESC LIMIT 10')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 5: Valuation & Fundamentals (api_id 38-55) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(38, '查询指数PE',
 '参数1：指数代码',
 'sql',
 'SELECT pe FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(39, '查询指数PE近5年分位',
 '参数1：指数代码',
 'sql',
 'SELECT pe_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(40, '查询指数PB',
 '参数1：指数代码',
 'sql',
 'SELECT pb FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(41, '查询指数PB近5年分位',
 '参数1：指数代码',
 'sql',
 'SELECT pb_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(42, '查询指数PEG',
 '参数1：指数代码',
 'sql',
 'SELECT peg FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(43, '查询指数PEG近5年分位',
 '参数1：指数代码',
 'sql',
 'SELECT peg_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(44, '查询指数PS',
 '参数1：指数代码',
 'sql',
 'SELECT ps FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(45, '查询指数PS近5年分位',
 '参数1：指数代码',
 'sql',
 'SELECT ps_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(46, '查询指数ROE',
 '参数1：指数代码',
 'sql',
 'SELECT roe FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(47, '查询指数ROE近5年分位',
 '参数1：指数代码',
 'sql',
 'SELECT roe_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(48, '查询指数股息率TTM',
 '参数1：指数代码',
 'sql',
 'SELECT dividend_yield_ttm FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(49, '查询指数股息率分位数',
 '参数1：指数代码',
 'sql',
 'SELECT dy_pct5y FROM dwd.idx_valuation WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(50, '查询指数归母净利润',
 '参数1：指数代码',
 'sql',
 'SELECT net_profit FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(51, '查询指数归母净利润环比',
 '参数1：指数代码',
 'sql',
 'SELECT net_profit_qoq FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(52, '查询指数归母净利润占A股比例',
 '参数1：指数代码',
 'sql',
 'SELECT net_profit_a_ratio FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(53, '查询指数本年预测净利润',
 '参数1：指数代码',
 'sql',
 'SELECT forecast_profit FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(54, '查询指数本年预测净利润同比',
 '参数1：指数代码',
 'sql',
 'SELECT forecast_yoy FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(55, '查询指数本年预测净利润较上月变动',
 '参数1：指数代码',
 'sql',
 'SELECT forecast_mom_change FROM dwd.idx_fundamental WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 6: Holding Structure (api_id 56-65) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(56, '查询ETF国家队持仓占比',
 '参数1：ETF产品代码',
 'sql',
 'SELECT national_team_ratio FROM dwd.etf_holder WHERE stock=$1 ORDER BY report_date DESC LIMIT 1'),

(57, '查询ETF国家队持仓金额',
 '参数1：ETF产品代码',
 'sql',
 'SELECT national_team_amount FROM dwd.etf_holder WHERE stock=$1 ORDER BY report_date DESC LIMIT 1'),

(58, '查询ETF机构持仓占比',
 '参数1：ETF产品代码',
 'sql',
 'SELECT inst_ratio FROM dwd.etf_holder WHERE stock=$1 ORDER BY report_date DESC LIMIT 1'),

(59, '查询ETF前十大持仓',
 '参数1：ETF产品代码。返回前十大重仓股及权重(多行)',
 'sql',
 'SELECT holding_stock, holding_name, weight, industry FROM dwd.etf_holding WHERE stock=$1 ORDER BY weight DESC LIMIT 10'),

(60, '查询ETF行业权重分布',
 '参数1：ETF产品代码。按行业汇总权重',
 'sql',
 'SELECT industry, SUM(weight) AS total_weight FROM dwd.etf_holding WHERE stock=$1 GROUP BY industry ORDER BY total_weight DESC'),

(61, '查询ETF基金持仓分析',
 '参数1：ETF产品代码。返回全部持仓明细',
 'sql',
 'SELECT holding_stock, holding_name, weight, industry, style FROM dwd.etf_holding WHERE stock=$1 ORDER BY weight DESC'),

(62, '查询ETF机构持仓占比_详情',
 '参数1：ETF产品代码。返回机构持仓占比及持有人数',
 'sql',
 'SELECT inst_ratio, holder_count FROM dwd.etf_holder WHERE stock=$1 ORDER BY report_date DESC LIMIT 1'),

(63, '查询指数公募持仓市值',
 '参数1：指数代码',
 'sql',
 'SELECT holding_mv FROM dwd.idx_fund_holding WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(64, '查询指数成分公募持仓市值占比',
 '参数1：指数代码',
 'sql',
 'SELECT holding_ratio FROM dwd.idx_fund_holding WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1'),

(65, '查询指数成分公募持仓市值占比分位',
 '参数1：指数代码',
 'sql',
 'SELECT holding_pct_rank FROM dwd.idx_fund_holding WHERE index_code=$1 ORDER BY report_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 7: Constituent Stock Behavior (api_id 66-80) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(66, '查询指数成分市值',
 '参数1：指数代码',
 'sql',
 'SELECT total_mv FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(67, '查询指数成分市值占A股比例',
 '参数1：指数代码',
 'sql',
 'SELECT mv_a_ratio FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(68, '查询指数成分股平均市值',
 '参数1：指数代码',
 'sql',
 'SELECT avg_mv FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(69, '查询指数成分成交金额',
 '参数1：指数代码',
 'sql',
 'SELECT amount FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(70, '查询指数成分成交金额占A股比例',
 '参数1：指数代码',
 'sql',
 'SELECT amount_a_ratio FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(71, '查询指数成分成交金额占A股比例环比',
 '参数1：指数代码',
 'sql',
 'SELECT amount_a_ratio_qoq FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(72, '查询指数成分股新高占比',
 '参数1：指数代码',
 'sql',
 'SELECT new_high_ratio FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(73, '查询指数成分前十大集中度',
 '参数1：指数代码',
 'sql',
 'SELECT top10_concentration FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(74, '查询指数成分已成立未上市ETF规模合计',
 '参数1：指数代码',
 'sql',
 'SELECT unlisted_etf_scale FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(75, '查询指数成分机构调研次数',
 '参数1：指数代码',
 'sql',
 'SELECT research_count FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(76, '查询指数成分机构调研参与方人次',
 '参数1：指数代码',
 'sql',
 'SELECT research_people FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(77, '查询指数成分机构调研次数环比',
 '参数1：指数代码',
 'sql',
 'SELECT research_qoq FROM dwd.idx_component_stat WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(78, '查询指数跟踪ETF产品数量',
 '参数1：指数代码',
 'sql',
 'SELECT etf_count FROM dwd.idx_tracking WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(79, '查询指数跟踪ETF规模合计',
 '参数1：指数代码',
 'sql',
 'SELECT total_scale FROM dwd.idx_tracking WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1'),

(80, '查询指数跟踪ETF净申购合计',
 '参数1：指数代码',
 'sql',
 'SELECT net_purchase FROM dwd.idx_tracking WHERE index_code=$1 ORDER BY trade_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 8: Customer Behavior (api_id 81-87) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(81, '查询ETF建仓客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT build_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(82, '查询ETF加仓客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT add_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(83, '查询ETF减仓客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT reduce_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(84, '查询ETF清仓客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT clear_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(85, '查询ETF自选客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT fav_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(86, '查询ETF新增自选客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT new_fav_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1'),

(87, '查询ETF搜索客户数',
 '参数1：ETF产品代码',
 'sql',
 'SELECT search_count FROM dwd.etf_customer WHERE stock=$1 ORDER BY trade_date DESC LIMIT 1')

ON CONFLICT (api_id) DO NOTHING;


-- -------- Category 9: Technical Indicators (api_id 88-100) --------

INSERT INTO api_metadata (api_id, api_name, api_comment, api_type, api_sql)
VALUES
(88, '查询指数量价指标_乖离率',
 '参数1：产品/指数代码，参数2：均线天数',
 'indicator',
 '{"indicator":"BIAS","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(89, '查询指数量价连续指标_创最近N天最值',
 '参数1：产品/指数代码，参数2：统计天数N。返回最近N天内最高价和最低价',
 'sql',
 'SELECT MAX(high) AS max_high, MIN(low) AS min_low FROM (SELECT high, low FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT $2) sub'),

(90, '查询指数量价指标_同向涨跌',
 '参数1：产品/指数代码，参数2：连续天数N。检查最近N天是否同向涨跌',
 'sql',
 'WITH daily AS (
    SELECT close_price, LAG(close_price) OVER (ORDER BY trade_date) AS prev_close
    FROM dwd.etf_daily WHERE stock=$1 ORDER BY trade_date DESC LIMIT $2
  )
  SELECT
    COUNT(*) FILTER (WHERE close_price > prev_close) AS up_days,
    COUNT(*) FILTER (WHERE close_price < prev_close) AS down_days,
    COUNT(*) FILTER (WHERE close_price = prev_close) AS flat_days
  FROM daily WHERE prev_close IS NOT NULL'),

(91, '查询指数量价指标_均线变化率',
 '参数1：产品/指数代码，参数2：均线天数。返回均线的变化率',
 'indicator',
 '{"indicator":"MA","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(92, '查询指数量价指标_指数均线变化率',
 '参数1：指数代码，参数2：均线天数',
 'indicator',
 '{"indicator":"MA","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(93, '查询指数技术指标_MACD',
 '参数1：产品/指数代码。返回DIF、DEA、MACD柱值',
 'indicator',
 '{"indicator":"MACD","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(94, '查询指数技术指标_KDJ',
 '参数1：产品/指数代码。返回K、D、J值',
 'indicator',
 '{"indicator":"KDJ","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date","high_field":"high","low_field":"low"}'),

(95, '查询指数技术指标_BOLL',
 '参数1：产品/指数代码。返回上轨、中轨、下轨',
 'indicator',
 '{"indicator":"BOLL","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(96, '查询指数技术指标_RSI',
 '参数1：产品/指数代码，参数2：RSI周期(默认14)',
 'indicator',
 '{"indicator":"RSI","source_table":"dwd.etf_daily","code_field":"stock","price_field":"close_price","date_field":"trade_date"}'),

(97, '查询指数成分股权重合成指标',
 '参数1：指数代码。返回成分股权重前十',
 'sql',
 'SELECT stock_code, weight FROM dwd.idx_component WHERE index_code=$1 ORDER BY weight DESC LIMIT 10'),

(98, '查询ETF基金行业风格权重表',
 '参数1：ETF产品代码',
 'sql',
 'SELECT style_type, style_data FROM dwd.etf_style WHERE stock=$1 AND style_type=''行业'' ORDER BY report_date DESC LIMIT 1'),

(99, '查询指数持仓风格分析',
 '参数1：指数/ETF代码',
 'sql',
 'SELECT style_type, style_data FROM dwd.etf_style WHERE stock=$1 AND style_type=''风格'' ORDER BY report_date DESC LIMIT 1'),

(100, '查询指数行业风格权重表',
 '参数1：指数/ETF代码。返回所有风格分析',
 'sql',
 'SELECT style_type, style_data FROM dwd.etf_style WHERE stock=$1 ORDER BY report_date DESC')

ON CONFLICT (api_id) DO NOTHING;


-- ======================== Part 4: Test Data ========================

-- 4.1 Legacy table data (kept)
TRUNCATE TABLE dwd.table1;
TRUNCATE TABLE dwd.table2;

INSERT INTO dwd.table1 (stock, init_date, price) VALUES
('A', '20260101', 10.5), ('A', '20260105', 12.8),
('B', '20260101', 8.0),  ('B', '20260105', 9.5),
('C', '20260901', 3.0),  ('C', '20260910', 3.5), ('C', '20260920', 4.0),
('D', '20260901', 4.0),  ('D', '20260910', 4.5), ('D', '20260920', 5.0),
('T', '20260101', 7.0),  ('T', '20260105', 7.5);

INSERT INTO dwd.table2 (stock, price) VALUES
('A', 15.0), ('C', 9.9), ('D', 6.0), ('T', 8.0);


-- 4.2 ETF日行情数据
TRUNCATE TABLE dwd.etf_daily;
INSERT INTO dwd.etf_daily (stock, trade_date, open_price, high, low, close_price, volume, amount, turnover_rate) VALUES
('A', '20260915', 11.8, 12.2, 11.5, 12.0, 1500000, 18000000, 2.5),
('A', '20260916', 12.0, 12.5, 11.9, 12.3, 1600000, 19680000, 2.7),
('A', '20260917', 12.3, 12.8, 12.1, 12.5, 1800000, 22500000, 3.0),
('A', '20260918', 12.5, 12.9, 12.3, 12.8, 2000000, 25600000, 3.3),
('A', '20260919', 12.8, 13.0, 12.6, 12.7, 1700000, 21590000, 2.8),
('C', '20260915', 3.5,  3.7,  3.4,  3.6,  800000,  2880000,  1.8),
('C', '20260916', 3.6,  3.8,  3.5,  3.7,  850000,  3145000,  1.9),
('C', '20260917', 3.7,  3.9,  3.6,  3.8,  900000,  3420000,  2.0),
('C', '20260918', 3.8,  4.0,  3.7,  3.9,  950000,  3705000,  2.1),
('C', '20260919', 3.9,  4.1,  3.8,  4.0,  1000000, 4000000,  2.2),
('D', '20260915', 4.3,  4.5,  4.2,  4.4,  600000,  2640000,  1.5),
('D', '20260916', 4.4,  4.6,  4.3,  4.5,  620000,  2790000,  1.6),
('D', '20260917', 4.5,  4.7,  4.4,  4.6,  650000,  2990000,  1.7),
('D', '20260918', 4.6,  4.8,  4.5,  4.7,  680000,  3196000,  1.8),
('D', '20260919', 4.7,  5.0,  4.6,  5.0,  750000,  3750000,  2.0),
('B', '20260915', 9.0,  9.3,  8.9,  9.2,  1200000, 11040000, 2.1),
('B', '20260916', 9.2,  9.4,  9.0,  9.1,  1100000, 10010000, 1.9),
('B', '20260917', 9.1,  9.5,  9.0,  9.4,  1300000, 12220000, 2.3),
('B', '20260918', 9.4,  9.6,  9.2,  9.5,  1400000, 13300000, 2.5),
('B', '20260919', 9.5,  9.5,  9.1,  9.3,  1250000, 11625000, 2.2),
('T', '20260915', 7.1,  7.3,  7.0,  7.2,  500000,  3600000,  1.2),
('T', '20260916', 7.2,  7.4,  7.1,  7.3,  520000,  3796000,  1.3),
('T', '20260917', 7.3,  7.5,  7.2,  7.4,  540000,  3996000,  1.4),
('T', '20260918', 7.4,  7.6,  7.3,  7.5,  560000,  4200000,  1.5),
('T', '20260919', 7.5,  7.5,  7.2,  7.3,  530000,  3869000,  1.3);


-- 4.3 ETF净值与溢价
TRUNCATE TABLE dwd.etf_nav;
INSERT INTO dwd.etf_nav (stock, trade_date, nav, premium_rate) VALUES
('A', '20260918', 12.75, 0.0039), ('A', '20260919', 12.68, 0.0016),
('C', '20260918', 3.88,  0.0052), ('C', '20260919', 3.97,  0.0076),
('D', '20260918', 4.68,  0.0043), ('D', '20260919', 4.98,  0.0040);


-- 4.4 ETF规模
TRUNCATE TABLE dwd.etf_scale;
INSERT INTO dwd.etf_scale (stock, trade_date, total_share, net_asset, purchase, redeem) VALUES
('A', '20260918', 50000000, 6.38, 2000000, 1500000),
('A', '20260919', 50500000, 6.41, 1800000, 1300000),
('C', '20260918', 30000000, 1.16, 800000,  500000),
('C', '20260919', 30300000, 1.21, 900000,  600000),
('D', '20260918', 20000000, 0.94, 400000,  350000),
('D', '20260919', 20050000, 1.00, 500000,  450000);


-- 4.5 ETF融资融券
TRUNCATE TABLE dwd.etf_finance;
INSERT INTO dwd.etf_finance (stock, trade_date, margin_balance, margin_ratio) VALUES
('A', '20260918', 3200.50, 0.0502), ('A', '20260919', 3350.80, 0.0523),
('C', '20260918', 580.20,  0.0500), ('C', '20260919', 610.50,  0.0505);


-- 4.6 ETF分红
TRUNCATE TABLE dwd.etf_dividend;
INSERT INTO dwd.etf_dividend (stock, ex_date, dividend_per_unit) VALUES
('A', '20260301', 0.05), ('A', '20260601', 0.06), ('A', '20260901', 0.05),
('C', '20260601', 0.02);


-- 4.7 ETF持有人
TRUNCATE TABLE dwd.etf_holder;
INSERT INTO dwd.etf_holder (stock, report_date, holder_count, inst_ratio, national_team_ratio, national_team_amount) VALUES
('A', '20260630', 125000, 0.35, 0.08, 5104.00),
('C', '20260630', 45000,  0.25, 0.05, 580.00),
('D', '20260630', 32000,  0.20, 0.03, 282.00);


-- 4.8 ETF持仓明细
TRUNCATE TABLE dwd.etf_holding;
INSERT INTO dwd.etf_holding (stock, report_date, holding_stock, holding_name, weight, industry, style) VALUES
('A', '20260630', '600519', '贵州茅台', 9.80, '食品饮料', '大盘价值'),
('A', '20260630', '000858', '五粮液',   7.50, '食品饮料', '大盘价值'),
('A', '20260630', '000568', '泸州老窖', 5.20, '食品饮料', '大盘价值'),
('A', '20260630', '002304', '洋河股份', 4.80, '食品饮料', '大盘价值'),
('A', '20260630', '000596', '古井贡酒', 4.30, '食品饮料', '中盘成长'),
('A', '20260630', '600809', '山西汾酒', 4.10, '食品饮料', '大盘成长'),
('A', '20260630', '603369', '今世缘',   3.50, '食品饮料', '中盘价值'),
('A', '20260630', '000799', '酒鬼酒',   2.80, '食品饮料', '小盘成长'),
('A', '20260630', '600600', '青岛啤酒', 2.50, '食品饮料', '大盘价值'),
('A', '20260630', '603288', '海天味业', 2.30, '食品饮料', '大盘价值'),
('C', '20260630', '300750', '宁德时代', 15.00, '电力设备', '大盘成长'),
('C', '20260630', '002594', '比亚迪',   10.50, '汽车',     '大盘成长'),
('C', '20260630', '601012', '隆基绿能', 6.80,  '电力设备', '大盘价值'),
('C', '20260630', '300274', '阳光电源', 5.50,  '电力设备', '中盘成长'),
('C', '20260630', '002459', '晶澳科技', 4.20,  '电力设备', '中盘成长');


-- 4.9 ETF客户行为
TRUNCATE TABLE dwd.etf_customer;
INSERT INTO dwd.etf_customer (stock, trade_date, build_count, add_count, reduce_count, clear_count, fav_count, new_fav_count, search_count) VALUES
('A', '20260918', 320,  580,  210, 85,  15000, 450, 2800),
('A', '20260919', 350,  620,  195, 78,  15200, 480, 3100),
('C', '20260918', 180,  290,  120, 45,  8000,  220, 1500),
('C', '20260919', 210,  340,  105, 38,  8200,  260, 1800),
('D', '20260918', 95,   150,  80,  30,  4500,  110, 800),
('D', '20260919', 110,  175,  72,  25,  4600,  130, 950);


-- 4.10 指数估值
TRUNCATE TABLE dwd.idx_valuation;
INSERT INTO dwd.idx_valuation (index_code, trade_date, pe, pb, ps, peg, roe, dividend_yield_ttm, pe_pct5y, pb_pct5y, ps_pct5y, peg_pct5y, roe_pct5y, dy_pct5y) VALUES
('IDX001', '20260919', 25.30, 3.80, 2.10, 1.20, 15.02, 2.35, 0.45, 0.55, 0.40, 0.38, 0.60, 0.52),
('IDX002', '20260919', 18.50, 2.20, 1.50, 0.85, 11.80, 3.10, 0.30, 0.35, 0.28, 0.25, 0.42, 0.68);


-- 4.11 指数基本面
TRUNCATE TABLE dwd.idx_fundamental;
INSERT INTO dwd.idx_fundamental (index_code, report_date, net_profit, net_profit_qoq, net_profit_a_ratio, forecast_profit, forecast_yoy, forecast_mom_change) VALUES
('IDX001', '20260630', 8500.00, 0.0520, 0.0380, 18200.00, 0.1200, 0.0080),
('IDX002', '20260630', 12300.00, 0.0310, 0.0550, 25800.00, 0.0850, -0.0120);


-- 4.12 指数成分股
TRUNCATE TABLE dwd.idx_component;
INSERT INTO dwd.idx_component (index_code, trade_date, stock_code, weight) VALUES
('IDX001', '20260919', '600519', 12.50), ('IDX001', '20260919', '000858', 8.30),
('IDX001', '20260919', '000568', 6.20),  ('IDX001', '20260919', '002304', 5.80),
('IDX001', '20260919', '000596', 5.10),  ('IDX001', '20260919', '600809', 4.80),
('IDX001', '20260919', '603369', 3.90),  ('IDX001', '20260919', '000799', 3.20),
('IDX001', '20260919', '600600', 2.80),  ('IDX001', '20260919', '603288', 2.50),
('IDX002', '20260919', '300750', 18.00), ('IDX002', '20260919', '002594', 12.80),
('IDX002', '20260919', '601012', 7.50),  ('IDX002', '20260919', '300274', 6.30),
('IDX002', '20260919', '002459', 5.00);


-- 4.13 指数成分股统计
TRUNCATE TABLE dwd.idx_component_stat;
INSERT INTO dwd.idx_component_stat (index_code, trade_date, total_mv, mv_a_ratio, avg_mv, amount, amount_a_ratio, amount_a_ratio_qoq, new_high_ratio, top10_concentration, margin_balance, margin_mv_ratio, margin_change, margin_growth, research_count, research_people, research_qoq, unlisted_etf_scale) VALUES
('IDX001', '20260919', 58000.00, 0.062, 5800.00, 850.00, 0.045, 0.012, 0.15, 0.55, 4200.00, 0.072, 150.00, 0.037, 42, 186, 0.08, 12.50),
('IDX002', '20260919', 95000.00, 0.102, 6333.33, 1520.00, 0.081, -0.005, 0.22, 0.49, 7800.00, 0.082, -200.00, -0.025, 68, 320, -0.05, 25.80);


-- 4.14 指数跟踪ETF
TRUNCATE TABLE dwd.idx_tracking;
INSERT INTO dwd.idx_tracking (index_code, trade_date, etf_count, total_scale, net_purchase) VALUES
('IDX001', '20260919', 8,  52.30, 3.50),
('IDX002', '20260919', 12, 185.60, -5.20);


-- 4.15 指数公募持仓
TRUNCATE TABLE dwd.idx_fund_holding;
INSERT INTO dwd.idx_fund_holding (index_code, report_date, holding_mv, holding_ratio, holding_pct_rank) VALUES
('IDX001', '20260630', 3200.00, 0.055, 0.62),
('IDX002', '20260630', 8500.00, 0.089, 0.78);


-- 4.16 ETF跟踪质量
TRUNCATE TABLE dwd.etf_tracking;
INSERT INTO dwd.etf_tracking (stock, trade_date, tracking_error, excess_return, annual_return_1y, annual_return_3y, annual_return_5y, dividend_count_1y, annual_dividend_rate_1y) VALUES
('A', '20260919', 0.0012, 0.0035, 0.1520, 0.0820, 0.0650, 3, 0.0125),
('C', '20260919', 0.0018, -0.0015, 0.2800, 0.1200, NULL, 1, 0.0050),
('D', '20260919', 0.0015, 0.0022, 0.1950, 0.0950, 0.0720, 2, 0.0085);


-- 4.17 ETF/指数风格分析
TRUNCATE TABLE dwd.etf_style;
INSERT INTO dwd.etf_style (stock, report_date, style_type, style_data) VALUES
('A', '20260630', '行业', '{"食品饮料": 85.5, "商贸零售": 8.2, "农林牧渔": 3.8, "其他": 2.5}'),
('A', '20260630', '风格', '{"大盘价值": 52.3, "大盘成长": 18.5, "中盘价值": 15.2, "中盘成长": 8.8, "小盘成长": 5.2}'),
('C', '20260630', '行业', '{"电力设备": 55.0, "汽车": 22.5, "有色金属": 12.0, "机械设备": 10.5}'),
('C', '20260630', '风格', '{"大盘成长": 45.0, "中盘成长": 30.5, "大盘价值": 15.0, "中盘价值": 9.5}');


-- ======================== Script Execution Complete ========================
-- Created 17 tables (including 2 legacy), registered 100 API skills, inserted complete test data
-- Start service: uvicorn main:app --reload
