"""Structured Agent-to-Agent message protocol for Incident Diagnosis."""
import time
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class AgentRole(str, Enum):
    MONITOR = "monitor"
    DIAGNOSIS = "diagnosis"
    REMEDIATION = "remediation"
    ORCHESTRATOR = "orchestrator"


class MessageStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    AWAITING_APPROVAL = "awaiting_approval"


class AgentMessage(BaseModel):
    sender: AgentRole
    receiver: AgentRole
    content: str
    confidence: float = Field(ge=0.0, le=1.0)
    status: MessageStatus = MessageStatus.SUCCESS
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    tokens_used: int = 0
    latency_ms: float = 0.0
    metadata: dict = Field(default_factory=dict)


class AgentMetrics(BaseModel):
    agent_name: str
    start_time: float = 0.0
    end_time: float = 0.0
    latency_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    confidence: float = 0.0

    def start(self):
        self.start_time = time.time()

    def stop(self):
        self.end_time = time.time()
        self.latency_ms = (self.end_time - self.start_time) * 1000


class PipelineMetrics(BaseModel):
    total_latency_ms: float = 0.0
    total_tokens: int = 0
    agent_metrics: list[AgentMetrics] = Field(default_factory=list)
    messages: list[AgentMessage] = Field(default_factory=list)
    evaluation_scores: dict = Field(default_factory=dict)

    def add_agent_metric(self, metric: AgentMetrics):
        self.agent_metrics.append(metric)
        self.total_latency_ms += metric.latency_ms
        self.total_tokens += metric.input_tokens + metric.output_tokens

    def add_message(self, msg: AgentMessage):
        self.messages.append(msg)
