import os
import queue
import threading
import time

from iometer_emulator.control_channel import _run_polled_file, start_control_channel


def test_polled_file_backend_delivers_appended_lines(tmp_path):
    path = tmp_path / "control"
    q: "queue.Queue[str]" = queue.Queue()
    stop = threading.Event()
    thread = threading.Thread(target=_run_polled_file, args=(str(path), q, stop), daemon=True)
    thread.start()
    try:
        time.sleep(0.4)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("set power=42\n")
        line = q.get(timeout=2)
        assert line == "set power=42"
    finally:
        stop.set()


def test_fifo_backend_does_not_block_writer(tmp_path):
    """Regression test: a writer opening the FIFO must not hang forever
    because the reader closed its end between polls (see control_channel.py
    history — an earlier O_NONBLOCK-based implementation had this race)."""
    if not hasattr(os, "mkfifo"):
        return  # POSIX-only backend
    path = tmp_path / "control"
    q: "queue.Queue[str]" = queue.Queue()
    stop = threading.Event()
    start_control_channel(str(path), q, stop)
    time.sleep(0.3)

    result = {}

    def writer():
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("status\n")
        result["done"] = True

    writer_thread = threading.Thread(target=writer, daemon=True)
    writer_thread.start()
    writer_thread.join(timeout=3)
    stop.set()

    assert result.get("done") is True, "writer blocked — FIFO reader race regressed"
    assert q.get(timeout=2) == "status"
