"""Stops this process from using the network, apart from the model server on this computer."""

import asyncio
import socket
from contextlib import contextmanager


class NetworkBlocked(RuntimeError):
    pass


LOCAL = {"127.0.0.1", "::1", "localhost"}


@contextmanager
def no_network(allow_port: int | None = None):
    # Windows' default event loop connects without calling socket.connect, so it would slip past this guard.
    # The selector loop does not. It is made first, because it needs a local socket pair of its own.
    asyncio.set_event_loop(asyncio.SelectorEventLoop())
    connect, connect_ex, lookup = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def check(address) -> None:
        if isinstance(address, tuple) and not (address[0] in LOCAL and address[1] == allow_port):
            raise NetworkBlocked(f"Blocked a connection to {address[0]}:{address[1]}")

    def guarded_connect(self, address):
        check(address)
        return connect(self, address)

    def guarded_connect_ex(self, address):
        check(address)
        return connect_ex(self, address)

    def guarded_lookup(host, port, *args, **kwargs):
        if host not in LOCAL:
            raise NetworkBlocked(f"Blocked a lookup of {host}")
        return lookup(host, port, *args, **kwargs)

    socket.socket.connect, socket.socket.connect_ex = guarded_connect, guarded_connect_ex
    socket.getaddrinfo = guarded_lookup
    try:
        yield
    finally:
        socket.socket.connect, socket.socket.connect_ex = connect, connect_ex
        socket.getaddrinfo = lookup
