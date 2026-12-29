
from chatbot import Chatbot
from database import get_conversations, initialise_database
initialise_database()

print("================================")
print("Connected to Ollama on the HP.")

while True:
    conversations = get_conversations()

    print("\nPrevious conversations:")

    if conversations:
        for conversation in conversations:
            print(
                f"{conversation['id']}: "
                f"{conversation['title']}"
            )
    else:
        print("No previous conversations found.")

    print("\nOptions:")
    print("N - Start a new conversation")
    print("Q - Quit")

    choice = input(
        "\nSelect a conversation ID or an option: "
    ).strip()

    if choice.lower() == "q":
        print("Goodbye!")
        break

    elif choice.lower() == "n":
        chatbot = Chatbot()

    elif choice.isdigit():
        conversation_id = int(choice)

        if any(c["id"] == conversation_id for c in conversations):
            chatbot = Chatbot(conversation_id)
        else:
            print("Invalid conversation ID.")
            continue

    else:
        print("Invalid selection.")
        continue

    print(f"\nConversation: {chatbot.conversation_id}")
    print("Type 'exit' to return to the menu.\n")

    while True:
        question = input("You: ")
        if not question.strip():
            continue

        if question.lower() == "exit":
            print("\nReturning to conversations...")
            break

        answer = chatbot.ask_ai(question)

        print("\nAI:", answer)
        print()

