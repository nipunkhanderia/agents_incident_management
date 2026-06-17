from app.utils.llm import get_llm
from app.utils.agent_protocol import AgentMessage, AgentMetrics, AgentRole, MessageStatus

MONITOR_PROMPT = """You are an infrastructure monitoring agent. Analyze the following logs and metrics to detect anomalies and incidents.

Logs and Metrics:
{logs}

Identify:
1. **Anomalies Detected**: List each abnormal event with timestamp and service
2. **Severity Assessment**: Rate overall severity (CRITICAL/HIGH/MEDIUM/LOW)
3. **Affected Services**: List all services showing issues
4. **Correlation**: Group related events that appear to be part of the same incident
5. **Timeline**: Provide a chronological timeline of the incident progression

Be precise and reference specific log entries."""


class MonitorAgent:
    """Monitors infrastructure logs/metrics and detects anomalies."""

    def __init__(self):
        self.role = AgentRole.MONITOR

    def analyze(self, logs: list[dict]) -> tuple[str, AgentMessage, AgentMetrics]:
        metrics = AgentMetrics(agent_name="MonitorAgent")
        metrics.start()

        llm = get_llm()
        log_text = "\n".join(
            f"[{l['timestamp']}] [{l['level']}] {l['service']}: {l['message']} | {l['metric']}"
            for l in logs
        )
        prompt = MONITOR_PROMPT.format(logs=log_text)
        metrics.input_tokens = len(prompt.split())

        response = llm.invoke(prompt)
        content = response.content

        metrics.output_tokens = len(content.split())
        metrics.stop()

        critical_count = sum(1 for l in logs if l["level"] == "CRITICAL")
        confidence = min(0.95, 0.7 + (critical_count * 0.05))
        metrics.confidence = confidence

        message = AgentMessage(
            sender=self.role,
            receiver=AgentRole.DIAGNOSIS,
            content=content,
            confidence=confidence,
            tokens_used=metrics.input_tokens + metrics.output_tokens,
            latency_ms=metrics.latency_ms,
            metadata={"log_count": len(logs), "critical_events": critical_count},
        )

        return content, message, metrics
