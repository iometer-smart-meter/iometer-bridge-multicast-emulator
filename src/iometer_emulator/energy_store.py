"""Persisted cumulative energy counters, keyed by meter number.

Survives emulator restarts by storing Wh totals in a small JSON file so a
freshly started process resumes energy accounting where the last one left
off, rather than resetting to zero.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass


@dataclass
class MeterEnergy:
    in_wh: float = 0.0
    out_wh: float = 0.0


class EnergyStore:
    def __init__(self, data_dir: str):
        self._path = os.path.join(os.path.expanduser(data_dir), "energy_state.json")
        self._data: dict[str, MeterEnergy] = {}
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except (json.JSONDecodeError, OSError):
            return
        for meter_number, values in raw.items():
            self._data[meter_number] = MeterEnergy(
                in_wh=float(values.get("in_wh", 0.0)),
                out_wh=float(values.get("out_wh", 0.0)),
            )

    def _save(self) -> None:
        os.makedirs(os.path.dirname(self._path), exist_ok=True)
        serializable = {number: asdict(energy) for number, energy in self._data.items()}
        tmp_path = self._path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(serializable, fh, indent=2, sort_keys=True)
        os.replace(tmp_path, self._path)

    def get(self, meter_number: str) -> MeterEnergy:
        return self._data.setdefault(meter_number, MeterEnergy())

    def accumulate(self, meter_number: str, power_w: float, elapsed_seconds: float) -> MeterEnergy:
        """Integrate power over elapsed time and persist the result.

        Positive power imports energy, negative power exports it.
        """
        energy = self.get(meter_number)
        delta_wh = power_w * elapsed_seconds / 3600.0
        if delta_wh > 0:
            energy.in_wh += delta_wh
        elif delta_wh < 0:
            energy.out_wh += -delta_wh
        self._save()
        return energy
