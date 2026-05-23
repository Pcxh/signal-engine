from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pathlib import Path
import json

app = FastAPI(title="量化信号订阅")

SIGNALS_DIR = Path(r"E:\workspace\signals")

@app.get("/api/signals/latest")
def latest_signals():
    files = sorted(SIGNALS_DIR.glob("signals_*.json"), reverse=True)
    if not files:
        return {"signals": [], "date": None}
    data = json.loads(files[0].read_text(encoding="utf-8"))
    return {"signals": data, "date": files[0].stem}

@app.get("/api/performance")
def performance():
    bt_files = sorted(SIGNALS_DIR.glob("backtest_*.json"), reverse=True)
    if not bt_files:
        return {"error": "No backtest data"}
    return json.loads(bt_files[0].read_text(encoding="utf-8"))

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
<p>每日AI量化信号，基于趋势跟踪+均值回归双策略</p>
<ul>
<li><a href="/api/signals/latest">最新信号</a></li>
<li><a href="/api/performance">回测绩效</a></li>
</ul>
<p>仅供参考，不构成投资建议</p>
</body></html>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8899)
