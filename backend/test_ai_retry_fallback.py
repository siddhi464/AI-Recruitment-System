from types import SimpleNamespace

from google.genai.errors import APIError

from app.services import ai_service


EXPECTED_RESPONSE = "RETRY_FALLBACK_TEST_SUCCESS"


class FakeModels:

    def __init__(self):
        self.calls = []

    def generate_content(self, *, model, contents, config):

        self.calls.append(model)

        # -------------------------------------------------
        # First model:
        # Simulate HTTP 503 twice.
        # This should trigger one retry and then fallback.
        # -------------------------------------------------

        if model == "temporary-failure-model":

            failure_count = self.calls.count(
                "temporary-failure-model"
            )

            raise APIError(
                code=503,
                response_json={
                    "error": {
                        "code": 503,
                        "message": "Simulated service unavailable",
                        "status": "UNAVAILABLE",
                    }
                },
            )

        # -------------------------------------------------
        # Fallback model succeeds.
        # -------------------------------------------------

        return SimpleNamespace(
            text=EXPECTED_RESPONSE
        )


class FakeClient:

    def __init__(self):
        self.models = FakeModels()


def main() -> None:

    # -----------------------------------------------------
    # Save original configuration
    # -----------------------------------------------------

    original_models = ai_service.GEMINI_MODELS.copy()
    original_client = ai_service.client

    fake_client = FakeClient()

    try:

        # -------------------------------------------------
        # Configure controlled test models
        # -------------------------------------------------

        ai_service.GEMINI_MODELS = [
            "temporary-failure-model",
            "fallback-success-model",
        ]

        ai_service.client = fake_client

        print("\n" + "=" * 60)
        print("TESTING RETRY + FALLBACK MECHANISM")
        print("=" * 60)

        print("\nConfigured model order:")

        for index, model in enumerate(
            ai_service.GEMINI_MODELS,
            start=1,
        ):
            print(f"{index}. {model}")

        print("\nExpected behavior:")
        print("1. temporary-failure-model → 503")
        print("2. temporary-failure-model → 503")
        print("3. fallback-success-model → SUCCESS")

        print("\nStarting generation...\n")

        # -------------------------------------------------
        # Call shared AI service
        # -------------------------------------------------

        response = ai_service.generate_content(
            prompt="Return the required test response.",
            system_instruction="Return the required test response.",
            response_mime_type="text/plain",
        )

        # -------------------------------------------------
        # Extract response
        # -------------------------------------------------

        response_text = (
            response.text or ""
        ).strip()

        print("\n" + "=" * 60)
        print("RETRY + FALLBACK RESULT")
        print("=" * 60)

        print("\nFINAL RESPONSE:")
        print(response_text)

        # -------------------------------------------------
        # Display actual call sequence
        # -------------------------------------------------

        print("\nMODEL CALL SEQUENCE:")

        for index, model in enumerate(
            fake_client.models.calls,
            start=1,
        ):
            print(f"{index}. {model}")

        # -------------------------------------------------
        # Expected call sequence
        # -------------------------------------------------

        expected_calls = [
            "temporary-failure-model",
            "temporary-failure-model",
            "fallback-success-model",
        ]

        if fake_client.models.calls != expected_calls:

            print(
                "\nSTATUS: RETRY + FALLBACK TEST FAILED"
            )

            print(
                "\nEXPECTED CALL SEQUENCE:"
            )

            for index, model in enumerate(
                expected_calls,
                start=1,
            ):
                print(f"{index}. {model}")

            print(
                "\nRECEIVED CALL SEQUENCE:"
            )

            for index, model in enumerate(
                fake_client.models.calls,
                start=1,
            ):
                print(f"{index}. {model}")

            return

        # -------------------------------------------------
        # Validate final response
        # -------------------------------------------------

        if response_text != EXPECTED_RESPONSE:

            print(
                "\nSTATUS: RETRY + FALLBACK TEST FAILED"
            )

            print(
                f"\nEXPECTED RESPONSE: "
                f"{EXPECTED_RESPONSE}"
            )

            print(
                f"RECEIVED RESPONSE: "
                f"{response_text}"
            )

            return

        # -------------------------------------------------
        # Test passed
        # -------------------------------------------------

        print(
            "\nSTATUS: RETRY + FALLBACK TEST PASSED"
        )

        print(
            "\nVerified:"
        )

        print(
            "- Retryable 503 error was detected."
        )

        print(
            "- Failed model was retried."
        )

        print(
            "- Failed model was attempted twice."
        )

        print(
            "- Fallback model was used after retries."
        )

        print(
            "- Fallback model returned successfully."
        )

    except Exception as exc:

        print(
            "\n" + "=" * 60
        )

        print(
            "RETRY + FALLBACK TEST FAILED"
        )

        print(
            "=" * 60
        )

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
        ai_service.client = original_client


if __name__ == "__main__":
    main()