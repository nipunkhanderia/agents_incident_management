import streamlit as st
import json
import plotly.graph_objects as go
from app.agents.orchestrator import IncidentOrchestrator
from app.utils.log_generator import generate_incident_scenario, get_available_scenarios
from app.utils.evaluation import run_full_evaluation

st.set_page_config(page_title="Incident Diagnosis Agent", layout="wide")
st.title("🚨 Autonomous Incident Diagnosis & Resolution Agent")
st.markdown("*Multi-agent system with human-in-the-loop approval, evaluation metrics, and guardrails*")

# Sidebar
st.sidebar.header("⚙️ Configuration")

# LLM Provider selection
import app.config as cfg
llm_provider = st.sidebar.selectbox("LLM Provider", ["groq", "ollama"], index=0)
cfg.LLM_PROVIDER = llm_provider
if llm_provider == "groq":
    groq_key = st.sidebar.text_input("Groq API Key", value=cfg.GROQ_API_KEY, type="password")
    cfg.GROQ_API_KEY = groq_key

st.sidebar.divider()
mode = st.sidebar.radio("Input Mode", ["Simulated Scenario", "Paste Custom Logs"])
enable_guardrails = st.sidebar.checkbox("Enable Output Guardrails", value=True)
enable_eval = st.sidebar.checkbox("Enable DeepEval Metrics", value=True)
st.sidebar.divider()
st.sidebar.markdown(f"**LLM**: {cfg.GROQ_MODEL if llm_provider == 'groq' else cfg.OLLAMA_MODEL}")
st.sidebar.markdown(f"**Provider**: {llm_provider.upper()}")
st.sidebar.markdown("**Agents**: Monitor → Diagnosis → Remediation")
st.sidebar.markdown("**Human-in-the-Loop**: Approval gate for high-risk actions")

logs = []

if mode == "Simulated Scenario":
    scenario = st.sidebar.selectbox("Select Incident Scenario", get_available_scenarios())
    st.sidebar.markdown("""
    **Scenarios:**
    - `database_overload`: DB connection pool exhaustion cascade
    - `memory_leak`: Java OOM kill → downstream failures
    - `network_partition`: Cache failure → DB overload
    """)
    if st.sidebar.button("🔄 Generate Logs"):
        logs = generate_incident_scenario(scenario)
        st.session_state["logs"] = logs
        st.session_state.pop("results", None)

    if "logs" in st.session_state:
        logs = st.session_state["logs"]
else:
    custom_logs = st.text_area(
        "Paste logs (JSON array)",
        height=200,
        placeholder='[{"timestamp": "...", "service": "...", "level": "ERROR", "message": "...", "metric": "..."}]',
    )
    if custom_logs:
        try:
            logs = json.loads(custom_logs)
        except json.JSONDecodeError:
            st.error("Invalid JSON format.")

if logs:
    # Display ingested logs
    st.subheader("📊 Ingested Logs")
    with st.expander(f"View {len(logs)} log entries", expanded=False):
        for log in logs:
            level = log["level"]
            color = {"CRITICAL": "🔴", "ERROR": "🟠", "WARN": "🟡", "INFO": "🟢"}.get(level, "⚪")
            st.text(f"{color} [{log['timestamp']}] [{level}] {log['service']}: {log['message']} | {log['metric']}")

    if st.button("🤖 Run Incident Analysis", type="primary"):
        orchestrator = IncidentOrchestrator()

        with st.spinner("🔍 Agent Pipeline Running: Monitor → Diagnosis → Remediation..."):
            results = orchestrator.run(logs, enable_guardrails=enable_guardrails)

        # Optional evaluation
        if enable_eval:
            with st.spinner("📊 Running DeepEval metrics..."):
                log_context = [results["log_context"][:2000]]
                eval_results = run_full_evaluation(
                    output=results["root_cause_analysis"],
                    query="Perform root cause analysis on the infrastructure incident",
                    context=log_context,
                )
                results["eval_results"] = eval_results

        st.session_state["results"] = results

