"""Risk control filters for quant signals."""
import json
from pathlib import Path

SIGNALS_DIR = Path(r"E:\workspace\signals")

TRACK_RECORD_FILE = SIGNALS_DIR / "strategy_track_record.json"

def load_track_record():
    if TRACK_RECORD_FILE.exists():
        return json.loads(TRACK_RECORD_FILE.read_text(encoding="utf-8"))
    return {}

def save_track_record(record):
    SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
    TRACK_RECORD_FILE.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

def apply_risk_control(signals, max_signals=5, max_position_pct=0.20, max_drawdown_pct=-0.15):
    """Apply risk rules to filter signals."""
    track = load_track_record()
    filtered = []

    for sig in signals:
        symbol = sig.get("symbol", "")
        for s in sig.get("signals", []):
            strategy = s.get("strategy", "unknown")
            key = f"{symbol}_{strategy}"
            tr = track.get(key, {"consecutive_losses": 0, "active": True})

            if not tr.get("active", True):
                continue
            if tr.get("consecutive_losses", 0) >= 3:
                continue

    # Sort by confidence descending, take top N
    all_flat = []
    for sig in signals:
        for s in sig.get("signals", []):
            all_flat.append({"symbol": sig["symbol"], "price": sig.get("price"), "signal": s})

    all_flat.sort(key=lambda x: x["signal"].get("confidence", 0), reverse=True)
    all_flat = all_flat[:max_signals]

    # Rebuild signal groups
    result = {}
    for item in all_flat:
        sym = item["symbol"]
        if sym not in result:
            result[sym] = {"symbol": sym, "price": item["price"], "signals": []}
        result[sym]["signals"].append(item["signal"])

    return list(result.values())

def update_track_record(signals, outcomes):
    """Update strategy track record based on outcomes.
    outcomes: dict of {symbol_strategy: profit_or_loss}
    """
    track = load_track_record()
    for sym_strat, pnl in outcomes.items():
        if sym_strat not in track:
            track[sym_strat] = {"consecutive_losses": 0, "active": True, "total_trades": 0, "total_wins": 0}
        track[sym_strat]["total_trades"] += 1
        if pnl > 0:
            track[sym_strat]["total_wins"] += 1
            track[sym_strat]["consecutive_losses"] = 0
        else:
            track[sym_strat]["consecutive_losses"] += 1
        track[sym_strat]["win_rate"] = round(
            track[sym_strat]["total_wins"] / track[sym_strat]["total_trades"], 2
        )
    save_track_record(track)
    return track
