"""
ETF Data Query API Service

Supported features:
1. POST /api/query     — Single-step data query
2. POST /api/workflow  — Multi-step workflow (query + calculation + technical indicators)
3. POST /api/unhandled_question — Log unhandled user questions for future skill configuration
4. GET  /health        — Health check
5. GET  /api/skills    — Skill listing
5. GET  /api/skill_detail — Skill detail lookup
"""
import traceback
import logging
from simpleeval import simple_eval
import json
import re
import requests
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime
from decimal import Decimal

import psycopg2.extras
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from typing import Any, Union
from pydantic import BaseModel, Field

from db import get_conn, put_conn, close_pool


# ---- 应用生命周期 ----

@asynccontextmanager
async def lifespan(application: FastAPI):
    yield
    close_pool()


app = FastAPI(title="ETF Data Query API", lifespan=lifespan)


# ---- 数据模型 ----

class QueryRequest(BaseModel):
    api_name: str
    params: list[str] = []


class QueryResponse(BaseModel):
    code: int = 0
    data: list[dict[str, Any]] = []
    message: str = "success"


class UnhandledQuestionRequest(BaseModel):
    """User question submitted when no skill matches."""
    username: str = Field(..., min_length=1, max_length=100, description="提问用户名")
    question: str = Field(..., min_length=1, max_length=16000, description="用户问题全文")
    chat_history: Any = Field(
        ...,
        description="聊天记录，可传字符串或结构化 JSON",
    )
    asked_at: datetime | None = Field(
        default=None,
        description="提出时间，ISO8601；不传默认服务端当前时间",
    )
    extra: dict[str, Any] | None = Field(
        default=None,
        description="可选上下文，如会话 id、agent、前端版本等",
    )


class UnhandledQuestionResponse(BaseModel):
    code: int = 0
    id: int
    message: str = "success"


# ---- Database utilities ----

@contextmanager
def db_cursor():
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        put_conn(conn)

 
def prepare_sql(template: str, params: list[str]) -> tuple[str, list[str]]:
    """Replace $1, $2, ... placeholders in SQL template with %s and return ordered params."""
    placeholders = sorted(set(re.findall(r"\$(\d+)", template)), key=int)

    if len(params) < len(placeholders):
        raise ValueError(
            f"需要 {len(placeholders)} 个参数，但只提供了 {len(params)} 个"
        )

    ordered_params = []
    result = template
    for idx in placeholders:
        result = result.replace(f"${idx}", "%s")
        ordered_params.append(params[int(idx) - 1])

    return result, ordered_params


# ---- Call logging ----

def _get_client_ip(request: Request) -> str:
    """Extract client real IP from request headers (supports Nginx/proxy forwarding)."""
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    x_real_ip = request.headers.get("X-Real-IP")
    if x_real_ip:
        return x_real_ip
    return request.client.host if request.client else None

def _log_call(api_name: str, params, source_ip: str = None):
    """Log API call to api_call_log table."""
    try:
        with db_cursor() as cur:
            # 假设你的 api_call_log 表已经加上了 source_ip 字段
            cur.execute(
                "INSERT INTO api_call_log (api_name, params, source_ip) VALUES (%s, %s, %s)",
                (api_name, json.dumps(params, ensure_ascii=False), source_ip),
            )
    except Exception as e:
        # 不要直接 pass，打印错误以防日志静默丢失
        logging.error(f"写入日志失败: API={api_name}, Error={e}")


# ---- Skill listing endpoint ----

