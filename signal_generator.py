import json
import pandas as pd
from datetime import datetime
from config import SIGNALS_DIR, DATA_DIR, ETF_POOL, A_SHARE_POOL
from strategies.trend_following import generate_signals as trend_sig
from strategies.mean_reversion import generate_signals as mean_rev_sig
from strategies.momentum import generate_signals as mom_sig
from risk_control import apply_risk_control

def get_dynamic_confidence(symbol, strategy_name):
    """Calculate confidence based on historical backtest Sharpe ratio."""
    bt_files = sorted(SIGNALS_DIR.glob("backtest_*.json"), reverse=True)
    if not bt_files:
        return 0.5
    bt = json.loads(bt_files[0].read_text(encoding="utf-8"))
    key = f"{strategy_name}_{symbol}"
    if key in bt:
        sharpe = bt[key].get("sharpe_ratio", 0)
        win_rate = bt[key].get("win_rate_pct", 50) / 100
        confidence = 0.3 + (sharpe / 5) * 0.4 + (win_rate - 0.5) * 0.6
        return round(max(0.1, min(0.95, confidence)), 2)
    return 0.5

def generate_daily_signals():
    data_files = sorted(DATA_DIR.glob("market_*.parquet"))
    if not data_files:
        print("No market data")
        return []

    df_all = pd.read_parquet(data_files[-1])

    all_signals = []
    for symbol in ETF_POOL + A_SHARE_POOL[:3]:
        try:
            df = df_all.xs(symbol)
        except KeyError:
            continue

        trend_result = trend_sig(df)
        mean_rev_result = mean_rev_sig(df)

        last_trend = trend_result.iloc[-1]
        last_mr = mean_rev_result.iloc[-1]

        signal = {
            "symbol": symbol,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "price": round(float(last_trend['Close']), 2),
            "signals": [],
        }

        if last_trend['buy_signal']:
            signal["signals"].append({
                "strategy": "trend_following",
                "action": "BUY",
                "confidence": get_dynamic_confidence(symbol, "trend"),
                "reason": "快线上穿慢线"
            })
        elif last_trend['sell_signal']:
            signal["signals"].append({
                "strategy": "trend_following",
                "action": "SELL",
                "confidence": get_dynamic_confidence(symbol, "trend"),
                "reason": "快线下穿慢线"
            })

        if last_mr['buy_signal']:
            signal["signals"].append({
                "strategy": "mean_reversion",
                "action": "BUY",
                "confidence": get_dynamic_confidence(symbol, "meanrev"),
                "reason": "触及布林下轨"
            })
        elif last_mr['sell_signal']:
            signal["signals"].append({
                "strategy": "mean_reversion",
                "action": "SELL",
                "confidence": get_dynamic_confidence(symbol, "meanrev"),
                "reason": "触及布林上轨"
            })

        momentum_result = mom_sig(df)
        last_mom = momentum_result.iloc[-1]
        if last_mom['buy_signal']:
            signal["signals"].append({
                "strategy": "momentum",
                "action": "BUY",
                "confidence": get_dynamic_confidence(symbol, "momentum"),
                "reason": "动量加速上行"
            })
        elif last_mom['sell_signal']:
            signal["signals"].append({
                "strategy": "momentum",
                "action": "SELL",
                "confidence": get_dynamic_confidence(symbol, "momentum"),
                "reason": "动量转负"
            })

        if signal["signals"]:
            all_signals.append(signal)

    filtered = apply_risk_control(all_signals)

    out = SIGNALS_DIR / f"signals_{datetime.now().strftime('%Y%m%d')}.json"
    out.write_text(json.dumps(filtered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Generated {len(all_signals)} signal groups, {len(filtered)} after risk filter -> {out}")
    return filtered

def format_signal_message(signals):
    if not signals:
        return "今日无信号"

    lines = [f"量化信号 {datetime.now().strftime('%m.%d')}", "=" * 30]
    for s in signals:
        for sig in s["signals"]:
            mark = "BUY" if sig["action"] == "BUY" else "SELL"
            lines.append(f"[{mark}] {s['symbol']} @{s['price']}")
            lines.append(f"  策略: {sig['strategy']} | 置信度: {sig['confidence']}")
            lines.append(f"  理由: {sig['reason']}")
            lines.append("")

    lines.append("仅供参考，不构成投资建议")
    return "\n".join(lines)

def main():
    signals = generate_daily_signals()
    msg = format_signal_message(signals)
    print(msg)

    msg_path = SIGNALS_DIR / f"message_{datetime.now().strftime('%Y%m%d')}.txt"
    msg_path.write_text(msg, encoding="utf-8")
    print(f"Push message saved to {msg_path}")

if __name__ == "__main__":
    main()
