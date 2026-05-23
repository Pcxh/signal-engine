import os
from pathlib import Path

BASE_DIR = Path(r"E:\workspace\signal-engine")
SIGNALS_DIR = Path(r"E:\workspace\signals")
LOGS_DIR = Path(r"E:\workspace\logs")

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
MODEL = "deepseek-v4-pro"

A_SHARE_POOL = [
    "600519.SS",
    "000858.SZ",
    "601318.SS",
    "000333.SZ",
    "600036.SS",
    "300750.SZ",
]

ETF_POOL = [
    "510050.SS",
    "510300.SS",
    "159915.SZ",
    "512880.SS",
]

DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