@app.get("/api/skills", response_class=PlainTextResponse)
def skills(request: Request, agents: str = "common"):
    """Auto-generate skill listing text from api_metadata table.
    Supports filtering by agent, comma-separated, e.g. ?agents=etf,common
    """
    # 1. 获取IP并记录日志
    source_ip = _get_client_ip(request)
    _log_call("get_skills", {"agents": agents}, source_ip)

    # 2. 将逗号分隔的字符串转为安全的 Python List
    agent_list = [a.strip() for a in agents.split(",") if a.strip()]

    with db_cursor() as cur:
        # 3. 【安全修复】使用 = ANY(%s) 替代原本危险的字符串拼接 IN (%s)
        cur.execute(
            "SELECT api_name, api_comment FROM api_metadata "
            "WHERE agent = ANY(%s) and is_valid='1' ORDER BY api_id",
            (agent_list,)
        )
        rows = cur.fetchall()

    lines = []
    for row in rows:
        name = row["api_name"]
        comment = row["api_comment"] or ""
        lines.append(f"技能名称：{name}，{comment}")

    return "\n".join(lines)


# ---- Unhandled question registration ----

@app.post("/api/unhandled_question", response_model=UnhandledQuestionResponse)
def register_unhandled_question(request: Request, body: UnhandledQuestionRequest):
    """Accept natural language questions and persist them for later skill configuration."""
    username = body.username.strip()
    q = body.question.strip()
    if not username:
        raise HTTPException(status_code=400, detail="username 不能为空或全空白")
    if not q:
        raise HTTPException(status_code=400, detail="question 不能为空或全空白")

    source_ip = _get_client_ip(request)
    asked_at = body.asked_at or datetime.now()
    chat_history_json = json.dumps(body.chat_history, ensure_ascii=False)
    extra_json = json.dumps(body.extra, ensure_ascii=False) if body.extra else None
    _log_call(
        "register_unhandled_question",
        {
            "username": username,
            "question": q,
            "chat_history": body.chat_history,
            "asked_at": asked_at.isoformat(),
            "extra": body.extra,
        },
        source_ip,
    )

    try:
        with db_cursor() as cur:
            cur.execute(
                "INSERT INTO unhandled_user_question "
                "(username, user_question, chat_history, asked_at, source_ip, extra) "
                "VALUES (%s, %s, %s::jsonb, %s, %s, %s::jsonb) RETURNING id",
                (username, q, chat_history_json, asked_at, source_ip, extra_json),
            )
            row = cur.fetchone()
    except Exception as e:
        logging.exception("写入未处理问题失败")
        raise HTTPException(status_code=500, detail=f"数据库写入失败: {e}") from e

    return UnhandledQuestionResponse(id=row["id"])


# ---- Skill detail endpoint ----

@app.get("/api/skill_detail")
def skill_detail(request: Request, api_name: str):
    """Get detailed info for a specific skill, including api_comment and api_sql."""
    source_ip = _get_client_ip(request)
    _log_call("get_skill_detail", {"api_name": api_name}, source_ip)

    with db_cursor() as cur:
        cur.execute(
            "SELECT api_name, api_comment, api_sql, api_type FROM api_metadata WHERE api_name = %s",
            (api_name,),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="未找到该API详情")

    return {
        "api_name": row["api_name"],
        "api_comment": row["api_comment"],
        "api_sql": row["api_sql"],
        "api_type": row.get("api_type", "sql"),
    }


# ---- Single-query endpoint ----

@app.post("/api/query", response_model=QueryResponse)
def query(request: Request, req: QueryRequest):
    source_ip = _get_client_ip(request)
    _log_call(req.api_name, req.params, source_ip)

    with db_cursor() as cur:
        cur.execute(
            "SELECT api_sql, api_type FROM api_metadata WHERE api_name = %s",
            (req.api_name,),
        )
        row = cur.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail=f"未找到API: {req.api_name}")

    api_sql: str = row["api_sql"]
    api_type: str = row.get("api_type", "sql")

    if api_type == "api":
        try:
            data = _execute_api(api_sql, req.params)
            return QueryResponse(data=_extract_multi_row(data))
        except requests.RequestException as e:
            raise HTTPException(status_code=502, detail=f"API调用失败: {e}")

    try:
        sql, params = prepare_sql(api_sql, req.params)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    with db_cursor() as cur:
        cur.execute(sql, params)
        rows = cur.fetchall()

    return QueryResponse(data=_extract_multi_row([dict(r) for r in rows]))


