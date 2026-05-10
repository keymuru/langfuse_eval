"""
Agent registry — discovers and manages available AI agents.
"""

_agents: dict[str, dict] = {}


def register_agent(agent_id: str, name: str, description: str, system_prompt: str, tools: list[str] = None):
    """Register an agent in the global registry."""
    _agents[agent_id] = {
        "id": agent_id,
        "name": name,
        "description": description,
        "system_prompt": system_prompt,
        "tools": tools or [],
    }


def get_agent(agent_id: str) -> dict | None:
    _ensure_loaded()
    return _agents.get(agent_id)


def get_all_agents() -> list[dict]:
    _ensure_loaded()
    return [
        {"id": a["id"], "name": a["name"], "description": a["description"], "tools": a["tools"]}
        for a in _agents.values()
    ]


_loaded = False


def _ensure_loaded():
    global _loaded
    if not _loaded:
        # Import agent modules to trigger registration
        from agents import general_chat, web_search, code_execution, rag_agent  # noqa: F401
        _loaded = True
