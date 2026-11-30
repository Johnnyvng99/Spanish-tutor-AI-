"""Terminal version of the tutor (replaces the original tutor.py prototype).
Handy for quick prompt testing without the web UI.

    python cli.py
    python cli.py --scenario introductions --mode direct --no-english
"""

import argparse

from tutor.llm import MissingApiKeyError
from tutor.prompts import CORRECTION_MODES, PROMPT_VERSIONS
from tutor.scenarios import DEFAULT_SCENARIO_ID, SCENARIOS
from tutor.session import TutorSession


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with the Spanish tutor in the terminal.")
    parser.add_argument("--scenario", choices=list(SCENARIOS), default=DEFAULT_SCENARIO_ID)
    parser.add_argument("--mode", choices=CORRECTION_MODES, default="guided")
    parser.add_argument("--no-english", action="store_true", help="Hide English translations")
    parser.add_argument("--prompt-version", choices=list(PROMPT_VERSIONS), default="v1")
    parser.add_argument("--show-prompt", action="store_true", help="Print the system prompt first")
    args = parser.parse_args()

    session = TutorSession(
        scenario_id=args.scenario,
        mode=args.mode,
        show_english=not args.no_english,
        prompt_version=args.prompt_version,
        time_limit_seconds=None,  # no time limit in the terminal
    )
    if args.show_prompt:
        print(session.system_prompt, "\n" + "-" * 60)

    name = session.persona.name
    print(f"Scenario: {session.scenario.title} | mode: {session.mode} | prompt {session.prompt_version}")
    print("Type 'q' to quit.\n")
    print(f"{name}: {session.messages[0].text}\n")

    while True:
        text = input("Tú: ").strip()
        if text.lower() == "q":
            break
        if not text:
            continue
        try:
            print(f"{name} está escribiendo...")
            reply = session.send_text(text)
            print(f"{name}: {reply.text}\n")
        except MissingApiKeyError as e:
            print(e)
            return
        except Exception as e:  # bad key, wrong model name, timeout, rate limit
            print(f"[Error] {e}\n")

    if len(session.messages) > 1:
        print(f"Conversation saved to {session.save()}")
    print("¡Adiós!")


if __name__ == "__main__":
    main()
