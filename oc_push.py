"""Bridge signal output to Open Claw distribution queue."""
import json
from pathlib import Path
from datetime import datetime

SIGNALS_DIR = Path(r"E:\workspace\signals")
QUEUE_DIR = Path(r"E:\workspace\queue")

def build_signal_push():
    msg_files = sorted(SIGNALS_DIR.glob("message_*.txt"), reverse=True)
    if not msg_files:
        print("No signal messages")
        return

    msg = msg_files[0].read_text(encoding="utf-8")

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

    # Keep last 30 entries
    existing = existing[-30:]
    out.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Signal push queued: {len(existing)} entries in queue")

if __name__ == "__main__":
    build_signal_push()
