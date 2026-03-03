from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    PrimaryKeyConstraint,
    UniqueConstraint,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import EvidenceType, enum_values

if TYPE_CHECKING:
    from app.db.models.attack_plan import AttackPlanStep
    from app.db.models.checklist import EngagementChecklistItem
    from app.db.models.findings import Finding
    from app.db.models.engagements import Engagement
    from app.db.models.exchanges import HttpExchange
    from app.db.models.toolruns import ToolRun


class EvidenceAnchor(Base):
    __tablename__ = "evidence_anchors"
    __table_args__ = (
        UniqueConstraint("engagement_id", "id", name="uq_evidence_anchors_engagement_id_id"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    anchor_type: Mapped[EvidenceType] = mapped_column(
        SQLEnum(EvidenceType, name="evidence_type", values_callable=enum_values),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagement: Mapped["Engagement"] = relationship(back_populates="evidence_anchors")
    blob: Mapped["EvidenceBlob | None"] = relationship(back_populates="anchor", uselist=False)
    tool_run: Mapped["ToolRun | None"] = relationship(back_populates="anchor", uselist=False)
    http_exchange: Mapped["HttpExchange | None"] = relationship(
        back_populates="anchor",
        uselist=False,
    )


class EvidenceBlob(Base):
    __tablename__ = "evidence_blobs"

    id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        primary_key=True,
    )
    blob_kind: Mapped[str] = mapped_column(String(64), nullable=False)
    original_filename: Mapped[str | None] = mapped_column(String(512))
    media_type: Mapped[str | None] = mapped_column(String(255))
    storage_uri: Mapped[str] = mapped_column(String(1024), nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    byte_size: Mapped[int | None] = mapped_column(BigInteger)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)

    anchor: Mapped["EvidenceAnchor"] = relationship(back_populates="blob")


class EngagementChecklistEvidence(Base):
    __tablename__ = "engagement_checklist_evidence"
    __table_args__ = (
        PrimaryKeyConstraint(
            "engagement_checklist_item_id",
            "evidence_id",
            name="pk_engagement_checklist_evidence",
        ),
    )

    engagement_checklist_item_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagement_checklist_items.id", ondelete="CASCADE"),
        nullable=False,
    )
    evidence_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type: Mapped[str] = mapped_column(String(32), default="supporting", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagement_checklist_item: Mapped["EngagementChecklistItem"] = relationship()
    evidence: Mapped["EvidenceAnchor"] = relationship()


class FindingEvidence(Base):
    __tablename__ = "finding_evidence"
    __table_args__ = (
        PrimaryKeyConstraint("finding_id", "evidence_id", name="pk_finding_evidence"),
    )

    finding_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("findings.id", ondelete="CASCADE"),
        nullable=False,
    )
    evidence_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type: Mapped[str] = mapped_column(String(32), default="supporting", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    finding: Mapped["Finding"] = relationship()
    evidence: Mapped["EvidenceAnchor"] = relationship()


class AttackPlanStepEvidence(Base):
    __tablename__ = "attack_plan_step_evidence"
    __table_args__ = (
        PrimaryKeyConstraint(
            "attack_plan_step_id",
            "evidence_id",
            name="pk_attack_plan_step_evidence",
        ),
    )

    attack_plan_step_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("attack_plan_steps.id", ondelete="CASCADE"),
        nullable=False,
    )
    evidence_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type: Mapped[str] = mapped_column(String(32), default="context", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    attack_plan_step: Mapped["AttackPlanStep"] = relationship()
    evidence: Mapped["EvidenceAnchor"] = relationship()
