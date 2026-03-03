from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import INET, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import AuthRole, enum_values

if TYPE_CHECKING:
    from app.db.models.assets import WebApp
    from app.db.models.endpoints import Endpoint
    from app.db.models.engagements import Engagement
    from app.db.models.evidence import EvidenceAnchor, EvidenceBlob
    from app.db.models.toolruns import ToolRun


class AuthContext(Base):
    __tablename__ = "auth_contexts"
    __table_args__ = (
        UniqueConstraint("engagement_id", "name", name="uq_auth_contexts_scope_name"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[AuthRole] = mapped_column(
        SQLEnum(AuthRole, name="auth_role", values_callable=enum_values),
        nullable=False,
        index=True,
    )
    account_label: Mapped[str | None] = mapped_column(String(255))
    auth_scheme: Mapped[str | None] = mapped_column(String(64))
    context_fingerprint: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagement: Mapped["Engagement"] = relationship(back_populates="auth_contexts")
    http_exchanges: Mapped[list["HttpExchange"]] = relationship(back_populates="auth_context")


class HttpExchange(Base):
    __tablename__ = "http_exchanges"

    id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_anchors.id", ondelete="CASCADE"),
        primary_key=True,
    )
    engagement_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("engagements.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_run_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tool_runs.id", ondelete="SET NULL"),
        index=True,
    )
    source_blob_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_blobs.id", ondelete="SET NULL"),
    )
    web_app_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("web_apps.id", ondelete="SET NULL"),
        index=True,
    )
    endpoint_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("endpoints.id", ondelete="SET NULL"),
        index=True,
    )
    auth_context_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("auth_contexts.id", ondelete="SET NULL"),
        index=True,
    )
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    request_method: Mapped[str] = mapped_column(String(16), nullable=False)
    scheme: Mapped[str] = mapped_column(String(8), nullable=False)
    host: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    port: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_path: Mapped[str] = mapped_column(String(2048), nullable=False)
    raw_query: Mapped[str | None] = mapped_column(Text)
    request_headers: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    request_body_blob_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_blobs.id", ondelete="SET NULL"),
    )

    response_status_code: Mapped[int | None] = mapped_column(Integer, index=True)
    response_headers: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    response_body_blob_id: Mapped[PyUUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evidence_blobs.id", ondelete="SET NULL"),
    )

    duration_ms: Mapped[int | None] = mapped_column(BigInteger)
    remote_ip: Mapped[str | None] = mapped_column(INET)
    transport_meta: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)

    anchor: Mapped["EvidenceAnchor"] = relationship(back_populates="http_exchange")
    engagement: Mapped["Engagement"] = relationship(back_populates="http_exchanges")
    tool_run: Mapped["ToolRun | None"] = relationship(back_populates="http_exchanges")
    source_blob: Mapped["EvidenceBlob | None"] = relationship(foreign_keys=[source_blob_id])
    web_app: Mapped["WebApp | None"] = relationship(back_populates="http_exchanges")
    endpoint: Mapped["Endpoint | None"] = relationship(
        back_populates="http_exchanges",
        foreign_keys=[endpoint_id],
    )
    auth_context: Mapped["AuthContext | None"] = relationship(back_populates="http_exchanges")
    request_body_blob: Mapped["EvidenceBlob | None"] = relationship(
        foreign_keys=[request_body_blob_id]
    )
    response_body_blob: Mapped["EvidenceBlob | None"] = relationship(
        foreign_keys=[response_body_blob_id]
    )
