# AI-Powered Recruitment Screening & Candidate Ranking System

A recruiter workspace for managing job descriptions and resumes, finding candidates, and reviewing candidate profiles. The application uses AI to assist recruiters. Recruiters review the evidence and make all hiring decisions.

## Project status

Implemented:

- Recruiter login and invitation-based registration
- Job creation, editing, and job description extraction
- PDF and DOCX resume upload and processing
- Batch resume upload with background processing
- Candidate profiles, matching, AI Screening, and candidate analysis
- Resume consistency flags for recruiter review
- A basic provision for connecting an employee data source in the future

The company database is **not connected**. The project includes a generic employee connector interface and a candidate sync service, but no company-specific connector, scheduled sync, or automatic import of company resumes.

## Main features

### Job management

Recruiters can:

- Create and edit jobs
- Set a job status: `draft`, `active`, `closed`, or `archived`
- Upload a PDF or DOCX job description for AI extraction
- Review and edit extracted details before saving the job

### Resume processing

Recruiters can upload PDF and DOCX resumes individually or in batches. Each file can be up to 10 MB.

The backend:

1. Saves the uploaded resume under `backend/storage/resumes`.
2. Extracts text with `pypdf` or `python-docx`.
3. Cleans the extracted text.
4. Uses Gemini to produce structured resume information.
5. Validates and saves the profile and related records in PostgreSQL.
6. Generates a candidate embedding for search and matching.

Resume processing can run in the background using Celery and Redis. Processing status values include `uploaded`, `processing`, `completed`, and `failed`.

A batch can optionally be associated with a job. When it is, the system can create job application records for processed candidates.

### Candidate matching and AI Screening

The system can find and compare candidates using:

- A saved job
- A newly supplied job description
- A natural-language search or staffing requirement

Matching uses local text embeddings and other information, including skills, experience, education, and location. Candidate results are advisory. A match score is not a hiring decision, and a candidate missing from a result must not be treated as rejected.

### Candidate review and resume consistency flags

Recruiters can review candidate profiles, resumes, analysis, and flags about information that may need a closer look. Flags can identify possible date or timeline concerns and other resume inconsistencies.

A flag is a signal for human review. It is not proof that a candidate provided false information.

### Login and registration

Recruiters sign in through the Streamlit interface. New accounts require an administrator-issued invitation and an email address ending in `@hcltech.com`.

Passwords must be 12–128 characters for self-registration. Existing accounts can still sign in, including older accounts that do not use an HCL email address.

Administrators can create invitations through the protected backend API. The invitation code is returned once and is stored in PostgreSQL as a hash. Invitation email delivery is not implemented.

The current roles are `admin` and `recruiter`. Administrators can create invitations; no candidate or job ownership permissions have been added.

Passwords are stored as hashes, not readable text. JWT access tokens expire after 30 minutes. Logging out clears the token from the Streamlit session; the server does not maintain a token revocation list.

## Future company employee data connection

The project has a basic provision for a future company data connector:

- A PostgreSQL table maps an external employee ID to an application candidate.
- The external ID is stored as text, preserving leading zeroes.
- A generic employee record format and connector interface are defined.
- A sync service can create or update candidate metadata using the external ID.
- Resume records have optional source and file hash fields.
- Resume processing preserves an already-associated candidate’s identity.

The provision is not a live company integration. The company-specific connector, read-only credentials, resume retrieval, scheduled syncing, and automatic processing of company resumes still need to be implemented after the company provides its technical details.

## Technology

### Backend

- Python
- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL and pgvector
- Pydantic
- Gemini through Google's `google-genai` SDK
- `pypdf` and `python-docx` for document text extraction
- Celery and Redis for background processing
- Sentence Transformers with `BAAI/bge-base-en-v1.5` for local embeddings
- `pwdlib` for password hashing
- PyJWT for access tokens

### Frontend

- Streamlit
- Requests
- Custom CSS

## Repository layout

```text
backend/
  app/
    api/v1/          FastAPI API routes
    config/          Embedding configuration
    dependencies/    Authentication dependencies
    integrations/    Generic employee source interface
    models/          SQLAlchemy database models
    repositories/    Database access helpers
    schemas/         Pydantic request and response models
    services/        Resume, job, matching, screening, AI, and sync logic
  alembic/           Database migration configuration and revisions
  scripts/           Admin and maintenance scripts
  storage/resumes/   Uploaded resume files
  tests/             Isolated automated tests

frontend/
  app.py             Streamlit application entry point
  components/        Navigation and layout components
  screens/           Login, dashboard, jobs, resume upload, and screening
  services/api.py    FastAPI client functions
  styles/            Application CSS