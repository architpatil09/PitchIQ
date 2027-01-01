"""PitchIQ — a local football standings and scenario API."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).parent
DB = ROOT / "pitch.db"
app = FastAPI(title="PitchIQ")


def demo():
    clubs = ["Arsenal", "Chelsea", "Liverpool", "Man City",
             "Tottenham", "Newcastle", "Aston Villa", "Brighton"]
    scores = [(2, 0), (1, 1), (3, 1), (0, 2),
              (2, 2), (1, 0), (0, 3), (1, 2),
              (3, 0), (0, 1), (2, 2), (1, 0)]
    rows = []
    for week in range(7):
        for i in range(4):
            home, away = clubs[i], clubs[-1-i]
            if week % 2:
                home, away = away, home
            n = len(rows)
            a, b = scores[n] if n < len(scores) else (None, None)
            rows.append(dict(id=n+1, week=week+1, home=home, away=away,
                             a=a, b=b, date=None, status="FINISHED" if a is not None else "SCHEDULED"))
        clubs.insert(1, clubs.pop())
    return rows


def standings(matches):
    table = {}
    for m in matches:
        for team in (m["home"], m["away"]):
            table.setdefault(team, dict(team=team, played=0, gd=0, gf=0, pts=0, form=[]))
        if m["a"] is None:
            continue
        for club, scored, conceded in [(m["home"], m["a"], m["b"]),
                                       (m["away"], m["b"], m["a"])]:
            row = table[club]
            row["played"] += 1
            row["gd"] += scored - conceded
            row["gf"] += scored
            points = 3 if scored > conceded else int(scored == conceded)
            row["pts"] += points
            row["form"] = (row["form"] + [{3:"W", 1:"D", 0:"L"}[points]])[-5:]
    return sorted(table.values(), key=lambda r: (-r["pts"], -r["gd"], -r["gf"], r["team"]))


def normalize(records):
    matches = []
    for item in sorted(records, key=lambda x: x["utcDate"]):
        result = item["score"]["fullTime"]
        a, b = result["home"], result["away"]
        if item["status"] != "FINISHED" or None in (a, b):
            a = b = None
        def name(side):
            return side.get("shortName") or side["name"]
        matches.append(dict(id=item["id"], week=item["matchday"],
                            home=name(item["homeTeam"]), away=name(item["awayTeam"]),
                            date=item["utcDate"], status=item["status"], a=a, b=b))
    if not matches:
        raise ValueError("Empty season")
    return matches


def snapshot():
    with closing(sqlite3.connect(DB)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS season (id INTEGER PRIMARY KEY, data TEXT)")
        result = db.execute("SELECT data FROM season WHERE id=1").fetchone()
        if not result:
            db.execute("INSERT OR IGNORE INTO season VALUES (1, ?)", (json.dumps(demo()),))
            db.commit()
        return json.loads(db.execute("SELECT data FROM season WHERE id=1").fetchone()[0])


@app.get("/api/league")
def league():
    matches = snapshot()
    return {"matches": matches, "table": standings(matches),
            "demo": matches[0]["date"] is None}


class Score(BaseModel):
    home: int = Field(ge=0, le=99, strict=True)
    away: int = Field(ge=0, le=99, strict=True)


@app.post("/api/scenario/{match_id}")
def simulate(match_id: int, score: Score):
    matches = snapshot()
    match = next((m for m in matches if m["id"] == match_id), None)
    if not match:
        raise HTTPException(404, "Unknown fixture")
    if match["status"] not in ("TIMED", "SCHEDULED"):
        raise HTTPException(409, "Choose an upcoming fixture")
    match.update(a=score.home, b=score.away)
    return standings(matches)  # Never write a hypothetical result to disk.


if (ROOT / "dist").exists():
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True))

if __name__ == "__main__":
    # Optional local import. The browser never sees the provider credential.
    token = os.environ.get("FOOTBALL_DATA_TOKEN")
    if not token:
        raise SystemExit("Set FOOTBALL_DATA_TOKEN first.")
    response = httpx.get("https://api.football-data.org/v4/competitions/PL/matches",
                         headers={"X-Auth-Token": token}, timeout=20)
    response.raise_for_status()
    rows = normalize(response.json()["matches"])
    standings(rows)
    snapshot()
    with closing(sqlite3.connect(DB)) as db:
        db.execute("UPDATE season SET data=? WHERE id=1", (json.dumps(rows),))
        db.commit()
    print(f"Imported {len(rows)} matches. Reload the dashboard.")
