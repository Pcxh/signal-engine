"""Bridge signal output to Open Claw distribution queue."""
import json
from pathlib import Path
from datetime import datetime

SIGNALS_DIR = Path(r"E:\workspace\signals")
DATA_DIR = Path(r"E:\workspace\signal-engine\data")
QUEUE_DIR = Path(r"E:\workspace\queue")

def read_signals():
    """Read signals: prefer new JSONL, fallback to old JSON format."""
    today = datetime.now().strftime("%Y%m%d")

    # Try new JSONL first
    jsonl = DATA_DIR / "signals" / f"{today}.jsonl"
    if jsonl.exists():
        entries = []
        with open(jsonl, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        if entries:
            return today, entries

    # Fallback to old JSON format
    json_files = sorted(SIGNALS_DIR.glob("signals_*.json"), reverse=True)
    if json_files:
        data = json.loads(json_files[0].read_text(encoding="utf-8"))
        return json_files[0].stem.replace("signals_", ""), data

    return None, []

def format_message(entries):
    if not entries:
        return "今日无信号"

    lines = [f"量化信号 {datetime.now().strftime('%m.%d')}", "=" * 30]
    for e in entries[:10]:
        symbol = e.get("symbol", "?")
        score = e.get("score", 0)
        time_window = e.get("time_window", "")
        mark = "BUY" if score > 0 else "SELL"
        lines.append(f"[{mark}] {symbol} 评分:{score:.2f} 窗口:{time_window}")
        factors = e.get("factors", {})
        if factors:
            lines.append(f"  因子: {', '.join(f'{k}={v:.2f}' for k,v in list(factors.items())[:5])}")
        lines.append("")
    lines.append("仅供参考，不构成投资建议")
    return "\n".join(lines)

def build_signal_push():
    date, entries = read_signals()
    if not entries and date is None:
        print("No signal messages")
        return

    msg = format_message(entries)

    push = {
        "type": "quant_signal",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "message": msg,
        "channels": ["feishu", "qqbot"],
        "timestamp": datetime.now().isoformat(),
    }

    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    out = QUEUE_DIR / "oc_signal_queue.json"

    existing = []
    if out.exists():
        existing = json.loads(out.read_text(encoding="utf-8"))
    existing.append(push)

    existing = existing[-30:]
    out.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Signal push queued: {len(existing)} entries in queue")

if __name__ == "__main__":
    build_signal_push()
