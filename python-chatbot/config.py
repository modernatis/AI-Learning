import os
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

OLLAMA_URL = os.getenv("OLLAMA_URL")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL")


# Validate configuration
if not OLLAMA_URL:
    raise ValueError("OLLAMA_URL is missing from .env")

if not OLLAMA_MODEL:
    raise ValueError("OLLAMA_MODEL is missing from .env")
