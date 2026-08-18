# IOmeter Multicast Emulator

A CLI tool that emulates the UDP multicast messages sent by a real
[IOmeter](https://iometer.de) Bridge — `iometer.reading.v1` and
`iometer.status.v1` — so that software integrating with IOmeter can be
developed and tested without physical hardware.

The message schemas emulated here are documented in
[`iometer-local-api-example/doc`](https://github.com/energy-smart-control/iometer-local-api-example/tree/develop/doc).

Runs on Windows, macOS, and Linux. Pure Python standard library — no
third-party runtime dependencies.

## Install

Requires [uv](https://github.com/astral-sh/uv).

```bash
uv sync
```

## Run

### Interactive mode

Interactive mode is the default when run from a terminal. It gives you a
`iometer>` prompt to change settings while the emulator runs:

```bash
uv run iometer-emulator
```

### Non-interactive mode

Non-interactive mode is the default when stdin isn't a terminal (e.g. run in
the background or from a script). Commands are sent by writing lines to a
control file/pipe (default `~/.iometer-emulator/control`):

```bash
uv run iometer-emulator --non-interactive &
echo "set power=500" > ~/.iometer-emulator/control
```

On POSIX systems the control file is a real named pipe (FIFO) created with
`mkfifo`. Windows has no FIFO in the standard library, so there the same path
is used as a plain text file that the emulator polls for newly appended
lines — write to it the same way.

You can force a mode explicitly with `--interactive` / `--non-interactive`.

## CLI Flags

| Flag | Default | Description |
| ---- | ------- | ----------- |
| `--address` | `232.10.11.12` | Multicast group address |
| `--port` | `8080` | Multicast UDP port |
| `--ttl` | `10` | Multicast TTL |
| `--meter-type` | `single` | `single` or `three` |
| `--power` | `0` | Power in Watts (negative = export) |
| `--meter-number` | `1DGZ0062413513` | Meter serial number |
| `--installation-id` | `93633ec8-2c9c-4023-abb3-863499e86771` | Installation UUID |
| `--device-id` | `87fc1fcf-eb46-4e56-a5c4-b7300f969f2b` | Device UUID |
| `--bridge-version` | `app:build-110.6, idf:v5.5.4` | Bridge firmware version string |
| `--core-version` | `app:build-84.8` | Core firmware version string |
| `--power-save` | off | Enable power save mode |
| `--interval` | `realtime` | `realtime`, `1min`, or `15min` |
| `--limit-interval` | `off` | `off`, `3s`, or `10s` (realtime only) |
| `--control-file` | `~/.iometer-emulator/control` | Control channel path (non-interactive mode) |
| `--data-dir` | `~/.iometer-emulator` | Where cumulative energy counters are persisted |

Energy import/export counters (Wh) are persisted per meter number in
`<data-dir>/energy_state.json` and survive restarts.

## Commands (REPL and control file — same syntax in both modes)

```
set power=<watts>              # e.g. set power=-500 (negative = export)
set meter_type=single|three
set interval=realtime|1min|15min
set limit_interval=off|3s|10s
powersave on|off
fault core_bridge=lost|ok      # simulate Core<->Bridge RF link loss
fault pin=missing|pending|entered
fault attachment=detached|attached  # simulate Core detached from meter
status
help
quit
```

While `core_bridge` is `lost` or `attachment` is `detached`, reading messages
stop entirely (no meter data is flowing) but status messages keep being sent
so a client can observe the fault. While `pin` is `missing` or `pending`,
reading messages keep being sent but are degraded: no power values are
included, and energy registers (`01.08.00`/`02.08.00`) are reported at
coarse 1 kWh resolution (e.g. an actual 1234 Wh reads as 1000 Wh) instead of
1 Wh — matching real device behavior when the meter isn't authenticated.

## Verifying output

Use the multicast receiver example from
[`iometer-local-api-example/doc/api.md`](https://github.com/energy-smart-control/iometer-local-api-example/blob/develop/doc/api.md#receiving-multicast-messages)
in a second terminal, or:

```bash
socat UDP4-RECVFROM:8080,ip-add-membership=232.10.11.12:0.0.0.0,fork -
```

## Tests

```bash
uv run pytest
```

## Building a Windows executable (optional)

A standalone `iometer-emulator.exe` (no Python install required to run it)
can be built with [PyInstaller](https://pyinstaller.org/) via `uv`:

```powershell
.\build.ps1
```

This produces `dist\iometer-emulator.exe`. See
[`docs/User-Manual.md`](docs/User-Manual.md) for the end-user documentation
that ships alongside the built executable.
