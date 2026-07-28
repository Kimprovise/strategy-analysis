"""Central configuration for the retail pricing pipeline.

Every path, credential, and tunable lives here so services never hard-code
them. When the project grows, this module is the natural place to swap in
``pydantic-settings`` or ``python-dotenv`` without touching any service code.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Project layout --------------------------------------------------------
# BASE_DIR resolves to the repo root regardless of where Python is invoked
# from. `parents[2]` walks up: settings.py -> config -> src -> <root>.
BASE_DIR: Path = Path(__file__).resolve().parents[2]
DATA_DIR: Path = BASE_DIR / "data"
DATA_PATH: Path = DATA_DIR / "products.csv"

# --- LLM configuration -----------------------------------------------------
# Read secrets from the environment so they never get committed to git.
# Later: `pip install python-dotenv` and load a local `.env` here.
LLM_API_KEY: str | None = os.environ.get("LLM_API_KEY")
LLM_MODEL_NAME: str = os.environ.get("LLM_MODEL_NAME", "placeholder-model")
LLM_ENDPOINT: str = os.environ.get("LLM_ENDPOINT", "endpoint")

# --- Logging ---------------------------------------------------------------
LOG_LEVEL: str = os.environ.get("LOG_LEVEL", "INFO")
