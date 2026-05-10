"""
契约校验层 (Schema Validation)

使用 Pydantic 定义严格的 DSL 输入模型，在入口处完成：
- indicator 白名单校验
- math_operator 合法性校验
- time_window 格式校验
- sort_by / order 校验
"""
from __future__ import annotations

from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, field_validator

# ---- 白名单定义 ----

ALLOWED_INDICATORS: set[str] = {
    "return_rate",
    "volatility",
    "fund_size",
    "volume",
    "turnover_rate",
    "sharpe_ratio",
    "max_drawdown",
}

ALLOWED_MATH_OPERATORS: set[str] = {">=", "<=", ">", "<", "==", "!="}

ALLOWED_TIME_WINDOWS: set[str] = {"1d", "7d", "30d", "90d", "1y"}

ALLOWED_SORT_FIELDS: set[str] = ALLOWED_INDICATORS

ALLOWED_ORDERS: set[str] = {"ASC", "DESC"}


# ---- Pydantic 模型 ----

class Condition(BaseModel):
    logic_operator: Literal["AND", "OR"] = "AND"
    indicator: str
    time_window: str | None = None
    math_operator: str
    value: float

    @field_validator("indicator")
    @classmethod
    def validate_indicator(cls, v: str) -> str:
        if v not in ALLOWED_INDICATORS:
            raise HTTPException(
                status_code=400,
                detail=f"非法指标: '{v}'，允许的指标为: {sorted(ALLOWED_INDICATORS)}",
            )
        return v

    @field_validator("math_operator")
    @classmethod
    def validate_math_operator(cls, v: str) -> str:
        if v not in ALLOWED_MATH_OPERATORS:
            raise HTTPException(
                status_code=400,
                detail=f"非法操作符: '{v}'，允许的操作符为: {sorted(ALLOWED_MATH_OPERATORS)}",
            )
        return v

    @field_validator("time_window")
    @classmethod
    def validate_time_window(cls, v: str | None) -> str | None:
        if v is not None and v not in ALLOWED_TIME_WINDOWS:
            raise HTTPException(
                status_code=400,
                detail=f"非法时间窗口: '{v}'，允许的时间窗口为: {sorted(ALLOWED_TIME_WINDOWS)}",
            )
        return v


class DSLRequest(BaseModel):
    action: str
    target_asset: str | None = None
    conditions: list[Condition] = []
    sort_by: str | None = None
    order: Literal["ASC", "DESC"] = "DESC"

    @field_validator("sort_by")
    @classmethod
    def validate_sort_by(cls, v: str | None) -> str | None:
        if v is not None and v not in ALLOWED_SORT_FIELDS:
            raise HTTPException(
                status_code=400,
                detail=f"非法排序字段: '{v}'，允许的排序字段为: {sorted(ALLOWED_SORT_FIELDS)}",
            )
        return v
