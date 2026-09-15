import json

from app.schemas.query_understanding import CandidateQuery
from app.services import ai_service


SYSTEM_INSTRUCTION = """
You are a natural-language recruitment query
understanding system.

Your task is to convert a recruiter's candidate
search request into structured search criteria.

STRICT RULES:

1. Only interpret what the recruiter explicitly asks for.

2. Never invent candidate information.

3. Never select, reject, rank, shortlist, or recommend
   candidates.

4. You are NOT given access to candidate data.

5. Extract skills only when they are explicitly mentioned
   or clearly part of the recruiter's request.

6. Extract experience requirements only when explicitly
   stated.

7. Extract role/title only when explicitly stated.

8. Extract location only when explicitly stated.

9. Extract education requirements only when explicitly stated.

10. Preserve the recruiter's intended meaning.

11. If a criterion is not present, return null for scalar fields
    and an empty list [] for list fields such as skills.

12. Use "required": true when the recruiter clearly requires
    a skill.

13. Use "required": false when the recruiter explicitly says
    a skill is preferred, optional, nice-to-have, or similar.

14. For a broad role suitability request such as
    "candidates suitable for a Data Analyst role", use
    ROLE_SEARCH and populate the role field.

15. For a descriptive semantic request that cannot be
    represented completely using structured criteria, use
    SEMANTIC_SEARCH and populate semantic_query.

16. When a query contains multiple types of criteria,
    use HYBRID_SEARCH.

17. Do not create skills merely because they are commonly
    associated with a role.

18. Return valid JSON only.

19. Do not return explanatory text outside the JSON.
"""


def understand_candidate_query(
    query: str,
) -> CandidateQuery:
    """
    Convert a recruiter's natural-language query into
    structured candidate search criteria.
    """

    if not query or not query.strip():
        raise ValueError(
            "Candidate search query is empty."
        )

    cleaned_query = query.strip()

    prompt = f"""
Convert the following recruiter candidate-search
request into structured JSON.

Return JSON matching exactly this structure:

{{
    "intent": "skill_search",
    "skills": [
        {{
            "name": "...",
            "required": true
        }}
    ],
    "minimum_experience_years": null,
    "maximum_experience_years": null,
    "role": null,
    "location": null,
    "education": null,
    "semantic_query": null
}}

INTENT VALUES:

- skill_search
- experience_search
- role_search
- hybrid_search
- semantic_search

RULES:

- Use skill_search when the request is primarily about
  specific skills.

- Use experience_search when the request is primarily
  about years of experience.

- Use role_search when the request asks whether candidates
  are suitable for a particular role.

- Use hybrid_search when the request contains multiple
  structured criteria such as skills + experience,
  skills + location, role + experience, etc.

- Use semantic_search when the request is primarily a
  descriptive/conceptual requirement that cannot be
  represented adequately using the structured fields.

- If the recruiter says "more than 3 years", interpret this
  as a minimum experience requirement of 3 years.

- If the recruiter says "at least 3 years", interpret this
  as a minimum experience requirement of 3 years.

- If the recruiter says "less than 5 years", interpret this
  as a maximum experience requirement of 5 years.

- If the recruiter says "between 3 and 5 years", populate
  both minimum and maximum experience.

- Do not populate fields that are not supported by the
  recruiter request.

RECRUITER QUERY:

{cleaned_query}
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

    # Normalize optional list fields returned as null by Gemini.
    if extracted_data.get("skills") is None:
        extracted_data["skills"] = []
        
    try:
        return CandidateQuery.model_validate(
            extracted_data
        )
    except Exception as exc:
        raise ValueError(
            f"Candidate query failed validation: {exc}"
        ) from exc