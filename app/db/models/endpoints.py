from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.assets import WebApp
    from app.db.models.engagements import Engagement
    from app.db.models.exchanges import HttpExchange


class Endpoint(Base):
    __tablename__ = "endpoints"
    __table_args__ = (
        UniqueConstraint(
            "engagement_id",
            "web_app_id",
            "method",
            "path_template",
            name="uq_endpoints_scope",
        ),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    web_app_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("web_apps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    method: Mapped[str] = mapped_column(String(16), nullable=False)
    path_template: Mapped[str] = mapped_column(String(1024), nullable=False)
    normalization_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    query_keys: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    template_hints: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    first_seen_exchange_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("http_exchanges.id", ondelete="SET NULL"),
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)

    engagement: Mapped["Engagement"] = relationship(back_populates="endpoints")
    web_app: Mapped["WebApp"] = relationship(back_populates="endpoints")
    first_seen_exchange: Mapped["HttpExchange | None"] = relationship(
        foreign_keys=[first_seen_exchange_id]
    )
    http_exchanges: Mapped[list["HttpExchange"]] = relationship(
        back_populates="endpoint",
        foreign_keys="HttpExchange.endpoint_id",
    )
