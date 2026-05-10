"""
Skill list fetch & System Prompt assembly — demo script

Core flow: request /api/skills → get skill text → compose System Prompt → ready to send to LLM
"""

import requests


# ============================================================
#  Step 1: Call /api/skills endpoint, get skill list for specified agent
# ============================================================

def fetch_skills(agents: str) -> str:
    """Request skill listing from the API, return plain text skill spec.

    Args:
        agents: Agent types to query, comma-separated, e.g. "etf,common"
    """
    resp = requests.get(
        "http://127.0.0.1:8000/api/skills",
        params={"agents": agents},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.text


# ============================================================
#  Step 2: Embed skill list into System Prompt template
# ============================================================

SYSTEM_PROMPT_TEMPLATE = """\
# Role
You are a professional financial data analysis assistant.

# Available Skills
Below are all the skills you are currently authorized to use. Plan your workflow strictly according to this list:

{skills_text}

# Workflow Output Specification
- You must and can only invoke skills listed in the above skill catalog.
- Output workflow plans in standard JSON format, each step containing skill (name) and params (call parameters).
- Do not fabricate skills not present in the catalog.\
"""


def build_system_prompt(skills_text: str) -> str:
    """Embed skill list text into the System Prompt template, return complete prompt."""
    return SYSTEM_PROMPT_TEMPLATE.format(skills_text=skills_text)


# ============================================================
#  Main flow: fetch skills → compose prompt → ready for LLM
# ============================================================

if __name__ == "__main__":
    # 1) Fetch skill lists for "etf" and "common" agent categories
    skills_text = fetch_skills(agents="etf,common")
    print("===== Skill list from API =====")
    print(skills_text)

    # 2) Compose the final System Prompt
    system_prompt = build_system_prompt(skills_text)
    print("\n===== Composed System Prompt =====")
    print(system_prompt)

    # 3) Then just pass system_prompt as system message to any LLM
    #    Example (pseudocode):
    #    response = llm_client.chat(
    #        model="your-model",
    #        messages=[
    #            {"role": "system", "content": system_prompt},
    #            {"role": "user",   "content": "Please analyze the recent fund NAV volatility"},
    #        ],
    #    )
