import json

from app.schemas.job import JobCreate

from app.services import ai_service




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

def normalize_requirements(data: dict) -> dict:
    """
    Normalize requirement lists returned by the AI.

    Gemini may return requirements either as:
        ["text 1", "text 2"]

    or as:
        [
            {"content": "text 1", "required": true},
            {"content": "text 2", "required": false}
        ]

    Convert both forms into the JobCreate schema format.
    """

    requirement_fields = [
        "responsibilities",
        "qualifications",
        "benefits",
    ]

    for field in requirement_fields:
        items = data.get(field, [])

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
                normalized_items.append(item)

        data[field] = normalized_items

    return data

def extract_job_data(
    text: str,
) -> JobCreate:
    """
    Extract structured job information from cleaned JD text.
    """

    if not text or not text.strip():
        raise ValueError(
            "Job description text is empty."
        )

    prompt = f"""
Extract the job information from the following job description.

Return JSON matching this structure:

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
    "skills": [],
    "education": [],
    "responsibilities": [],
    "qualifications": [],
    "benefits": []
}}

SKILL FORMAT:

{{
    "name": "...",
    "normalized_name": "...",
    "requirement_type": "required",
    "importance": null
}}

EDUCATION FORMAT:

{{
    "degree": null,
    "field_of_study": null,
    "minimum_level": null,
    "required": true
}}

REQUIREMENT FORMAT:

{{
    "content": "...",
    "required": true
}}

IMPORTANT:

- If employment type is not explicitly stated, return null.
- If employment type is explicitly stated, use one of:
  full_time, part_time, contract, internship, temporary,
  freelance, volunteer.
- Do not guess missing values.
- Do not include explanatory text outside the JSON.

JOB DESCRIPTION:

{text}
"""

    response = ai_service.generate_content(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION,
        response_mime_type="application/json",
    )

    raw_response = response.text

    if not raw_response:
        raise ValueError(
            "Gemini returned an empty response."
        )

    try:
        extracted_data = json.loads(
            raw_response
        )
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Gemini returned invalid JSON."
        ) from exc

    try:
        extracted_data = normalize_requirements(
            extracted_data
        )

        # -------------------------------------------------
        # Normalize skill requirement defaults
        # -------------------------------------------------

        for skill in extracted_data.get("skills", []):
            if skill.get("requirement_type") is None:
                skill["requirement_type"] = "required"

        # -------------------------------------------------
        # Validate extracted job
        # -------------------------------------------------

        job_data = JobCreate.model_validate(
            extracted_data
        )

        return JobCreate.model_validate(
            extracted_data
        )
    except Exception as exc:
        raise ValueError(
            f"Extracted job data failed validation: {exc}"
        ) from exc