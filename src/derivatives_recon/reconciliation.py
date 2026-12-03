"""Independent-source mark comparison with configurable tolerances."""

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class Tolerances:
    absolute: float = 1.0
    relative: float = 0.0001

    def __post_init__(self) -> None:
        if self.absolute < 0 or self.relative < 0:
            raise ValueError("tolerances must be non-negative")


def reconcile(source_a: Iterable[dict], source_b: Iterable[dict], tolerances: Tolerances) -> list[dict]:
    """Compare unit prices by instrument; missing records are always exceptions."""
    left = {row["instrument_id"]: row for row in source_a}
    right = {row["instrument_id"]: row for row in source_b}
    output = []
    for instrument_id in sorted(left.keys() | right.keys()):
        a, b = left.get(instrument_id), right.get(instrument_id)
        if a is None or b is None:
            output.append({"instrument_id": instrument_id, "price_a": a and a["unit_price"],
                           "price_b": b and b["unit_price"], "difference": None,
                           "tolerance": None, "status": "MISSING_SOURCE"})
            continue
        pa, pb = float(a["unit_price"]), float(b["unit_price"])
        difference = pa - pb
        threshold = tolerances.absolute + tolerances.relative * max(abs(pa), abs(pb))
        output.append({"instrument_id": instrument_id, "price_a": pa, "price_b": pb,
                       "difference": difference, "tolerance": threshold,
                       "status": "PASS" if abs(difference) <= threshold else "BREAK"})
    return output
