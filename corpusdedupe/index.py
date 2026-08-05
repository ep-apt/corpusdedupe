"""SQLite backed storage for paragraph fingerprints.

Each paragraph is recorded with its source and ordinal; the individual shingle
hashes live in a separate table so candidate lookups stay cheap even when the
corpus grows well past a few thousand blocks.
"""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS paragraphs (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    ordinal INTEGER NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS members (
    paragraph_id INTEGER NOT NULL,
    shingle TEXT NOT NULL,
    PRIMARY KEY (paragraph_id, shingle)
);
CREATE INDEX IF NOT EXISTS members_shingle ON members (shingle);
"""


class ParagraphStore:
    """Small wrapper around an in-memory or on-disk paragraph index."""

    def __init__(self, path=':memory:'):
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    def add(self, source, ordinal, text, hashes):
        """Insert one paragraph and its shingle hashes, returning the new id."""
        cursor = self.conn.execute(
            'INSERT INTO paragraphs (source, ordinal, text) VALUES (?, ?, ?)',
            (source, ordinal, text),
        )
        paragraph_id = cursor.lastrowid
        self.conn.executemany(
            'INSERT OR IGNORE INTO members (paragraph_id, shingle) VALUES (?, ?)',
            [(paragraph_id, value) for value in sorted(hashes)],
        )
        return paragraph_id

    def candidates(self, hashes):
        """Return (paragraph_id, shared_hashes) pairs for any overlap."""
        if not hashes:
            return []
        placeholders = ','.join('?' for _ in hashes)
        query = (
            'SELECT paragraph_id, shingle FROM members '
            f'WHERE shingle IN ({placeholders})'
        )
        rows = self.conn.execute(query, tuple(sorted(hashes))).fetchall()
        grouped = {}
        for paragraph_id, shingle in rows:
            grouped.setdefault(paragraph_id, set()).add(shingle)
        return sorted(grouped.items())

    def count(self):
        """Number of paragraphs currently indexed."""
        row = self.conn.execute('SELECT COUNT(*) FROM paragraphs').fetchone()
        return row[0]

    def close(self):
        self.conn.close()
