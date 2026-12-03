"""Black-Scholes-Merton valuation for European calls and puts."""

from dataclasses import dataclass
from math import exp, log, sqrt
from statistics import NormalDist
from typing import Literal

OptionType = Literal["call", "put"]
_NORMAL = NormalDist()


@dataclass(frozen=True)
class Option:
    symbol: str
    option_type: OptionType
    spot: float
    strike: float
    time_to_expiry: float  # ACT/365 year fraction
    volatility: float  # annualized decimal
    risk_free_rate: float  # continuously compounded annual rate
    dividend_yield: float = 0.0

    def validate(self) -> None:
        if self.option_type not in ("call", "put"):
            raise ValueError("option_type must be 'call' or 'put'")
        if self.spot <= 0 or self.strike <= 0:
            raise ValueError("spot and strike must be positive")
        if self.time_to_expiry < 0 or self.volatility < 0:
            raise ValueError("time_to_expiry and volatility cannot be negative")
        if self.volatility == 0 or self.time_to_expiry == 0:
            return


@dataclass(frozen=True)
class Greeks:
    price: float
    delta: float
    gamma: float
    theta: float  # annualized change in option value per calendar year
    vega: float  # change per 1.00 volatility; divide by 100 for 1 vol point
    rho: float  # change per 1.00 rate; divide by 100 for 1 rate point


def black_scholes(option: Option) -> Greeks:
    """Return price and spot/rate/volatility Greeks; theta is annualized.

    At expiry or zero volatility, price uses discounted intrinsic value and delta uses
    the right-hand spot derivative. Gamma, vega, theta and rho are set to zero at this
    boundary because the classical smooth formulas do not apply there.
    """
    option.validate()
    s, k, t, sigma = option.spot, option.strike, option.time_to_expiry, option.volatility
    r, q = option.risk_free_rate, option.dividend_yield
    sign = 1.0 if option.option_type == "call" else -1.0

    if t == 0 or sigma == 0:
        discounted_strike = k * exp(-r * t)
        forward_intrinsic = sign * (s * exp(-q * t) - discounted_strike)
        price = max(forward_intrinsic, 0.0)
        if forward_intrinsic > 0:
            delta = sign * exp(-q * t)
        elif forward_intrinsic < 0:
            delta = 0.0
        else:
            delta = 0.5 * sign * exp(-q * t)
        return Greeks(price, delta, 0.0, 0.0, 0.0, 0.0)

    root_t = sqrt(t)
    d1 = (log(s / k) + (r - q + 0.5 * sigma * sigma) * t) / (sigma * root_t)
    d2 = d1 - sigma * root_t
    discount_q, discount_r = exp(-q * t), exp(-r * t)
    n_d1, n_d2 = _NORMAL.cdf(sign * d1), _NORMAL.cdf(sign * d2)
    price = sign * (s * discount_q * n_d1 - k * discount_r * n_d2)
    pdf_d1 = exp(-0.5 * d1 * d1) / sqrt(2.0 * 3.141592653589793)
    delta = sign * discount_q * n_d1
    gamma = discount_q * pdf_d1 / (s * sigma * root_t)
    vega = s * discount_q * pdf_d1 * root_t
    theta = (
        -s * discount_q * pdf_d1 * sigma / (2 * root_t)
        - sign * r * k * discount_r * n_d2
        + sign * q * s * discount_q * n_d1
    )
    rho = sign * k * t * discount_r * n_d2
    return Greeks(price, delta, gamma, theta, vega, rho)
