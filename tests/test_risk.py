import pytest
import asyncio
from datetime import datetime
from event_bus import EventBus
from events import CompositeSignal, RiskDecision, OrderEvent, Action
from risk.manager import RiskManager
from risk.order_gate import OrderGate
from risk.order_manager import OrderManager

# --- RiskManager tests ---

@pytest.mark.asyncio
async def test_risk_manager_emits_buy_on_positive_signal():
    bus = EventBus()
    await bus.start()
    rm = RiskManager(bus)
    await rm.start()

    decisions = []
    bus.subscribe(RiskDecision, lambda e: decisions.append(e))

    signal = CompositeSignal("600519", 0.5, 0.7, "auction",
                             {"trend": 0.5}, datetime.now())
    await bus.emit(signal)
    await asyncio.sleep(0.02)

    assert len(decisions) == 1
    assert decisions[0].action == Action.BUY
    assert decisions[0].symbol == "600519"
    await bus.stop()

@pytest.mark.asyncio
async def test_risk_manager_emits_sell_on_negative_signal():
    bus = EventBus()
    await bus.start()
    rm = RiskManager(bus)
    await rm.start()

    decisions = []
    bus.subscribe(RiskDecision, lambda e: decisions.append(e))

    signal = CompositeSignal("000858", -0.5, 0.7, "closing",
                             {"momentum": -0.5}, datetime.now())
    await bus.emit(signal)
    await asyncio.sleep(0.02)

    assert len(decisions) == 1
    assert decisions[0].action == Action.SELL
    await bus.stop()

@pytest.mark.asyncio
async def test_risk_manager_ignores_neutral_signal():
    bus = EventBus()
    await bus.start()
    rm = RiskManager(bus)
    await rm.start()

    decisions = []
    bus.subscribe(RiskDecision, lambda e: decisions.append(e))

    signal = CompositeSignal("600519", 0.1, 0.5, "morning",
                             {"trend": 0.1}, datetime.now())
    await bus.emit(signal)
    await asyncio.sleep(0.02)

    assert len(decisions) == 0
    await bus.stop()

@pytest.mark.asyncio
async def test_risk_manager_track_record_disables_after_losses():
    bus = EventBus()
    await bus.start()
    rm = RiskManager(bus)
    await rm.start()

    # Simulate 3 consecutive losses for a strategy
    rm.update_outcome("600519", "trend", -0.05)
    rm.update_outcome("600519", "trend", -0.03)
    rm.update_outcome("600519", "trend", -0.04)

    decisions = []
    bus.subscribe(RiskDecision, lambda e: decisions.append(e))

    signal = CompositeSignal("600519", 0.5, 0.7, "auction",
                             {"trend": 0.5}, datetime.now())
    await bus.emit(signal)
    await asyncio.sleep(0.02)

    assert len(decisions) == 0  # blocked due to 3 consecutive losses
    await bus.stop()

# --- OrderGate tests ---

@pytest.mark.asyncio
async def test_order_gate_emits_order():
    bus = EventBus()
    await bus.start()
    gate = OrderGate(bus, max_price_deviation=0.03, initial_cash=100000)
    await gate.start()
    gate.update_price("600519", 100.0)

    orders = []
    bus.subscribe(OrderEvent, lambda e: orders.append(e))

    decision = RiskDecision("600519", Action.BUY, 0.20, 0.08, "test",
                            datetime.now(),
                            CompositeSignal("600519", 0.5, 0.7, "auction", {}, datetime.now()))
    await bus.emit(decision)
    await asyncio.sleep(0.02)

    assert len(orders) == 1
    assert orders[0].symbol == "600519"
    assert orders[0].quantity == 200  # 20000 / 100 / 100 * 100
    await bus.stop()

@pytest.mark.asyncio
async def test_order_gate_no_price_skips():
    bus = EventBus()
    await bus.start()
    gate = OrderGate(bus)
    await gate.start()

    orders = []
    bus.subscribe(OrderEvent, lambda e: orders.append(e))

    decision = RiskDecision("600519", Action.BUY, 0.20, 0.08, "test",
                            datetime.now(),
                            CompositeSignal("600519", 0.5, 0.7, "auction", {}, datetime.now()))
    await bus.emit(decision)
    await asyncio.sleep(0.02)

    assert len(orders) == 0  # no price cached
    await bus.stop()

# --- OrderManager tests ---

@pytest.mark.asyncio
async def test_order_manager_records_mock_orders():
    bus = EventBus()
    await bus.start()
    om = OrderManager(bus)
    await om.start()

    order = OrderEvent("600519", Action.BUY, 200, "market", None, datetime.now())
    await bus.emit(order)
    await asyncio.sleep(0.02)

    pending = om.pending()
    assert len(pending) == 1
    assert pending[0]["symbol"] == "600519"
    await bus.stop()
