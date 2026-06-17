"""Historical incident knowledge base using ChromaDB for RAG.
Stores past incidents and retrieves similar ones for context-aware diagnosis.
"""
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from app.config import EMBEDDING_MODEL, CHROMA_PERSIST_DIR

HISTORICAL_INCIDENTS = [
    {
        "id": "INC-2024-001",
        "title": "Database Connection Pool Exhaustion",
        "root_cause": "Unoptimized query in payment-service caused connection leaks. Each transaction opened a new connection without releasing it due to missing finally block in JDBC code.",
        "resolution": "1. Immediately increased max_connections to 200. 2. Killed idle connections older than 5 min. 3. Deployed hotfix to close connections in finally block. 4. Added connection pool monitoring alerts at 70% threshold.",
        "duration_minutes": 45,
        "severity": "CRITICAL",
        "services_affected": ["db-primary", "payment-service", "api-gateway"],
    },
    {
        "id": "INC-2024-002",
        "title": "Memory Leak in Payment Service",
        "root_cause": "HashMap in transaction cache never evicted entries. After 48 hours of runtime, the JVM heap filled completely. The OOM killer terminated the container.",
        "resolution": "1. Restarted the pod immediately. 2. Increased memory limit to 2Gi as temporary fix. 3. Replaced HashMap with Guava Cache with TTL=1hr and maxSize=10000. 4. Added JMX memory monitoring.",
        "duration_minutes": 30,
        "severity": "HIGH",
        "services_affected": ["payment-service", "api-gateway", "worker-queue"],
    },
    {
        "id": "INC-2024-003",
        "title": "Redis Cluster Network Partition",
        "root_cause": "Network policy update accidentally blocked inter-node communication on port 6379. Redis cluster lost quorum and became read-only, causing all cache reads to fail and fall back to database.",
        "resolution": "1. Reverted network policy change. 2. Forced Redis cluster failover to restore write capability. 3. Implemented network policy change review process. 4. Added Redis cluster health monitoring.",
        "duration_minutes": 60,
        "severity": "CRITICAL",
        "services_affected": ["cache-redis", "auth-service", "db-primary", "api-gateway"],
    },
    {
        "id": "INC-2024-004",
        "title": "Load Balancer Health Check Cascade",
        "root_cause": "Aggressive health check timeout (2s) combined with a GC pause in Java services caused multiple backends to be marked unhealthy simultaneously, resulting in all traffic hitting the remaining healthy node which then also failed.",
        "resolution": "1. Increased health check timeout to 10s. 2. Added retry logic (3 failures before marking unhealthy). 3. Tuned G1GC parameters to reduce pause times. 4. Implemented graceful degradation.",
        "duration_minutes": 20,
        "severity": "HIGH",
        "services_affected": ["load-balancer", "api-gateway", "payment-service"],
    },
    {
        "id": "INC-2024-005",
        "title": "Message Queue Backlog Overflow",
        "root_cause": "Downstream payment processor API went down for maintenance (unannounced). Worker service kept retrying failed messages, consuming all threads. Queue depth grew to 100k+ messages.",
        "resolution": "1. Scaled worker replicas from 2 to 8. 2. Implemented circuit breaker for payment processor calls. 3. Added dead-letter queue for messages failing >5 retries. 4. Set up external dependency monitoring.",
        "duration_minutes": 90,
        "severity": "MEDIUM",
        "services_affected": ["worker-queue", "payment-service"],
    },
]


def get_incident_vectorstore():
    """Create or load the historical incident vector store."""
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    texts = [
        f"Incident: {inc['title']}\nRoot Cause: {inc['root_cause']}\nResolution: {inc['resolution']}\nServices: {', '.join(inc['services_affected'])}"
        for inc in HISTORICAL_INCIDENTS
    ]
    metadatas = [{"id": inc["id"], "title": inc["title"], "severity": inc["severity"]} for inc in HISTORICAL_INCIDENTS]

    return Chroma.from_texts(
        texts,
        embedding=embeddings,
        metadatas=metadatas,
        collection_name="historical_incidents",
        persist_directory=CHROMA_PERSIST_DIR,
    )


def find_similar_incidents(query: str, k: int = 3) -> list[dict]:
    """Find similar historical incidents using semantic search."""
    vectorstore = get_incident_vectorstore()
    results = vectorstore.similarity_search_with_score(query, k=k)
    similar = []
    for doc, score in results:
        similar.append({
            "content": doc.page_content,
            "metadata": doc.metadata,
            "similarity_score": round(1 - score, 3),  # Convert distance to similarity
        })
    return similar
