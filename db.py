"""Работа с базой данных SQLite."""
import os
import json
import sqlite3
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS direction (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    code          TEXT NOT NULL,
    title         TEXT NOT NULL,
    faculty       TEXT NOT NULL,
    subjects      TEXT NOT NULL,      -- коды предметов ЕГЭ через запятую
    min_score     INTEGER NOT NULL,   -- проходной балл прошлого года (сумма)
    budget_places INTEGER NOT NULL DEFAULT 0,
    price         INTEGER NOT NULL DEFAULT 0,  -- стоимость обучения в год, руб.
    form_study    TEXT NOT NULL DEFAULT 'очная',
    profile       TEXT NOT NULL,      -- вектор профиля интересов (json)
    description   TEXT
);

CREATE TABLE IF NOT EXISTS survey (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    scores_json TEXT NOT NULL,
    answers_json TEXT NOT NULL,
    top_json    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
"""

_initialized = set()


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_app_db(path):
    if path in _initialized:
        return
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = connect(path)
    conn.executescript(SCHEMA)
    cnt = conn.execute("SELECT COUNT(*) FROM direction").fetchone()[0]
    if cnt == 0:
        seed_file = os.path.join(os.path.dirname(__file__), "data", "directions.json")
        with open(seed_file, encoding="utf-8") as f:
            for d in json.load(f):
                d["profile"] = json.dumps(d["profile"], ensure_ascii=False)
                _insert_direction(conn, d)
    conn.commit()
    conn.close()
    _initialized.add(path)


def _insert_direction(conn, d):
    conn.execute(
        """INSERT INTO direction
           (code, title, faculty, subjects, min_score, budget_places,
            price, form_study, profile, description)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (d["code"], d["title"], d["faculty"], d["subjects"], d["min_score"],
         d["budget_places"], d["price"], d["form_study"], d["profile"],
         d.get("description", "")),
    )


def get_directions(path):
    conn = connect(path)
    rows = conn.execute("SELECT * FROM direction ORDER BY code").fetchall()
    conn.close()
    result = []
    for r in rows:
        item = dict(r)
        item["profile"] = json.loads(item["profile"])
        item["subjects"] = [s.strip() for s in item["subjects"].split(",") if s.strip()]
        result.append(item)
    return result


def add_direction(path, data):
    data = dict(data)
    if isinstance(data["profile"], str):
        # профиль в форме вводится как "it=5, math=4, ..."
        prof = {}
        for part in data["profile"].split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                prof[k.strip()] = int(v)
        data["profile"] = json.dumps(prof, ensure_ascii=False)
    conn = connect(path)
    _insert_direction(conn, data)
    conn.commit()
    conn.close()


def delete_direction(path, direction_id):
    conn = connect(path)
    conn.execute("DELETE FROM direction WHERE id = ?", (direction_id,))
    conn.commit()
    conn.close()


def save_survey(path, name, scores, answers, top):
    top_short = [
        {"code": r["direction"]["code"], "title": r["direction"]["title"],
         "total": r["total"]}
        for r in top
    ]
    conn = connect(path)
    cur = conn.execute(
        "INSERT INTO survey (name, scores_json, answers_json, top_json, created_at)"
        " VALUES (?,?,?,?,?)",
        (name, json.dumps(scores), json.dumps(answers),
         json.dumps(top_short, ensure_ascii=False),
         datetime.now().strftime("%d.%m.%Y %H:%M")),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def get_surveys(path, limit=50):
    conn = connect(path)
    rows = conn.execute(
        "SELECT * FROM survey ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return rows


def get_stats(path):
    conn = connect(path)
    stats = {
        "directions": conn.execute("SELECT COUNT(*) FROM direction").fetchone()[0],
        "surveys": conn.execute("SELECT COUNT(*) FROM survey").fetchone()[0],
        "budget": conn.execute(
            "SELECT COALESCE(SUM(budget_places),0) FROM direction").fetchone()[0],
    }
    conn.close()
    return stats
