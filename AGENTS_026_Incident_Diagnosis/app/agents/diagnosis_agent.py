from app.utils.llm import get_llm
from app.utils.agent_protocol import AgentMessage, AgentMetrics, AgentRole, MessageStatus

RCA_PROMPT = """You are a senior Site Reliability Engineer performing root cause analysis. Based on the monitoring analysis below, determine the root cause of the incident.

Monitoring Analysis:
{analysis}

Provide:
1. **Root Cause**: The primary underlying cause of the incident
2. **Contributing Factors**: Secondary issues that worsened the situation
3. **Blast Radius**: Full list of affected services and their impact level
4. **Failure Chain**: The sequence of failures (A caused B, which caused C...)
5. **Evidence**: Specific log entries/metrics supporting your conclusion
6. **Confidence Level**: How confident are you in this diagnosis (HIGH/MEDIUM/LOW) and why

Be definitive in your root cause identification. Avoid vague conclusions."""


class DiagnosisAgent:
    """Performs root cause analysis on detected incidents."""

    def __init__(self):
        self.role = AgentRole.DIAGNOSIS

    def diagnose(self, monitoring_analysis: str) -> tuple[str, AgentMessage, AgentMetrics]:
        metrics = AgentMetrics(agent_name="DiagnosisAgent")
        metrics.start()

        llm = get_llm()
        prompt = RCA_PROMPT.format(analysis=monitoring_analysis)
        metrics.input_tokens = len(prompt.split())

        response = llm.invoke(prompt)
        content = response.content

        metrics.output_tokens = len(content.split())
        metrics.stop()

        has_rca = any(k in content.lower() for k in ["root cause", "failure chain", "evidence"])
        confidence = 0.85 if has_rca else 0.6
        metrics.confidence = confidence

        message = AgentMessage(
            sender=self.role,
            receiver=AgentRole.REMEDIATION,
            content=content,
            confidence=confidence,
            tokens_used=metrics.input_tokens + metrics.output_tokens,
            latency_ms=metrics.latency_ms,
        )

        return content, message, metrics
