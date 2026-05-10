"""
元数据映射层 (Metadata Mapping)

将前端 DSL 中的业务指标名 + 时间窗口，映射到 SQLAlchemy Model 的真实字段名。

映射规则:
  1. 先查 INDICATOR_COLUMN_MAP 拿到字段前缀，如 "return_rate" -> "f_return_rate"
  2. 若有 time_window（如 "7d"），拼接为 "f_return_rate_7d"
  3. 若无 time_window，使用默认后缀 "_pct"（即 "f_return_rate_pct"）
  4. 部分指标（如 fund_size）无时间窗口变体，直接映射到固定字段
"""
from __future__ import annotations

from .models import FundData

# ---- 指标 -> 列前缀 映射 ----

INDICATOR_COLUMN_MAP: dict[str, str] = {
    "return_rate":   "f_return_rate",
    "volatility":    "f_volatility",
    "fund_size":     "f_asset_nav",       # fund_size 直接映射到 f_asset_nav
    "volume":        "f_volume",
    "turnover_rate": "f_turnover_rate",
    "sharpe_ratio":  "f_sharpe_ratio",
    "max_drawdown":  "f_max_drawdown",
}

# 不支持时间窗口后缀的指标，直接使用固定列名
NO_TIME_WINDOW_INDICATORS: set[str] = {"fund_size", "volume", "turnover_rate"}


def resolve_column_name(indicator: str, time_window: str | None = None) -> str:
    """将业务指标 + 时间窗口解析为 ORM 字段名。

    Examples:
        ("return_rate", "7d")  -> "f_return_rate_7d"
        ("return_rate", None)  -> "f_return_rate_pct"
        ("fund_size",   None)  -> "f_asset_nav"
        ("fund_size",   "30d") -> "f_asset_nav"   (忽略 time_window)
    """
    prefix = INDICATOR_COLUMN_MAP.get(indicator)
    if prefix is None:
        raise ValueError(f"未知指标: {indicator}")

    if indicator in NO_TIME_WINDOW_INDICATORS:
        return prefix

    if time_window:
        return f"{prefix}_{time_window}"

    return f"{prefix}_pct"


def get_model_column(indicator: str, time_window: str | None = None):
    """返回 FundData 模型上对应的 Column 属性对象。

    Raises:
        AttributeError: 如果模型上不存在该字段。
    """
    col_name = resolve_column_name(indicator, time_window)
    column = getattr(FundData, col_name, None)
    if column is None:
        raise AttributeError(
            f"FundData 模型上不存在字段: {col_name} "
            f"(indicator={indicator}, time_window={time_window})"
        )
    return column
