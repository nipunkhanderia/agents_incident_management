"""DeepEval evaluation metrics for incident diagnosis outputs.
Uses Groq for fast evaluation when available.
"""
try:
    from deepeval.metrics import (
        FaithfulnessMetric,
        AnswerRelevancyMetric,
        HallucinationMetric,
    )
    from deepeval.test_case import LLMTestCase
    from deepeval.models.base_model import DeepEvalBaseLLM
    DEEPEVAL_AVAILABLE = True
except ImportError:
    DEEPEVAL_AVAILABLE = False

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False

from app.config import LLM_PROVIDER, GROQ_API_KEY, GROQ_MODEL, OLLAMA_BASE_URL, OLLAMA_MODEL


if DEEPEVAL_AVAILABLE:
    class GroqEvalModel(DeepEvalBaseLLM):
        """Use Groq API for fast DeepEval evaluation."""

        def __init__(self):
            self.client = Groq(api_key=GROQ_API_KEY)

        def generate(self, prompt: str) -> str:
            response = self.client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.choices[0].message.content

        async def a_generate(self, prompt: str) -> str:
            return self.generate(prompt)

        def get_model_name(self) -> str:
            return f"groq/{GROQ_MODEL}"

        def load_model(self):
            return self.client

    class OllamaEvalModel(DeepEvalBaseLLM):
        """Use Ollama for DeepEval evaluation (slower)."""

        def __init__(self):
            from langchain_ollama import ChatOllama
            self.model_name = OLLAMA_MODEL
            self._llm = ChatOllama(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0.0)

        def generate(self, prompt: str) -> str:
            return self._llm.invoke(prompt).content

        async def a_generate(self, prompt: str) -> str:
            return self.generate(prompt)

        def get_model_name(self) -> str:
            return self.model_name

        def load_model(self):
            return self._llm


def _get_eval_model():
    if not DEEPEVAL_AVAILABLE:
        return None
    if GROQ_AVAILABLE and GROQ_API_KEY:
        return GroqEvalModel()
    return OllamaEvalModel()


def evaluate_faithfulness(output: str, retrieval_context: list[str]) -> dict:
    if not DEEPEVAL_AVAILABLE:
        return {"score": None, "reason": "deepeval not installed", "passed": None}
    try:
        model = _get_eval_model()
        metric = FaithfulnessMetric(model=model, threshold=0.7)
        test_case = LLMTestCase(
            input="Diagnose the infrastructure incident",
            actual_output=output,
            retrieval_context=retrieval_context,
        )
        metric.measure(test_case)
        return {"score": metric.score, "reason": metric.reason, "passed": metric.is_successful()}
    except Exception as e:
        return {"score": None, "reason": str(e), "passed": None}


def evaluate_relevancy(query: str, output: str) -> dict:
    if not DEEPEVAL_AVAILABLE:
        return {"score": None, "reason": "deepeval not installed", "passed": None}
    try:
        model = _get_eval_model()
        metric = AnswerRelevancyMetric(model=model, threshold=0.7)
        test_case = LLMTestCase(input=query, actual_output=output)
        metric.measure(test_case)
        return {"score": metric.score, "reason": metric.reason, "passed": metric.is_successful()}
    except Exception as e:
        return {"score": None, "reason": str(e), "passed": None}


def evaluate_hallucination(output: str, context: list[str]) -> dict:
    if not DEEPEVAL_AVAILABLE:
        return {"score": None, "reason": "deepeval not installed", "passed": None}
    try:
        model = _get_eval_model()
        metric = HallucinationMetric(model=model, threshold=0.5)
        test_case = LLMTestCase(input="Analyze incident", actual_output=output, context=context)
        metric.measure(test_case)
        return {"score": metric.score, "reason": metric.reason, "passed": metric.is_successful()}
    except Exception as e:
        return {"score": None, "reason": str(e), "passed": None}


def run_full_evaluation(output: str, query: str, context: list[str]) -> dict:
    results = {
        "faithfulness": evaluate_faithfulness(output, context),
        "relevancy": evaluate_relevancy(query, output),
        "hallucination": evaluate_hallucination(output, context),
    }
    scores = [r["score"] for r in results.values() if r["score"] is not None]
    results["aggregate_score"] = sum(scores) / len(scores) if scores else None
    return results
