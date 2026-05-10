"""
AST 动态构建层 + 安全兜底层

职责:
- 根据校验后的 DSLRequest，使用 SQLAlchemy 2.0 语法动态构建 SELECT 查询
- 绝对不拼接原始 SQL 字符串
- 强制追加交易日期范围限制，防止全表历史数据大扫描
- 强制追加 LIMIT 100 安全兜底
"""
from __future__ import annotations

import operator as op
from datetime import date, timedelta

from sqlalchemy import Select, and_, or_, select
from sqlalchemy.sql.elements import BinaryExpression

from .mapping import get_model_column
from .models import FundData
from .schemas import Condition, DSLRequest

# ---- 操作符映射 ----

OPERATOR_MAP: dict[str, callable] = {
    ">=": op.ge,
    "<=": op.le,
    ">":  op.gt,
    "<":  op.lt,
    "==": op.eq,
    "!=": op.ne,
}

MAX_LIMIT = 100


def _build_condition(cond: Condition) -> BinaryExpression:
    """将单个 Condition 转换为 SQLAlchemy BinaryExpression。"""
    column = get_model_column(cond.indicator, cond.time_window)

    op_func = OPERATOR_MAP.get(cond.math_operator)
    if op_func is None:
        raise ValueError(f"不支持的操作符: {cond.math_operator}")

    return op_func(column, cond.value)


def build_query(dsl: DSLRequest) -> Select:
    """根据 DSLRequest 构建完整的 SQLAlchemy Select 对象。

    处理流程:
      1. 基础 SELECT: select(FundData)
      2. target_asset 过滤（如有）
      3. 按 logic_operator 组装 AND/OR 条件
      4. 安全兜底 1: 强制 trade_date >= 近 30 天，防止全表历史扫描
      5. 排序（如有）
      6. 安全兜底 2: 强制 LIMIT 100

    Returns:
        sqlalchemy.Select 对象，可直接传入 session.execute()。
    """
    stmt = select(FundData)

    # ---- target_asset 过滤 ----
    if dsl.target_asset:
        stmt = stmt.where(FundData.asset_type == dsl.target_asset)

    # ---- 条件组装 ----
    if dsl.conditions:
        and_clauses: list[BinaryExpression] = []
        or_clauses: list[BinaryExpression] = []

        for cond in dsl.conditions:
            expr = _build_condition(cond)
            if cond.logic_operator == "OR":
                or_clauses.append(expr)
            else:
                and_clauses.append(expr)

        # 先 AND 再 OR: WHERE (a AND b) OR c OR d
        parts = []
        if and_clauses:
            parts.append(and_(*and_clauses))
        parts.extend(or_clauses)

        if len(parts) == 1:
            stmt = stmt.where(parts[0])
        elif len(parts) > 1:
            stmt = stmt.where(or_(*parts))

    # ---- 安全兜底 1: 强制交易日期范围 ----
    thirty_days_ago = date.today() - timedelta(days=30)
    stmt = stmt.where(FundData.trade_date >= thirty_days_ago)

    # ---- 排序 ----
    if dsl.sort_by:
        sort_column = get_model_column(dsl.sort_by)
        if dsl.order == "ASC":
            stmt = stmt.order_by(sort_column.asc())
        else:
            stmt = stmt.order_by(sort_column.desc())

    # ---- 安全兜底 2: 强制 LIMIT ----
    stmt = stmt.limit(MAX_LIMIT)

    return stmt
