# IOmeter Multicast Emulator — User Manual

Version 0.1.0

A tool that emulates the UDP multicast messages sent by a real
[IOmeter](https://iometer.de) Bridge — `iometer.reading.v1` and
`iometer.status.v1` — so that software integrating with IOmeter can be
developed and tested without physical hardware.

This manual covers the standalone `iometer-emulator.exe` for Windows. No
Python installation or other software is required to run it.

## Getting Started

1. Copy `iometer-emulator.exe` to any folder on your machine.
2. Open a Command Prompt or PowerShell window in that folder.
3. Run it:

   ```
   iometer-emulator.exe
   ```

Running the `.exe` by double-clicking it also works, but it opens in
interactive mode (see below) and the window closes as soon as you quit or
close it, so running it from a terminal is recommended if you want to keep
the output visible or pass command-line flags.

To check which version you have:

```
iometer-emulator.exe --version
```

### First-run prompts

The `.exe` is not code-signed, so Windows may show two prompts the first
time you run it — both are expected and safe to accept:

- **"Windows protected your PC" (SmartScreen)** — click **More info**, then
  **Run anyway**.
- **Windows Defender Firewall** — click **Allow access**. The emulator
  sends UDP multicast traffic, so it needs this to actually reach other
  software on the network.

## Running

### Interactive mode

Interactive mode is the default when run from a terminal. It gives you an
`iometer>` prompt to change settings while the emulator runs:

```
iometer-emulator.exe
```

### Non-interactive mode

Non-interactive mode is the default when the tool isn't run from an
interactive terminal (e.g. started in the background or from a script).
Commands are sent by writing lines to a control file (default
`%USERPROFILE%\.iometer-emulator\control`):

```
iometer-emulator.exe --non-interactive
```

Then, from another window:

```
echo set power=500 > %USERPROFILE%\.iometer-emulator\control
```

The control file is a plain text file that the emulator polls for newly
appended lines — write to it the same way each time you want to send a
command.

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
| `--version` | — | Print the version number and exit |

Energy import/export counters (Wh) are persisted per meter number in
`<data-dir>\energy_state.json` and survive restarts. On Windows, the default
data directory (`~/.iometer-emulator`) resolves to
`%USERPROFILE%\.iometer-emulator`, e.g. `C:\Users\<you>\.iometer-emulator`.

## Commands (interactive prompt and control file — same syntax in both modes)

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
in a second window to confirm messages are being received.
