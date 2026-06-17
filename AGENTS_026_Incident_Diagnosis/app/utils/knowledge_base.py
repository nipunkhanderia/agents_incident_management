"""Knowledge base of known remediation actions."""

REMEDIATION_PLAYBOOKS = {
    "database_connection_pool": {
        "symptoms": ["connection pool exhausted", "max connections reached", "connection timeout"],
        "actions": [
            {"action": "Scale connection pool", "command": "ALTER SYSTEM SET max_connections = 200;", "risk": "LOW", "automated": True},
            {"action": "Kill idle connections", "command": "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle' AND query_start < now() - interval '5 minutes';", "risk": "MEDIUM", "automated": True},
            {"action": "Restart connection pooler (PgBouncer)", "command": "systemctl restart pgbouncer", "risk": "LOW", "automated": True},
            {"action": "Scale database read replicas", "command": "kubectl scale deployment db-replica --replicas=3", "risk": "LOW", "automated": True},
        ],
    },
    "out_of_memory": {
        "symptoms": ["OutOfMemoryError", "OOM killer", "memory usage critical"],
        "actions": [
            {"action": "Restart affected service", "command": "kubectl rollout restart deployment/{service}", "risk": "MEDIUM", "automated": True},
            {"action": "Increase memory limits", "command": "kubectl set resources deployment/{service} --limits=memory=2Gi", "risk": "LOW", "automated": True},
            {"action": "Enable heap dump for analysis", "command": "kubectl exec {pod} -- jcmd 1 GC.heap_dump /tmp/heapdump.hprof", "risk": "LOW", "automated": False},
            {"action": "Scale horizontally", "command": "kubectl scale deployment/{service} --replicas=3", "risk": "LOW", "automated": True},
        ],
    },
    "network_connectivity": {
        "symptoms": ["connection refused", "ECONNREFUSED", "health check failed", "unreachable"],
        "actions": [
            {"action": "Check network policies", "command": "kubectl get networkpolicies -A", "risk": "LOW", "automated": False},
            {"action": "Restart affected pods", "command": "kubectl delete pod -l app={service}", "risk": "MEDIUM", "automated": True},
            {"action": "Check DNS resolution", "command": "kubectl exec -it {pod} -- nslookup {target_service}", "risk": "LOW", "automated": False},
            {"action": "Verify service endpoints", "command": "kubectl get endpoints {service}", "risk": "LOW", "automated": False},
        ],
    },
    "disk_full": {
        "symptoms": ["unable to persist on disk", "disk usage", "no space left"],
        "actions": [
            {"action": "Clear old logs", "command": "find /var/log -name '*.log' -mtime +7 -delete", "risk": "LOW", "automated": True},
            {"action": "Expand PVC", "command": "kubectl patch pvc {pvc_name} -p '{\"spec\":{\"resources\":{\"requests\":{\"storage\":\"100Gi\"}}}}'", "risk": "LOW", "automated": True},
            {"action": "Purge expired RDB snapshots", "command": "redis-cli CONFIG SET save ''", "risk": "MEDIUM", "automated": True},
        ],
    },
    "queue_backlog": {
        "symptoms": ["queue backlog", "messages pending", "consumer lag"],
        "actions": [
            {"action": "Scale consumers", "command": "kubectl scale deployment/worker --replicas=5", "risk": "LOW", "automated": True},
            {"action": "Increase consumer throughput", "command": "kubectl set env deployment/worker BATCH_SIZE=100", "risk": "LOW", "automated": True},
            {"action": "Dead-letter stale messages", "command": "rabbitmqctl purge_queue dead_letter_queue", "risk": "MEDIUM", "automated": False},
        ],
    },
}


def match_playbook(symptoms: list[str]) -> list[dict]:
    """Find matching remediation playbooks based on symptoms."""
    matches = []
    for playbook_name, playbook in REMEDIATION_PLAYBOOKS.items():
        for symptom in playbook["symptoms"]:
            if any(symptom.lower() in s.lower() for s in symptoms):
                matches.append({"name": playbook_name, **playbook})
                break
    return matches
