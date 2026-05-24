import os
from pathlib import Path

BASE_DIR = Path(r"E:\workspace\signal-engine")
DATA_DIR = Path(r"E:\workspace\signal-engine\data")
SIGNALS_DIR = Path(r"E:\workspace\signals")
LOGS_DIR = Path(r"E:\workspace\logs")

for d in [DATA_DIR, SIGNALS_DIR, LOGS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Subdirs for new data layout
DATA_DIR.joinpath("market").mkdir(parents=True, exist_ok=True)
DATA_DIR.joinpath("auction").mkdir(parents=True, exist_ok=True)
DATA_DIR.joinpath("factors").mkdir(parents=True, exist_ok=True)
DATA_DIR.joinpath("trades").mkdir(parents=True, exist_ok=True)
DATA_DIR.joinpath("fundamentals").mkdir(parents=True, exist_ok=True)

# LLM
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
MODEL = "deepseek-v4-pro"

# Symbols
A_SHARE_POOL = [
    "600519.SS", "000858.SZ", "601318.SS",
    "000333.SZ", "600036.SS", "300750.SZ",
]

ETF_POOL = [
    "510050.SS", "510300.SS", "159915.SZ", "512880.SS",
]

# QMT
QMT_ACCOUNT_TYPE = os.environ.get("QMT_ACCOUNT_TYPE", "SIMULATE")  # SIMULATE | REAL
QMT_ACCOUNT_ID = os.environ.get("QMT_ACCOUNT_ID", "")
QMT_PATH = os.environ.get("QMT_PATH", r"C:\国金证券QMT交易端")

# Time weight matrix (category -> {time_window: weight})
TIME_WEIGHTS = {
    "auction":    {"price": 0.50, "flow": 0.30, "event": 0.15, "fundamental": 0.05},
    "opening":    {"price": 0.45, "flow": 0.35, "event": 0.15, "fundamental": 0.05},
    "morning":    {"price": 0.30, "flow": 0.30, "event": 0.30, "fundamental": 0.10},
    "afternoon":  {"price": 0.25, "flow": 0.25, "event": 0.20, "fundamental": 0.30},
    "closing":    {"price": 0.45, "flow": 0.35, "event": 0.15, "fundamental": 0.05},
}

# Risk limits
MAX_SIGNALS_PER_WINDOW = 5
MAX_POSITION_PCT = 0.20
MAX_DRAWDOWN_PCT = -0.15
MAX_CONSECUTIVE_LOSSES = 3
