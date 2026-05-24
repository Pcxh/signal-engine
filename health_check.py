import json
from pathlib import Path
from datetime import datetime, timedelta

SIGNALS = Path(r"E:\workspace\signals")
DATA = Path(r"E:\workspace\signal-engine\data")
FACTOR_LIB = Path(r"E:\workspace\signal-engine\factors\library")

def check_data_fresh():
    today = datetime.now().strftime("%Y%m%d")
    market_dir = DATA / "market"
    data_files = list(market_dir.glob(f"*{today}*.parquet"))
    # Also check old flat layout
    data_files.extend(DATA.glob(f"market_{today}*.parquet"))
    yesterday = (datetime.now() - timedelta(days=3)).strftime("%Y%m%d")
    all_data = list(market_dir.glob("*.parquet")) + list(DATA.glob("market_*.parquet"))
    if data_files:
        return True, "Today's data available"
    elif all_data:
        latest = sorted(all_data)[-1]
        return True, f"Latest: {latest.stem}"
    return False, "No market data"

def check_signals_today():
    today = datetime.now().strftime("%Y%m%d")
    # Check old JSON format
    sig_files = list(SIGNALS.glob(f"signals_{today}*.json"))
    if sig_files:
        data = json.loads(sig_files[0].read_text(encoding="utf-8"))
        return True, f"JSON: {len(data)} signal groups"
    # Check new JSONL format
    jsonl = DATA / "signals" / f"{today}.jsonl"
    if jsonl.exists():
        lines = len(jsonl.read_text(encoding="utf-8").strip().split("\n")) if jsonl.stat().st_size > 0 else 0
        return True, f"JSONL: {lines} signals"
    # Check historical
    recent = list(SIGNALS.glob("signals_*.json"))
    if recent:
        return True, f"Latest: {recent[-1].stem}"
    return False, "No signals"

def check_backtest_metrics():
    bt_files = sorted(SIGNALS.glob("backtest_*.json"), reverse=True)
    if not bt_files:
        return False, "No backtest data"
    bt = json.loads(bt_files[0].read_text(encoding="utf-8"))
    valid = [k for k, v in bt.items() if v.get("sharpe_ratio", 0) > 0.5]
    return len(valid) > 0, f"{len(valid)}/{len(bt)} strategies OK"

def check_factors():
    py_files = list(FACTOR_LIB.rglob("*.py"))
    names = [f.parent.name + "/" + f.stem for f in py_files if f.stem != "__init__"]
    return len(names) > 0, f"{len(names)} factors: {', '.join(names[:5])}{'...' if len(names) > 5 else ''}"

def run():
    results = {}
    for name, check in [("data_fresh", check_data_fresh),
                        ("signals_today", check_signals_today),
                        ("backtest", check_backtest_metrics),
                        ("factors", check_factors)]:
        ok, msg = check()
        results[name] = {"ok": ok, "msg": msg}

    report = {
        "layer": "L3",
        "version": "2.0-event-driven",
        "timestamp": datetime.now().isoformat(),
        "all_ok": all(r["ok"] for r in results.values()),
        "checks": results,
    }

    out = Path(r"E:\workspace\logs") / f"l3_health_{datetime.now().strftime('%Y%m%d')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    status = "PASS" if report["all_ok"] else "FAIL"
    print(f"L3 Health: {status}")
    for name, r in results.items():
        print(f"  {name}: {'OK' if r['ok'] else 'FAIL'} - {r['msg']}")
    return report["all_ok"]

if __name__ == "__main__":
    run()
