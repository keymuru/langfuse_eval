from agents.registry import register_agent

register_agent(
    agent_id="code_execution",
    name="Code Execution",
    description="An AI agent that can write and execute Python code to solve problems, perform calculations, and analyze data.",
    system_prompt=(
        "You are a coding assistant that can write and execute Python code. When the user asks for "
        "calculations, data analysis, or programming help, write Python code and use the execute_python "
        "tool to run it. Show the code and explain the results clearly."
    ),
    tools=["execute_python", "calculate"],
)
