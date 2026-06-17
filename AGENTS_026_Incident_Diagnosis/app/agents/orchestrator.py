from app.agents.monitor_agent import MonitorAgent
from app.agents.diagnosis_agent import DiagnosisAgent
from app.agents.remediation_agent import RemediationAgent
from app.utils.agent_protocol import PipelineMetrics
from app.utils.guardrails import check_guardrails
from app.utils.incident_rag import find_similar_incidents


class IncidentOrchestrator:
    """Orchestrates the multi-agent incident diagnosis pipeline with metrics and guardrails."""

    def __init__(self):
        self.monitor_agent = MonitorAgent()
        self.diagnosis_agent = DiagnosisAgent()
        self.remediation_agent = RemediationAgent()
        self.pipeline_metrics = PipelineMetrics()

    def run(self, logs: list[dict], enable_guardrails: bool = True) -> dict:
        # Step 1: Monitor & detect
        monitoring, msg_mon, metrics_mon = self.monitor_agent.analyze(logs)
        self.pipeline_metrics.add_agent_metric(metrics_mon)
        self.pipeline_metrics.add_message(msg_mon)

        guardrail_results = {}
        log_context = "\n".join(f"[{l['level']}] {l['service']}: {l['message']}" for l in logs)

        if enable_guardrails:
            passed, gr = check_guardrails(monitoring, log_context)
            guardrail_results["monitoring"] = {"passed": passed, "details": gr.model_dump()}

        # Step 2: RAG - find similar historical incidents
        similar_incidents = find_similar_incidents(monitoring, k=3)
        rag_context = "\n\n".join(
            f"Similar Past Incident:\n{inc['content']}" for inc in similar_incidents
        )

        # Step 3: Root cause analysis (enriched with historical context)
        enriched_monitoring = f"{monitoring}\n\n--- Historical Context (Similar Incidents) ---\n{rag_context}"
        diagnosis, msg_diag, metrics_diag = self.diagnosis_agent.diagnose(enriched_monitoring)
        self.pipeline_metrics.add_agent_metric(metrics_diag)
        self.pipeline_metrics.add_message(msg_diag)

        if enable_guardrails:
            passed, gr = check_guardrails(diagnosis, monitoring)
            guardrail_results["diagnosis"] = {"passed": passed, "details": gr.model_dump()}

        # Step 4: Remediation
        symptoms = [log["message"] for log in logs if log["level"] in ("ERROR", "CRITICAL")]
        remediation, msg_rem, metrics_rem = self.remediation_agent.recommend(diagnosis, symptoms)
        self.pipeline_metrics.add_agent_metric(metrics_rem)
        self.pipeline_metrics.add_message(msg_rem)

        if enable_guardrails:
            passed, gr = check_guardrails(remediation, diagnosis)
            guardrail_results["remediation"] = {"passed": passed, "details": gr.model_dump()}

        # Check if human approval needed
        requires_approval = msg_rem.metadata.get("requires_approval", False)

        return {
            "monitoring_analysis": monitoring,
            "root_cause_analysis": diagnosis,
            "remediation_plan": remediation,
            "similar_incidents": similar_incidents,
            "pipeline_metrics": self.pipeline_metrics,
            "guardrail_results": guardrail_results,
            "requires_approval": requires_approval,
            "logs_analyzed": len(logs),
            "critical_events": sum(1 for l in logs if l["level"] == "CRITICAL"),
            "log_context": log_context,
        }
