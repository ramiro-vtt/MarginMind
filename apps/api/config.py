from pathlib import Path
import os
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
RUNTIME = ROOT / ".runtime"
RUNTIME.mkdir(mode=0o700, exist_ok=True)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
LIVE = os.getenv("ENABLE_LIVE", "false").lower() == "true" and bool(os.getenv("GEMINI_API_KEY"))

def make_model():
    from strands.models.gemini import GeminiModel
    if not LIVE:
        raise RuntimeError("Habilitá ENABLE_LIVE y GEMINI_API_KEY en .env")
    return GeminiModel(client_args={"api_key": os.environ["GEMINI_API_KEY"]},
                       model_id=MODEL, params={"temperature": 0.2})