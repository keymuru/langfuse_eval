"""
Tool registry and built-in tool implementations.
"""

import json
import logging
from typing import Callable
from tracing.decorators import traced

logger = logging.getLogger(__name__)

# Global tool registry
_tools: dict[str, dict] = {}


def tool(name: str, description: str, parameters: dict | None = None):
    """Decorator to register a function as a callable tool."""

    def decorator(func: Callable):
        _tools[name] = {
            "name": name,
            "description": description,
            "parameters": parameters or {},
            "function": func,
        }
        return func

    return decorator


def get_tool(name: str) -> dict | None:
    return _tools.get(name)


def get_all_tools() -> list[dict]:
    return [
        {"name": t["name"], "description": t["description"], "parameters": t["parameters"]}
        for t in _tools.values()
    ]


def get_tools_for_openai() -> list[dict]:
    """Format tools for OpenAI function calling."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["parameters"],
            },
        }
        for t in _tools.values()
    ]


def execute_tool(name: str, arguments: dict, **trace_kwargs) -> str:
    """Execute a registered tool by name."""
    tool_def = get_tool(name)
    if not tool_def:
        return json.dumps({"error": f"Unknown tool: {name}"})

    try:
        result = tool_def["function"](**arguments)
        return json.dumps(result) if not isinstance(result, str) else result
    except Exception as e:
        logger.exception("Tool execution failed: %s", name)
        return json.dumps({"error": str(e)})


# ── Built-in Tools ──────────────────────────────────────────


@tool(
    name="calculate",
    description="Evaluate a mathematical expression and return the result.",
    parameters={
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "The mathematical expression to evaluate, e.g. '2 + 2 * 3'",
            }
        },
        "required": ["expression"],
    },
)
def calculate(expression: str) -> dict:
    """Safely evaluate a mathematical expression."""
    allowed_chars = set("0123456789+-*/.() ")
    if not all(c in allowed_chars for c in expression):
        return {"error": "Expression contains invalid characters"}
    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return {"expression": expression, "result": result}
    except Exception as e:
        return {"error": f"Failed to evaluate: {str(e)}"}


@tool(
    name="get_current_time",
    description="Get the current date and time in UTC.",
    parameters={"type": "object", "properties": {}, "required": []},
)
def get_current_time() -> dict:
    import datetime

    now = datetime.datetime.now(datetime.timezone.utc)
    return {
        "datetime": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "timezone": "UTC",
    }


@tool(
    name="web_search",
    description="Search the web for information on a given query. Returns relevant search results.",
    parameters={
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query",
            }
        },
        "required": ["query"],
    },
)
def web_search(query: str) -> dict:
    """Perform a web search. Uses Tavily if key is available, otherwise returns a mock."""
    from django.conf import settings

    if settings.TAVILY_API_KEY:
        try:
            import requests

            resp = requests.post(
                "https://api.tavily.com/search",
                json={"api_key": settings.TAVILY_API_KEY, "query": query, "max_results": 5},
                timeout=10,
            )
            data = resp.json()
            results = [
                {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")}
                for r in data.get("results", [])
            ]
            return {"query": query, "results": results}
        except Exception as e:
            return {"query": query, "error": str(e)}

    return {
        "query": query,
        "results": [
            {
                "title": f"Search result for: {query}",
                "url": "https://example.com",
                "snippet": f"This is a mock search result for '{query}'. Configure TAVILY_API_KEY for real results.",
            }
        ],
    }


@tool(
    name="execute_python",
    description="Execute a Python code snippet and return the output. Only simple expressions and print statements are supported for safety.",
    parameters={
        "type": "object",
        "properties": {
            "code": {
                "type": "string",
                "description": "Python code to execute",
            }
        },
        "required": ["code"],
    },
)
def execute_python(code: str) -> dict:
    """Execute Python code in a restricted environment."""
    import io
    import contextlib

    stdout_capture = io.StringIO()
    try:
        with contextlib.redirect_stdout(stdout_capture):
            exec(code, {"__builtins__": {"print": print, "range": range, "len": len, "str": str, "int": int, "float": float, "list": list, "dict": dict, "sum": sum, "min": min, "max": max, "sorted": sorted, "enumerate": enumerate, "zip": zip, "map": map, "filter": filter, "abs": abs, "round": round}})
        output = stdout_capture.getvalue()
        return {"code": code, "output": output or "(no output)", "status": "success"}
    except Exception as e:
        return {"code": code, "output": str(e), "status": "error"}