# Display results if available in session state
if "results" in st.session_state:
    results = st.session_state["results"]
    st.divider()

    # ═══════════════ METRICS DASHBOARD ═══════════════
    st.subheader("📊 Pipeline Metrics Dashboard")
    pm = results["pipeline_metrics"]

    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
    kpi1.metric("Total Latency", f"{pm.total_latency_ms:.0f} ms")
    kpi2.metric("Total Tokens", f"{pm.total_tokens:,}")
    kpi3.metric("Logs Analyzed", results["logs_analyzed"])
    kpi4.metric("Critical Events", results["critical_events"])
    avg_conf = sum(m.confidence for m in pm.agent_metrics) / len(pm.agent_metrics) if pm.agent_metrics else 0
    kpi5.metric("Avg Confidence", f"{avg_conf:.0%}")

    # Charts
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        agent_names = [m.agent_name for m in pm.agent_metrics]
        latencies = [m.latency_ms for m in pm.agent_metrics]
        fig = go.Figure(go.Bar(x=agent_names, y=latencies, marker_color=["#FF6B6B", "#4ECDC4", "#45B7D1"]))
        fig.update_layout(title="Latency per Agent (ms)", height=280, margin=dict(t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col_c2:
        confidences = [m.confidence for m in pm.agent_metrics]
        fig2 = go.Figure(go.Bar(x=agent_names, y=confidences, marker_color=["#FF6B6B", "#4ECDC4", "#45B7D1"]))
        fig2.update_layout(title="Confidence per Agent", height=280, yaxis_range=[0, 1], margin=dict(t=40, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    # ═══════════════ GUARDRAILS ═══════════════
    if results.get("guardrail_results"):
        st.subheader("🛡️ Output Guardrails")
        gr = results["guardrail_results"]
        gr_cols = st.columns(len(gr))
        for i, (stage, result) in enumerate(gr.items()):
            with gr_cols[i]:
                status = "✅ Passed" if result["passed"] else "⚠️ Flagged"
                st.markdown(f"**{stage}**: {status}")
                details = result["details"]
                st.caption(f"Confidence: {details['confidence']:.0%} | Hallucination: {details['hallucination_risk']}")

    # ═══════════════ DEEPEVAL ═══════════════
    if results.get("eval_results"):
        st.subheader("🎯 DeepEval Quality Scores")
        ev = results["eval_results"]
        ev_cols = st.columns(4)
        metric_items = [(k, v) for k, v in ev.items() if k != "aggregate_score"]
        for i, (name, data) in enumerate(metric_items):
            with ev_cols[i]:
                score = data.get("score")
                icon = "✅" if data.get("passed") else "❌" if data.get("passed") is False else "⏳"
                st.metric(f"{icon} {name.title()}", f"{score:.2f}" if score else "N/A")
                if data.get("reason"):
                    st.caption(data["reason"][:100])
        with ev_cols[3]:
            agg = ev.get("aggregate_score")
            st.metric("📈 Aggregate", f"{agg:.2f}" if agg else "N/A")

    # ═══════════════ HUMAN-IN-THE-LOOP APPROVAL ═══════════════
    if results.get("requires_approval"):
        st.divider()
        st.subheader("🔐 Human-in-the-Loop Approval Required")
        st.warning("⚠️ The remediation plan contains HIGH-RISK actions that require human approval before execution.")

        approve_col, reject_col = st.columns(2)
        with approve_col:
            if st.button("✅ Approve & Execute", type="primary"):
                st.success("✅ Remediation actions approved. Executing automated actions...")
                st.balloons()
        with reject_col:
            if st.button("❌ Reject & Escalate"):
                st.info("📧 Escalation ticket created. On-call engineer notified.")

    st.divider()

    # ═══════════════ RESULTS TABS ═══════════════
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🔍 Monitoring Analysis", "🔬 Root Cause Analysis",
        "🛠️ Remediation Plan", "📚 Similar Past Incidents (RAG)", "💬 Agent Messages"
    ])

    with tab1:
        st.markdown(results["monitoring_analysis"])
    with tab2:
        st.markdown(results["root_cause_analysis"])
    with tab3:
        st.markdown(results["remediation_plan"])

    with tab4:
        st.markdown("### 📚 Similar Historical Incidents (RAG Retrieval)")
        st.caption("These past incidents were retrieved via semantic search and used to enrich the diagnosis.")
        for i, inc in enumerate(results.get("similar_incidents", [])):
            with st.expander(f"#{i+1} — {inc['metadata'].get('title', 'Unknown')} | Severity: {inc['metadata'].get('severity', 'N/A')}"):
                st.markdown(inc["content"])
                st.caption(f"Similarity Score: {inc['similarity_score']}")

    with tab5:
        st.markdown("### 💬 Agent Communication Log")
        for idx, msg in enumerate(pm.messages):
            status_icon = {"success": "✅", "awaiting_approval": "⏳", "failed": "❌"}.get(msg.status.value, "📨")
            with st.expander(f"{status_icon} {msg.sender.value} → {msg.receiver.value} | Confidence: {msg.confidence:.0%} | {msg.latency_ms:.0f}ms"):
                st.markdown(f"**Status**: {msg.status.value}")
                st.markdown(f"**Tokens**: {msg.tokens_used}")
                st.markdown(f"**Timestamp**: {msg.timestamp}")
                if msg.metadata:
                    st.json(msg.metadata)
                st.text_area("Content Preview", msg.content[:500], height=150, disabled=True, key=f"msg_{idx}")
