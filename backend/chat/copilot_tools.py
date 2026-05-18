"""
Tool definitions for GitHub Copilot SDK using @define_tool decorator.
"""

import datetime
import io
import contextlib
import json
import logging

from pydantic import BaseModel, Field
from copilot import define_tool
from copilot.tools import ToolInvocation

logger = logging.getLogger(__name__)


class CalculateParams(BaseModel):
    expression: str = Field(description="Mathematical expression to evaluate, e.g. '2 + 2 * 3'")


@define_tool(name="calculate", description="Evaluate a mathematical expression and return the result.")
async def calculate(params: CalculateParams, invocation: ToolInvocation) -> str:
    allowed_chars = set("0123456789+-*/.() ")
    if not all(c in allowed_chars for c in params.expression):
        return json.dumps({"error": "Expression contains invalid characters"})
    try:
        result = eval(params.expression, {"__builtins__": {}}, {})
        return json.dumps({"expression": params.expression, "result": result})
    except Exception as e:
        return json.dumps({"error": f"Failed to evaluate: {str(e)}"})


class GetCurrentTimeParams(BaseModel):
    pass


@define_tool(name="get_current_time", description="Get the current date and time in UTC.")
async def get_current_time(params: GetCurrentTimeParams, invocation: ToolInvocation) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    return json.dumps({
        "datetime": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "timezone": "UTC",
    })


class WebSearchParams(BaseModel):
    query: str = Field(description="The search query")


@define_tool(name="web_search", description="Search the web for information on a given query.")
async def web_search(params: WebSearchParams, invocation: ToolInvocation) -> str:
    from django.conf import settings
    import requests

    if settings.TAVILY_API_KEY:
        try:
            resp = requests.post(
                "https://api.tavily.com/search",
                json={"api_key": settings.TAVILY_API_KEY, "query": params.query, "max_results": 5},
                timeout=10,
            )
            data = resp.json()
            results = [
                {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")}
                for r in data.get("results", [])
            ]
            return json.dumps({"query": params.query, "results": results})
        except Exception as e:
            return json.dumps({"query": params.query, "error": str(e)})

    return json.dumps({
        "query": params.query,
        "results": [{
            "title": f"Search result for: {params.query}",
            "url": "https://example.com",
            "snippet": f"Mock result for '{params.query}'. Configure TAVILY_API_KEY for real results.",
        }],
    })


class ExecutePythonParams(BaseModel):
    code: str = Field(description="Python code to execute")


@define_tool(name="execute_python", description="Execute a Python code snippet and return the output.")
async def execute_python(params: ExecutePythonParams, invocation: ToolInvocation) -> str:
    stdout_capture = io.StringIO()
    safe_builtins = {
        "print": print, "range": range, "len": len, "str": str,
        "int": int, "float": float, "list": list, "dict": dict,
        "sum": sum, "min": min, "max": max, "sorted": sorted,
        "enumerate": enumerate, "zip": zip, "map": map, "filter": filter,
        "abs": abs, "round": round,
    }
    try:
        with contextlib.redirect_stdout(stdout_capture):
            exec(params.code, {"__builtins__": safe_builtins})
        output = stdout_capture.getvalue()
        return json.dumps({"code": params.code, "output": output or "(no output)", "status": "success"})
    except Exception as e:
        return json.dumps({"code": params.code, "output": str(e), "status": "error"})


# All tools as a list for session registration
ALL_TOOLS = [calculate, get_current_time, web_search, execute_python]
