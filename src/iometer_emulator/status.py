"""Builds `iometer.status.v1` payloads, including simulated fault state."""

from __future__ import annotations

from typing import Any

from .config import EmulatorConfig

# The Core is emulated as USB-C (wired) powered; no battery level is reported.
CORE_POWER_STATUS = "wired"
BRIDGE_RSSI_DBM = -55
CORE_RSSI_DBM = -60


def build_status_message(config: EmulatorConfig) -> dict[str, Any]:
    return {
        "__typename": "iometer.status.v1",
        "installationId": config.installation_id,
        "meter": {"number": config.meter_number},
        "device": {
            "bridge": {
                "rssi": BRIDGE_RSSI_DBM,
                "version": config.bridge_version,
            },
            "id": config.device_id,
            "core": {
                "connectionStatus": config.core_connection_status,
                "rssi": CORE_RSSI_DBM,
                "version": config.core_version,
                "powerStatus": CORE_POWER_STATUS,
                "attachmentStatus": config.core_attachment_status,
                "pinStatus": config.pin_status,
            },
        },
    }
