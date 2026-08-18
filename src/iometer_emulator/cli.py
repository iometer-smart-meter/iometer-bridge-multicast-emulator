"""Command-line entry point."""

from __future__ import annotations

import argparse
import queue
import signal
import sys
import threading

from . import __version__
from .config import (
    DEFAULT_BRIDGE_VERSION,
    DEFAULT_CORE_VERSION,
    DEFAULT_DEVICE_ID,
    DEFAULT_INSTALLATION_ID,
    DEFAULT_MCAST_ADDR,
    DEFAULT_MCAST_PORT,
    DEFAULT_METER_NUMBER,
    DEFAULT_TTL,
    LIMIT_READING_INTERVALS,
    LIMIT_OFF,
    METER_TYPE_SINGLE,
    METER_TYPES,
    READING_INTERVALS,
    INTERVAL_REALTIME,
    EmulatorConfig,
)
from .control_channel import start_control_channel
from .energy_store import EnergyStore
from .engine import Engine
from .multicast import MulticastSender
from .repl import start_repl

DEFAULT_CONTROL_PATH = "~/.iometer-emulator/control"
DEFAULT_DATA_DIR = "~/.iometer-emulator"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="iometer-emulator",
        description="Emulates the UDP multicast messages sent by an IOmeter Bridge.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("--address", default=DEFAULT_MCAST_ADDR, help="multicast group address")
    parser.add_argument("--port", type=int, default=DEFAULT_MCAST_PORT, help="multicast UDP port")
    parser.add_argument("--ttl", type=int, default=DEFAULT_TTL, help="multicast TTL")

    parser.add_argument("--meter-type", choices=METER_TYPES, default=METER_TYPE_SINGLE)
    parser.add_argument("--power", type=float, default=0.0, help="power in Watts (negative = export)")

    parser.add_argument("--meter-number", default=DEFAULT_METER_NUMBER)
    parser.add_argument("--installation-id", default=DEFAULT_INSTALLATION_ID)
    parser.add_argument("--device-id", default=DEFAULT_DEVICE_ID)
    parser.add_argument("--bridge-version", default=DEFAULT_BRIDGE_VERSION)
    parser.add_argument("--core-version", default=DEFAULT_CORE_VERSION)

    parser.add_argument("--power-save", action="store_true", help="enable power save mode")
    parser.add_argument(
        "--interval", choices=READING_INTERVALS, default=INTERVAL_REALTIME, dest="reading_interval"
    )
    parser.add_argument(
        "--limit-interval",
        choices=LIMIT_READING_INTERVALS,
        default=LIMIT_OFF,
        dest="limit_reading_interval",
        help="minimum reading interval when --interval=realtime and --power-save is enabled",
    )

    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--interactive", action="store_true", dest="interactive", default=None)
    mode.add_argument("--non-interactive", action="store_false", dest="interactive", default=None)
    parser.add_argument("--control-file", default=DEFAULT_CONTROL_PATH)
    parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR)

    return parser


def config_from_args(args: argparse.Namespace) -> EmulatorConfig:
    return EmulatorConfig(
        mcast_addr=args.address,
        mcast_port=args.port,
        ttl=args.ttl,
        meter_type=args.meter_type,
        power_w=args.power,
        meter_number=args.meter_number,
        installation_id=args.installation_id,
        device_id=args.device_id,
        bridge_version=args.bridge_version,
        core_version=args.core_version,
        power_save_enabled=args.power_save,
        reading_interval=args.reading_interval,
        limit_reading_interval=args.limit_reading_interval,
        data_dir=args.data_dir,
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        config = config_from_args(args)
    except ValueError as exc:
        parser.error(str(exc))
        return 2

    interactive = args.interactive
    if interactive is None:
        interactive = sys.stdin.isatty()

    energy_store = EnergyStore(config.data_dir)
    sender = MulticastSender(config.mcast_addr, config.mcast_port, config.ttl)
    command_queue: "queue.Queue[str]" = queue.Queue()
    stop_event = threading.Event()

    engine = Engine(config, energy_store, sender, command_queue)

    def handle_signal(signum: int, frame: object) -> None:
        stop_event.set()
        engine.stop()

    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_signal)

    if interactive:
        start_repl(command_queue, stop_event)
    else:
        start_control_channel(args.control_file, command_queue, stop_event)
        print(f"Non-interactive mode. Send commands by writing lines to: {args.control_file}")

    try:
        engine.run()
    finally:
        stop_event.set()
        sender.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
