from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
import app.config as cfg


def get_llm(temperature: float = 0.1):
    """Returns LLM based on current config. Reads config at call time, not import time."""
    if cfg.LLM_PROVIDER == "groq" and cfg.GROQ_API_KEY:
        return ChatGroq(
            model=cfg.GROQ_MODEL,
            api_key=cfg.GROQ_API_KEY,
            temperature=temperature,
        )
    else:
        return ChatOllama(
            model=cfg.OLLAMA_MODEL,
            base_url=cfg.OLLAMA_BASE_URL,
            temperature=temperature,
        )
