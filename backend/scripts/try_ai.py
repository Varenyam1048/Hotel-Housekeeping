import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import get_settings  # noqa: E402
from app.guest_request_ai import GeminiGuestRequestInterpreter, InterpreterFailure  # noqa: E402

SAMPLE_MESSAGES = [
    "Can I have extra towels, and please skip cleaning today?",
    "The AC is making a loud noise. Could someone fix it?",
    "I am allergic to feathers.",
    "Please bring two bottles of water at 8 PM.",
    "Can you sort it out?",
    "The minibar charge on my bill is wrong.",
    "There is smoke coming from the hallway!",
    "Please send towels to room 305.",
]


def main() -> None:
    settings = get_settings()
    interpreter = GeminiGuestRequestInterpreter(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_seconds=settings.gemini_timeout_seconds,
    )

    for message in SAMPLE_MESSAGES:
        print(f"\nGuest: {message}")
        try:
            result = interpreter.interpret(message)
            print(result.model_dump_json(indent=2))
        except InterpreterFailure as failure:
            print(f"Could not parse: {failure.category} - {failure.review_reason}")


if __name__ == "__main__":
    main()
