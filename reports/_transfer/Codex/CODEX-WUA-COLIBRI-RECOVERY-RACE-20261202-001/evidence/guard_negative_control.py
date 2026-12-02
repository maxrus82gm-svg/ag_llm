"""Prove the OFFLINE audit hook rejects DNS before any external request."""
import socket

try:
    socket.getaddrinfo("example.invalid", 443)
except OSError as exc:
    assert str(exc) == "OFFLINE guard denied external socket/DNS", str(exc)
    print("OFFLINE_GUARD_NEGATIVE_CONTROL=DENIED")
else:
    raise AssertionError("OFFLINE audit hook did not deny external DNS")
