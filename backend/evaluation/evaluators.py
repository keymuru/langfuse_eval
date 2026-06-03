"""
Evaluation scoring functions (evaluators).
"""

import logging

from chat.copilot_service import create_chat_session, stream_session_response

logger = logging.getLogger(__name__)


class BaseEvaluator:
    """Base evaluator class."""

    name: str = "base"

    async def score(self, input_text: str, expected: str, actual: str, **kwargs) -> float:
        raise NotImplementedError


class ExactMatchEvaluator(BaseEvaluator):
    """Exact string match (case-insensitive)."""

    name = "exact_match"

    async def score(self, input_text: str, expected: str, actual: str, **kwargs) -> float:
        if not expected:
            return 0.0
        return 1.0 if actual.strip().lower() == expected.strip().lower() else 0.0


class ContainsEvaluator(BaseEvaluator):
    """Check if the expected output (or keywords) appear in the actual output."""

    name = "contains"

    async def score(self, input_text: str, expected: str, actual: str, **kwargs) -> float:
        if not expected:
            return 0.0
        keywords = [k.strip() for k in expected.split(",") if k.strip()]
        if not keywords:
            return 0.0
        matches = sum(1 for k in keywords if k.lower() in actual.lower())
        return matches / len(keywords)


class LengthEvaluator(BaseEvaluator):
    """Score based on response length — penalizes very short or very long responses."""

    name = "length"

    async def score(self, input_text: str, expected: str, actual: str, **kwargs) -> float:
        min_len = kwargs.get("min_length", 50)
        max_len = kwargs.get("max_length", 2000)
        length = len(actual)
        if length < min_len:
            return length / min_len
        if length > max_len:
            return max(0, 1 - (length - max_len) / max_len)
        return 1.0


class LLMJudgeEvaluator(BaseEvaluator):
    """Use an LLM (via Copilot SDK) to score the output quality."""

    name = "llm_judge"

    def __init__(self, model: str = "gpt-4o-mini"):
        self.model = model

    async def score(self, input_text: str, expected: str, actual: str, **kwargs) -> float:
        rubric = kwargs.get("rubric", "accuracy, relevance, and helpfulness")

        judge_prompt = f"""You are an expert evaluator. Score the AI assistant's response on a scale of 0.0 to 1.0.

Evaluation criteria: {rubric}

User question: {input_text}

{f"Expected answer: {expected}" if expected else ""}

AI response: {actual}

Respond with ONLY a number between 0.0 and 1.0, nothing else."""

        try:
            session = await create_chat_session(
                model=self.model,
                system_prompt="You are a precise scoring judge. Output only a decimal number.",
                agent_id="llm_judge",
            )

            full_response = ""
            try:
                async for event in stream_session_response(session, judge_prompt):
                    if event["type"] == "text_delta":
                        full_response += event.get("content", "")
                    elif event["type"] in ("done", "error"):
                        if event["type"] == "done":
                            full_response = event.get("full_response", full_response)
                        break
            finally:
                try:
                    session.destroy()
                except Exception:
                    pass

            score_str = full_response.strip()
            return max(0.0, min(1.0, float(score_str)))
        except Exception as e:
            logger.warning("LLM Judge evaluation failed: %s", e)
            return 0.0


# ── Evaluator Registry ──────────────────────────────────────

EVALUATORS: dict[str, BaseEvaluator] = {
    "exact_match": ExactMatchEvaluator(),
    "contains": ContainsEvaluator(),
    "length": LengthEvaluator(),
    "llm_judge": LLMJudgeEvaluator(),
}


def get_evaluator(name: str) -> BaseEvaluator | None:
    return EVALUATORS.get(name)


async def run_evaluators(
    input_text: str, expected: str, actual: str, evaluator_names: list[str] | None = None, **kwargs
) -> dict[str, float]:
    """Run multiple evaluators and return a dict of scores."""
    if evaluator_names is None:
        evaluator_names = ["contains", "length", "llm_judge"]

    scores = {}
    for name in evaluator_names:
        evaluator = get_evaluator(name)
        if evaluator:
            try:
                scores[name] = await evaluator.score(input_text, expected, actual, **kwargs)
            except Exception as e:
                logger.warning("Evaluator %s failed: %s", name, e)
                scores[name] = 0.0
    return scores
