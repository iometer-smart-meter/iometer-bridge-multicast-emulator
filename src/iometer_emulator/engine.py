"""Main run loop: ties together meter readings, status, power-save gating,
multicast transmission, and commands arriving from the REPL or control
channel.
"""

from __future__ import annotations

import queue
import time
from typing import Callable, Optional

from .commands import CommandError, CommandProcessor, QuitRequested
from .config import EmulatorConfig
from .energy_store import EnergyStore
from .meter import build_reading_message
from .multicast import MulticastSender
from .power_save import PowerSaveGate
from .status import build_status_message

# How often the engine wakes up to check for due readings / pending commands.
# Small relative to the fastest sample period (1s) so commands feel responsive.
TICK_SECONDS = 0.2


class Engine:
    def __init__(
        self,
        config: EmulatorConfig,
        energy_store: EnergyStore,
        sender: MulticastSender,
        command_queue: "queue.Queue[str]",
        log_fn: Callable[[str], None] = print,
    ):
        self.config = config
        self.energy_store = energy_store
        self.sender = sender
        self.command_queue = command_queue
        self.log = log_fn
        self._power_save_gate = PowerSaveGate()
        self._processor = CommandProcessor(config, status_text=self._status_text)
        self._stop = False

    def _status_text(self) -> str:
        return (
            f"power={self.config.power_w}W meter_type={self.config.meter_type} "
            f"interval={self.config.reading_interval}/{self.config.limit_reading_interval} "
            f"powersave={self.config.power_save_enabled} "
            f"core_bridge={'ok' if self.config.core_bridge_connected else 'lost'} "
            f"pin={self.config.pin_status} "
            f"attachment={self.config.core_attachment_status}"
        )

    def _drain_commands(self) -> None:
        while True:
            try:
                line = self.command_queue.get_nowait()
            except queue.Empty:
                return
            try:
                result = self._processor.process(line)
                if result:
                    self.log(result)
            except QuitRequested:
                self._stop = True
                return
            except CommandError as exc:
                self.log(f"error: {exc}")

    def run(self, max_iterations: Optional[int] = None) -> None:
        last_status_snapshot: Optional[dict] = None
        next_reading_due = time.monotonic()
        last_sample_time = time.monotonic()
        iterations = 0

        while not self._stop:
            self._drain_commands()
            if self._stop:
                break

            now = time.monotonic()

            status_msg = build_status_message(self.config)
            if status_msg != last_status_snapshot:
                self.sender.send(status_msg)
                self.log(f"-> status: {self._status_text()}")
                last_status_snapshot = status_msg

            if now >= next_reading_due:
                elapsed = now - last_sample_time
                last_sample_time = now
                if self.config.readings_flowing:
                    energy = self.energy_store.accumulate(
                        self.config.meter_number, self.config.power_w, elapsed
                    )
                    should_send = (
                        not self.config.power_save_enabled
                        or self._power_save_gate.should_send(self.config.power_w, energy, now)
                    )
                    if should_send:
                        reading = build_reading_message(self.config, energy)
                        self.sender.send(reading)
                        self._power_save_gate.record_sent(self.config.power_w, energy, now)
                        self.log(f"-> reading: power={self.config.power_w}W")
                else:
                    self._power_save_gate.reset()
                next_reading_due = now + self.config.sample_period_seconds

            iterations += 1
            if max_iterations is not None and iterations >= max_iterations:
                break
            time.sleep(TICK_SECONDS)

    def stop(self) -> None:
        self._stop = True
