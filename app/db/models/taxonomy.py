from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Numeric,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import TagSource, TaxonomyType, enum_values

if TYPE_CHECKING:
    from app.db.models.endpoints import Endpoint
    from app.db.models.findings import Finding


class TaxonomyTerm(Base):
    __tablename__ = "taxonomy_terms"
    __table_args__ = (
        UniqueConstraint("taxonomy", "code", name="uq_taxonomy_terms_taxonomy_code"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    taxonomy: Mapped[TaxonomyType] = mapped_column(
        SQLEnum(TaxonomyType, name="taxonomy_type", values_callable=enum_values),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class EndpointTaxonomyTag(Base):
    __tablename__ = "endpoint_taxonomy_tags"
    __table_args__ = (
        PrimaryKeyConstraint("endpoint_id", "taxonomy_term_id", name="pk_endpoint_taxonomy_tags"),
    )

    endpoint_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("endpoints.id", ondelete="CASCADE"),
        nullable=False,
    )
    taxonomy_term_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("taxonomy_terms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source: Mapped[TagSource] = mapped_column(
        SQLEnum(TagSource, name="tag_source", values_callable=enum_values),
        default=TagSource.DERIVED,
        nullable=False,
    )
    confidence: Mapped[float | None] = mapped_column(Numeric(3, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    endpoint: Mapped["Endpoint"] = relationship()
    taxonomy_term: Mapped["TaxonomyTerm"] = relationship()


class FindingTaxonomyTag(Base):
    __tablename__ = "finding_taxonomy_tags"
    __table_args__ = (
        PrimaryKeyConstraint("finding_id", "taxonomy_term_id", name="pk_finding_taxonomy_tags"),
    )

    finding_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("findings.id", ondelete="CASCADE"),
        nullable=False,
    )
    taxonomy_term_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("taxonomy_terms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    source: Mapped[TagSource] = mapped_column(
        SQLEnum(
            TagSource,
            name="tag_source",
            create_type=False,
            values_callable=enum_values,
        ),
        default=TagSource.DERIVED,
        nullable=False,
    )
    confidence: Mapped[float | None] = mapped_column(Numeric(3, 2))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    finding: Mapped["Finding"] = relationship()
    taxonomy_term: Mapped["TaxonomyTerm"] = relationship()
