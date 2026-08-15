"""Non-interactive control channel: lets an external process send the same
commands the REPL accepts, without an attached terminal.

On POSIX, a real named pipe (FIFO) is used: `mkfifo`, then blocking reads in
a loop so writers can open/close it repeatedly (e.g. `echo "set power=500" >
control`). Windows has no `os.mkfifo`, so there we fall back to a plain text
file that is polled for newly appended lines and truncated after each read —
functionally equivalent for this use case and needs no extra dependency.
"""

from __future__ import annotations

import os
import queue
import threading
import time

POLL_INTERVAL_SECONDS = 0.3


def _run_fifo(path: str, command_queue: "queue.Queue[str]", stop_event: threading.Event) -> None:
    if not os.path.exists(path):
        os.mkfifo(path)
    while not stop_event.is_set():
        # A blocking open waits here until a writer connects (e.g. `echo ...
        # > fifo`); iterating the open file yields lines until the writer
        # closes (EOF), then we loop back and open again for the next writer.
        try:
            with open(path, "r", encoding="utf-8") as fifo:
                for line in fifo:
                    if line.strip():
                        command_queue.put(line.strip())
        except OSError:
            time.sleep(POLL_INTERVAL_SECONDS)


def _run_polled_file(path: str, command_queue: "queue.Queue[str]", stop_event: threading.Event) -> None:
    if not os.path.exists(path):
        open(path, "a", encoding="utf-8").close()
    while not stop_event.is_set():
        time.sleep(POLL_INTERVAL_SECONDS)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                lines = fh.readlines()
        except OSError:
            continue
        if not lines:
            continue
        # Truncate so already-processed commands aren't re-read.
        try:
            open(path, "w", encoding="utf-8").close()
        except OSError:
            pass
        for line in lines:
            if line.strip():
                command_queue.put(line.strip())


def start_control_channel(
    path: str, command_queue: "queue.Queue[str]", stop_event: threading.Event
) -> threading.Thread:
    os.makedirs(os.path.dirname(os.path.expanduser(path)) or ".", exist_ok=True)
    path = os.path.expanduser(path)

    if hasattr(os, "mkfifo"):
        target = _run_fifo
    else:
        target = _run_polled_file

    thread = threading.Thread(
        target=target, args=(path, command_queue, stop_event), name="control-channel", daemon=True
    )
    thread.start()
    return thread
