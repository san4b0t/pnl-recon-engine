# Derivatives Valuation & P&L Reconciliation Engine

Demonstration of a daily valuation control workflow for a fictional listed-option portfolio. Combines a transparent Black-Scholes model, position-level risk and P&L, two-feed mark reconciliation, exception handling, persistence, and a small dashboard.

## Quick start

Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -e '.[dev]'
pytest
streamlit run app.py
```

Run one saved reconciliation from the terminal:

```bash
derivatives-recon --abs-tol 1.0 --rel-tol 0.0001
```

The CLI prints a run ID and exception summary, and stores the results in `data/reconciliation.sqlite`. Change the database location with `--db /path/to/file.sqlite`. The Streamlit dashboard lets you adjust tolerances, view and download marks and exceptions, and save runs. The sample universe and market data are deterministic and fictional.

## What it demonstrates

- European call and put values under Black-Scholes-Merton, including continuous dividend yield.
- Delta, gamma, vega, rho, and annualized theta, with signed quantity and contract-multiplier scaling.
- Portfolio marks and a sequential one-factor P&L bridge: spot, volatility, rate, then carry/time. A residual is retained to close the bridge.
- Comparison of two simulated valuation feeds using `absolute tolerance + relative tolerance × max(|mark A|, |mark B|)`. Missing source records are always exceptions.
- SQLite persistence for run headers, reconciliation output, and timestamped audit events. The schema uses ordinary SQL types and can be adapted to PostgreSQL; the current implementation is SQLite-specific.
- CSV download, an exception table, and a simple dashboard suitable for exploring control settings.
- Automated unit tests and GitHub Actions CI for tests and linting.

## Project layout

```text
app.py                         Streamlit dashboard
src/derivatives_recon/pricing.py Black-Scholes and Greeks
src/derivatives_recon/portfolio.py Portfolio marks and P&L attribution
src/derivatives_recon/reconciliation.py Mark comparison and tolerances
src/derivatives_recon/storage.py SQLite persistence and audit events
src/derivatives_recon/data.py  Deterministic fictional positions and feeds
tests/                         Calculation and workflow tests
.github/workflows/ci.yml       GitHub Actions checks
```

## Calculation conventions

- Time to expiry is calendar days divided by 365 (ACT/365); rates, dividend yield, and volatility are annualized decimals.
- Rates and dividend yield are continuously compounded. Vega and rho are derivatives per 1.00 change in volatility or rate; divide by 100 for a one percentage-point move. Theta is per year; divide by 365 for a rough calendar-day estimate.
- Position market value is option value × signed quantity × contract multiplier. Exposure columns apply the same scale to unit Greeks.
- P&L attribution reprices in a fixed order: spot, volatility, rates, and finally time passage. Since one-factor allocations depend on order, the bridge is explanatory rather than uniquely correct. The residual captures any closure difference.
- The two sources are simulated from the same model with seeded perturbations and selected, intentional exceptions. Their agreement is not independent market validation.

## Limitations and production considerations

This project is educational and does not provide investment advice or production marks. Black-Scholes is appropriate only as an illustrative model for European options under its assumptions. The sample excludes early exercise, discrete dividends, volatility surfaces and skew, stochastic rates, market calendars, corporate actions, transaction costs, liquidity adjustments, stale-price controls, and model reserves. It uses a single volatility and rate per position, and the simulated valuation sources are not genuinely independent.

The SQLite audit table is append-only by application convention, not tamper-proof. There is no authentication, role separation, approval workflow, maker-checker control, or immutable external log. A production implementation would require validated market data and model governance, robust instrument identifiers, explicit calendars and day-counts, database migrations and transactional controls, access security, monitoring, reconciliation lineage, sign-off workflow, and review by qualified valuation, risk, and compliance teams. PostgreSQL compatibility refers to the portable relational design only; this repository currently opens SQLite directly.

## Tests

```bash
pytest
```

Tests check a benchmark Black-Scholes value and Greeks, put-call parity, boundary validation, reconciliation exceptions, P&L bridge closure, and persisted output/audit events. CI runs these checks on pushes and pull requests.
