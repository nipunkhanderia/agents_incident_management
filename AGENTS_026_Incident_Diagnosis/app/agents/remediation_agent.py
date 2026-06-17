from app.utils.llm import get_llm
from app.utils.knowledge_base import match_playbook
from app.utils.agent_protocol import AgentMessage, AgentMetrics, AgentRole, MessageStatus

REMEDIATION_PROMPT = """You are an automated remediation agent. Based on the root cause analysis and available playbooks, recommend and prioritize resolution actions.

Root Cause Analysis:
{diagnosis}

Available Remediation Playbooks:
{playbooks}

Provide a prioritized remediation plan:

## Immediate Actions (Auto-executable, restore service NOW)
For each action provide:
- Action name
- Command to execute
- Risk level (LOW/MEDIUM/HIGH)
- Expected outcome
- Auto-execute: YES/NO

## Short-term Actions (within 1 hour, may need approval)
- Action, rationale, command

## Post-Incident Actions (prevent recurrence)
- Permanent fix recommendations

## ITSM Ticket
Generate a structured incident ticket:
- Title:
- Severity:
- Impact:
- Root Cause:
- Resolution Steps:
- Teams Involved:"""


class RemediationAgent:
    """Recommends and orchestrates remediation actions with human-in-the-loop."""

    def __init__(self):
        self.role = AgentRole.REMEDIATION

    def recommend(self, diagnosis: str, symptoms: list[str]) -> tuple[str, AgentMessage, AgentMetrics]:
        metrics = AgentMetrics(agent_name="RemediationAgent")
        metrics.start()

        llm = get_llm()
        playbooks = match_playbook(symptoms)
        playbook_text = ""
        for pb in playbooks:
            playbook_text += f"\n--- Playbook: {pb['name']} ---\n"
            for action in pb["actions"]:
                playbook_text += f"  - {action['action']}: `{action['command']}` [Risk: {action['risk']}, Auto: {action['automated']}]\n"

        if not playbook_text:
            playbook_text = "No pre-defined playbooks matched. Recommend actions based on your analysis."

        prompt = REMEDIATION_PROMPT.format(diagnosis=diagnosis, playbooks=playbook_text)
        metrics.input_tokens = len(prompt.split())

        response = llm.invoke(prompt)
        content = response.content

        metrics.output_tokens = len(content.split())
        metrics.stop()

        has_actions = any(k in content.lower() for k in ["immediate", "auto-execute", "itsm"])
        confidence = 0.8 if has_actions else 0.55
        metrics.confidence = confidence

        has_high_risk = "high" in content.lower() and "risk" in content.lower()
        status = MessageStatus.AWAITING_APPROVAL if has_high_risk else MessageStatus.SUCCESS

        message = AgentMessage(
            sender=self.role,
            receiver=AgentRole.ORCHESTRATOR,
            content=content,
            confidence=confidence,
            status=status,
            tokens_used=metrics.input_tokens + metrics.output_tokens,
            latency_ms=metrics.latency_ms,
            metadata={"playbooks_matched": len(playbooks), "requires_approval": has_high_risk},
        )

        return content, message, metrics
