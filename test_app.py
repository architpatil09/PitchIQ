import pytest
from fastapi.testclient import TestClient
import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DB", tmp_path / "test.db")
    return TestClient(app.app)

def test_demo(client):
    data = client.get("/api/league").json()
    assert data["demo"] and len(data["matches"]) == 28
    assert len(data["table"]) == 8
    assert sum(r["gd"] for r in data["table"]) == 0
    assert all(r["played"] == 3 for r in data["table"])

def test_tiebreaks():
    rows = app.standings([dict(home="A",away="B",a=1,b=0),
                          dict(home="C",away="D",a=3,b=2)])
    assert [r["team"] for r in rows] == ["C","A","D","B"]

@pytest.mark.parametrize("score,points", [((2,1),(3,0)),((1,1),(1,1)),((0,1),(0,3))])
def test_preview(client, score, points):
    data = client.get("/api/league").json()
    match = data["matches"][12]
    before = {r["team"]:r["pts"] for r in data["table"]}
    response = client.post("/api/scenario/13", json=dict(home=score[0],away=score[1]))
    delta = {r["team"]:r["pts"]-before[r["team"]] for r in response.json()}
    assert (delta[match["home"]],delta[match["away"]]) == points
    assert client.get("/api/league").json() == data

@pytest.mark.parametrize("mid,goals,status", [(1,1,409),(100,1,404),(13,-1,422),(13,100,422)])
def test_invalid(client,mid,goals,status):
    assert client.post(f"/api/scenario/{mid}",json=dict(home=goals,away=1)).status_code == status

def test_import():
    record = dict(id=1,utcDate="2026-01-01T12:00:00Z",matchday=1,
                  homeTeam={"name":"A"},awayTeam={"name":"B"},
                  score={"fullTime":{"home":1,"away":0}})
    assert app.normalize([dict(record,status="IN_PLAY")])[0]["a"] is None
    assert app.normalize([dict(record,status="FINISHED")])[0]["a"] == 1
