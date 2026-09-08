import json

from app.services import ai_service


TEST_SYSTEM_INSTRUCTION = """
You are a simple test assistant.

Return exactly this text:

FALLBACK_TEST_SUCCESS
"""


EXPECTED_RESPONSE = "FALLBACK_TEST_SUCCESS"


def main() -> None:

    # -----------------------------------------------------
    # Save original configuration
    # -----------------------------------------------------

    original_models = ai_service.GEMINI_MODELS.copy()

    try:

        # -------------------------------------------------
        # Force the first model to fail
        # -------------------------------------------------

        ai_service.GEMINI_MODELS = [
            "invalid-model-for-fallback-test",
            *original_models,
        ]

        print("\n" + "=" * 60)
        print("TESTING AI FALLBACK MECHANISM")
        print("=" * 60)

        print("\nConfigured model order:")

        for index, model in enumerate(
            ai_service.GEMINI_MODELS,
            start=1,
        ):
            print(f"{index}. {model}")

        print("\nStarting generation...\n")

        # -------------------------------------------------
        # Call shared AI service
        # -------------------------------------------------

        response = ai_service.generate_content(
            prompt="Return the required test response.",
            system_instruction=TEST_SYSTEM_INSTRUCTION,
        )

        # -------------------------------------------------
        # Safely extract response text
        # -------------------------------------------------

        response_text = response.text or ""
        response_text = response_text.strip()

        # -------------------------------------------------
        # Display response
        # -------------------------------------------------

        print("\n" + "=" * 60)
        print("FALLBACK RESULT")
        print("=" * 60)

        print("\nFINAL RESPONSE:")
        print(response_text)

        # -------------------------------------------------
        # Validate response
        # -------------------------------------------------

        # The expected response is plain text, not JSON.
        #
        # However, if the model returns a JSON string such as:
        #
        #     "FALLBACK_TEST_SUCCESS"
        #
        # we also accept that form.

        normalized_response = response_text

        try:
            parsed_response = json.loads(response_text)

            if isinstance(parsed_response, str):
                normalized_response = parsed_response.strip()

        except json.JSONDecodeError:
            # Normal case:
            # Gemini returned plain text.
            pass

        # -------------------------------------------------
        # Final validation
        # -------------------------------------------------

        if normalized_response == EXPECTED_RESPONSE:

            print(
                "\nSTATUS: FALLBACK TEST PASSED"
            )

        elif not response_text:

            print(
                "\nSTATUS: FALLBACK TEST FAILED"
            )

            print(
                "REASON: AI service returned an empty response."
            )

        else:

            print(
                "\nSTATUS: RESPONSE RECEIVED, "
                "BUT CONTENT WAS UNEXPECTED"
            )

            print(
                f"EXPECTED: {EXPECTED_RESPONSE}"
            )

            print(
                f"RECEIVED: {response_text}"
            )

    except Exception as exc:

        print("\n" + "=" * 60)
        print("FALLBACK TEST FAILED")
        print("=" * 60)

        print(
            f"\nERROR TYPE: {type(exc).__name__}"
        )

        print(
            f"ERROR: {exc}"
        )

    finally:

        # -------------------------------------------------
        # Restore original configuration
        # -------------------------------------------------

        ai_service.GEMINI_MODELS = original_models


if __name__ == "__main__":
    main()
