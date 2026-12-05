#!/usr/bin/env python3
"""Check a built Aion echo executable over a real TCP connection."""

import os
import pty
import selectors
import socket
import subprocess
import sys
from pathlib import Path


def receive_exact(connection: socket.socket, length: int) -> bytes:
    received = bytearray()
    while len(received) < length:
        chunk = connection.recv(length - len(received))
        if not chunk:
            raise RuntimeError("server closed before echoing the full payload")
        received.extend(chunk)
    return bytes(received)


def main(executable: Path) -> None:
    # A terminal lets Vita's first output line flush while the server is still running.
    reader, writer = pty.openpty()
    with os.fdopen(reader, "rb") as output, os.fdopen(writer, "wb") as terminal, subprocess.Popen(
        [str(executable.resolve())], stdout=terminal
    ) as server:
        terminal.close()
        try:
            with selectors.DefaultSelector() as ready:
                ready.register(output, selectors.EVENT_READ)
                if not ready.select(timeout=5):
                    raise RuntimeError("echo server did not report its port")
                port = int(output.readline())

            with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
                for payload in (b"\0a\n\xff", bytes(range(256)) * 128, b"last\0chunk"):
                    connection.sendall(payload)
                    if receive_exact(connection, len(payload)) != payload:
                        raise RuntimeError("echo server changed the payload")
                connection.shutdown(socket.SHUT_WR)
                if connection.recv(1) != b"":
                    raise RuntimeError("server sent unexpected bytes after client EOF")

            if server.wait(timeout=5) != 0:
                raise RuntimeError("echo server exited unsuccessfully")
        finally:
            if server.poll() is None:
                server.kill()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} path/to/echo")
    main(Path(sys.argv[1]))
