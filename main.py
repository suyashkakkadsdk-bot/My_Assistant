from brain import chat
import voice
import memory


def _say(reply):
    print(f"Jarvis: {reply}\n")
    voice.speak(reply)


def _print_startup_stats():
    facts = memory.get_all_facts()
    pending = [n for n in memory.list_notes() if not n["done"]]
    print(f"Jarvis loaded: {len(facts)} saved fact(s), {len(pending)} pending note(s).")


def _handle_special(user_text):
    """Returns (handled, reply_or_None). If handled, reply may be None (no speak)."""
    cmd = user_text.strip().lower()
    if cmd == "/memory":
        facts = memory.get_all_facts()
        notes = memory.list_notes(include_done=False)
        lines = []
        if facts:
            lines.append("Saved facts:")
            for f in facts:
                lines.append(f"  - {f['key']}: {f['value']}")
        else:
            lines.append("Saved facts: (none)")
        if notes:
            lines.append("Pending notes:")
            for n in notes:
                lines.append(f"  [{n['id']}] {n['content']}")
        else:
            lines.append("Pending notes: (none)")
        print("\n".join(lines) + "\n")
        return True, None
    if cmd == "/clear":
        memory.clear_chat_history()
        print("Recent chat history clear kar diya. Facts aur notes intact rahe honge.\n")
        return True, None
    return False, None


def _text_mode():
    _print_startup_stats()
    print("Jarvis: Namaste! Main Jarvis hoon. Kaise madad kar sakta hoon? (Type 'exit' to quit)\n"
          "Commands: /memory (dekho facts aur notes), /clear (chat history clear karo)\n")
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
        handled, reply = _handle_special(user_text)
        if handled:
            continue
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
