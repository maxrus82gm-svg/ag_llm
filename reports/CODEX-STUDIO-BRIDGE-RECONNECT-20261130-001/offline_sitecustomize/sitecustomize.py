"""Task-local network guard for OFFLINE regression tests."""

from __future__ import annotations

import ipaddress
import socket
from typing import Any


_original_connect = socket.socket.connect
_original_connect_ex = socket.socket.connect_ex
_original_create_connection = socket.create_connection


def _host_is_loopback(host: Any) -> bool:
    if isinstance(host, bytes):
        host = host.decode("ascii", errors="strict")
    if not isinstance(host, str):
        return False
    if host.casefold() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        try:
            return all(
                ipaddress.ip_address(item[4][0]).is_loopback
                for item in socket.getaddrinfo(host, None)
            )
        except OSError:
            return False


def _guard(address: Any) -> None:
    if isinstance(address, tuple) and address and _host_is_loopback(address[0]):
        return
    if isinstance(address, str) and address.startswith("\\\\.\\pipe\\"):
        return
    raise OSError("OFFLINE task guard denied a non-loopback socket")


def _connect(sock: socket.socket, address: Any) -> Any:
    _guard(address)
    return _original_connect(sock, address)


def _connect_ex(sock: socket.socket, address: Any) -> int:
    _guard(address)
    return _original_connect_ex(sock, address)


def _create_connection(address: Any, *args: Any, **kwargs: Any) -> socket.socket:
    _guard(address)
    return _original_create_connection(address, *args, **kwargs)


socket.socket.connect = _connect
socket.socket.connect_ex = _connect_ex
socket.create_connection = _create_connection
