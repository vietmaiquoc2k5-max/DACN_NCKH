import errno
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from src import dashboard_api


@pytest.fixture
def probe(monkeypatch):
    for name in ("HOST", "PORT", "INTERNAL_URL"):
        monkeypatch.delenv("FIREWATCH_API_" + name, raising=False)
    socket = MagicMock()
    monkeypatch.setattr(dashboard_api.socket, "socket", socket)
    return socket.return_value.__enter__.return_value


def test_default_port_and_url_match(probe):
    assert dashboard_api.dashboard_endpoint() == ("127.0.0.1", 8000, "http://127.0.0.1:8000")


def test_busy_default_moves_both_api_and_client(probe):
    probe.bind.side_effect = [OSError(errno.EADDRINUSE, "busy"), None]
    probe.getsockname.return_value = ("127.0.0.1", 50001)
    assert dashboard_api.dashboard_endpoint() == ("127.0.0.1", 50001, "http://127.0.0.1:50001")
    probe.bind.assert_called_with(("127.0.0.1", 0))


def test_existing_api_is_reused_on_dashboard_reload(probe):
    server = SimpleNamespace(config=SimpleNamespace(host="127.0.0.1", port=51234))
    assert dashboard_api.dashboard_endpoint(server)[2] == "http://127.0.0.1:51234"
    probe.bind.assert_not_called()


def test_explicit_port_is_respected_even_when_busy(probe, monkeypatch):
    monkeypatch.setenv("FIREWATCH_API_PORT", "12345")
    assert dashboard_api.dashboard_endpoint()[2] == "http://127.0.0.1:12345"
    probe.bind.side_effect = OSError(errno.EADDRINUSE, "busy")
    with pytest.raises(OSError):
        dashboard_api.dashboard_endpoint()


def test_explicit_internal_url_prevents_fallback(probe, monkeypatch):
    monkeypatch.setenv("FIREWATCH_API_INTERNAL_URL", "http://localhost:8000/")
    assert dashboard_api.dashboard_endpoint()[2] == "http://localhost:8000"
    probe.bind.side_effect = OSError(errno.EADDRINUSE, "busy")
    with pytest.raises(OSError):
        dashboard_api.dashboard_endpoint()


def test_external_listener_keeps_configured_port(probe, monkeypatch):
    monkeypatch.setenv("FIREWATCH_API_HOST", "0.0.0.0")
    assert dashboard_api.dashboard_endpoint() == ("0.0.0.0", 8000, "http://127.0.0.1:8000")
    probe.bind.assert_not_called()
