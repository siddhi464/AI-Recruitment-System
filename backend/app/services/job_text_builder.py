from app.models.job import Job

class JobTextBuilder:

    @staticmethod
    def build(job: Job) -> str:

        sections: list[str] = []

        # -------------------------------------------------
        # Job Profile
        # -------------------------------------------------

        lines = ["JOB PROFILE"]

        if job.title:
            lines.append(
                f"Job Title: {job.title}"
            )

        if job.department:
            lines.append(
                f"Department: {job.department}"
            )

        if job.location:
            lines.append(
                f"Location: {job.location}"
            )

        if job.employment_type:
            lines.append(
                f"Employment Type: {job.employment_type}"
            )

        if (
            job.min_experience_years is not None
            or job.max_experience_years is not None
        ):
            minimum = (
                job.min_experience_years
                if job.min_experience_years is not None
                else "not specified"
            )

            maximum = (
                job.max_experience_years
                if job.max_experience_years is not None
                else "not specified"
            )

            lines.append(
                f"Required Experience: "
                f"{minimum}–{maximum} years"
            )

        if job.work_authorization:
            lines.append(
                f"Work Authorization: "
                f"{job.work_authorization}"
            )

        if job.description:
            lines.append(
                f"Job Description: "
                f"{job.description}"
            )

        sections.append("\n".join(lines))

        # -------------------------------------------------
        # Skills
        # -------------------------------------------------

        if job.skills:

            required_skills = []
            preferred_skills = []

            for skill in job.skills:

                skill_name = (
                    skill.normalized_name
                    or skill.name
                )

                if skill.requirement_type == "required":
                    required_skills.append(skill_name)

                elif skill.requirement_type == "preferred":
                    preferred_skills.append(skill_name)

            if required_skills:
                sections.append(
                    "REQUIRED SKILLS\n"
                    f"Skills: {', '.join(required_skills)}"
                )

            if preferred_skills:
                sections.append(
                    "PREFERRED SKILLS\n"
                    f"Skills: {', '.join(preferred_skills)}"
                )

        # -------------------------------------------------
        # Responsibilities
        # -------------------------------------------------

        responsibilities = [
            requirement.content
            for requirement in job.requirements
            if requirement.requirement_type == "responsibility"
            and requirement.content
        ]

        if responsibilities:

            lines = ["RESPONSIBILITIES"]

            for responsibility in responsibilities:
                lines.append(
                    f"- {responsibility}"
                )

            sections.append(
                "\n".join(lines)
            )

        # -------------------------------------------------
        # Qualifications
        # -------------------------------------------------

        required_qualifications = []
        preferred_qualifications = []

        for requirement in job.requirements:

            if (
                requirement.requirement_type != "qualification"
                or not requirement.content
            ):
                continue

            if requirement.required:
                required_qualifications.append(
                    requirement.content
                )
            else:
                preferred_qualifications.append(
                    requirement.content
                )

        if required_qualifications:

            lines = ["REQUIRED QUALIFICATIONS"]

            for qualification in required_qualifications:
                lines.append(
                    f"- {qualification}"
                )

            sections.append(
                "\n".join(lines)
            )

        if preferred_qualifications:

            lines = ["PREFERRED QUALIFICATIONS"]

            for qualification in preferred_qualifications:
                lines.append(
                    f"- {qualification}"
                )

            sections.append(
                "\n".join(lines)
            )

        # -------------------------------------------------
        # Education
        # -------------------------------------------------

        required_education = []
        preferred_education = []

        for education in job.education:

            parts = []

            if education.degree:
                parts.append(
                    f"Degree: {education.degree}"
                )

            if education.field_of_study:
                parts.append(
                    f"Field: {education.field_of_study}"
                )

            if education.minimum_level:
                parts.append(
                    f"Minimum Level: "
                    f"{education.minimum_level}"
                )

            if not parts:
                continue

            education_text = " | ".join(parts)

            if education.required:
                required_education.append(
                    education_text
                )
            else:
                preferred_education.append(
                    education_text
                )

        if required_education:

            lines = ["REQUIRED EDUCATION"]

            for education in required_education:
                lines.append(
                    f"- {education}"
                )

            sections.append(
                "\n".join(lines)
            )

        if preferred_education:

            lines = ["PREFERRED EDUCATION"]

            for education in preferred_education:
                lines.append(
                    f"- {education}"
                )

            sections.append(
                "\n".join(lines)
            )

        return "\n\n".join(
            sections
        ).strip()
