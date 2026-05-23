"""Paper trading engine: simulate daily signals and track P&L."""
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict

SIGNALS_DIR = Path(r"E:\workspace\signals")

def load_latest_signals():
    files = sorted(SIGNALS_DIR.glob("signals_*.json"), reverse=True)
    if not files:
        return []
    return json.loads(files[0].read_text(encoding="utf-8"))

def load_journal():
    journal_file = SIGNALS_DIR / "paper_journal.json"
    if journal_file.exists():
        return json.loads(journal_file.read_text(encoding="utf-8"))
    return {"positions": {}, "closed_trades": [], "daily_pnl": [], "start_date": None}

def save_journal(journal):
    journal_file = SIGNALS_DIR / "paper_journal.json"
    SIGNALS_DIR.mkdir(parents=True, exist_ok=True)
    journal_file.write_text(json.dumps(journal, ensure_ascii=False, indent=2), encoding="utf-8")

def execute_paper_trades(signals, journal):
    """Simulate opening/closing positions based on signals."""
    today = datetime.now().strftime("%Y-%m-%d")
    positions = journal.get("positions", {})

    for sig_group in signals:
        symbol = sig_group["symbol"]
        price = sig_group["price"]

        for sig in sig_group.get("signals", []):
            strategy = sig["strategy"]
            action = sig["action"]
            key = f"{symbol}_{strategy}"

            if action == "BUY" and key not in positions:
                positions[key] = {
                    "symbol": symbol,
                    "strategy": strategy,
                    "entry_price": price,
                    "entry_date": today,
                    "action": "BUY",
                }
            elif action == "SELL" and key in positions:
                pos = positions.pop(key)
                pnl_pct = (price - pos["entry_price"]) / pos["entry_price"] * 100
                journal.setdefault("closed_trades", []).append({
                    "symbol": symbol,
                    "strategy": strategy,
                    "entry_date": pos["entry_date"],
                    "exit_date": today,
                    "entry_price": pos["entry_price"],
                    "exit_price": price,
                    "pnl_pct": round(pnl_pct, 2),
                    "action": pos["action"],
                })

    journal["positions"] = positions
    journal.setdefault("daily_pnl", []).append({
        "date": today,
        "open_positions": len(positions),
        "total_closed": len(journal.get("closed_trades", [])),
    })
    if journal.get("start_date") is None:
        journal["start_date"] = today

    return journal

def compute_stats(journal):
    trades = journal.get("closed_trades", [])
    if not trades:
        return {"total_trades": 0, "win_rate": 0, "total_pnl_pct": 0, "avg_pnl_pct": 0}

    wins = [t for t in trades if t["pnl_pct"] > 0]
    total_pnl = sum(t["pnl_pct"] for t in trades)
    return {
        "total_trades": len(trades),
        "wins": len(wins),
        "losses": len(trades) - len(wins),
        "win_rate": round(len(wins) / len(trades) * 100, 1) if trades else 0,
        "total_pnl_pct": round(total_pnl, 2),
        "avg_pnl_pct": round(total_pnl / len(trades), 2) if trades else 0,
        "start_date": journal.get("start_date"),
    }

def main():
    signals = load_latest_signals()
    journal = load_journal()
    journal = execute_paper_trades(signals, journal)
    save_journal(journal)

    stats = compute_stats(journal)
    print(f"Paper Trading: {stats['total_trades']} trades | Win rate: {stats['win_rate']}% | Total P&L: {stats['total_pnl_pct']}%")
    print(json.dumps(stats, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
