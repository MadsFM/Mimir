from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.db.models.evidence import EvidenceAnchor, EvidenceBlob
    from app.db.models.exchanges import HttpExchange


class ToolRun(Base):
    __tablename__ = "tool_runs"

    id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tool_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    tool_version: Mapped[str | None] = mapped_column(String(64))
    parser_name: Mapped[str] = mapped_column(String(128), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    exit_status: Mapped[int | None] = mapped_column(Integer)
    target_summary: Mapped[str | None] = mapped_column(String(512))
    command_redacted: Mapped[str | None] = mapped_column(Text)
    source_blob_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_blobs.id", ondelete="SET NULL"),
    )
    raw_log_blob_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_blobs.id", ondelete="SET NULL"),
    )
    parsed_summary: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)

    anchor: Mapped["EvidenceAnchor"] = relationship(back_populates="tool_run")
    source_blob: Mapped["EvidenceBlob | None"] = relationship(foreign_keys=[source_blob_id])
    raw_log_blob: Mapped["EvidenceBlob | None"] = relationship(foreign_keys=[raw_log_blob_id])
    http_exchanges: Mapped[list["HttpExchange"]] = relationship(back_populates="tool_run")
