import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError(
        "GEMINI_API_KEY is not configured."
    )


client = genai.Client(api_key=api_key)


MODELS_TO_TEST = [
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.1-flash-lite",
]


SYSTEM_INSTRUCTION = """
You are a job description information extraction system.

Extract only factual information explicitly present in the
provided job description.

STRICT RULES:

1. Never invent information.
2. Do not infer missing information.
3. If information is unavailable, use null or an empty list.
4. Return ONLY valid JSON.
5. Do not include markdown.
6. Do not include explanatory text outside the JSON.
"""


JOB_DESCRIPTION = """
We are looking for a Backend Engineer to join our engineering team
in Pune.

The candidate should have 2 to 4 years of professional experience
in backend development.

You will build and maintain scalable REST APIs and backend services.

Required Skills:
- Python
- FastAPI
- PostgreSQL
- Docker

Nice to have:
- Kubernetes
- AWS

The position is full-time.

Responsibilities:
- Design and develop backend services
- Build scalable REST APIs
- Collaborate with frontend engineers

Qualifications:
- Bachelor's degree in Computer Science, Engineering,
  or a related field
- Strong understanding of Python and backend development
"""


EXPECTED_FIELDS = [
    "title",
    "location",
    "employment_type",
    "experience",
    "skills",
    "education",
    "responsibilities",
    "qualifications",
]


def test_model(model_name: str) -> dict:
    print("\n" + "=" * 70)
    print(f"TESTING MODEL: {model_name}")
    print("=" * 70)

    prompt = f"""
Extract structured information from the following job description.

Return JSON in exactly this format:

{{
    "title": null,
    "location": null,
    "employment_type": null,

    "experience": {{
        "minimum_years": null,
        "maximum_years": null
    }},

    "skills": [
        {{
            "name": "",
            "requirement_type": ""
        }}
    ],

    "education": [
        {{
            "degree": null,
            "field_of_study": null,
            "required": true
        }}
    ],

    "responsibilities": [],

    "qualifications": []
}}

Rules for skills:

- Use "required" when explicitly required.
- Use "preferred" when described as nice-to-have.
- Do not invent skills.

JOB DESCRIPTION:

---BEGIN JOB DESCRIPTION---

{JOB_DESCRIPTION}

---END JOB DESCRIPTION---
"""

    result = {
        "model": model_name,
        "success": False,
        "response_time": None,
        "valid_json": False,
        "required_fields_present": False,
        "error": None,
    }

    try:
        start_time = time.perf_counter()

        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                response_mime_type="application/json",
            ),
        )

        end_time = time.perf_counter()

        response_time = end_time - start_time

        result["response_time"] = response_time

        if not response.text:
            raise ValueError(
                "Model returned an empty response."
            )

        print(f"\nResponse time: {response_time:.2f} seconds")

        print("\nRAW RESPONSE:")
        print("-" * 70)
        print(response.text)
        print("-" * 70)

        try:
            data = json.loads(response.text)
            result["valid_json"] = True

            print("\nJSON VALID: YES")

        except json.JSONDecodeError as exc:
            result["error"] = f"Invalid JSON: {exc}"

            print("\nJSON VALID: NO")
            print(f"ERROR: {exc}")

            return result

        missing_fields = [
            field
            for field in EXPECTED_FIELDS
            if field not in data
        ]

        if missing_fields:
            print("\nREQUIRED FIELDS: MISSING")
            print(
                "Missing: "
                + ", ".join(missing_fields)
            )

        else:
            result["required_fields_present"] = True

            print(
                "\nREQUIRED FIELDS: ALL PRESENT"
            )

        result["success"] = (
            result["valid_json"]
            and result["required_fields_present"]
        )

        print("\nEXTRACTION CHECK:")

        print(
            f"Title: "
            f"{data.get('title')}"
        )

        print(
            f"Location: "
            f"{data.get('location')}"
        )

        print(
            f"Employment Type: "
            f"{data.get('employment_type')}"
        )

        print(
            f"Experience: "
            f"{data.get('experience')}"
        )

        print(
            f"Skills: "
            f"{data.get('skills')}"
        )

        return result

    except Exception as exc:
        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print("\nSTATUS: FAILED")
        print(f"ERROR TYPE: {type(exc).__name__}")
        print(f"ERROR: {exc}")

        return result


def print_summary(results: list[dict]) -> None:
    print("\n")
    print("=" * 70)
    print("FINAL COMPARISON")
    print("=" * 70)

    for result in results:
        print(f"\nMODEL: {result['model']}")

        print(
            f"Success: "
            f"{'YES' if result['success'] else 'NO'}"
        )

        if result["response_time"] is not None:
            print(
                f"Response Time: "
                f"{result['response_time']:.2f} seconds"
            )

        print(
            f"Valid JSON: "
            f"{'YES' if result['valid_json'] else 'NO'}"
        )

        print(
            f"Required Fields Present: "
            f"{'YES' if result['required_fields_present'] else 'NO'}"
        )

        if result["error"]:
            print(
                f"Error: {result['error']}"
            )


def main():
    results = []

    for model_name in MODELS_TO_TEST:
        result = test_model(model_name)
        results.append(result)

    print_summary(results)


if __name__ == "__main__":
    main()