"""
Text2DSL 查询构建器单元测试

测试策略:
  - 将 DSL JSON 输入传入 build_query，检查生成的 SQL 字符串
  - 使用 SQLAlchemy 的 stmt.compile() 获取可读 SQL
  - 不需要真实数据库连接
"""
from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import postgresql

from text2dsl.models import FundData
from text2dsl.schemas import DSLRequest
from text2dsl.mapping import resolve_column_name, get_model_column
from text2dsl.query_builder import build_query


def compile_sql(stmt) -> str:
    """将 SQLAlchemy Select 编译为可读 SQL 字符串（PostgreSQL 方言）。"""
    compiled = stmt.compile(
        dialect=postgresql.dialect(),
        compile_kwargs={"literal_binds": True},
    )
    return str(compiled)


# ========== 映射层测试 ==========


class TestMapping:
    def test_return_rate_with_time_window(self):
        assert resolve_column_name("return_rate", "7d") == "f_return_rate_7d"

    def test_return_rate_default(self):
        assert resolve_column_name("return_rate") == "f_return_rate_pct"

    def test_fund_size_ignores_time_window(self):
        assert resolve_column_name("fund_size", "30d") == "f_asset_nav"
        assert resolve_column_name("fund_size") == "f_asset_nav"

    def test_unknown_indicator_raises(self):
        with pytest.raises(ValueError, match="未知指标"):
            resolve_column_name("unknown_field")

    def test_get_model_column_returns_attribute(self):
        col = get_model_column("return_rate", "7d")
        assert col.key == "f_return_rate_7d"

    def test_get_model_column_missing_raises(self):
        with pytest.raises(AttributeError, match="不存在字段"):
            get_model_column("return_rate", "999d")


# ========== Schema 校验层测试 ==========


class TestSchemaValidation:
    def test_valid_dsl_request(self):
        dsl = DSLRequest(
            action="complex_screen",
            target_asset="ETF",
            conditions=[
                {
                    "logic_operator": "AND",
                    "indicator": "return_rate",
                    "time_window": "7d",
                    "math_operator": ">=",
                    "value": 0.10,
                }
            ],
            sort_by="fund_size",
            order="DESC",
        )
        assert dsl.action == "complex_screen"
        assert len(dsl.conditions) == 1

    def test_invalid_indicator_raises_400(self):
        with pytest.raises(HTTPException) as exc_info:
            DSLRequest(
                action="screen",
                conditions=[
                    {
                        "indicator": "hacked_field",
                        "math_operator": ">=",
                        "value": 1,
                    }
                ],
            )
        assert exc_info.value.status_code == 400
        assert "非法指标" in exc_info.value.detail

    def test_invalid_operator_raises_400(self):
        with pytest.raises(HTTPException) as exc_info:
            DSLRequest(
                action="screen",
                conditions=[
                    {
                        "indicator": "return_rate",
                        "math_operator": "DROP TABLE",
                        "value": 1,
                    }
                ],
            )
        assert exc_info.value.status_code == 400
        assert "非法操作符" in exc_info.value.detail

    def test_invalid_time_window_raises_400(self):
        with pytest.raises(HTTPException) as exc_info:
            DSLRequest(
                action="screen",
                conditions=[
                    {
                        "indicator": "return_rate",
                        "time_window": "999y",
                        "math_operator": ">=",
                        "value": 1,
                    }
                ],
            )
        assert exc_info.value.status_code == 400
        assert "非法时间窗口" in exc_info.value.detail

    def test_invalid_sort_by_raises_400(self):
        with pytest.raises(HTTPException) as exc_info:
            DSLRequest(action="screen", sort_by="injection_field")
        assert exc_info.value.status_code == 400
        assert "非法排序字段" in exc_info.value.detail


# ========== 查询构建层测试 ==========


