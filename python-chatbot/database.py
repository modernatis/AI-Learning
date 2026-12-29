import sqlite3
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

DATABASE_PATH = Path(__file__).parent / "chatbot.db"

@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def initialise_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
        """)

def create_conversation(title):
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO conversations (title, created_at, updated_at)
            VALUES (?, ?, ?)
        """, (title, timestamp, timestamp))

        return cursor.lastrowid
    
def save_message(conversation_id, role, content):
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT INTO messages (
                conversation_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (conversation_id, role, content, timestamp))

        connection.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, (timestamp, conversation_id))

        return cursor.lastrowid

def get_messages(conversation_id):
    with get_connection() as connection:
        cursor = connection.execute("""
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (conversation_id,))

        messages = cursor.fetchall()

        return [
            {
                "role": message[0],
                "content": message[1]
            }
            for message in messages
        ]
def get_conversations():
    with get_connection() as connection:
        cursor = connection.execute("""
            SELECT id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
        """)

        conversations = cursor.fetchall()

        return [
            {
                "id": conversation[0],
                "title": conversation[1],
                "created_at": conversation[2],
                "updated_at": conversation[3]
            }
            for conversation in conversations
        ]

def delete_conversation(conversation_id):
    with get_connection() as connection:
        cursor = connection.execute("""
            DELETE FROM conversations
            WHERE id = ?
        """, (conversation_id,))

        return cursor.rowcount > 0

def update_conversation_title(conversation_id, title):
    with get_connection() as connection:
        cursor = connection.execute("""
            UPDATE conversations
            SET title = ?
            WHERE id = ?
        """, (title, conversation_id))

        return cursor.rowcount > 0


def get_conversation(conversation_id):
    with get_connection() as connection:
        cursor = connection.execute("""
            SELECT id, title, created_at, updated_at
            FROM conversations
            WHERE id = ?
        """, (conversation_id,))

        conversation = cursor.fetchone()

        if conversation is None:
            return None

        return {
            "id": conversation[0],
            "title": conversation[1],
            "created_at": conversation[2],
            "updated_at": conversation[3]
        }
