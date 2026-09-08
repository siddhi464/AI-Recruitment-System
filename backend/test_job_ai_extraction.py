from app.services.job_ai_service import extract_job_data


def main():
    jd_text = """
    Backend Engineer

    We are looking for a Backend Engineer to join our
    engineering team in Pune.

    The candidate should have 2 to 4 years of experience
    building backend applications using Python and FastAPI.

    Responsibilities:
    - Develop and maintain REST APIs.
    - Work with PostgreSQL databases.
    - Collaborate with frontend engineers.

    Qualifications:
    - Strong Python programming skills.
    - Experience with FastAPI.
    - Experience with PostgreSQL.

    Docker experience is preferred.

    A Bachelor's degree in Computer Science or a related
    field is required.
    """

    job = extract_job_data(jd_text)

    print("\n--- EXTRACTED JOB ---")
    print(job.model_dump_json(indent=2))


if __name__ == "__main__":
    main()