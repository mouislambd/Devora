"""Application-level exception types mapped to HTTP responses in ``app.main``."""

from __future__ import annotations


class DevoraError(Exception):
    """Base class for DEVORA domain errors."""

    status_code = 400
    default_detail = "An error occurred."

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.default_detail
        super().__init__(self.detail)


class NotFoundError(DevoraError):
    """A requested resource does not exist."""

    status_code = 404
    default_detail = "Resource not found."


class ConflictError(DevoraError):
    """The request conflicts with current state (e.g. duplicate, unavailable)."""

    status_code = 409
    default_detail = "Conflicting request."


class BusinessRuleError(DevoraError):
    """A domain rule was violated."""

    status_code = 400
    default_detail = "Business rule violated."


class UnauthorizedError(DevoraError):
    """Authentication failed or credentials are missing / invalid."""

    status_code = 401
    default_detail = "Could not validate credentials."


class ForbiddenError(DevoraError):
    """Authenticated user lacks permission."""

    status_code = 403
    default_detail = "Insufficient permissions."
