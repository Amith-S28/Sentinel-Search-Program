import aiosqlite
import os
from config import settings

DB_PATH = str(settings.DATA_DIR / "metadata.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS folders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT UNIQUE NOT NULL,
    recursive INTEGER DEFAULT 1,
    last_scan_time TEXT,
    file_count INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT UNIQUE NOT NULL,
    file_name TEXT NOT NULL,
    folder_id INTEGER,
    modality TEXT NOT NULL CHECK(modality IN ('text', 'image', 'audio')),
    file_hash TEXT,
    file_size INTEGER,
    index_status TEXT DEFAULT 'pending' CHECK(index_status IN ('pending', 'processing', 'indexed', 'error')),
    chunk_count INTEGER DEFAULT 0,
    transcript TEXT,
    error_message TEXT,
    indexed_at TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query_text TEXT,
    query_image_path TEXT,
    query_audio_path TEXT,
    result_count INTEGER DEFAULT 0,
    answer TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_documents_folder ON documents(folder_id);
CREATE INDEX IF NOT EXISTS idx_documents_modality ON documents(modality);
CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(index_status);
CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(file_hash);
"""


async def get_db() -> aiosqlite.Connection:
    """Get a database connection."""
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    """Initialize the database schema."""
    db = await get_db()
    try:
        await db.executescript(SCHEMA)
        await db.commit()
    finally:
        await db.close()


async def execute_query(query: str, params: tuple = ()):
    """Execute a query and return all results."""
    db = await get_db()
    try:
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
        await db.commit()
        return [dict(row) for row in rows]
    finally:
        await db.close()


async def execute_insert(query: str, params: tuple = ()):
    """Execute an insert and return the last row id."""
    db = await get_db()
    try:
        cursor = await db.execute(query, params)
        await db.commit()
        return cursor.lastrowid
    finally:
        await db.close()


async def execute_update(query: str, params: tuple = ()):
    """Execute an update and return rows affected."""
    db = await get_db()
    try:
        cursor = await db.execute(query, params)
        await db.commit()
        return cursor.rowcount
    finally:
        await db.close()
