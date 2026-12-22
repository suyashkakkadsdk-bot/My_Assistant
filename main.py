from brain import chat
import voice


def _say(reply):
    print(f"Jarvis: {reply}\n")
    voice.speak(reply)


def _text_mode():
    print("Jarvis: Namaste! Main Jarvis hoon. Kaise madad kar sakta hoon? (Type 'exit' to quit)\n")
    while True:
        try:
            user_text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nJarvis: Alvida!")
            break
        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit", "bye", "alvida"}:
            _say("Alvida! Phir milenge.")
            break
        reply = chat(user_text)
        _say(reply)


def _voice_mode():
    print(
        "Jarvis: Namaste! Main Jarvis hoon. Voice mode on hai. "
        "Har command ke liye Enter dabaayein aur boliye. ('exit' kahein ya Ctrl+C dabaayein alvida kehne ke liye)\n"
    )
    while True:
        try:
            input("You (press Enter to speak): ")
        except (EOFError, KeyboardInterrupt):
            print("\nJarvis: Alvida!")
            break
        user_text = voice.listen()
        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit", "bye", "alvida"}:
            _say("Alvida! Phir milenge.")
            break
        reply = chat(user_text)
        _say(reply)


def main():
    print("Jarvis: Namaste! Main Jarvis hoon.")
    print("1. Text mode (type to chat)")
    print("2. Voice mode (speak to chat)")
    choice = input("Chunein (1/2): ").strip()
    if choice == "2":
        _voice_mode()
    else:
        _text_mode()


if __name__ == "__main__":
    main()
