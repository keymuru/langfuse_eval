from agents.registry import register_agent

register_agent(
    agent_id="general_chat",
    name="General Chat",
    description="A general-purpose AI assistant that can answer questions, help with writing, analysis, and creative tasks.",
    system_prompt=(
        "You are a helpful, knowledgeable AI assistant. You provide clear, accurate, and well-structured "
        "responses. When you don't know something, say so honestly. You can help with writing, analysis, "
        "math, coding questions, and general knowledge."
    ),
    tools=["calculate", "get_current_time"],
)
