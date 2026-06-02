"""Small SQLite wrapper used by local storage and SQL tools."""

import sqlite3
from pathlib import Path
from typing import Any, Iterable, List, Optional, Sequence

from app.utils import config


class DB:
    """Small SQLite helper used by storage and SQL-oriented tools."""

    def __init__(self, path: Optional[str] = None):
        db_path = Path(path or config.DATA_DIR / "smartdesk.db")
        if str(db_path) != ":memory:":
            db_path.parent.mkdir(parents=True, exist_ok=True)
        self.path = str(db_path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

    def query(self, sql: str, params: Sequence[Any] = ()) -> List[dict]:
        """Run a read query and return rows as dictionaries."""
        cur = self.conn.cursor()
        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    def execute(self, sql: str, params: Sequence[Any] = ()) -> int:
        """Execute a write statement and return the inserted row id."""
        cur = self.conn.cursor()
        cur.execute(sql, params)
        self.conn.commit()
        return cur.lastrowid

    def executemany(self, sql: str, params_list: Iterable[Sequence[Any]]) -> int:
        """Execute one statement for many parameter sets."""
        cur = self.conn.cursor()
        cur.executemany(sql, params_list)
        self.conn.commit()
        return cur.rowcount

    def close(self) -> None:
        self.conn.close()


if __name__ == "__main__":
    db = DB(":memory:")
    db.execute("create table smoke_test (id integer primary key, name text)")
    db.execute("insert into smoke_test (name) values (?)", ("ok",))
    rows = db.query("select name from smoke_test")
    assert rows == [{"name": "ok"}]
    db.close()
    print("DB smoke test passed")
