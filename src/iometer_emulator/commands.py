"""Shared command language used by both the interactive REPL and the
non-interactive control channel, so both modes behave identically.

Command syntax (one command per line):

    set power=<watts>            e.g. "set power=-500" (negative = export)
    set meter_type=single|three
    set interval=realtime|1min|15min
    set limit_interval=off|3s|10s   (only takes effect while powersave is on)
    powersave on|off
    fault core_bridge=lost|ok
    fault pin=missing|pending|entered
    fault attachment=detached|attached
    status
    help
    quit

While `fault pin` is missing/pending, readings still transmit but without
power values, and energy is reported at coarse (1 kWh) resolution.
"""

from __future__ import annotations

from typing import Callable, Optional

from .config import (
    LIMIT_READING_INTERVALS,
    METER_TYPES,
    PIN_STATUSES,
    READING_INTERVALS,
    EmulatorConfig,
)

HELP_TEXT = __doc__ or ""


class CommandError(ValueError):
    pass


class QuitRequested(Exception):
    pass


_BOOL_WORDS = {"on": True, "true": True, "1": True, "off": False, "false": False, "0": False}


def _parse_bool(word: str) -> bool:
    try:
        return _BOOL_WORDS[word.lower()]
    except KeyError:
        raise CommandError(f"expected on/off, got {word!r}") from None


class CommandProcessor:
    """Applies parsed commands to an EmulatorConfig, in place."""

    def __init__(self, config: EmulatorConfig, status_text: Optional[Callable[[], str]] = None):
        self.config = config
        self._status_text = status_text

    def process(self, line: str) -> str:
        line = line.strip()
        if not line or line.startswith("#"):
            return ""
        parts = line.split(maxsplit=1)
        name = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""

        if name in ("quit", "exit"):
            raise QuitRequested()
        if name == "help":
            return HELP_TEXT
        if name == "status":
            return self._status_text() if self._status_text else repr(self.config)
        if name == "set":
            return self._handle_set(rest)
        if name == "powersave":
            return self._handle_powersave(rest)
        if name == "fault":
            return self._handle_fault(rest)
        raise CommandError(f"unknown command {name!r}")

    def _handle_set(self, rest: str) -> str:
        if "=" not in rest:
            raise CommandError("usage: set <key>=<value>")
        key, _, value = rest.partition("=")
        key = key.strip().lower()
        value = value.strip()

        if key == "power":
            try:
                self.config.power_w = float(value)
            except ValueError:
                raise CommandError(f"power must be a number, got {value!r}") from None
        elif key == "meter_type":
            if value not in METER_TYPES:
                raise CommandError(f"meter_type must be one of {METER_TYPES}")
            self.config.meter_type = value
        elif key == "interval":
            if value not in READING_INTERVALS:
                raise CommandError(f"interval must be one of {READING_INTERVALS}")
            self.config.reading_interval = value
        elif key == "limit_interval":
            if value not in LIMIT_READING_INTERVALS:
                raise CommandError(f"limit_interval must be one of {LIMIT_READING_INTERVALS}")
            self.config.limit_reading_interval = value
        else:
            raise CommandError(f"unknown setting {key!r}")

        self.config.validate()
        return f"ok: {key}={value}"

    def _handle_powersave(self, rest: str) -> str:
        enabled = _parse_bool(rest.strip())
        previous = self.config.power_save_enabled
        self.config.power_save_enabled = enabled
        try:
            self.config.validate()
        except ValueError:
            self.config.power_save_enabled = previous
            raise
        return f"ok: powersave={'on' if enabled else 'off'}"

    def _handle_fault(self, rest: str) -> str:
        if "=" not in rest:
            raise CommandError("usage: fault <name>=<value>")
        key, _, value = rest.partition("=")
        key = key.strip().lower()
        value = value.strip().lower()

        if key == "core_bridge":
            if value not in ("lost", "ok"):
                raise CommandError("fault core_bridge must be 'lost' or 'ok'")
            self.config.core_bridge_connected = value == "ok"
        elif key == "pin":
            if value not in PIN_STATUSES:
                raise CommandError(f"fault pin must be one of {PIN_STATUSES}")
            self.config.pin_status = value
        elif key == "attachment":
            if value not in ("detached", "attached"):
                raise CommandError("fault attachment must be 'detached' or 'attached'")
            self.config.core_attached = value == "attached"
        else:
            raise CommandError(f"unknown fault {key!r}")

        return f"ok: fault {key}={value}"
