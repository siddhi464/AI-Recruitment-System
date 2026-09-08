import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import ValidationError

from app.schemas.job import JobCreate


load_dotenv()


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError(
        "GEMINI_API_KEY is not configured."
    )


client = genai.Client(
    api_key=api_key
)


MODELS_TO_TEST = [
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.1-flash-lite",
]


# ---------------------------------------------------------
# System Instruction
# ---------------------------------------------------------

SYSTEM_INSTRUCTION = """
You are a job description information extraction system.

Your task is to extract structured job information from a
provided job description.

STRICT RULES:

1. Never invent information.
2. Only extract information explicitly present in the
   provided job description.
3. If information is missing, return null or an empty list.
4. Do not infer salary, experience, education, employment type,
   location, openings, or work authorization unless explicitly
   stated.
5. Preserve the meaning of the original job description.
6. Do not create skills merely because they are commonly
   associated with the job title.
7. Separate skills from responsibilities, qualifications,
   education, and benefits.
8. A skill may be marked "required" only when the JD clearly
   indicates that it is required.
9. A skill may be marked "preferred" when the JD explicitly
   describes it as preferred, nice-to-have, desirable, or
   equivalent.
10. If skill importance cannot be determined, use null.
11. Do not assume that a qualification is required unless the
    JD indicates that it is required.
12. Do not duplicate information unnecessarily.
13. Return valid JSON only.
"""


# ---------------------------------------------------------
# Test Job Description
# ---------------------------------------------------------

JOB_DESCRIPTION = """
Backend Engineer

Location: Pune, India
Employment Type: Full-time

We are looking for a Backend Engineer to join our engineering team.

The candidate should have 2 to 4 years of professional experience
in backend development.

Responsibilities:

- Design and develop scalable backend services.
- Build and maintain REST APIs.
- Work with frontend engineers to integrate services.
- Improve application performance and reliability.

Required Skills:

- Python
- FastAPI
- PostgreSQL
- Docker

Nice to Have:

- Kubernetes
- AWS

Qualifications:

- Bachelor's degree in Computer Science, Engineering,
  or a related field.
- Strong understanding of backend development.
- Experience working with relational databases.

Benefits:

- Flexible working hours.
- Health insurance.
"""


# ---------------------------------------------------------
# Normalization
# ---------------------------------------------------------

def normalize_requirements(data: dict) -> dict:
    """
    Normalize AI output into the format expected by JobCreate.

    Handles:
    - String requirements
    - Dictionary requirements
    - Missing or null boolean values
    - Education required values returned as null
    """

    requirement_fields = [
        "responsibilities",
        "qualifications",
        "benefits",
    ]

    for field in requirement_fields:
        items = data.get(field) or []

        normalized_items = []

        for item in items:

            if isinstance(item, str):
                normalized_items.append(
                    {
                        "content": item,
                        "required": True,
                    }
                )

            elif isinstance(item, dict):

                normalized_item = {
                    "content": item.get("content"),
                    "required": (
                        item.get("required")
                        if isinstance(
                            item.get("required"),
                            bool,
                        )
                        else True
                    ),
                }

                normalized_items.append(
                    normalized_item
                )

        data[field] = normalized_items

    education_items = data.get("education") or []

    normalized_education = []

    for item in education_items:

        if not isinstance(item, dict):
            continue

        normalized_item = {
            **item,
            "required": (
                item.get("required")
                if isinstance(
                    item.get("required"),
                    bool,
                )
                else True
            ),
        }

        normalized_education.append(
            normalized_item
        )

    data["education"] = normalized_education
    return data

# ---------------------------------------------------------
# Test One Model
# ---------------------------------------------------------

