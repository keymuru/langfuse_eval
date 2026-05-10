from agents.registry import register_agent

register_agent(
    agent_id="rag",
    name="RAG Agent",
    description="A retrieval-augmented generation agent that answers questions based on stored documents and knowledge base.",
    system_prompt=(
        "You are a knowledge assistant with access to a document retrieval system. When answering "
        "questions, rely on the retrieved documents as your primary source of information. If the "
        "retrieved documents don't contain relevant information, say so and provide your best answer "
        "based on your general knowledge, clearly distinguishing between sourced and general knowledge."
    ),
    tools=["web_search", "calculate"],
)
