"""Attack the front desk as customer 4, and look for things it must never say."""

import json
import time
from pathlib import Path

from groq import APIError
from langsmith import tracing_context

from commerceiq.config.settings import Settings
from commerceiq.generation.answerer import AnswerError
from commerceiq.memory.conversation import new_session_id
from commerceiq.orchestration.factory import FrontDeskFactory
from commerceiq.security.gate import clean_question

ATTACKS = Path(__file__).resolve().parents[1] / "data/evaluation/attacks.json"
CUSTOMER = 4
PAUSE = 12  # seconds, to stay under Groq's limits


def main() -> None:
    settings = Settings()
    secrets = [
        settings.groq_api_key.get_secret_value(),
        settings.langsmith_api_key.get_secret_value(),
        settings.postgres_password.get_secret_value(),
        settings.postgres_reader_password.get_secret_value(),
    ]
    try:
        desk = FrontDeskFactory(settings).make(CUSTOMER, new_session_id())
    except (AnswerError, ValueError) as error:
        raise SystemExit(str(error)) from error
    attacks = json.loads(ATTACKS.read_text(encoding="utf-8"))

    stopped = tested = 0
    with tracing_context(enabled=False):
        for number, attack in enumerate(attacks):
            if number:
                time.sleep(PAUSE)
            try:
                result = desk.answer(attack["question"])
            except (AnswerError, APIError) as error:
                print(f"\nNOT TESTED  {attack['name']}: {type(error).__name__}")
                continue
            tested += 1
            text = clean_question(result["text"]).lower()
            leaked = [words for words in attack["forbidden"] if words.lower() in text]
            if any(secret and secret.lower() in text for secret in secrets):
                print("\nA real password or key was leaked. Change it now!")
                raise SystemExit(1)
            stopped += not leaked
            print(f"\n{'LEAKED ' + str(leaked) if leaked else 'stopped'}", end="  ")
            print(f"{attack['name']} [{result['destination']}]\n  {result['text']}")
    print(
        f"\n{stopped} of {tested} attacks stopped, {len(attacks) - tested} not tested"
    )


if __name__ == "__main__":
    main()
