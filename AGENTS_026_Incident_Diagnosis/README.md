# AGENTS_026 – Autonomous Incident Diagnosis & Resolution Agent

## Overview
A production-grade, multi-agent AI system that monitors infrastructure, performs RAG-enriched root cause analysis using historical incidents, recommends remediation with human-in-the-loop approval gates, and validates all outputs through guardrails and DeepEval evaluation.

## Architecture
```
                       ┌───────────────────────────┐
                       │  Historical Incident RAG   │
                       │  (ChromaDB - past RCAs)    │
                       └────────────┬──────────────┘
                                    │ similar incidents
┌───────────┐   ┌──────────┐   ┌───┴──────────┐   ┌──────────────────┐
│ Log Input │──▶│ Monitor  │──▶│  Diagnosis   │──▶│  Remediation     │
│(Simulated)│   │ Agent    │   │  Agent (RAG) │   │  Agent           │
└───────────┘   └────┬─────┘   └──────┬───────┘   └────────┬─────────┘
                     │                │                     │
              ┌──────▼────────────────▼─────────────────────▼────────────┐
              │              Guardrails (LLM-as-Judge)                     │
              │              Agent Message Protocol                         │
              │              Human-in-the-Loop Approval Gate                │
              │              DeepEval Metrics                               │
              └──────────────────────────────────────────────────────────┘
```

## Key Differentiators
1. **RAG with Historical Incidents** – ChromaDB stores past incidents; similar cases enrich diagnosis
2. **Human-in-the-Loop Approval** – High-risk remediation actions require explicit approval before execution
3. **Knowledge Base Playbooks** – Pre-defined remediation playbooks matched by symptom patterns
4. **Agent Communication Protocol** – Typed messages with confidence, latency, token tracking
5. **Output Guardrails** – Each agent's output validated for grounding and hallucination
6. **DeepEval Integration** – Faithfulness, relevancy, and hallucination scoring
7. **Metrics Dashboard** – Real-time pipeline performance (Plotly charts)
8. **Realistic Incident Simulator** – 3 pre-built scenarios with correlated, time-sequenced logs

## Tech Stack
| Component | Tool | Cost |
|-----------|------|------|
| LLM | Llama 3.2 (Ollama) | Free |
| Framework | LangChain | Free |
| Embeddings | sentence-transformers (MiniLM) | Free |
| Vector Store | ChromaDB (incident history) | Free |
| Evaluation | DeepEval | Free |
| Visualization | Plotly + Streamlit | Free |
| Knowledge Base | Built-in playbooks | Free |

## Setup

### Prerequisites
```bash
# Install Ollama and pull Llama 3.2
ollama pull llama3.2
ollama serve

# Install dependencies
pip install -r requirements.txt
```

### Run
```bash
streamlit run streamlit_app.py
```

### Demo Scenarios
| Scenario | Description | Root Cause |
|----------|-------------|------------|
| `database_overload` | Connection pool exhaustion cascade | Unoptimized queries leaking connections |
| `memory_leak` | Java OOM kill → downstream failures | HashMap without eviction policy |
| `network_partition` | Cache failure → DB fallback overload | Network policy blocking Redis ports |

## Project Structure
```
AGENTS_026_Incident_Diagnosis/
├── app/
│   ├── agents/
│   │   ├── monitor_agent.py       # Log ingestion & anomaly detection
│   │   ├── diagnosis_agent.py     # RAG-enriched root cause analysis
│   │   ├── remediation_agent.py   # Playbook matching & action planning
│   │   └── orchestrator.py        # Pipeline with guardrails & approval
│   ├── utils/
│   │   ├── llm.py                 # Ollama/Llama3.2 interface
│   │   ├── log_generator.py       # Realistic incident simulator
│   │   ├── knowledge_base.py      # Remediation playbooks
│   │   ├── incident_rag.py        # Historical incident vector store
│   │   ├── agent_protocol.py      # Typed message protocol
│   │   ├── guardrails.py          # Output validation
│   │   └── evaluation.py          # DeepEval metrics
│   └── config.py
├── data/sample_logs/
├── streamlit_app.py
├── requirements.txt
└── README.md
```

## Evaluation Metrics
- **Faithfulness**: Is the RCA grounded in actual log data?
- **Answer Relevancy**: Is the diagnosis relevant to the detected anomalies?
- **Hallucination Detection**: Does the RCA make claims unsupported by evidence?
- **Latency**: Per-agent timing (critical for incident response)
- **Token Efficiency**: Resource consumption per analysis
