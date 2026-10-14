from dataclasses import dataclass
from typing import BinaryIO, Iterable, Protocol


@dataclass(frozen=True)
class EmployeeRecord:
    """Employee data normalized by a source-specific connector."""

    external_id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    location: str | None = None
    resume_reference: str | None = None


@dataclass(frozen=True)
class ResumeDocument:
    """Resume file opened by a connector, ready for the importer to consume."""

    filename: str
    content_type: str
    stream: BinaryIO


class EmployeeSource(Protocol):
    """Interface future company-data connectors must implement."""

    @property
    def source_system(self) -> str:
        """Stable label used with the external employee ID."""
        ...

    def iter_employees(self) -> Iterable[EmployeeRecord]:
        """Yield employees normalized to the app's source-neutral format."""
        ...

    def open_resume(
        self,
        resume_reference: str,
    ) -> ResumeDocument | None:
        """Open a resume, or return None if no resume is available."""
        ...