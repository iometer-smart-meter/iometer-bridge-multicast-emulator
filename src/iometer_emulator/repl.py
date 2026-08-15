"""Interactive text REPL for controlling the emulator.

Runs in a background thread: reads lines from stdin and pushes them onto the
engine's command queue. Responses/log lines are printed by the engine itself
(via its log_fn), so this thread only needs to forward input.
"""

from __future__ import annotations

import queue
import threading


def start_repl(command_queue: "queue.Queue[str]", stop_event: threading.Event) -> threading.Thread:
    def _run() -> None:
        print("IOmeter multicast emulator — interactive mode. Type 'help' for commands.")
        while not stop_event.is_set():
            try:
                line = input("iometer> ")
            except EOFError:
                command_queue.put("quit")
                return
            except KeyboardInterrupt:
                print()
                command_queue.put("quit")
                return
            command_queue.put(line)
            if line.strip().lower() in ("quit", "exit"):
                return

    thread = threading.Thread(target=_run, name="repl", daemon=True)
    thread.start()
    return thread
