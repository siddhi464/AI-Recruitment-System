from app.models.candidate import Candidate


class CandidateTextBuilder:

    @staticmethod
    def build(candidate: Candidate) -> str:
        sections: list[str] = []

        # -------------------------------------------------
        # Professional Profile
        # -------------------------------------------------

        profile = candidate.professional_profile

        if profile:
            lines = ["PROFESSIONAL PROFILE"]

            if profile.professional_summary:
                lines.append(
                    f"Professional Summary: "
                    f"{profile.professional_summary}"
                )

            if profile.current_job_title:
                lines.append(
                    f"Current Job Title: "
                    f"{profile.current_job_title}"
                )

            if profile.seniority_level:
                lines.append(
                    f"Seniority Level: "
                    f"{profile.seniority_level}"
                )

            if profile.total_experience_years is not None:
                lines.append(
                    f"Total Experience: "
                    f"{profile.total_experience_years} years"
                )

            CandidateTextBuilder._add_list(
                lines,
                "Primary Roles",
                profile.primary_roles,
            )

            CandidateTextBuilder._add_list(
                lines,
                "Industries",
                profile.industries,
            )

            CandidateTextBuilder._add_list(
                lines,
                "Domains",
                profile.domains,
            )

            CandidateTextBuilder._add_list(
                lines,
                "Career Focus",
                profile.career_focus,
            )

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Skills
        # -------------------------------------------------

        if candidate.skill_evidence:
            lines = ["SKILLS"]

            for evidence in candidate.skill_evidence:
                if not evidence.skill:
                    continue

                skill_name = evidence.skill.canonical_name

                skill_line = f"- {skill_name}"

                if evidence.proficiency:
                    skill_line += (
                        f" | Proficiency: "
                        f"{evidence.proficiency}"
                    )

                if evidence.years_of_experience is not None:
                    skill_line += (
                        f" | Experience: "
                        f"{evidence.years_of_experience} years"
                    )

                if evidence.last_used:
                    skill_line += (
                        f" | Last Used: "
                        f"{evidence.last_used}"
                    )

                if evidence.aliases_detected:
                    skill_line += (
                        f" | Aliases: "
                        f"{', '.join(evidence.aliases_detected)}"
                    )

                lines.append(skill_line)

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Work Experience
        # -------------------------------------------------

        if candidate.work_experiences:
            lines = ["WORK EXPERIENCE"]

            for experience in candidate.work_experiences:
                lines.append(
                    f"- {experience.job_title}"
                    + (
                        f" at {experience.company}"
                        if experience.company
                        else ""
                    )
                )

                if experience.normalized_job_title:
                    lines.append(
                        f"  Normalized Role: "
                        f"{experience.normalized_job_title}"
                    )

                if experience.seniority_level:
                    lines.append(
                        f"  Seniority: "
                        f"{experience.seniority_level}"
                    )

                if experience.location:
                    lines.append(
                        f"  Location: "
                        f"{experience.location}"
                    )

                if experience.description:
                    lines.append(
                        f"  Description: "
                        f"{experience.description}"
                    )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Responsibilities",
                    experience.responsibilities,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Achievements",
                    experience.achievements,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Skills Used",
                    experience.skills_used,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Technologies",
                    experience.technologies,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Domains",
                    experience.domains,
                )

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Projects
        # -------------------------------------------------

        if candidate.projects:
            lines = ["PROJECTS"]

            for project in candidate.projects:
                lines.append(f"- {project.name}")

                if project.role:
                    lines.append(
                        f"  Role: {project.role}"
                    )

                if project.domain:
                    lines.append(
                        f"  Domain: {project.domain}"
                    )

                if project.description:
                    lines.append(
                        f"  Description: "
                        f"{project.description}"
                    )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Technologies",
                    project.technologies,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Skills",
                    project.skills,
                )

                CandidateTextBuilder._add_list(
                    lines,
                    "  Outcomes",
                    project.outcomes,
                )

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Education
        # -------------------------------------------------

        if candidate.education:
            lines = ["EDUCATION"]

            for education in candidate.education:
                education_line = "-"

                if education.degree:
                    education_line += (
                        f" {education.degree}"
                    )

                if education.field_of_study:
                    education_line += (
                        f" in {education.field_of_study}"
                    )

                if education.institution:
                    education_line += (
                        f" | Institution: "
                        f"{education.institution}"
                    )

                if education.grade:
                    education_line += (
                        f" | Grade: {education.grade}"
                    )

                lines.append(education_line)

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Certifications
        # -------------------------------------------------

        if candidate.certifications:
            lines = ["CERTIFICATIONS"]

            for certification in candidate.certifications:
                certification_line = (
                    f"- {certification.name}"
                )

                if certification.issuing_organization:
                    certification_line += (
                        f" | Issuer: "
                        f"{certification.issuing_organization}"
                    )

                if certification.status:
                    certification_line += (
                        f" | Status: "
                        f"{certification.status}"
                    )

                lines.append(certification_line)

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Languages
        # -------------------------------------------------

        if candidate.languages:
            lines = ["LANGUAGES"]

            for language in candidate.languages:
                language_line = (
                    f"- {language.language}"
                )

                if language.proficiency:
                    language_line += (
                        f" | Proficiency: "
                        f"{language.proficiency}"
                    )

                lines.append(language_line)

            if len(lines) > 1:
                sections.append("\n".join(lines))

        # -------------------------------------------------
        # Final representation
        # -------------------------------------------------

        return "\n\n".join(sections).strip()

    @staticmethod
    def _add_list(
        lines: list[str],
        label: str,
        values: list[str] | None,
    ) -> None:

        if not values:
            return

        cleaned = [
            str(value).strip()
            for value in values
            if value and str(value).strip()
        ]

        if cleaned:
            lines.append(
                f"{label}: {', '.join(cleaned)}"
            )