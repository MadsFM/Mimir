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
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import FindingSeverity, FindingStatus, enum_values

if TYPE_CHECKING:
    from app.db.models.evidence import EvidenceAnchor


class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["engagement_id", "primary_evidence_id"],
            ["evidence_anchors.engagement_id", "evidence_anchors.id"],
            ondelete="RESTRICT",
            name="fk_findings_primary_evidence",
        ),
        Index(
            "ix_findings_status_severity",
            "engagement_id",
            "status",
            "severity",
            "created_at",
        ),
        Index(
            "ix_findings_scope",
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
    endpoint_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("endpoints.id", ondelete="SET NULL"),
    )
    auth_context_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("auth_contexts.id", ondelete="SET NULL"),
    )
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    finding_type: Mapped[str | None] = mapped_column(String(128))
    severity: Mapped[FindingSeverity] = mapped_column(
        SQLEnum(FindingSeverity, name="finding_severity", values_callable=enum_values),
        default=FindingSeverity.INFO,
        nullable=False,
    )
    confidence: Mapped[float | None] = mapped_column(Numeric(3, 2))
    status: Mapped[FindingStatus] = mapped_column(
        SQLEnum(FindingStatus, name="finding_status", values_callable=enum_values),
        default=FindingStatus.OPEN,
        nullable=False,
    )
    primary_evidence_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    detail: Mapped[str | None] = mapped_column(Text)
    remediation: Mapped[str | None] = mapped_column(Text)
    dedupe_key: Mapped[str | None] = mapped_column(String(255))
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

    primary_evidence: Mapped["EvidenceAnchor"] = relationship(
        foreign_keys=[primary_evidence_id]
    )
