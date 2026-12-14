import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from services.gateway.app import app


def test_browser_origin() -> None:
    with TestClient(app) as client:
        with client.websocket_connect(
            "/graphql",
            subprotocols=["graphql-transport-ws"],
            headers={"origin": "http://127.0.0.1:5173"},
        ) as ws:
            ws.send_json({"type": "connection_init"})
            assert ws.receive_json()["type"] == "connection_ack"
        with (
            pytest.raises(WebSocketDisconnect),
            client.websocket_connect(
                "/graphql",
                subprotocols=["graphql-transport-ws"],
                headers={"origin": "https://invalid.example"},
            ),
        ):
            pytest.fail("Unauthorized origin connected")
