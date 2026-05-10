
---
# ETF Data Query API — Dynamic SQL & Indicator Calculation API Service

## Overview
This project provides underlying data support and computational capabilities for LLM Agents (e.g., ETF Q&A assistants). By encapsulating PostgreSQL database query logic and financial technical indicator computations (MA, MACD, max drawdown, etc.), it offers standardized RESTful API interfaces.

The system primarily addresses the "hallucination" and "weak computational ability" of LLMs when processing structured financial data, enabling LLMs to complete complex single-point queries and time-series indicator calculations by orchestrating API workflows.

## Core Business Flow: Single Query & Time-Series Workflow

This API service supports two core calling modes:

### 1. Single Query Flow
Suitable for stateless, one-time simple data retrieval (e.g., querying an ETF's current price, latest scale).
- **Flow**: LLM parses user intent → extracts key parameters → calls `/api/query` → API backend assembles SQL and executes → returns structured data to LLM.

### 2. Multi-Step Time-Series/Calculation Workflow
Suitable for scenarios requiring multi-step data retrieval, merged calculations, or technical indicator computations relying on historical time series (e.g., ETF price changes, QoQ, PE percentile calculations).
- **Flow**: LLM decomposes complex questions into multi-step execution plans → calls `/api/workflow` and submits the complete step dictionary → API backend executes single-step queries sequentially → if "merge calculation" or "built-in technical indicator" is encountered, extracts previous step results for native Python computation → aggregates all results and returns.

---

## API Interface Specifications

### 1. Basic Single Query Interface
- **Endpoint**: `POST /api/query`
- **Function**: Executes dynamic SQL based on predefined API skill names and parameters.
- **Request Body (JSON)**:
    | Parameter | Type | Required | Description |
    | :--- | :--- | :--- | :--- |
    | `api_name` | String | Yes | Skill name, e.g.: "查询ETF产品的当前价格" |
    | `params` | List[String] | No | Corresponding query parameter list, e.g.: `["510300"]` |
- **Response Example**:
    ```json
    {
      "code": 0,
      "data": [
        {"stock": "510300", "price": 4.12}
      ],
      "message": "success"
    }
    ```

### 2. Multi-Step Workflow Orchestration Interface
- **Endpoint**: `POST /api/workflow`
- **Function**: Accepts a dictionary containing multiple steps, supporting data queries, indicator computations, and result merging between steps.
- **Request Body (JSON)**:
    Pass in a step dictionary where keys are step identifiers (e.g., "步骤1") and values are specific skills and parameters.
- **Response Example**:
    ```json
    {
      "code": 0,
      "data": {
        "步骤1": {"result": 4.12, "detail": [...]},
        "步骤2": {"result": 3.85, "detail": [...]},
        "步骤3": {"result": 0.0701}
      },
      "message": "success"
    }
    ```

### 3. Health Check Interface
- **Endpoint**: `GET /health`
- **Function**: Monitors the health status of the API service and database connection pool.

---

## Quick Start & Usage Guide

For developers who need to call this service (e.g., Agent development side), you can quickly test using the provided `client.py` script.

---

## Environment Setup & Deployment Guide

### 1. Dependencies
Install project dependencies:
```bash
pip install -r requirements.txt
```

### 2. Database Configuration
Create a `.env` file in the project root directory to configure PostgreSQL connection pool parameters:
```env
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=your_db_name
DB_USER=your_username
DB_PASSWORD=your_password
```
_To initialize data, execute the `init.sql` script in the project, which creates DWD layer data tables and inserts test data._

### 3. Starting the Service
Use Uvicorn to start the FastAPI service:
```bash
uvicorn main:app --reload
```

---

## Author
ALIENWARE
