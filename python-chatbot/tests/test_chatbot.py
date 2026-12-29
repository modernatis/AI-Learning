from chatbot import Chatbot
from unittest.mock import patch, Mock
import requests 
import pytest
import database as db
import sqlite3
from copy import deepcopy

@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    monkeypatch.setattr(db, "DATABASE_PATH", database_path)

    db.initialise_database()

def test_chatbot_initialization():
    chatbot=Chatbot()
    assert chatbot.model == "llama3.2:3b"

@patch("chatbot.requests.post")
def test_ask_ai(mock_post):
    mock_response = Mock()

    mock_response.json.return_value = {
        "message": {
            "content": "Hello! I am your local AI."
        }
    }

    mock_post.return_value = mock_response

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Hello! I am your local AI."
    assert len(chatbot.conversation_history) == 2

@patch("chatbot.requests.post")
def test_connection_error(mock_post):
    mock_post.side_effect = requests.exceptions.ConnectionError

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Error: Could not connect to Ollama."
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]

@patch("chatbot.requests.post")
def test_http_error(mock_post):
    mock_response = Mock()

    mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError(
        "500 Server Error"
    )

    mock_post.return_value = mock_response

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "HTTP error: 500 Server Error"
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]

@patch("chatbot.requests.post")
def test_timeout(mock_post):
    mock_post.side_effect = requests.exceptions.Timeout

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Error: Ollama request timed out."
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]

@patch("chatbot.requests.post")
def test_invalid_json(mock_post):
    mock_response = Mock()

    mock_response.json.side_effect = ValueError("Invalid JSON")
    mock_post.return_value = mock_response

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Invalid response from Ollama: Invalid JSON"
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]

@patch("chatbot.requests.post")
def test_missing_response_field(mock_post):
    mock_response = Mock()

    mock_response.json.return_value = {}
    mock_post.return_value = mock_response

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert "Invalid response from Ollama" in answer
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]

@patch("chatbot.requests.post")
def test_request_payload(mock_post):
    captured_payload = {}

    def fake_post(url, json, timeout):
        captured_payload["url"] = url
        captured_payload["timeout"] = timeout
        captured_payload["json"] = deepcopy(json)

        mock_response = Mock()
        mock_response.json.return_value = {
            "message": {
                "content": "Hello!"
            }
        }

        return mock_response

    mock_post.side_effect = fake_post

    chatbot = Chatbot()

    chatbot.ask_ai("Hello")

    assert captured_payload["url"] == chatbot.ollama_url
    assert captured_payload["timeout"] == 120

    payload = captured_payload["json"]

    assert payload["model"] == chatbot.model
    assert payload["stream"] is False
    assert payload["messages"] == [
        {"role": "user", "content": "Hello"}
    ]

@patch("chatbot.requests.post")
def test_conversation_history(mock_post):
    captured_payloads = []

    responses = [
        "My name is John.",
        "Nice to meet you, John!"
    ]

    def fake_post(url, json, timeout):
        captured_payloads.append(deepcopy(json))

        mock_response = Mock()
        mock_response.json.return_value = {
            "message": {
                "content": responses[len(captured_payloads) - 1]
            }
        }

        return mock_response

    mock_post.side_effect = fake_post

    chatbot = Chatbot()

    chatbot.ask_ai("My name is John.")
    chatbot.ask_ai("What is my name?")

    assert len(chatbot.conversation_history) == 4

    assert len(captured_payloads[0]["messages"]) == 1
    assert len(captured_payloads[1]["messages"]) == 3

    assert captured_payloads[1]["messages"][0]["content"] == "My name is John."
    assert captured_payloads[1]["messages"][1]["content"] == "My name is John."
    assert captured_payloads[1]["messages"][2]["content"] == "What is my name?"

@patch("chatbot.requests.post")
def test_request_error(mock_post):
    mock_post.side_effect = requests.exceptions.RequestException(
        "Unexpected request failure"
    )

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Request error: Unexpected request failure"
    assert chatbot.conversation_history == [
    {
        "role": "user",
        "content": "Hello"
    }
]


@patch("chatbot.requests.post")
def test_user_message_database_error(mock_post, monkeypatch):
    def fail_saving_message(*args, **kwargs):
        raise sqlite3.OperationalError("Database unavailable")

    monkeypatch.setattr(
        db,
        "save_message",
        fail_saving_message
    )

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Database error: Database unavailable"
    assert chatbot.conversation_history == []
    mock_post.assert_not_called()

@patch("chatbot.requests.post")
def test_assistant_message_database_error(mock_post, monkeypatch):
    mock_response = Mock()

    mock_response.json.return_value = {
        "message": {
            "content": "Hello!"
        }
    }

    mock_post.return_value = mock_response

    original_save_message = db.save_message

    def fail_assistant_save(conversation_id, role, content):
        if role == "assistant":
            raise sqlite3.OperationalError("Database unavailable")

        return original_save_message(conversation_id, role, content)

    monkeypatch.setattr(
        db,
        "save_message",
        fail_assistant_save
    )

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Database error: Database unavailable"
    assert chatbot.conversation_history == [
        {"role": "user", "content": "Hello"}
    ]

@patch("chatbot.requests.post")
def test_title_update_database_error(mock_post, monkeypatch):
    mock_response = Mock()

    mock_response.json.return_value = {
        "message": {
            "content": "Hello!"
        }
    }

    mock_post.return_value = mock_response

    def fail_title_update(*args, **kwargs):
        raise sqlite3.OperationalError("Database unavailable")

    monkeypatch.setattr(
        db,
        "update_conversation_title",
        fail_title_update
    )

    chatbot = Chatbot()

    answer = chatbot.ask_ai("Hello")

    assert answer == "Hello!"
    assert len(chatbot.conversation_history) == 2

def test_chatbot_invalid_conversation_id():
    with pytest.raises(
        ValueError,
        match="Conversation 999 does not exist"
    ):
        Chatbot(conversation_id=999)