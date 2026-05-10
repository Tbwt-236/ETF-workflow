"""
SQLAlchemy 2.0 ORM 模型定义

对应底层数据库表 fund_data，包含 ETF/基金 的核心指标字段。
实际项目中请替换为真实的表结构。
"""
from sqlalchemy import Column, Date, Float, Integer, String
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class FundData(Base):
    __tablename__ = "fund_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    fund_code = Column(String(20), nullable=False, comment="基金代码")
    fund_name = Column(String(100), comment="基金名称")
    asset_type = Column(String(20), comment="资产类型: ETF / LOF / 场外基金")
    trade_date = Column(Date, comment="交易日期")

    # ---- 收益率指标 (按时间窗口) ----
    f_return_rate_1d = Column(Float, comment="日收益率")
    f_return_rate_7d = Column(Float, comment="近7日收益率")
    f_return_rate_30d = Column(Float, comment="近30日收益率")
    f_return_rate_90d = Column(Float, comment="近90日收益率")
    f_return_rate_1y = Column(Float, comment="近1年收益率")
    f_return_rate_pct = Column(Float, comment="收益率(默认)")

    # ---- 波动率指标 ----
    f_volatility_7d = Column(Float, comment="近7日波动率")
    f_volatility_30d = Column(Float, comment="近30日波动率")
    f_volatility_90d = Column(Float, comment="近90日波动率")
    f_volatility_pct = Column(Float, comment="波动率(默认)")

    # ---- 规模与量价指标 ----
    f_asset_nav = Column(Float, comment="基金规模/净值")
    f_volume = Column(Float, comment="成交量")
    f_turnover_rate = Column(Float, comment="换手率")

    # ---- 夏普比率 ----
    f_sharpe_ratio_30d = Column(Float, comment="近30日夏普比率")
    f_sharpe_ratio_90d = Column(Float, comment="近90日夏普比率")
    f_sharpe_ratio_pct = Column(Float, comment="夏普比率(默认)")

    # ---- 最大回撤 ----
    f_max_drawdown_30d = Column(Float, comment="近30日最大回撤")
    f_max_drawdown_90d = Column(Float, comment="近90日最大回撤")
    f_max_drawdown_pct = Column(Float, comment="最大回撤(默认)")
