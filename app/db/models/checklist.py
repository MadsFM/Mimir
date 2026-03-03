from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import ChecklistStatus, enum_values

if TYPE_CHECKING:
    from app.db.models.evidence import EvidenceAnchor


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    category: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    test_objective: Mapped[str | None] = mapped_column(Text)
    guidance: Mapped[str | None] = mapped_column(Text)
    reference_links: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagement_items: Mapped[list["EngagementChecklistItem"]] = relationship(
        back_populates="checklist_item"
    )


class EngagementChecklistItem(Base):
    __tablename__ = "engagement_checklist_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["engagement_id", "primary_evidence_id"],
            ["evidence_anchors.engagement_id", "evidence_anchors.id"],
            ondelete="RESTRICT",
            name="fk_engagement_checklist_items_primary_evidence",
        ),
        Index(
            "ix_engagement_checklist_items_status",
            "engagement_id",
            "status",
            "checklist_item_id",
        ),
        Index(
            "ix_engagement_checklist_items_scope",
            "engagement_id",
            "endpoint_id",
            "auth_context_id",
        ),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
    )
    checklist_item_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("checklist_items.id", ondelete="RESTRICT"),
        nullable=False,
    )
    endpoint_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("endpoints.id", ondelete="SET NULL"),
    )
    auth_context_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("auth_contexts.id", ondelete="SET NULL"),
    )
    status: Mapped[ChecklistStatus] = mapped_column(
        SQLEnum(ChecklistStatus, name="checklist_status", values_callable=enum_values),
        default=ChecklistStatus.NOT_STARTED,
        nullable=False,
    )
    primary_evidence_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    rationale: Mapped[str | None] = mapped_column(Text)
    analyst_notes: Mapped[str | None] = mapped_column(Text)
    evidence_summary: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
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

    checklist_item: Mapped["ChecklistItem"] = relationship(back_populates="engagement_items")
    primary_evidence: Mapped["EvidenceAnchor"] = relationship(
        foreign_keys=[primary_evidence_id]
    )
