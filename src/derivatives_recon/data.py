"""Deterministic, fictional option portfolio and two simulated pricing feeds."""

from datetime import date
from random import Random

from .portfolio import MarketState, Position, mark_portfolio


def sample_positions() -> list[Position]:
    rng = Random(20261203)
    today = date(2026, 12, 3)
    universe = [
        ("SPX-20270319-C-6000", "call", 6000, 80, 20),
        ("SPX-20270319-P-5700", "put", 5700, -55, 20),
        ("SPX-20270618-C-6200", "call", 6200, 35, 20),
        ("SPX-20270618-P-5500", "put", 5500, 70, 20),
        ("SPX-20261218-C-5900", "call", 5900, -25, 20),
        ("SPX-20261218-P-5800", "put", 5800, 40, 20),
        ("SPX-20270917-C-6500", "call", 6500, 18, 20),
        ("SPX-20270917-P-5400", "put", 5400, -32, 20),
        ("SPX-20270319-C-5800", "call", 5800, -12, 20),
        ("SPX-20270618-P-6000", "put", 6000, 22, 20),
        ("SPX-20261218-C-6100", "call", 6100, 15, 20),
        ("SPX-20270917-C-6000", "call", 6000, 8, 20),
    ]
    positions = []
    for idx, (symbol, kind, strike, qty, multiplier) in enumerate(universe, 1):
        expiry = date.fromisoformat(symbol.split("-")[1])
        positions.append(Position(f"POS-{idx:03}", symbol, kind, qty, multiplier, strike,
                                  expiry, round(rng.uniform(0.14, 0.31), 4), 0.0375, 0.012))
    assert all(position.expiry > today for position in positions)
    return positions


def sample_sources() -> tuple[list[dict], list[dict], str]:
    positions = sample_positions()
    state = MarketState(date(2026, 12, 3), 5985.25)
    primary = mark_portfolio(positions, state)
    rng = Random(314159)
    secondary = []
    for row in primary:
        perturbation = rng.gauss(0, max(0.015, row["unit_price"] * 0.000025))
        secondary.append({**row, "unit_price": row["unit_price"] + perturbation})
    # Deliberate illustrative cases exercise investigation workflow.
    secondary[2]["unit_price"] += 2.4
    secondary[5]["unit_price"] -= 1.8
    secondary.pop(9)  # missing-feed exception
    return primary, secondary, state.valuation_date.isoformat()