class TestQueryBuilder:
    def test_full_dsl_generates_expected_sql(self):
        """核心测试：完整 DSL 输入 -> 生成的 SQL 包含所有预期子句。"""
        dsl = DSLRequest.model_validate({
            "action": "complex_screen",
            "target_asset": "ETF",
            "conditions": [
                {
                    "logic_operator": "AND",
                    "indicator": "return_rate",
                    "time_window": "7d",
                    "math_operator": ">=",
                    "value": 0.10,
                }
            ],
            "sort_by": "fund_size",
            "order": "DESC",
        })

        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print("\n===== 生成的 SQL =====")
        print(sql)
        print("======================\n")

        # 验证关键子句
        assert "fund_data" in sql
        assert "f_return_rate_7d >= 0.1" in sql.replace(" ", "").lower() or \
               "f_return_rate_7d >= 0.1" in sql
        assert "asset_type" in sql and "'ETF'" in sql
        assert "trade_date" in sql  # 安全兜底: 交易日期范围
        assert "ORDER BY" in sql.upper()
        assert "f_asset_nav" in sql
        assert "DESC" in sql.upper()
        assert "LIMIT" in sql.upper()
        assert "100" in sql

    def test_no_conditions(self):
        """无筛选条件时，仍然有 trade_date 兜底 + LIMIT。"""
        dsl = DSLRequest(action="list_all")
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[no_conditions] {sql}\n")

        # 即使无业务条件，trade_date 兜底仍然存在
        assert "trade_date" in sql
        # WHERE 子句中不应出现 asset_type 过滤（SELECT 列表中会有该字段）
        where_clause = sql.upper().split("WHERE")[1].split("ORDER")[0] if "WHERE" in sql.upper() else ""
        assert "ASSET_TYPE =" not in where_clause
        assert "LIMIT" in sql.upper()

    def test_multiple_and_conditions(self):
        """多个 AND 条件。"""
        dsl = DSLRequest(
            action="screen",
            conditions=[
                {"indicator": "return_rate", "time_window": "7d",
                 "math_operator": ">=", "value": 0.05},
                {"indicator": "volatility", "time_window": "30d",
                 "math_operator": "<=", "value": 0.20},
            ],
        )
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[multi_and] {sql}\n")

        assert "f_return_rate_7d" in sql
        assert "f_volatility_30d" in sql
        assert "AND" in sql.upper()

    def test_or_conditions(self):
        """OR 条件。"""
        dsl = DSLRequest(
            action="screen",
            conditions=[
                {"logic_operator": "OR", "indicator": "return_rate",
                 "time_window": "7d", "math_operator": ">=", "value": 0.1},
                {"logic_operator": "OR", "indicator": "return_rate",
                 "time_window": "30d", "math_operator": ">=", "value": 0.2},
            ],
        )
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[or_conditions] {sql}\n")

        assert "OR" in sql.upper()

    def test_mixed_and_or_conditions(self):
        """AND + OR 混合条件。"""
        dsl = DSLRequest(
            action="screen",
            conditions=[
                {"logic_operator": "AND", "indicator": "return_rate",
                 "time_window": "7d", "math_operator": ">=", "value": 0.05},
                {"logic_operator": "AND", "indicator": "volatility",
                 "time_window": "30d", "math_operator": "<=", "value": 0.15},
                {"logic_operator": "OR", "indicator": "fund_size",
                 "math_operator": ">=", "value": 100},
            ],
        )
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[mixed_and_or] {sql}\n")

        assert "f_return_rate_7d" in sql
        assert "f_volatility_30d" in sql
        assert "f_asset_nav" in sql
        assert "OR" in sql.upper()

    def test_limit_always_present(self):
        """安全兜底：任何查询都必须有 LIMIT 100。"""
        dsl = DSLRequest(action="anything")
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        assert "LIMIT 100" in sql.upper().replace(" ", "").replace("limit100", "") or \
               "LIMIT 100" in sql

    def test_asc_order(self):
        """ASC 排序。"""
        dsl = DSLRequest(action="screen", sort_by="volume", order="ASC")
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[asc_order] {sql}\n")

        assert "f_volume" in sql
        assert "ASC" in sql.upper()

    def test_trade_date_guardrail(self):
        """安全兜底：任何查询都必须包含 trade_date >= 近 30 天。"""
        dsl = DSLRequest(action="anything")
        stmt = build_query(dsl)
        sql = compile_sql(stmt)

        print(f"\n[trade_date_guardrail] {sql}\n")

        expected_date = str(date.today() - timedelta(days=30))
        assert "trade_date" in sql
        assert expected_date in sql
