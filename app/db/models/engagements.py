from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import EngagementStatus, enum_values

if TYPE_CHECKING:
    from app.db.models.assets import Asset
    from app.db.models.endpoints import Endpoint
    from app.db.models.evidence import EvidenceAnchor
    from app.db.models.exchanges import AuthContext, HttpExchange


class Engagement(Base):
    __tablename__ = "engagements"

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    client_name: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[EngagementStatus] = mapped_column(
        SQLEnum(
            EngagementStatus,
            name="engagement_status",
            values_callable=enum_values,
        ),
        default=EngagementStatus.PLANNED,
        nullable=False,
    )
    scope_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    assets: Mapped[list["EngagementAsset"]] = relationship(back_populates="engagement")
    auth_contexts: Mapped[list["AuthContext"]] = relationship(back_populates="engagement")
    endpoints: Mapped[list["Endpoint"]] = relationship(back_populates="engagement")
    evidence_anchors: Mapped[list["EvidenceAnchor"]] = relationship(
        back_populates="engagement"
    )
    http_exchanges: Mapped[list["HttpExchange"]] = relationship(back_populates="engagement")


class EngagementAsset(Base):
    __tablename__ = "engagement_assets"
    __table_args__ = (
        UniqueConstraint("engagement_id", "asset_id", name="uq_engagement_assets_pair"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    in_scope: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    source: Mapped[str | None] = mapped_column(String(128))
    notes: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagement: Mapped["Engagement"] = relationship(back_populates="assets")
    asset: Mapped["Asset"] = relationship(back_populates="engagements")
