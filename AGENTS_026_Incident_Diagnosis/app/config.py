import os

# LLM Provider: "ollama" or "groq"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")

# Ollama Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

# Groq Configuration (free, fast)
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# ChromaDB
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma_db")

# Embedding model (local, free)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

# Incident settings
LOG_MONITOR_INTERVAL = 5  # seconds
SEVERITY_LEVELS = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
