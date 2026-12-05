#!/usr/bin/env python3
"""Exercise Aion's TCP transfer operations against a real local peer."""

import os
import pty
import selectors
import socket
import subprocess
import sys
import time


def main(command: list[str]) -> None:
    reader, writer = pty.openpty()
    with os.fdopen(reader, "rb") as output, os.fdopen(writer, "wb") as terminal, subprocess.Popen(
        command, stdout=terminal
    ) as server:
        terminal.close()
        try:
            with selectors.DefaultSelector() as ready:
                ready.register(output, selectors.EVENT_READ)

                def read_status() -> bytes:
                    if not ready.select(timeout=10):
                        raise RuntimeError("transfer server did not report progress")
                    return output.readline().strip()

                port = int(read_status())
                with socket.create_connection(("127.0.0.1", port), timeout=10) as peer:
                    peer.sendall(b"\0\1")
                    if read_status() != b"partial":
                        raise RuntimeError("exact read did not suspend with a partial frame")
                    peer.sendall(b"\2\3\xfe\xff")
                    if read_status() != b"writing":
                        raise RuntimeError("exact read did not finish the frame")
                    time.sleep(0.25)

                    expected = b"".join(index.to_bytes(4, "big") * 4096 for index in range(256))
                    received = bytearray()
                    while len(received) < len(expected):
                        chunk = peer.recv(65536)
                        if not chunk:
                            raise RuntimeError("server closed during write_all")
                        received.extend(chunk)
                    if received != expected:
                        raise RuntimeError("write_all changed the payload")

                    peer.sendall(b"x")
                    peer.shutdown(socket.SHUT_WR)
                    if peer.recv(1):
                        raise RuntimeError("server returned extra data")

            if server.wait(timeout=10) != 0:
                raise RuntimeError("transfer server exited unsuccessfully")
        finally:
            if server.poll() is None:
                server.kill()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(f"usage: {sys.argv[0]} command [arguments...]")
    main(sys.argv[1:])
