from google.genai.errors import APIError

from app.services import ai_service


class FakeModels:

    def __init__(self):
        self.calls = []

    def generate_content(self, *, model, contents, config):

        self.calls.append(model)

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
        # Configure test models
        # -------------------------------------------------

        ai_service.GEMINI_MODELS = [
            "failing-model-1",
            "failing-model-2",
            "failing-model-3",
        ]

        ai_service.client = fake_client

        print("\n" + "=" * 60)
        print("TESTING ALL-MODELS-FAIL SCENARIO")
        print("=" * 60)

        print("\nConfigured model order:")

        for index, model in enumerate(
            ai_service.GEMINI_MODELS,
            start=1,
        ):
            print(f"{index}. {model}")

        print("\nExpected behavior:")

        for model in ai_service.GEMINI_MODELS:
            print(
                f"- {model} → 503 → retry → 503 → next model"
            )

        print(
            "- After all models fail → AIServiceError"
        )

        print("\nStarting generation...\n")

        # -------------------------------------------------
        # Call shared AI service
        # -------------------------------------------------

        try:

            ai_service.generate_content(
                prompt="This request should fail.",
                system_instruction="This request should fail.",
                response_mime_type="text/plain",
            )

            # If execution reaches here, the service
            # incorrectly returned a response.

            print("\n" + "=" * 60)
            print("ALL-MODELS-FAIL TEST FAILED")
            print("=" * 60)

            print(
                "\nREASON:"
            )

            print(
                "AI service returned successfully even though "
                "all configured models failed."
            )

            return

        except ai_service.AIServiceError as exc:

            # -------------------------------------------------
            # Expected failure
            # -------------------------------------------------

            print("\n" + "=" * 60)
            print("ALL-MODELS-FAIL RESULT")
            print("=" * 60)

            print(
                "\nEXPECTED EXCEPTION:"
            )

            print(
                "AIServiceError"
            )

            print(
                "\nACTUAL EXCEPTION:"
            )

            print(
                f"{type(exc).__name__}"
            )

            print(
                "\nERROR MESSAGE:"
            )

            print(
                str(exc)
            )

            # -------------------------------------------------
            # Validate call sequence
            # -------------------------------------------------

            expected_calls = [
                "failing-model-1",
                "failing-model-1",
                "failing-model-2",
                "failing-model-2",
                "failing-model-3",
                "failing-model-3",
            ]

            print(
                "\nMODEL CALL SEQUENCE:"
            )

            for index, model in enumerate(
                fake_client.models.calls,
                start=1,
            ):
                print(
                    f"{index}. {model}"
                )

            if fake_client.models.calls != expected_calls:

                print(
                    "\nSTATUS: ALL-MODELS-FAIL TEST FAILED"
                )

                print(
                    "\nREASON:"
                )

                print(
                    "Unexpected model call sequence."
                )

                print(
                    f"\nEXPECTED: {expected_calls}"
                )

                print(
                    f"RECEIVED: "
                    f"{fake_client.models.calls}"
                )

                return

            # -------------------------------------------------
            # Validate error information
            # -------------------------------------------------

            error_message = str(exc)

            all_errors_present = all(
                model in error_message
                for model in ai_service.GEMINI_MODELS
            )

            if not all_errors_present:

                print(
                    "\nSTATUS: ALL-MODELS-FAIL TEST FAILED"
                )

                print(
                    "\nREASON:"
                )

                print(
                    "AIServiceError did not contain "
                    "information about every failed model."
                )

                return

            # -------------------------------------------------
            # Test passed
            # -------------------------------------------------

            print(
                "\nSTATUS: ALL-MODELS-FAIL TEST PASSED"
            )

            print(
                "\nVerified:"
            )

            print(
                "- Every model was attempted."
            )

            print(
                "- Every model was retried once."
            )

            print(
                "- No model was skipped unexpectedly."
            )

            print(
                "- AIServiceError was raised after "
                "all models failed."
            )

            print(
                "- Error information for all models "
                "was preserved."
            )

    except Exception as exc:

        print(
            "\n" + "=" * 60
        )

        print(
            "ALL-MODELS-FAIL TEST FAILED"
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

        # -----------------------------------------------------
        # Restore original configuration
        # -----------------------------------------------------

        ai_service.GEMINI_MODELS = original_models
        ai_service.client = original_client


if __name__ == "__main__":
    main()