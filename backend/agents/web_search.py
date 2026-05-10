from agents.registry import register_agent

register_agent(
    agent_id="web_search",
    name="Web Search",
    description="An AI agent that can search the web for up-to-date information and answer questions based on search results.",
    system_prompt=(
        "You are a research assistant with web search capabilities. When the user asks a question, "
        "use the web_search tool to find relevant information, then synthesize the results into a "
        "clear, well-cited answer. Always mention your sources."
    ),
    tools=["web_search", "calculate", "get_current_time"],
)
