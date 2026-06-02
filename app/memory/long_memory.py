"""
long_memory.py - Long-term memory (English, SQLite example)

Class LongMemory:
- __init__(path='long_memory.db')
- add(text: str)
- query(q: str) -> List[Tuple]

Notes:
- Uses SQLite for simplicity. For scale consider Redis or specialized vector DB with metadata.
"""
import sqlite3
from typing import List, Tuple

class LongMemory:
    """SQLite-backed long-term text memory."""

    def __init__(self, path='long_memory.db'):
        # Create the table on startup so add/query can run immediately.
        self.conn = sqlite3.connect(path)
        cur = self.conn.cursor()
        cur.execute('CREATE TABLE IF NOT EXISTS memories(id INTEGER PRIMARY KEY, text TEXT)')
        self.conn.commit()

    def add(self, text: str):
        """Insert a text record into long-term memory."""
        self.conn.execute('INSERT INTO memories(text) VALUES(?)', (text,))
        self.conn.commit()

    def query(self, q: str) -> List[Tuple]:
        """Return list of (id, text) matching q via LIKE."""
        cur = self.conn.cursor()
        cur.execute('SELECT id, text FROM memories WHERE text LIKE ? LIMIT 20', (f'%{q}%',))
        return cur.fetchall()
