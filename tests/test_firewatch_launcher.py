from unittest.mock import MagicMock

import pytest

import firewatch


def test_web_missing_argon2(monkeypatch):
    monkeypatch.setattr(firewatch, "find_spec", lambda name: None)
    with pytest.raises(RuntimeError, match="argon2-cffi") as error:
        firewatch.run("web", True)
    assert firewatch.sys.executable in str(error.value)


def test_suite_starts_separate_local_apps_and_cleans_up(monkeypatch):
    monkeypatch.setattr(firewatch, "version", lambda name: "1.66.1")
    monkeypatch.setattr(firewatch.socket, "socket", MagicMock())
    children = [MagicMock() for _ in firewatch.APPS]
    for child in children:
        child.poll.return_value = None
    launch = MagicMock(side_effect=children)
    monkeypatch.setattr(firewatch.subprocess, "Popen", launch)
    health = MagicMock()
    health.return_value.__enter__.return_value.read.return_value = b"ok"
    monkeypatch.setattr(firewatch, "urlopen", health)
    opened = MagicMock()
    monkeypatch.setattr(firewatch.webbrowser, "open", opened)
    monkeypatch.setattr(firewatch.time, "sleep", MagicMock(side_effect=KeyboardInterrupt))
    assert firewatch.run("all", False) == 0
    opened.assert_called_once_with("http://127.0.0.1:8501")
    assert launch.call_count == 3
    for call, child, (script, port) in zip(launch.call_args_list, children, firewatch.APPS.values()):
        assert (firewatch.ROOT / script).is_file()
        assert script in call.args[0]
        assert ("--runner.postScriptGC=false" in call.args[0]) == (script == "web_app.py")
        assert "--server.address=127.0.0.1" in call.args[0]
        assert f"--server.port={port}" in call.args[0]
        assert call.kwargs["env"]["FIREWATCH_SUITE"] == "1"
        child.terminate.assert_called_once()
        child.wait.assert_called_once()


def test_startup_error_stops_only_owned_processes(monkeypatch):
    monkeypatch.setattr(firewatch, "version", lambda name: "1.66.1")
    probe = MagicMock()
    probe.return_value.__enter__.return_value.bind.side_effect = [None, OSError("busy")]
    monkeypatch.setattr(firewatch.socket, "socket", probe)
    child = MagicMock()
    child.poll.return_value = None
    monkeypatch.setattr(firewatch.subprocess, "Popen", MagicMock(return_value=child))
    with pytest.raises(OSError, match="busy"):
        firewatch.run("all", True)
    child.terminate.assert_called_once()
