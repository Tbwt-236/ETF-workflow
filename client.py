"""
Client demo: how to call the core API endpoints via requests
    1. POST /api/query     — Single-step query
    2. POST /api/workflow  — Multi-step workflow orchestration
    3. GET  /health        — Health check
    4. GET  /api/skills    — Skill listing
"""

import requests

BASE_URL = "http://127.0.0.1:8000"


# ==================== Endpoint 1: Single-step query ====================

def single_query(api_name: str, params: list[str]) -> dict:
    """Call /api/query endpoint, execute a single API query."""
    resp = requests.post(
        f"{BASE_URL}/api/query",
        json={"api_name": api_name, "params": params},
    )
    resp.raise_for_status()
    return resp.json()


# ==================== Endpoint 2: Multi-step workflow ====================

def workflow(steps: dict) -> dict:
    """Call /api/workflow endpoint, orchestrate queries and calculations by steps."""
    resp = requests.post(f"{BASE_URL}/api/workflow", json=steps)
    resp.raise_for_status()
    return resp.json()


# ==================== Endpoint 3: Health check ====================

def health_check() -> dict:
    """Call /health endpoint, check service status."""
    resp = requests.get(f"{BASE_URL}/health")
    resp.raise_for_status()
    return resp.json()


# ==================== Endpoint 4: Skill listing ====================

def get_skills(agents: str = "common") -> str:
    """Call /api/skills endpoint, get auto-generated skill listing text.
    agents: comma-separated agent names, e.g. "etf,common"
    """
    resp = requests.get(f"{BASE_URL}/api/skills", params={"agents": agents})
    resp.raise_for_status()
    return resp.text


# ==================== Demo examples ====================

def print_header(title: str):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


if __name__ == "__main__":

    # ---------- 0. Health check ----------
    print_header("Demo 0: Health Check")
    result = health_check()
    print(f"Service status: {result}")

    # ---------- 0.1 Skill listing (default: common) ----------
    print_header("Demo 0.1: Get skill listing (default agent=common)")
    skills_text = get_skills()
    for line in skills_text.splitlines()[:5]:
        print(f"  {line}")
    print(f"  ... Total {len(skills_text.splitlines())} skills")

    # ---------- 0.2 Skill listing (filter by agent) ----------
    print_header("Demo 0.2: Get skill listing (agents=etf,common)")
    skills_text_filtered = get_skills(agents="etf,common")
    for line in skills_text_filtered.splitlines()[:5]:
        print(f"  {line}")
    print(f"  ... Total {len(skills_text_filtered.splitlines())} skills")

    # ---------- Demo 1: Single-step query - Current price ----------
    print_header("Demo 1: Single-step query - Query product A current price")
    result = single_query("查询ETF产品的当前价格", ["A"])
    print(f"Response: {result}")

    # ---------- Demo 2: Single-step query - Prior low price (multi-param) ----------
    print_header("Demo 2: Single-step query - Query product C prior low price")
    result = single_query("查询ETF产品的前期最低价格", ["C", "20260901"])
    print(f"Response: {result}")

    # ---------- Demo 3: Decline calculation workflow (core scenario) ----------
    print_header("Demo 3: Decline calculation workflow - Product C decline from prior low")
    result = workflow({
        "步骤1": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "C",
        },
        "步骤2": {
            "技能名称": "查询ETF产品的前期最低价格",
            "ETF产品代码": "C",
            "统计开始日期": "20260901",
        },
        "步骤3": {
            "技能名称": "合并计算",
            "计算公式": "(步骤1 - 步骤2) / 步骤1",
            "计算说明": "Calculate decline of product C from prior low",
        },
    })
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 4: Built-in calc skill - Decline (optional enhancement) ----------
    print_header("Demo 4: Built-in calc - Calculate decline for product C")
    result = workflow({
        "步骤1": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "C",
        },
        "步骤2": {
            "技能名称": "查询ETF产品的前期最低价格",
            "ETF产品代码": "C",
            "统计开始日期": "20260901",
        },
        "步骤3": {
            "技能名称": "计算跌幅",
            "参数1": "步骤1",
            "参数2": "步骤2",
            "计算说明": "Calculate decline of product C from prior low",
        },
    })
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 5: Ten-step comprehensive business flow ----------
    print_header("Demo 5: Ten-step comprehensive flow - Decline + Summary")
    result = workflow({
        "步骤1": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "C",
        },
        "步骤2": {
            "技能名称": "查询ETF产品的前期最低价格",
            "ETF产品代码": "C",
            "统计开始日期": "20260901",
        },
        "步骤3": {
            "技能名称": "合并计算",
            "计算公式": "(步骤1 - 步骤2) / 步骤1",
            "计算说明": "Calculate decline of product C from prior low",
        },
        "步骤4": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "D",
        },
        "步骤5": {
            "技能名称": "查询ETF产品的前期最低价格",
            "ETF产品代码": "D",
            "统计开始日期": "20260901",
        },
        "步骤6": {
            "技能名称": "合并计算",
            "计算公式": "(步骤4 - 步骤5) / 步骤4",
            "计算说明": "Calculate decline of product D from prior low",
        },
        "步骤7": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "A",
        },
        "步骤8": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "B",
        },
        "步骤9": {
            "技能名称": "查询ETF产品的当前价格",
            "ETF产品代码": "T",
        },
        "步骤10": {
            "技能名称": "合并计算",
            "计算公式": "步骤7 + 步骤8 + 步骤9",
            "计算说明": "Calculate sum of prices for products A/B/T",
        },
    })
    print(f"Response code: {result['code']}")
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 6: Valuation query workflow ----------
    print_header("Demo 6: Valuation - Query index PE and percentile")
    result = workflow({
        "步骤1": {
            "技能名称": "查询指数PE",
            "指数代码": "IDX001",
        },
        "步骤2": {
            "技能名称": "查询指数PE近5年分位",
            "指数代码": "IDX001",
        },
    })
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 7: Customer behavior query ----------
    print_header("Demo 7: Customer behavior - Query ETF new/add position customers")
    result = workflow({
        "步骤1": {
            "技能名称": "查询ETF建仓客户数",
            "ETF产品代码": "A",
        },
        "步骤2": {
            "技能名称": "查询ETF加仓客户数",
            "ETF产品代码": "A",
        },
    })
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 8: QoQ calculation ----------
    print_header("Demo 8: QoQ calculation - ETF turnover amount QoQ")
    result = workflow({
        "步骤1": {
            "技能名称": "查询ETF成交金额",
            "ETF产品代码": "A",
        },
        "步骤2": {
            "技能名称": "合并计算",
            "计算公式": "步骤1 * 1.1",
            "计算说明": "Simulate previous period turnover (for testing)",
        },
        "步骤3": {
            "技能名称": "计算环比",
            "参数1": "步骤1",
            "参数2": "步骤2",
            "计算说明": "Calculate QoQ change of turnover amount",
        },
    })
    print("Step results:")
    for step_key, step_data in result["data"].items():
        print(f"  {step_key}: {step_data.get('计算结果', '-')}")

    # ---------- Demo 9: Multi-field compatibility test ----------
    print_header("Demo 9: Multi-field compatibility test")
    try:
        multi_result = single_query("多字段综合查询测试", ["A"])
        print(f"Single query response: {multi_result}")
    except Exception as e:
        print(f"Multi-field test skipped (API may not be registered): {e}")