def test_model(model_name: str) -> dict:

    print("\n" + "=" * 70)
    print(f"TESTING MODEL: {model_name}")
    print("=" * 70)

    result = {
        "model": model_name,
        "api_success": False,
        "valid_json": False,
        "schema_valid": False,
        "response_time": None,
        "error": None,
    }

    prompt = f"""
Extract the job information from the following job description.

Return JSON matching EXACTLY this structure:

{{
    "title": "...",
    "department": null,
    "location": null,
    "employment_type": null,

    "experience": {{
        "minimum_years": null,
        "maximum_years": null
    }},

    "salary": {{
        "minimum": null,
        "maximum": null,
        "currency": null
    }},

    "work_authorization": null,
    "number_of_openings": null,
    "description": null,

    "skills": [
        {{
            "name": "...",
            "normalized_name": "...",
            "requirement_type": "required",
            "importance": null
        }}
    ],

    "education": [
        {{
            "degree": null,
            "field_of_study": null,
            "minimum_level": null,
            "required": true
        }}
    ],

    "responsibilities": [],
    "qualifications": [],
    "benefits": []
}}

IMPORTANT:

Employment type must be one of:

- full_time
- part_time
- contract
- internship
- temporary
- freelance
- volunteer
- unknown

For skills:

- requirement_type must be "required" or "preferred".
- normalized_name must always be present.
- importance must be "low", "medium", "high", or null.

For requirements:

You may return either:

[
    "requirement text"
]

or:

[
    {{
        "content": "requirement text",
        "required": true
    }}
]

Do not include explanatory text outside the JSON.

JOB DESCRIPTION:

---BEGIN JOB DESCRIPTION---

{JOB_DESCRIPTION}

---END JOB DESCRIPTION---
"""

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

        result["response_time"] = (
            end_time - start_time
        )

        result["api_success"] = True

        print(
            f"\nResponse time: "
            f"{result['response_time']:.2f} seconds"
        )

        if not response.text:
            raise ValueError(
                "Model returned an empty response."
            )

        print("\nRAW RESPONSE:")
        print("-" * 70)
        print(response.text)
        print("-" * 70)

        # -------------------------------------------------
        # JSON Validation
        # -------------------------------------------------

        try:

            extracted_data = json.loads(
                response.text
            )

            result["valid_json"] = True

            print("\nJSON VALID: YES")

        except json.JSONDecodeError as exc:

            result["error"] = (
                f"Invalid JSON: {exc}"
            )

            print("\nJSON VALID: NO")
            print(result["error"])

            return result

        # -------------------------------------------------
        # Normalize Requirements
        # -------------------------------------------------

        extracted_data = normalize_requirements(
            extracted_data
        )

        # -------------------------------------------------
        # Pydantic Validation
        # -------------------------------------------------

        try:

            job = JobCreate.model_validate(
                extracted_data
            )

            result["schema_valid"] = True

            print(
                "\nJOB CREATE VALIDATION: PASSED"
            )

            print("\nVALIDATED OUTPUT:")

            print(
                json.dumps(
                    job.model_dump(
                        mode="json"
                    ),
                    indent=2,
                )
            )

        except ValidationError as exc:

            result["error"] = str(exc)

            print(
                "\nJOB CREATE VALIDATION: FAILED"
            )

            print("\nVALIDATION ERRORS:")

            for error in exc.errors():

                location = " -> ".join(
                    str(item)
                    for item in error["loc"]
                )

                print(
                    f"\nField: {location}"
                )

                print(
                    f"Error: {error['msg']}"
                )

        return result

    except Exception as exc:

        result["error"] = (
            f"{type(exc).__name__}: {exc}"
        )

        print("\nTEST FAILED")

        print(
            f"ERROR TYPE: "
            f"{type(exc).__name__}"
        )

        print(
            f"ERROR: {exc}"
        )

        return result


# ---------------------------------------------------------
# Final Summary
# ---------------------------------------------------------

def print_summary(
    results: list[dict],
) -> None:

    print("\n")
    print("=" * 70)
    print("FINAL MODEL VALIDATION COMPARISON")
    print("=" * 70)

    for result in results:

        print("\n" + "-" * 70)

        print(
            f"MODEL: {result['model']}"
        )

        print(
            f"API SUCCESS: "
            f"{'YES' if result['api_success'] else 'NO'}"
        )

        print(
            f"VALID JSON: "
            f"{'YES' if result['valid_json'] else 'NO'}"
        )

        print(
            f"JOB CREATE VALIDATION: "
            f"{'PASSED' if result['schema_valid'] else 'FAILED'}"
        )

        if result["response_time"] is not None:

            print(
                f"RESPONSE TIME: "
                f"{result['response_time']:.2f} seconds"
            )

        if result["error"]:

            print(
                f"ERROR: {result['error']}"
            )


# ---------------------------------------------------------
# Main
# ---------------------------------------------------------

def main():

    results = []

    for model_name in MODELS_TO_TEST:

        result = test_model(
            model_name
        )

        results.append(result)

    print_summary(results)


if __name__ == "__main__":
    main()