# ---- Health check ----

@app.get("/health")
def health():
    try:
        with db_cursor() as cur:
            cur.execute("SELECT 1")
        return {"status": "ok"}
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "detail": str(e)}


# ---- Workflow orchestration API ----

# 不参与数据库查询参数提取的字段
_EXCLUDED_KEYS = frozenset({"技能名称", "计算公式", "计算说明", "计算结果", "返回类型"})


def _extract_params(step: dict) -> list[str]:
    """Extract query params from step dict, preserving field order, excluding meta keys."""
    return [str(v) for k, v in step.items() if k not in _EXCLUDED_KEYS]


def _extract_number(rows: list[dict]) -> float:
    """Extract the first numeric value from the first row of query results."""
    if not rows:
        raise ValueError("查询未返回结果")
    first_row = rows[0]
    for value in first_row.values():
        if value is not None:
            return float(value)
    raise ValueError("查询结果中没有有效数值")


def _extract_value(rows: list[dict]):
    """Extract first non-null value from the first row, preserving original type."""
    if not rows:
        raise ValueError("查询未返回结果")
    first_row = rows[0]
    for value in first_row.values():
        if value is not None:
            if isinstance(value, Decimal):
                return float(value)
            return value
    raise ValueError("查询结果中没有有效值")


def _safe_value(v):
    """Convert Decimal and other DB types to JSON-safe Python native types."""
    if isinstance(v, Decimal):
        return float(v)
    return v


def _extract_multi_row(rows: list[dict]) -> list[dict[str, Any]]:
    """Transform multi-row results into column-oriented format, safely converting Decimal."""
    if not rows:
        return []

    # 1. 获取所有的原始列名 (比如 'stock_code', 'weight', 'trade_date' 等)
    keys = list(rows[0].keys())
    result = []

    # 2. 遍历每一个列名，提取这一列在所有行中的数据放入一个数组
    for k in keys:
        col_values = [_safe_value(row[k]) for row in rows]
        result.append({
            "key": str(k),           # 真实列名作为 key
            "value": col_values      # 该列下的所有数据作为 value 数组
        })

    return result


def _execute_api(url: str, params: list[str]):
    """Execute external HTTP API call with POST JSON body, return parsed JSON data."""
    body = {f"param{i+1}": v for i, v in enumerate(params)}
    resp = requests.post(url, json=body, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, list):
        return data
    return [data]


def _inject_step_references(step: dict, results: dict) -> dict:
    """Replace upstream step reference placeholders with actual computed values.

    Supported formats:
    - "步骤X"      → results["步骤X"]
    - "步骤X结果"   → results["步骤X"]
    """
    injected = dict(step)
    for k, v in injected.items():
        if k in _EXCLUDED_KEYS:
            continue
        if not isinstance(v, str):
            continue
        m = re.fullmatch(r"(步骤\d+)结果?", v)
        if m:
            ref_key = m.group(1)
            if ref_key in results:
                injected[k] = results[ref_key.replace('结果','')]
    return injected


def _eval_formula(formula: str, results: dict[str, float | list | dict]) -> float:
    """Evaluate a math formula with dependency validation.
    Only supports referencing steps whose results are numeric.
    """
    referenced_steps = re.findall(r"步骤\d+", formula)

    missing_steps = [s for s in referenced_steps if s not in results]
    if missing_steps:
        raise ValueError(f"依赖项执行失败或未返回结果: {', '.join(missing_steps)}")

    non_numeric = [s for s in referenced_steps if not isinstance(results[s], (int, float))]
    if non_numeric:
        raise ValueError(f"以下步骤的结果不是数值，无法参与公式计算: {', '.join(non_numeric)}")

    expr = formula
    for step_name in sorted(
        results.keys(),
        key=lambda s: int(re.search(r"\d+", s).group()),
        reverse=True,
    ):
        if isinstance(results[step_name], (int, float)):
            expr = expr.replace(step_name, str(results[step_name]))

    if re.search(r"[^\d\s+\-*/().eE<>]", expr):
        raise ValueError(f"公式包含不安全的字符: {expr}")
    print(expr)
    return simple_eval(expr)#, {"__builtins__": {}}, {}))


