"""Power-save transmission gating.

Implements the "Power Save Mode" behavior from TODO.md's Background Info
section: while enabled, a reading is only transmitted when power changes by
more than 10W or energy (imported or exported) changes by more than 100Wh
since the last transmitted reading. Every 15 minutes a reading is sent
unconditionally, regardless of thresholds.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .energy_store import MeterEnergy

POWER_THRESHOLD_W = 10.0
ENERGY_THRESHOLD_WH = 100.0
FORCE_SEND_INTERVAL_SECONDS = 15 * 60


@dataclass
class _LastSent:
    power_w: float
    in_wh: float
    out_wh: float
    at: float


class PowerSaveGate:
    def __init__(self) -> None:
        self._last: _LastSent | None = None

    def reset(self) -> None:
        self._last = None

    def should_send(self, power_w: float, energy: MeterEnergy, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        if self._last is None:
            return True
        if now - self._last.at >= FORCE_SEND_INTERVAL_SECONDS:
            return True
        if abs(power_w - self._last.power_w) > POWER_THRESHOLD_W:
            return True
        if abs(energy.in_wh - self._last.in_wh) > ENERGY_THRESHOLD_WH:
            return True
        if abs(energy.out_wh - self._last.out_wh) > ENERGY_THRESHOLD_WH:
            return True
        return False

    def record_sent(self, power_w: float, energy: MeterEnergy, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        self._last = _LastSent(power_w=power_w, in_wh=energy.in_wh, out_wh=energy.out_wh, at=now)
