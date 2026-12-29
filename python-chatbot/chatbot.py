import requests

from config import OLLAMA_URL, OLLAMA_MODEL

import database as db

import sqlite3

class Chatbot:
    def __init__(self, conversation_id=None):
        self.ollama_url = OLLAMA_URL
        self.model = OLLAMA_MODEL
        if conversation_id is None:
            self.conversation_id = db.create_conversation(
                "New conversation"
            )
        else:
            self.conversation_id = conversation_id
            if not db.get_conversation(self.conversation_id):
                raise ValueError(f"Conversation {conversation_id} does not exist.")
        
        self.conversation_history = db.get_messages(
            self.conversation_id
        )

        if not self.ollama_url:
            raise ValueError("OLLAMA_URL is missing from .env")

        if not self.model:
            raise ValueError("OLLAMA_MODEL is missing from .env")
    
    def ask_ai(self, question):
        try:
            db.save_message(self.conversation_id, "user", question)

        except sqlite3.Error as error:
            return f"Database error: {error}"
        self.conversation_history.append({
            "role": "user",
            "content": question
        })

        if len(self.conversation_history) == 1:
            title = question[:40]

            if len(question) > 40:
                title += "..."

            try:
                db.update_conversation_title(
                    self.conversation_id,
                    title
                )
            except sqlite3.Error:
                pass

        try: 
            payload = {
                "model": self.model,
                "messages": self.conversation_history,
                "stream": False
            }
            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            answer = result["message"]["content"]

            db.save_message(
                self.conversation_id,
                "assistant",
                answer
            )
            self.conversation_history.append({
                "role": "assistant",
                "content": answer
            })

            return answer
        
        except requests.exceptions.Timeout:
            return "Error: Ollama request timed out."

        except requests.exceptions.ConnectionError:
            return "Error: Could not connect to Ollama."

        except requests.exceptions.HTTPError as error:
            return f"HTTP error: {error}"

        except (ValueError, KeyError) as error:
            return f"Invalid response from Ollama: {error}"
        
        except requests.exceptions.RequestException as error:
            return f"Request error: {error}"
       
        except sqlite3.Error as error:
            return f"Database error: {error}"