def _format_result(value, step: dict) -> str:
    """Format result according to description and return type."""
    # Serialize multi-row/complex results as JSON
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)

    # Convert non-numeric results to string directly
    if not isinstance(value, (int, float)):
        return str(value)

    if isinstance(value, float) and value == int(value):
        return str(int(value))
    return str(round(value, 4))


def _execute_query_skill(skill_name: str, step: dict) -> tuple:
    """Execute a database query skill, returning (value, is_multi_row)."""
    params = _extract_params(step)

    with db_cursor() as cur:
        cur.execute(
            "SELECT api_sql, api_type FROM api_metadata WHERE api_name = %s",
            (skill_name,),
        )
        row = cur.fetchone()

    if not row:
        raise ValueError(f"未找到技能: {skill_name}")

    api_type = row.get("api_type", "sql")

    if api_type == "api":
        data = _execute_api(row["api_sql"], params)
        return _extract_multi_row(data), True

    sql, ordered_params = prepare_sql(row["api_sql"], params)
    with db_cursor() as cur:
        cur.execute(sql, ordered_params)
        rows = [dict(r) for r in cur.fetchall()]

    return_type = step.get("返回类型", "")
    if return_type == "多行" or len(rows) > 1 or (rows and len(rows[0].keys()) > 1):
        return _extract_multi_row(rows), True

    return _extract_value(rows), False


# ---- Workflow main endpoint ----

@app.post("/api/workflow")
def workflow(request: Request, steps: dict[str, dict]):
    """
    Workflow orchestration endpoint: execute queries and calculations in step order.

    Supported skill types:
    1. DB query skills  — SQL queries registered in api_metadata
    2. Merge calculation — Combine previous step results via math formulas
    3. Built-in calc     — Backend calculations (decline/growth/QoQ/ratio etc.)
    4. Technical indicators — api_type='indicator' technical indicator computation

    Example request body:
    {
      "步骤1": {"技能名称": "查询ETF产品的当前价格", "ETF产品代码": "C"},
      "步骤2": {"技能名称": "查询ETF产品的前期最低价格", "ETF产品代码": "C", "统计开始日期": "20260901"},
      "步骤3": {"技能名称": "合并计算", "计算公式": "(步骤1 - 步骤2) / 步骤1", "计算说明": "Calculate decline of product C from prior low"}
    }
    """
    source_ip = _get_client_ip(request)
    
    sorted_keys = sorted(
        steps.keys(),
        key=lambda k: int(re.search(r"\d+", k).group()),
    )

    results: dict[str, float | list | dict] = {}
    response: dict[str, dict] = {}

    for step_key in sorted_keys:
        step = dict(steps[step_key])
        # Replace upstream step reference placeholders with actual values
        step = _inject_step_references(step, results)
        skill_name = step.get("技能名称", "").replace(' ','')

        _log_call(skill_name, step, source_ip)

        try:
            if skill_name == "合并计算":
                formula = step.get("计算公式", "").replace('结果','')
                if not formula:
                    raise ValueError("合并计算步骤缺少 计算公式")
                value = _eval_formula(formula, results)

            else:
                value, is_multi = _execute_query_skill(skill_name, step)
                # Multi-row results: store directly without extracting a single number
                if is_multi:
                    results[step_key] = value
                    step["计算结果"] = _format_result(value, step)
                    response[step_key] = step
                    continue

            results[step_key] = value
            step["计算结果"] = _format_result(value, step)

        except Exception as e:
            traceback.print_exc()
            step["计算结果"] = f"错误: {e}"

        response[step_key] = step
    #print(results)
    return {"code": 0, "data": response, "message": "success"}
