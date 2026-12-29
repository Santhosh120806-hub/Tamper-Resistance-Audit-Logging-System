import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Use a throwaway database so the real audit.db is not touched
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.db")
    main.init_db()
    return TestClient(main.app)


def test_entries_are_linked(client):
    for action in ["login", "view", "logout"]:
        assert client.post("/log", json={"actor": "alice", "action": action}).status_code == 200
    entries = client.get("/entries").json()
    assert entries[0]["prev_hash"] == main.GENESIS_HASH
    for before, after in zip(entries, entries[1:]):
        assert after["prev_hash"] == before["hash"]


def test_empty_actor_is_rejected(client):
    assert client.post("/log", json={"actor": "", "action": "login"}).status_code == 422