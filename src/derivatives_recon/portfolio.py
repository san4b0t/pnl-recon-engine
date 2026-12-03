"""Portfolio marks and explainable two-date P&L attribution."""

from dataclasses import asdict, dataclass
from datetime import date
from typing import Iterable

from .pricing import Option, black_scholes


@dataclass(frozen=True)
class Position:
    position_id: str
    instrument_id: str
    option_type: str
    quantity: int
    multiplier: int
    strike: float
    expiry: date
    volatility: float
    rate: float
    dividend_yield: float = 0.0


@dataclass(frozen=True)
class MarketState:
    valuation_date: date
    spot: float
    volatility_shift: float = 0.0
    rate_shift: float = 0.0


def _unit_price(position: Position, state: MarketState) -> float:
    days = max((position.expiry - state.valuation_date).days, 0)
    return black_scholes(Option(
        position.instrument_id,
        position.option_type,  # type: ignore[arg-type]
        state.spot,
        position.strike,
        days / 365.0,
        max(0.0, position.volatility + state.volatility_shift),
        position.rate + state.rate_shift,
        position.dividend_yield,
    )).price


def mark_position(position: Position, state: MarketState) -> dict:
    days = max((position.expiry - state.valuation_date).days, 0)
    option = Option(
        position.instrument_id,
        position.option_type,  # type: ignore[arg-type]
        state.spot,
        position.strike,
        days / 365.0,
        max(0.0, position.volatility + state.volatility_shift),
        position.rate + state.rate_shift,
        position.dividend_yield,
    )
    result = black_scholes(option)
    scale = position.quantity * position.multiplier
    return {
        **asdict(position),
        "expiry": position.expiry.isoformat(),
        "valuation_date": state.valuation_date.isoformat(),
        "spot": state.spot,
        "unit_price": result.price,
        "market_value": result.price * scale,
        "delta_exposure": result.delta * scale,
        "gamma_exposure": result.gamma * scale,
        "vega_exposure": result.vega * scale,
        "theta_exposure": result.theta * scale,
    }


def mark_portfolio(positions: Iterable[Position], state: MarketState) -> list[dict]:
    return [mark_position(position, state) for position in positions]


def attribute_pnl(position: Position, previous: MarketState, current: MarketState) -> dict:
    """Sequential one-factor repricing; residual captures factor cross terms."""
    quantity_scale = position.quantity * position.multiplier
    start = _unit_price(position, previous)
    spot_only = MarketState(previous.valuation_date, current.spot,
                            previous.volatility_shift, previous.rate_shift)
    after_spot = _unit_price(position, spot_only)
    vol_only = MarketState(previous.valuation_date, current.spot,
                           current.volatility_shift, previous.rate_shift)
    after_vol = _unit_price(position, vol_only)
    rate_only = MarketState(previous.valuation_date, current.spot,
                            current.volatility_shift, current.rate_shift)
    after_rate = _unit_price(position, rate_only)
    end = _unit_price(position, current)
    spot_pnl = (after_spot - start) * quantity_scale
    vol_pnl = (after_vol - after_spot) * quantity_scale
    rate_pnl = (after_rate - after_vol) * quantity_scale
    carry_pnl = (end - after_rate) * quantity_scale
    total_pnl = (end - start) * quantity_scale
    return {
        "position_id": position.position_id,
        "instrument_id": position.instrument_id,
        "start_value": start * quantity_scale,
        "end_value": end * quantity_scale,
        "spot_pnl": spot_pnl,
        "vol_pnl": vol_pnl,
        "rate_pnl": rate_pnl,
        "carry_pnl": carry_pnl,
        "residual_pnl": total_pnl - spot_pnl - vol_pnl - rate_pnl - carry_pnl,
        "total_pnl": total_pnl,
    }
