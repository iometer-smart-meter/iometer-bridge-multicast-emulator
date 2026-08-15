"""Emulator configuration: defaults and startup settings."""

from __future__ import annotations

from dataclasses import dataclass, field

METER_TYPE_SINGLE = "single"
METER_TYPE_THREE = "three"
METER_TYPES = (METER_TYPE_SINGLE, METER_TYPE_THREE)

INTERVAL_REALTIME = "realtime"
INTERVAL_1MIN = "1min"
INTERVAL_15MIN = "15min"
READING_INTERVALS = (INTERVAL_REALTIME, INTERVAL_1MIN, INTERVAL_15MIN)

LIMIT_OFF = "off"
LIMIT_3S = "3s"
LIMIT_10S = "10s"
LIMIT_READING_INTERVALS = (LIMIT_OFF, LIMIT_3S, LIMIT_10S)

PIN_ENTERED = "entered"
PIN_PENDING = "pending"
PIN_MISSING = "missing"
PIN_STATUSES = (PIN_ENTERED, PIN_PENDING, PIN_MISSING)

DEFAULT_MCAST_ADDR = "232.10.11.12"
DEFAULT_MCAST_PORT = 8080
DEFAULT_TTL = 10

DEFAULT_METER_NUMBER = "1DGZ0062413513"
DEFAULT_INSTALLATION_ID = "93633ec8-2c9c-4023-abb3-863499e86771"
DEFAULT_DEVICE_ID = "87fc1fcf-eb46-4e56-a5c4-b7300f969f2b"

DEFAULT_BRIDGE_VERSION = "app:build-110.6, idf:v5.5.4"
DEFAULT_CORE_VERSION = "app:build-84.8"


def _sample_period_seconds(
    reading_interval: str, limit_reading_interval: str, power_save_enabled: bool
) -> float:
    """Seconds between meter samples for the given interval settings.

    `limit_reading_interval` only takes effect in realtime mode while power
    save is enabled — it's the Core's minimum sampling interval under power
    save (see Background Info in TODO.md). With power save off, `realtime`
    always samples every 1s regardless of the limit setting.
    """
    if reading_interval == INTERVAL_15MIN:
        return 15 * 60
    if reading_interval == INTERVAL_1MIN:
        return 60
    # realtime
    if power_save_enabled:
        if limit_reading_interval == LIMIT_3S:
            return 3
        if limit_reading_interval == LIMIT_10S:
            return 10
    return 1


@dataclass
class EmulatorConfig:
    mcast_addr: str = DEFAULT_MCAST_ADDR
    mcast_port: int = DEFAULT_MCAST_PORT
    ttl: int = DEFAULT_TTL

    meter_type: str = METER_TYPE_SINGLE
    power_w: float = 0.0

    meter_number: str = DEFAULT_METER_NUMBER
    installation_id: str = DEFAULT_INSTALLATION_ID
    device_id: str = DEFAULT_DEVICE_ID

    bridge_version: str = DEFAULT_BRIDGE_VERSION
    core_version: str = DEFAULT_CORE_VERSION

    power_save_enabled: bool = False
    reading_interval: str = INTERVAL_REALTIME
    limit_reading_interval: str = LIMIT_OFF

    # Fault simulation
    core_bridge_connected: bool = True
    pin_status: str = PIN_ENTERED
    core_attached: bool = True

    data_dir: str = field(default="~/.iometer-emulator")

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        if self.meter_type not in METER_TYPES:
            raise ValueError(f"meter_type must be one of {METER_TYPES}, got {self.meter_type!r}")
        if self.reading_interval not in READING_INTERVALS:
            raise ValueError(
                f"reading_interval must be one of {READING_INTERVALS}, got {self.reading_interval!r}"
            )
        if self.limit_reading_interval not in LIMIT_READING_INTERVALS:
            raise ValueError(
                f"limit_reading_interval must be one of {LIMIT_READING_INTERVALS}, "
                f"got {self.limit_reading_interval!r}"
            )
        if self.pin_status not in PIN_STATUSES:
            raise ValueError(f"pin_status must be one of {PIN_STATUSES}, got {self.pin_status!r}")
        if self.reading_interval == INTERVAL_15MIN and self.power_save_enabled:
            raise ValueError("power save mode is not available when reading_interval is '15min'")
        if self.ttl < 1 or self.ttl > 255:
            raise ValueError("ttl must be between 1 and 255")

    @property
    def sample_period_seconds(self) -> float:
        return _sample_period_seconds(
            self.reading_interval, self.limit_reading_interval, self.power_save_enabled
        )

    @property
    def core_connection_status(self) -> str:
        return "connected" if self.core_bridge_connected else "disconnected"

    @property
    def core_attachment_status(self) -> str:
        return "attached" if self.core_attached else "detached"

    @property
    def readings_flowing(self) -> bool:
        """Whether the (simulated) Core can currently deliver meter data at all.

        A missing/pending PIN does not stop readings outright — it degrades
        them (see `full_resolution`). Only a lost Core<->Bridge RF link or a
        detached Core stops readings entirely.
        """
        return self.core_bridge_connected and self.core_attached

    @property
    def full_resolution(self) -> bool:
        """Whether readings include power and full-precision energy.

        Without the meter PIN entered, the Core cannot read power at all and
        energy is only available at coarse (1 kWh) resolution.
        """
        return self.pin_status == PIN_ENTERED
