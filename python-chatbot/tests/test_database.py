import sqlite3
import pytest
import database


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"
    monkeypatch.setattr(database, "DATABASE_PATH", database_path)

    database.initialise_database()

    return database_path


def test_database_initialisation(test_db):
    with database.get_connection() as connection:
        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

    table_names = [table[0] for table in tables]

    assert "conversations" in table_names
    assert "messages" in table_names


def test_create_conversation(test_db):
    conversation_id = database.create_conversation("Test conversation")

    assert isinstance(conversation_id, int)
    assert conversation_id > 0

    conversations = database.get_conversations()

    assert len(conversations) == 1
    assert conversations[0]["id"] == conversation_id
    assert conversations[0]["title"] == "Test conversation"


def test_save_message(test_db):
    conversation_id = database.create_conversation("Test")

    message_id = database.save_message(
        conversation_id,
        "user",
        "Hello!"
    )

    assert isinstance(message_id, int)
    assert message_id > 0

    messages = database.get_messages(conversation_id)

    assert messages == [
        {"role": "user", "content": "Hello!"}
    ]


def test_get_messages(test_db):
    conversation_id = database.create_conversation("Test")

    database.save_message(conversation_id, "user", "Hello!")
    database.save_message(conversation_id, "assistant", "Hi!")
    database.save_message(conversation_id, "user", "How are you?")

    messages = database.get_messages(conversation_id)

    assert messages == [
        {"role": "user", "content": "Hello!"},
        {"role": "assistant", "content": "Hi!"},
        {"role": "user", "content": "How are you?"}
    ]


def test_get_messages_for_different_conversations(test_db):
    conversation_1 = database.create_conversation("Conversation 1")
    conversation_2 = database.create_conversation("Conversation 2")

    database.save_message(conversation_1, "user", "Message 1")
    database.save_message(conversation_2, "user", "Message 2")

    assert database.get_messages(conversation_1) == [
        {"role": "user", "content": "Message 1"}
    ]

    assert database.get_messages(conversation_2) == [
        {"role": "user", "content": "Message 2"}
    ]


def test_get_conversations_order(test_db):
    conversation_1 = database.create_conversation("First")
    conversation_2 = database.create_conversation("Second")

    with database.get_connection() as connection:
        connection.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, ("2026-01-01T10:00:00+00:00", conversation_1))

        connection.execute("""
            UPDATE conversations
            SET updated_at = ?
            WHERE id = ?
        """, ("2026-01-02T10:00:00+00:00", conversation_2))

    conversations = database.get_conversations()

    assert conversations[0]["id"] == conversation_2
    assert conversations[1]["id"] == conversation_1


def test_update_conversation_title(test_db):
    conversation_id = database.create_conversation("Old title")

    result = database.update_conversation_title(
        conversation_id,
        "New title"
    )

    assert result is True

    conversations = database.get_conversations()

    assert conversations[0]["title"] == "New title"


def test_update_nonexistent_conversation(test_db):
    result = database.update_conversation_title(999, "New title")

    assert result is False


def test_delete_conversation(test_db):
    conversation_id = database.create_conversation("Test")

    result = database.delete_conversation(conversation_id)

    assert result is True
    assert database.get_conversations() == []


def test_delete_nonexistent_conversation(test_db):
    result = database.delete_conversation(999)

    assert result is False


def test_delete_conversation_cascades_to_messages(test_db):
    conversation_id = database.create_conversation("Test")

    database.save_message(conversation_id, "user", "Hello!")
    database.save_message(conversation_id, "assistant", "Hi!")

    database.delete_conversation(conversation_id)

    assert database.get_messages(conversation_id) == []


def test_message_with_invalid_conversation_id(test_db):
    with pytest.raises(sqlite3.IntegrityError):
        database.save_message(999, "user", "Hello!")


def test_get_conversation(test_db):
    conversation_id = database.create_conversation("Test")

    conversation = database.get_conversation(conversation_id)

    assert conversation is not None
    assert conversation["id"] == conversation_id
    assert conversation["title"] == "Test"


def test_get_nonexistent_conversation(test_db):
    assert database.get_conversation(999) is None
