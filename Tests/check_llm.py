from semantic_cache import llm as llm_mod
import time

NOT_CHAT = ("whisper", "tts", "guard", "embed", "orpheus")


def main():
    try:
        ids = sorted(llm_mod.available_models())
    except llm_mod.LLMError as e:
        print("ERROR:", e)
        return

    print("Models your key can use (chat-like, speech models hidden):")
    for name in ids:
        if not any(word in name.lower() for word in NOT_CHAT):
            print("  ", name)
    print()

    try:
        t = time.perf_counter()
        print("Using model:", llm_mod.current_model())
        print("Reply:", llm_mod.llm("In one sentence, what is a stock dividend?"))
        print("seconds:", round(time.perf_counter() - t, 2))
    except llm_mod.LLMError as e:
        print("NOT READY:", e)


if __name__ == "__main__":
    main()