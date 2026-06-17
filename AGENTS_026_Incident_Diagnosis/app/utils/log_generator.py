"""Simulated log generator for demo purposes."""
import random
from datetime import datetime, timedelta

SERVICES = ["api-gateway", "auth-service", "payment-service", "db-primary", "db-replica", "cache-redis", "load-balancer", "worker-queue"]
LOG_LEVELS = ["INFO", "WARN", "ERROR", "CRITICAL"]

ERROR_TEMPLATES = [
    {"service": "db-primary", "level": "CRITICAL", "message": "Connection pool exhausted - max connections (100) reached", "metric": "db_connections: 100/100"},
    {"service": "api-gateway", "level": "ERROR", "message": "Upstream timeout after 30s connecting to payment-service", "metric": "response_time: 30200ms"},
    {"service": "payment-service", "level": "CRITICAL", "message": "OutOfMemoryError: Java heap space - container killed by OOM killer", "metric": "memory_usage: 98.7%"},
    {"service": "auth-service", "level": "ERROR", "message": "Redis connection refused - ECONNREFUSED 10.0.1.5:6379", "metric": "cache_hit_rate: 0%"},
    {"service": "cache-redis", "level": "CRITICAL", "message": "MISCONF Redis is configured to save RDB snapshots, but is currently unable to persist on disk", "metric": "disk_usage: 99.2%"},
    {"service": "load-balancer", "level": "ERROR", "message": "Health check failed for 3/5 backend nodes", "metric": "healthy_nodes: 2/5"},
    {"service": "worker-queue", "level": "ERROR", "message": "Message queue backlog exceeding threshold - 50000 messages pending", "metric": "queue_depth: 50000"},
    {"service": "db-replica", "level": "CRITICAL", "message": "Replication lag exceeded 120s - replica may be stale", "metric": "replication_lag: 125s"},
]

NORMAL_TEMPLATES = [
    {"service": "api-gateway", "level": "INFO", "message": "Request processed successfully", "metric": "response_time: 45ms"},
    {"service": "auth-service", "level": "INFO", "message": "Token validated successfully", "metric": "cache_hit_rate: 94%"},
    {"service": "payment-service", "level": "INFO", "message": "Transaction completed", "metric": "memory_usage: 62%"},
    {"service": "db-primary", "level": "INFO", "message": "Query executed in 12ms", "metric": "db_connections: 45/100"},
]


def generate_incident_scenario(scenario: str = "database_overload") -> list[dict]:
    """Generate a realistic incident scenario with correlated logs."""
    scenarios = {
        "database_overload": [
            {"timestamp": -300, "service": "db-primary", "level": "WARN", "message": "Connection pool usage at 80% (80/100)", "metric": "db_connections: 80/100"},
            {"timestamp": -240, "service": "api-gateway", "level": "WARN", "message": "Increased latency detected on /api/orders endpoint", "metric": "response_time: 2500ms"},
            {"timestamp": -180, "service": "db-primary", "level": "ERROR", "message": "Connection pool at 95% - new connections queuing", "metric": "db_connections: 95/100"},
            {"timestamp": -120, "service": "payment-service", "level": "ERROR", "message": "Database query timeout after 30s on transaction_history", "metric": "query_timeout_count: 15"},
            {"timestamp": -90, "service": "db-primary", "level": "CRITICAL", "message": "Connection pool exhausted - max connections (100) reached. Rejecting new connections.", "metric": "db_connections: 100/100"},
            {"timestamp": -60, "service": "api-gateway", "level": "CRITICAL", "message": "HTTP 503 rate exceeded 50% - service degradation", "metric": "error_rate: 52%"},
            {"timestamp": -30, "service": "worker-queue", "level": "ERROR", "message": "Failed to process async jobs - database unavailable", "metric": "failed_jobs: 234"},
            {"timestamp": -10, "service": "load-balancer", "level": "ERROR", "message": "Health check failed for payment-service and api-gateway", "metric": "healthy_nodes: 3/5"},
        ],
        "memory_leak": [
            {"timestamp": -600, "service": "payment-service", "level": "INFO", "message": "Service started - memory baseline 512MB", "metric": "memory_usage: 45%"},
            {"timestamp": -300, "service": "payment-service", "level": "WARN", "message": "Memory usage increasing - GC unable to reclaim objects", "metric": "memory_usage: 72%"},
            {"timestamp": -180, "service": "payment-service", "level": "WARN", "message": "GC pause time exceeded 5s - stop-the-world event", "metric": "gc_pause: 5200ms"},
            {"timestamp": -120, "service": "payment-service", "level": "ERROR", "message": "Memory usage critical - approaching container limit", "metric": "memory_usage: 91%"},
            {"timestamp": -60, "service": "payment-service", "level": "CRITICAL", "message": "OutOfMemoryError: Java heap space - container killed by OOM killer", "metric": "memory_usage: 98.7%"},
            {"timestamp": -45, "service": "api-gateway", "level": "ERROR", "message": "Upstream connection refused - payment-service unreachable", "metric": "response_time: timeout"},
            {"timestamp": -30, "service": "load-balancer", "level": "ERROR", "message": "Backend payment-service removed from pool - health check failed", "metric": "healthy_nodes: 4/5"},
            {"timestamp": -10, "service": "worker-queue", "level": "ERROR", "message": "Payment processing jobs failing - downstream unavailable", "metric": "failed_jobs: 89"},
        ],
        "network_partition": [
            {"timestamp": -180, "service": "cache-redis", "level": "WARN", "message": "Intermittent connection timeouts to replica nodes", "metric": "connection_errors: 12"},
            {"timestamp": -120, "service": "auth-service", "level": "ERROR", "message": "Redis connection refused - ECONNREFUSED 10.0.1.5:6379", "metric": "cache_hit_rate: 0%"},
            {"timestamp": -90, "service": "db-replica", "level": "CRITICAL", "message": "Replication lag exceeded 120s - replica may be stale", "metric": "replication_lag: 125s"},
            {"timestamp": -60, "service": "api-gateway", "level": "ERROR", "message": "Increased 5xx errors - auth service returning 500", "metric": "error_rate: 35%"},
            {"timestamp": -45, "service": "auth-service", "level": "CRITICAL", "message": "All cache reads failing - falling back to DB causing overload", "metric": "db_fallback_rate: 100%"},
            {"timestamp": -30, "service": "db-primary", "level": "ERROR", "message": "Spike in connections from auth-service - cache fallback detected", "metric": "db_connections: 88/100"},
            {"timestamp": -10, "service": "load-balancer", "level": "ERROR", "message": "Multiple services unhealthy - potential network issue", "metric": "healthy_nodes: 2/5"},
        ],
    }

    now = datetime.now()
    logs = []
    for entry in scenarios.get(scenario, scenarios["database_overload"]):
        logs.append({
            "timestamp": (now + timedelta(seconds=entry["timestamp"])).isoformat(),
            "service": entry["service"],
            "level": entry["level"],
            "message": entry["message"],
            "metric": entry["metric"],
        })
    return logs


def get_available_scenarios() -> list[str]:
    return ["database_overload", "memory_leak", "network_partition"]
