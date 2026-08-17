"""JWT access/refresh boundary (spec §11: "Auth ... self-implemented for depth").

Not implemented yet -- Phase 4 (spec §15). Signatures are fixed now so
``app.core.deps`` and the routers can be written against them.
"""

from __future__ import annotations


def create_access_token(user_id: str) -> str:
    raise NotImplementedError("JWT issuance is Phase 4 work — see spec §15")


def create_refresh_token(user_id: str) -> str:
    raise NotImplementedError("JWT issuance is Phase 4 work — see spec §15")


def decode_token(token: str) -> dict:
    raise NotImplementedError("JWT verification is Phase 4 work — see spec §15")
