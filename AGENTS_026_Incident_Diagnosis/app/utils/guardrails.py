"""Output guardrails for incident diagnosis pipeline."""
from pydantic import BaseModel, Field
from app.utils.llm import get_llm

VALIDATION_PROMPT = """You are a quality validator for an incident diagnosis system. Evaluate this AI output:

Output to validate:
{output}

Original input context (first 1000 chars):
{context}

Respond with ONLY a JSON object:
{{"grounded": true/false, "complete": true/false, "coherent": true/false, "hallucination_risk": "LOW"/"MEDIUM"/"HIGH", "confidence": 0.0-1.0, "issues": ["issue1"]}}"""


class GuardrailResult(BaseModel):
    grounded: bool = True
    complete: bool = True
    coherent: bool = True
    hallucination_risk: str = "LOW"
    confidence: float = Field(ge=0.0, le=1.0, default=0.8)
    issues: list[str] = Field(default_factory=list)


def validate_output(output: str, context: str) -> GuardrailResult:
    llm = get_llm(temperature=0.0)
    prompt = VALIDATION_PROMPT.format(output=output[:2000], context=context[:1000])
    try:
        response = llm.invoke(prompt)
        import json
        content = response.content
        start = content.find("{")
        end = content.rfind("}") + 1
        if start != -1 and end > start:
            data = json.loads(content[start:end])
            return GuardrailResult(**data)
    except Exception:
        pass
    return GuardrailResult(confidence=0.5, issues=["Guardrail validation could not parse response"])


def check_guardrails(output: str, context: str, min_confidence: float = 0.3) -> tuple[bool, GuardrailResult]:
    result = validate_output(output, context)
    passed = result.confidence >= min_confidence and result.hallucination_risk != "HIGH"
    return passed, result
