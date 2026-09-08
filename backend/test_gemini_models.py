import os

from dotenv import load_dotenv
from google import genai


load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not configured.")


client = genai.Client(api_key=api_key)


# Put the model names we want to test here.
# Some may fail because the exact API model ID could differ.
MODELS_TO_TEST = [
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-2.5-pro",
    "gemma-4",
    "gemini-3.1-flash-lite",
]


def test_model(model_name: str) -> None:
    print("\n" + "=" * 60)
    print(f"Testing: {model_name}")
    print("=" * 60)

    try:
        response = client.models.generate_content(
            model=model_name,
            contents="Reply with exactly: MODEL_WORKING",
        )

        if response.text:
            print("STATUS: SUCCESS")
            print(f"RESPONSE: {response.text}")
        else:
            print("STATUS: FAILED")
            print("ERROR: Model returned an empty response.")

    except Exception as exc:
        print("STATUS: FAILED")
        print(f"ERROR TYPE: {type(exc).__name__}")
        print(f"ERROR: {exc}")


def main():
    for model in MODELS_TO_TEST:
        test_model(model)


if __name__ == "__main__":
    main()