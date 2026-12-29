import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, Field

from chain import GENESIS_HASH, compute_hash

DB_PATH = Path(__file__).parent / "audit.db"


def connect():
    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(connect()) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                hash TEXT NOT NULL
            )"""
        )


init_db()

app = FastAPI()


class LogIn(BaseModel):
    actor: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=1, max_length=200)


@app.post("/log")
def add_log(item: LogIn):
    with closing(connect()) as conn:
        # Lock first, so two requests cannot use the same previous hash
        conn.execute("BEGIN IMMEDIATE")
        last = conn.execute("SELECT hash FROM entries ORDER BY id DESC LIMIT 1").fetchone()
        prev_hash = last["hash"] if last else GENESIS_HASH
        timestamp = datetime.now(timezone.utc).isoformat()
        entry_hash = compute_hash(prev_hash, timestamp, item.actor, item.action)
        cur = conn.execute(
            "INSERT INTO entries (timestamp, actor, action, prev_hash, hash) VALUES (?, ?, ?, ?, ?)",
            (timestamp, item.actor, item.action, prev_hash, entry_hash),
        )
        conn.execute("COMMIT")
        return {"id": cur.lastrowid, "hash": entry_hash}


@app.get("/entries")
def get_entries():
    with closing(connect()) as conn:
        rows = conn.execute("SELECT * FROM entries ORDER BY id").fetchall()
        return [dict(r) for r in rows]