"""WebSocket preview subscription tests without external services."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from src import week7_api


def test_visibility_survives_missing_first_frame_and_cleans_up(monkeypatch):
    manager = Mock()
    worker = Mock()
    manager.workers = {"CAM-01": worker}
    manager.get_all_snapshots.return_value = [{"cam_id": "CAM-01", "display_frame_id": None}]
    socket = SimpleNamespace(
        query_params={"ticket": "fixture"}, headers={"origin": "http://localhost:8501"},
        app=SimpleNamespace(state=SimpleNamespace(manager=manager)),
        accept=AsyncMock(), send_json=AsyncMock(),
        receive_json=AsyncMock(side_effect=[
            {"visible": ["unknown"]}, {"visible": ["CAM-01"], "displayed": {"CAM-01": 9}},
            {"visible": ["CAM-01"]}, week7_api.WebSocketDisconnect()]))
    monkeypatch.setattr(week7_api, "_consume_ticket", lambda *_: True)
    monkeypatch.setattr(week7_api, "_origin_is_allowed", lambda *_: True)
    asyncio.run(week7_api.camera_updates(socket))
    assert manager.set_displayed_cameras.call_count == 2
    client = manager.set_displayed_cameras.call_args.kwargs["client_id"]
    manager.set_displayed_cameras.assert_called_with({"CAM-01"}, client_id=client)
    manager.clear_display_client.assert_called_once_with(client)
    worker.remove_display_client.assert_called_once_with(client)
    worker.record_displayed_frame.assert_not_called()
