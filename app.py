
from chatbot import Chatbot


def main():
    chatbot = Chatbot()

    print("NovaTech Customer Support")
    print("Type 'exit' to end the conversation.\n")

    while True:
        user_input = input("You: ")

        if user_input.lower().strip() == "exit":
            break

        answer = chatbot.ask(user_input)

        print(f"\nBot: {answer}\n")


if __name__ == "__main__":
    main()
