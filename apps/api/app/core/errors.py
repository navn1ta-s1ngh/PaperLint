"""The one error envelope every non-2xx response uses (``docs/API_CONTRACT.md``
"Error envelope"):

    { "error": { "code": "VALIDATION_ERROR", "message": "..." } }

``APIError`` is the single exception type routers/services raise for any
expected failure; ``app.main`` registers one exception handler that turns
it into that envelope. Factory functions below are the only place the
contract's status-code/code table (spec: docs/API_CONTRACT.md) is encoded,
so a router never hand-rolls a mismatched pair.
"""

from __future__ import annotations


class APIError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


def validation_error(message: str) -> APIError:
    return APIError(400, "VALIDATION_ERROR", message)


def unauthenticated(message: str = "authentication required") -> APIError:
    return APIError(401, "UNAUTHENTICATED", message)


def refresh_reuse_detected(
    message: str = "refresh token reuse detected; the token family has been revoked",
) -> APIError:
    return APIError(401, "REFRESH_REUSE_DETECTED", message)


def forbidden(message: str = "forbidden") -> APIError:
    return APIError(403, "FORBIDDEN", message)


def not_found(message: str = "not found") -> APIError:
    return APIError(404, "NOT_FOUND", message)


def conflict(message: str) -> APIError:
    return APIError(409, "CONFLICT", message)


def payload_too_large(message: str = "upload exceeds the configured size limit") -> APIError:
    return APIError(413, "PAYLOAD_TOO_LARGE", message)


def unsupported_media_type(message: str = "unsupported content type") -> APIError:
    return APIError(415, "UNSUPPORTED_MEDIA_TYPE", message)


def spec_error(message: str) -> APIError:
    return APIError(500, "SPEC_ERROR", message)


def internal_error(message: str = "internal error") -> APIError:
    return APIError(500, "INTERNAL_ERROR", message)
