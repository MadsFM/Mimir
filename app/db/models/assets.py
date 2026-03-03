from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.enums import AssetType, TransportProtocol, enum_values

if TYPE_CHECKING:
    from app.db.models.endpoints import Endpoint
    from app.db.models.engagements import EngagementAsset
    from app.db.models.exchanges import HttpExchange


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        UniqueConstraint("asset_type", "value", name="uq_assets_type_value"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    asset_type: Mapped[AssetType] = mapped_column(
        SQLEnum(AssetType, name="asset_type", values_callable=enum_values),
        nullable=False,
    )
    value: Mapped[str] = mapped_column(String(512), nullable=False)
    display_name: Mapped[str | None] = mapped_column(String(255))
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    engagements: Mapped[list["EngagementAsset"]] = relationship(back_populates="asset")
    services: Mapped[list["Service"]] = relationship(back_populates="asset")


class Service(Base):
    __tablename__ = "services"
    __table_args__ = (
        UniqueConstraint("asset_id", "transport", "port", name="uq_services_asset_transport_port"),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    asset_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    transport: Mapped[TransportProtocol] = mapped_column(
        SQLEnum(TransportProtocol, name="transport_protocol", values_callable=enum_values),
        nullable=False,
    )
    port: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    service_name: Mapped[str | None] = mapped_column(String(128))
    tls: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    asset: Mapped["Asset"] = relationship(back_populates="services")
    web_apps: Mapped[list["WebApp"]] = relationship(back_populates="service")


class WebApp(Base):
    __tablename__ = "web_apps"
    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "host_header",
            "base_scheme",
            "base_path",
            name="uq_web_apps_service_host_scheme_path",
        ),
    )

    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    service_id: Mapped[PyUUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    host_header: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    base_scheme: Mapped[str] = mapped_column(String(8), nullable=False)
    base_path: Mapped[str] = mapped_column(String(512), nullable=False, default="/")
    app_name: Mapped[str | None] = mapped_column(String(255))
    tech_fingerprint: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    service: Mapped["Service"] = relationship(back_populates="web_apps")
    endpoints: Mapped[list["Endpoint"]] = relationship(back_populates="web_app")
    http_exchanges: Mapped[list["HttpExchange"]] = relationship(back_populates="web_app")
