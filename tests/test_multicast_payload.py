import json
import socket
import threading

import pytest

from iometer_emulator.multicast import MAX_PAYLOAD_BYTES, MulticastSender, PayloadTooLargeError


def test_payload_too_large_raises():
    sender = MulticastSender("239.255.0.1", 0, ttl=1)
    try:
        huge_message = {"data": "x" * MAX_PAYLOAD_BYTES}
        with pytest.raises(PayloadTooLargeError):
            sender.send(huge_message)
    finally:
        sender.close()


def test_send_delivers_json_over_loopback_multicast():
    group = "239.255.0.1"
    recv_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    recv_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    recv_sock.bind(("", 0))
    port = recv_sock.getsockname()[1]
    import struct

    mreq = socket.inet_aton(group) + socket.inet_aton("127.0.0.1")
    recv_sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    recv_sock.settimeout(2.0)

    sender = MulticastSender(group, port, ttl=1, interface="127.0.0.1")
    try:
        sender.send({"__typename": "iometer.reading.v1", "value": 1})
        data, _ = recv_sock.recvfrom(2048)
        assert json.loads(data.decode("utf-8"))["__typename"] == "iometer.reading.v1"
    finally:
        sender.close()
        recv_sock.close()
