import argparse
from pathlib import Path

from .graph import run_agent
from .memory import ConversationMemory


def main() -> None:
    parser = argparse.ArgumentParser(description="Natural-language SQL data agent")
    parser.add_argument("question", nargs="*", help="Business question about the retail data")
    parser.add_argument("--once", action="store_true", help="Answer one question and exit")
    args = parser.parse_args()
    memory = ConversationMemory(storage_path=Path(".conversation_memory.json"))
    if args.question:
        questions = [" ".join(args.question)]
    else:
        print("Retail SQL Data Analyst. Type 'exit' to quit or 'clear' to reset memory.")
        questions = iter(lambda: input("\nQuestion> "), "exit")
    for question in questions:
        if not question.strip():
            continue
        if question.strip().lower() == "clear":
            memory.clear()
            print("Conversation memory cleared.")
            continue
        result = run_agent(question, memory)
        print(f"SQL: {result.get('sql', '')}")
        print(f"Answer: {result.get('answer', result.get('error', 'No answer'))}")
        if args.once:
            break


if __name__ == "__main__":
    main()
