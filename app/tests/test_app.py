import pytest

from src.app import app, _notes


@pytest.fixture
def client():
    _notes.clear()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_add_and_list_notes(client):
    r = client.post("/notes", json={"text": "Bonjour"})
    assert r.status_code == 201
    assert client.get("/notes").get_json() == [{"id": 1, "text": "Bonjour"}]


def test_empty_note_rejected(client):
    assert client.post("/notes", json={"text": "  "}).status_code == 400


def test_too_long_note_rejected(client):
    assert client.post("/notes", json={"text": "a" * 501}).status_code == 400
