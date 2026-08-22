"""Pydantic request shapes for the auth router (``docs/API_CONTRACT.md``).

No token response shape here: tokens are never returned in a JSON body --
only as httpOnly cookies (spec §11: "cookies only, so a stolen token
can't be replayed from a script that merely reads response bodies").
"""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, field_validator

_MIN_PASSWORD_LENGTH = 8
# bcrypt (app.core.security) hard-caps its input at 72 bytes -- reject
# up front with a clear VALIDATION_ERROR rather than truncating silently.
_MAX_PASSWORD_BYTES = 72


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def _password_not_weak(cls, value: str) -> str:
        if len(value) < _MIN_PASSWORD_LENGTH:
            raise ValueError(f"password must be at least {_MIN_PASSWORD_LENGTH} characters")
        if len(value.encode("utf-8")) > _MAX_PASSWORD_BYTES:
            raise ValueError(f"password must be at most {_MAX_PASSWORD_BYTES} bytes")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
