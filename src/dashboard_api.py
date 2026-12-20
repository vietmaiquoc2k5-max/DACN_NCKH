"""Resolve the embedded API listener and dashboard URL together."""
import errno
import os
import socket


def dashboard_endpoint(active_server=None):
    host = os.getenv("FIREWATCH_API_HOST", "127.0.0.1")
    port = int(os.getenv("FIREWATCH_API_PORT", "8000"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid FIREWATCH_API_PORT")
    base = os.getenv("FIREWATCH_API_INTERNAL_URL", "").rstrip("/")
    if active_server is not None:
        port = active_server.config.port
        return active_server.config.host, port, base or f"http://127.0.0.1:{port}"
    # Never move an explicitly configured listener or a container's exposed port.
    if host == "127.0.0.1":
        with socket.socket() as probe:
            try:
                probe.bind((host, port))
            except OSError as error:
                if error.errno != errno.EADDRINUSE or base or "FIREWATCH_API_PORT" in os.environ:
                    raise
                probe.bind((host, 0))
                port = probe.getsockname()[1]
    return host, port, base or f"http://127.0.0.1:{port}"
