"""UDP multicast sender for IOmeter-shaped JSON messages."""

from __future__ import annotations

import json
import socket
from typing import Any, Optional

MAX_PAYLOAD_BYTES = 1460


class PayloadTooLargeError(ValueError):
    pass


class MulticastSender:
    def __init__(self, addr: str, port: int, ttl: int = 10, interface: Optional[str] = None):
        self._addr = addr
        self._port = port
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        self._sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, ttl)
        if interface is not None:
            self._sock.setsockopt(
                socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(interface)
            )

    def send(self, message: dict[str, Any]) -> bytes:
        payload = json.dumps(message, separators=(",", ":")).encode("utf-8")
        if len(payload) > MAX_PAYLOAD_BYTES:
            raise PayloadTooLargeError(
                f"message is {len(payload)} bytes, exceeds max {MAX_PAYLOAD_BYTES} bytes"
            )
        self._sock.sendto(payload, (self._addr, self._port))
        return payload

    def close(self) -> None:
        self._sock.close()

    def __enter__(self) -> "MulticastSender":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
