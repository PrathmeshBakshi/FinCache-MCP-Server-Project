import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq, GroqError

# Read .env from the project root, wherever Python was started from
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DEFAULT_MODEL = "openai/gpt-oss-20b"


class LLMError(Exception):
    """The LLM could not be reached or gave no answer."""


def _client() -> Groq:
    if not os.getenv("GROQ_API_KEY"):
        raise LLMError("GROQ_API_KEY is missing. Add it to the .env file.")
    return Groq(timeout=30)


def current_model() -> str:
    return os.getenv("GROQ_MODEL", DEFAULT_MODEL)


def available_models() -> list[str]:
    try:
        return [m.id for m in _client().models.list().data]
    except GroqError as e:
        raise LLMError(f"Could not list models: {e}") from e


def llm(query: str) -> str:
    try:
        response = _client().chat.completions.create(
            model=current_model(),
            messages=[
                {"role": "system",
                 "content": "You answer finance questions briefly and accurately."},
                {"role": "user", "content": query},
            ],
            max_completion_tokens=1024,
        )
    except GroqError as e:
        raise LLMError(f"Groq request failed: {e}") from e

    answer = response.choices[0].message.content
    if not answer:
        raise LLMError("The model returned an empty answer.")
    return answer.strip()
