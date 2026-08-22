"""``refresh_tokens`` -- not in the brief's four-table list, but required to
implement rotation-with-reuse-detection (spec §11, ``docs/API_CONTRACT.md``
``REFRESH_REUSE_DETECTED``) at all: detecting "this refresh token was
already used once" needs server-side state naming *which* tokens have
already been rotated, which a stateless JWT can't carry on its own.

Row lifecycle:

- Issued at login/refresh: ``revoked_at`` NULL.
- Rotated (client presents it at ``/auth/refresh`` while still valid):
  ``revoked_at`` set to now, a new row is created in the same
  ``family_id``.
- Reused (client presents a token whose row is already ``revoked_at``
  is-not-NULL): every row in that ``family_id`` still unrevoked gets
  revoked -- the whole chain from one login is invalidated, not just the
  replayed token, since reuse is the strongest signal available that the
  token was stolen (``app.services.auth.rotate_refresh_token``).
- Logout: only the presented token's row is revoked, not the family --
  logging out is not a compromise signal.

The refresh JWT itself carries this row's id as its ``jti`` claim and
``family_id`` as its ``family`` claim (``app.core.security``), so a
refresh/logout request only needs one primary-key lookup, never a scan.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    family_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="refresh_tokens")
