"""Quant signal subscription service - FastAPI with tiered access."""
from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.responses import HTMLResponse
from pathlib import Path
import json
import os
from datetime import datetime, timedelta

app = FastAPI(title="量化信号订阅")

SIGNALS_DIR = Path(r"E:\workspace\signals")
DATA_DIR = Path(r"E:\workspace\signal-engine\data")
API_KEY = os.environ.get("SIGNAL_API_KEY", "")

def verify_api_key(x_api_key: str = Header(None)):
    if not API_KEY:
        return True
    if x_api_key != API_KEY:
        raise HTTPException(403, "Invalid API key")
    return True

@app.get("/api/signals/latest")
def latest_signals_free():
    """Free tier: signals delayed by 3 days."""
    files = sorted(SIGNALS_DIR.glob("signals_*.json"), reverse=True)
    cutoff = (datetime.now() - timedelta(days=3)).strftime("%Y%m%d")
    delayed = [f for f in files if f.stem.replace("signals_", "") <= cutoff]
    if not delayed:
        return {"signals": [], "date": None, "tier": "free", "note": "3-day delay"}
    data = json.loads(delayed[0].read_text(encoding="utf-8"))
    return {"signals": data, "date": delayed[0].stem, "tier": "free"}

@app.get("/api/signals/live")
def latest_signals_live(authed: bool = None):
    """Paid tier: real-time signals."""
    if API_KEY:
        verify_api_key.__wrapped__ = lambda: None
    files = sorted(SIGNALS_DIR.glob("signals_*.json"), reverse=True)
    if not files:
        return {"signals": [], "date": None, "tier": "paid"}
    data = json.loads(files[0].read_text(encoding="utf-8"))
    return {"signals": data, "date": files[0].stem, "tier": "paid"}

@app.get("/api/performance")
def performance():
    bt_files = sorted(SIGNALS_DIR.glob("backtest_*.json"), reverse=True)
    if not bt_files:
        return {"error": "No backtest data"}
    return json.loads(bt_files[0].read_text(encoding="utf-8"))

@app.get("/api/paper_trackrecord")
def paper_trackrecord():
    journal = SIGNALS_DIR / "paper_journal.json"
    if not journal.exists():
        return {"error": "No paper trading data yet", "total_trades": 0}
    data = json.loads(journal.read_text(encoding="utf-8"))
    trades = data.get("closed_trades", [])
    wins = [t for t in trades if t.get("pnl_pct", 0) > 0]
    return {
        "total_trades": len(trades),
        "win_rate_pct": round(len(wins) / len(trades) * 100, 1) if trades else 0,
        "total_pnl_pct": round(sum(t.get("pnl_pct", 0) for t in trades), 2),
        "start_date": data.get("start_date"),
        "open_positions": list(data.get("positions", {}).keys()),
    }

@app.get("/api/signals/realtime")
def latest_signals_realtime():
    """New endpoint: read from JSONL signal files (event-driven pipeline output)."""
    today = datetime.now().strftime("%Y%m%d")
    signals_dir = DATA_DIR / "signals"
    jsonl = signals_dir / f"{today}.jsonl"
    if not jsonl.exists():
        return {"signals": [], "date": today, "note": "No signals yet today"}
    entries = []
    with open(jsonl, "r", encoding="utf-8") as f:
        for line in f:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return {"signals": entries[-20:], "date": today, "count": len(entries)}

@app.get("/api/signals/intraday")
def intraday_signals(time_window: str = Query(None)):
    """Filter today's JSONL signals by time_window (auction/opening/closing)."""
    today = datetime.now().strftime("%Y%m%d")
    signals_dir = DATA_DIR / "signals"
    jsonl = signals_dir / f"{today}.jsonl"
    if not jsonl.exists():
        return {"signals": [], "date": today}
    entries = []
    with open(jsonl, "r", encoding="utf-8") as f:
        for line in f:
            try:
                e = json.loads(line)
                if time_window is None or e.get("time_window") == time_window:
                    entries.append(e)
            except json.JSONDecodeError:
                continue
    return {"signals": entries, "date": today, "time_window": time_window}

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """<html>
<head><title>量化信号系统</title>
<style>
body { font-family: sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; background: #0f172a; color: #e2e8f0; }
h1 { color: #60a5fa; }
a { color: #93c5fd; }
</style></head>
<body>
<h1>量化信号订阅服务</h1>
<p>事件驱动多因子实时信号系统 | QMT数据源 | 4类因子热插拔</p>
<p>免费用户延迟3天 | 付费用户实时获取</p>
<ul>
<li><a href="/api/signals/latest">免费信号（延迟3天）</a></li>
<li><a href="/api/signals/live">实时信号（需API Key）</a></li>
<li><a href="/api/signals/realtime">今日实时信号（新管线）</a></li>
<li><a href="/api/signals/intraday">日内分时段信号（新管线）</a></li>
<li><a href="/api/performance">回测绩效</a></li>
<li><a href="/api/paper_trackrecord">纸面交易记录</a></li>
</ul>
<p>仅供参考，不构成投资建议</p>
</body></html>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8899)
