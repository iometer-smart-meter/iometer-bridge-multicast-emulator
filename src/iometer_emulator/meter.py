"""Builds `iometer.reading.v1` payloads for single- and three-phase meters."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .config import METER_TYPE_THREE, EmulatorConfig
from .energy_store import MeterEnergy

OBIS_ENERGY_IN_TOTAL = "01-00:01.08.00*ff"
OBIS_ENERGY_OUT_TOTAL = "01-00:02.08.00*ff"
OBIS_POWER_NET = "01-00:10.07.00*ff"
OBIS_POWER_L1 = "01-00:24.07.00*ff"
OBIS_POWER_L2 = "01-00:38.07.00*ff"
OBIS_POWER_L3 = "01-00:4C.07.00*ff"

# Without the meter PIN entered, energy is only available at coarse
# resolution (rounded down to the nearest whole kWh), matching the real
# device's degraded reporting when the PIN is missing/pending.
DEGRADED_ENERGY_RESOLUTION_WH = 1000


def _register(obis: str, value: float, unit: str) -> dict[str, Any]:
    return {"obis": obis, "value": value, "unit": unit}


def _energy_value(wh: float, full_resolution: bool) -> float:
    if full_resolution:
        return round(wh)
    return (int(wh) // DEGRADED_ENERGY_RESOLUTION_WH) * DEGRADED_ENERGY_RESOLUTION_WH


def build_registers(config: EmulatorConfig, energy: MeterEnergy) -> list[dict[str, Any]]:
    full_resolution = config.full_resolution
    registers = [
        _register(OBIS_ENERGY_IN_TOTAL, _energy_value(energy.in_wh, full_resolution), "Wh"),
    ]
    if full_resolution:
        registers.append(_register(OBIS_POWER_NET, round(config.power_w, 2), "W"))
    if energy.out_wh > 0:
        registers.append(
            _register(OBIS_ENERGY_OUT_TOTAL, _energy_value(energy.out_wh, full_resolution), "Wh")
        )
    if config.meter_type == METER_TYPE_THREE and full_resolution:
        per_phase = round(config.power_w / 3, 2)
        registers.append(_register(OBIS_POWER_L1, per_phase, "W"))
        registers.append(_register(OBIS_POWER_L2, per_phase, "W"))
        registers.append(_register(OBIS_POWER_L3, per_phase, "W"))
    return registers


def build_reading_message(config: EmulatorConfig, energy: MeterEnergy) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "__typename": "iometer.reading.v1",
        "installationId": config.installation_id,
        "meter": {
            "number": config.meter_number,
            "reading": {
                "time": timestamp,
                "registers": build_registers(config, energy),
            },
        },
    }
