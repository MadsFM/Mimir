"""initial schema

Revision ID: 20260303_000001
Revises: None
Create Date: 2026-03-03 00:00:01
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "20260303_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    engagement_status = postgresql.ENUM(
        "planned",
        "active",
        "paused",
        "closed",
        name="engagement_status",
        create_type=False,
    )
    asset_type = postgresql.ENUM(
        "domain",
        "hostname",
        "ipv4",
        "ipv6",
        "cidr",
        "url",
        name="asset_type",
        create_type=False,
    )
    transport_protocol = postgresql.ENUM(
        "tcp",
        "udp",
        name="transport_protocol",
        create_type=False,
    )
    auth_role = postgresql.ENUM(
        "anon",
        "user",
        "manager",
        "admin",
        "service",
        name="auth_role",
        create_type=False,
    )
    evidence_type = postgresql.ENUM(
        "blob",
        "tool_run",
        "http_exchange",
        name="evidence_type",
        create_type=False,
    )
    checklist_status = postgresql.ENUM(
        "not_started",
        "in_progress",
        "covered",
        "blocked",
        "not_applicable",
        name="checklist_status",
        create_type=False,
    )
    taxonomy_type = postgresql.ENUM(
        "owasp_top10",
        "portswigger",
        name="taxonomy_type",
        create_type=False,
    )
    tag_source = postgresql.ENUM(
        "manual",
        "derived",
        "imported",
        name="tag_source",
        create_type=False,
    )
    finding_severity = postgresql.ENUM(
        "info",
        "low",
        "medium",
        "high",
        "critical",
        name="finding_severity",
        create_type=False,
    )
    finding_status = postgresql.ENUM(
        "open",
        "triaged",
        "accepted_risk",
        "fixed",
        "invalid",
        name="finding_status",
        create_type=False,
    )
    attack_step_status = postgresql.ENUM(
        "planned",
        "ready",
        "blocked",
        "done",
        "skipped",
        name="attack_step_status",
        create_type=False,
    )

    bind = op.get_bind()
    for enum_type in (
        engagement_status,
        asset_type,
        transport_protocol,
        auth_role,
        evidence_type,
        checklist_status,
        taxonomy_type,
        tag_source,
        finding_severity,
        finding_status,
        attack_step_status,
    ):
        enum_type.create(bind, checkfirst=True)

    op.create_table(
        "engagements",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("client_name", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", engagement_status, nullable=False),
        sa.Column("scope_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_engagements"),
        sa.UniqueConstraint("slug", name="uq_engagements_slug"),
    )
    op.create_index("ix_engagements_status", "engagements", ["status"], unique=False)

    op.create_table(
        "assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_type", asset_type, nullable=False),
        sa.Column("value", sa.String(length=512), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_assets"),
        sa.UniqueConstraint("asset_type", "value", name="uq_assets_type_value"),
    )

    op.create_table(
        "engagement_assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("in_scope", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=128), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_engagement_assets"),
        sa.UniqueConstraint("engagement_id", "asset_id", name="uq_engagement_assets_pair"),
    )
    op.create_index("ix_engagement_assets_asset_id", "engagement_assets", ["asset_id"], unique=False)
    op.create_index("ix_engagement_assets_engagement_id", "engagement_assets", ["engagement_id"], unique=False)
    op.create_index("ix_engagement_assets_scope", "engagement_assets", ["engagement_id", "in_scope"], unique=False)

    op.create_table(
        "services",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("transport", transport_protocol, nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("service_name", sa.String(length=128), nullable=True),
        sa.Column("tls", sa.Boolean(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_services"),
        sa.UniqueConstraint("asset_id", "transport", "port", name="uq_services_asset_transport_port"),
    )
    op.create_index("ix_services_asset_id", "services", ["asset_id"], unique=False)
    op.create_index("ix_services_port", "services", ["port"], unique=False)

    op.create_table(
        "web_apps",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("service_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("host_header", sa.String(length=255), nullable=False),
        sa.Column("base_scheme", sa.String(length=8), nullable=False),
        sa.Column("base_path", sa.String(length=512), nullable=False),
        sa.Column("app_name", sa.String(length=255), nullable=True),
        sa.Column("tech_fingerprint", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["service_id"], ["services.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_web_apps"),
        sa.UniqueConstraint(
            "service_id",
            "host_header",
            "base_scheme",
            "base_path",
            name="uq_web_apps_service_host_scheme_path",
        ),
    )
    op.create_index("ix_web_apps_host_header", "web_apps", ["host_header"], unique=False)
    op.create_index("ix_web_apps_service_id", "web_apps", ["service_id"], unique=False)

    op.create_table(
        "auth_contexts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("role", auth_role, nullable=False),
        sa.Column("account_label", sa.String(length=255), nullable=True),
        sa.Column("auth_scheme", sa.String(length=64), nullable=True),
        sa.Column("context_fingerprint", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_auth_contexts"),
        sa.UniqueConstraint("engagement_id", "name", name="uq_auth_contexts_scope_name"),
    )
    op.create_index("ix_auth_contexts_engagement_id", "auth_contexts", ["engagement_id"], unique=False)
    op.create_index("ix_auth_contexts_role", "auth_contexts", ["role"], unique=False)
    op.create_index("ix_auth_contexts_engagement_role", "auth_contexts", ["engagement_id", "role"], unique=False)

    op.create_table(
        "evidence_anchors",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("anchor_type", evidence_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_evidence_anchors"),
        sa.UniqueConstraint("engagement_id", "id", name="uq_evidence_anchors_engagement_id_id"),
    )
    op.create_index("ix_evidence_anchors_anchor_type", "evidence_anchors", ["anchor_type"], unique=False)
    op.create_index("ix_evidence_anchors_engagement_id", "evidence_anchors", ["engagement_id"], unique=False)
    op.create_index(
        "ix_evidence_anchors_lookup",
        "evidence_anchors",
        ["engagement_id", "anchor_type", "created_at"],
        unique=False,
    )

    op.create_table(
        "evidence_blobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("blob_kind", sa.String(length=64), nullable=False),
        sa.Column("original_filename", sa.String(length=512), nullable=True),
        sa.Column("media_type", sa.String(length=255), nullable=True),
        sa.Column("storage_uri", sa.String(length=1024), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("byte_size", sa.BigInteger(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_evidence_blobs"),
    )
    op.create_index("ix_evidence_blobs_sha256", "evidence_blobs", ["sha256"], unique=False)

    op.create_table(
        "tool_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tool_name", sa.String(length=64), nullable=False),
        sa.Column("tool_version", sa.String(length=64), nullable=True),
        sa.Column("parser_name", sa.String(length=128), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("exit_status", sa.Integer(), nullable=True),
        sa.Column("target_summary", sa.String(length=512), nullable=True),
        sa.Column("command_redacted", sa.Text(), nullable=True),
        sa.Column("source_blob_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("raw_log_blob_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("parsed_summary", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["raw_log_blob_id"], ["evidence_blobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_blob_id"], ["evidence_blobs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_tool_runs"),
    )
    op.create_index("ix_tool_runs_tool_name", "tool_runs", ["tool_name"], unique=False)
    op.create_index("ix_tool_runs_tool_started", "tool_runs", ["tool_name", "started_at"], unique=False)

    op.create_table(
        "http_exchanges",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tool_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_blob_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("web_app_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("endpoint_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("auth_context_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("request_method", sa.String(length=16), nullable=False),
        sa.Column("scheme", sa.String(length=8), nullable=False),
        sa.Column("host", sa.String(length=255), nullable=False),
        sa.Column("port", sa.Integer(), nullable=False),
        sa.Column("raw_path", sa.String(length=2048), nullable=False),
        sa.Column("raw_query", sa.Text(), nullable=True),
        sa.Column("request_headers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("request_body_blob_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("response_status_code", sa.Integer(), nullable=True),
        sa.Column("response_headers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("response_body_blob_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("duration_ms", sa.BigInteger(), nullable=True),
        sa.Column("remote_ip", postgresql.INET(), nullable=True),
        sa.Column("transport_meta", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["auth_context_id"], ["auth_contexts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["request_body_blob_id"], ["evidence_blobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["response_body_blob_id"], ["evidence_blobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_blob_id"], ["evidence_blobs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["tool_run_id"], ["tool_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_http_exchanges"),
    )
    op.create_index("ix_http_exchanges_auth_context_id", "http_exchanges", ["auth_context_id"], unique=False)
    op.create_index("ix_http_exchanges_endpoint_id", "http_exchanges", ["endpoint_id"], unique=False)
    op.create_index("ix_http_exchanges_engagement_id", "http_exchanges", ["engagement_id"], unique=False)
    op.create_index("ix_http_exchanges_host", "http_exchanges", ["host"], unique=False)
    op.create_index("ix_http_exchanges_occurred_at", "http_exchanges", ["occurred_at"], unique=False)
    op.create_index("ix_http_exchanges_response_status_code", "http_exchanges", ["response_status_code"], unique=False)
    op.create_index("ix_http_exchanges_tool_run_id", "http_exchanges", ["tool_run_id"], unique=False)
    op.create_index("ix_http_exchanges_web_app_id", "http_exchanges", ["web_app_id"], unique=False)
    op.create_index(
        "ix_http_exchanges_status",
        "http_exchanges",
        ["engagement_id", "response_status_code", "occurred_at"],
        unique=False,
    )
    op.create_index(
        "ix_http_exchanges_host_path",
        "http_exchanges",
        ["engagement_id", "host", "raw_path"],
        unique=False,
    )

    op.create_table(
        "endpoints",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("web_app_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("method", sa.String(length=16), nullable=False),
        sa.Column("path_template", sa.String(length=1024), nullable=False),
        sa.Column("normalization_version", sa.Integer(), nullable=False),
        sa.Column("query_keys", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("template_hints", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("first_seen_exchange_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["first_seen_exchange_id"], ["http_exchanges.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["web_app_id"], ["web_apps.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_endpoints"),
        sa.UniqueConstraint(
            "engagement_id",
            "web_app_id",
            "method",
            "path_template",
            name="uq_endpoints_scope",
        ),
    )
    op.create_index("ix_endpoints_engagement_id", "endpoints", ["engagement_id"], unique=False)
    op.create_index("ix_endpoints_web_app_id", "endpoints", ["web_app_id"], unique=False)
    op.create_index(
        "ix_endpoints_lookup",
        "endpoints",
        ["engagement_id", "web_app_id", "method", "path_template"],
        unique=False,
    )

    op.create_table(
        "checklist_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("test_objective", sa.Text(), nullable=True),
        sa.Column("guidance", sa.Text(), nullable=True),
        sa.Column("reference_links", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_checklist_items"),
        sa.UniqueConstraint("code", name="uq_checklist_items_code"),
    )

    op.create_table(
        "taxonomy_terms",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("taxonomy", taxonomy_type, nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_taxonomy_terms"),
        sa.UniqueConstraint("taxonomy", "code", name="uq_taxonomy_terms_taxonomy_code"),
    )

    op.create_table(
        "engagement_checklist_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("checklist_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("endpoint_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("auth_context_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("status", checklist_status, nullable=False),
        sa.Column("primary_evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("analyst_notes", sa.Text(), nullable=True),
        sa.Column("evidence_summary", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["auth_context_id"], ["auth_contexts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["checklist_item_id"], ["checklist_items.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["endpoint_id"], ["endpoints.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["engagement_id", "primary_evidence_id"],
            ["evidence_anchors.engagement_id", "evidence_anchors.id"],
            name="fk_engagement_checklist_items_primary_evidence",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_engagement_checklist_items"),
    )
    op.create_index(
        "ix_engagement_checklist_items_status",
        "engagement_checklist_items",
        ["engagement_id", "status", "checklist_item_id"],
        unique=False,
    )
    op.create_index(
        "ix_engagement_checklist_items_scope",
        "engagement_checklist_items",
        ["engagement_id", "endpoint_id", "auth_context_id"],
        unique=False,
    )
    op.execute(
        """
        CREATE UNIQUE INDEX ux_engagement_checklist_items_scope
        ON engagement_checklist_items (
          engagement_id,
          checklist_item_id,
          COALESCE(endpoint_id, '00000000-0000-0000-0000-000000000000'::uuid),
          COALESCE(auth_context_id, '00000000-0000-0000-0000-000000000000'::uuid)
        )
        """
    )

    op.create_table(
        "findings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("endpoint_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("auth_context_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("finding_type", sa.String(length=128), nullable=True),
        sa.Column("severity", finding_severity, nullable=False),
        sa.Column("confidence", sa.Numeric(3, 2), nullable=True),
        sa.Column("status", finding_status, nullable=False),
        sa.Column("primary_evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("detail", sa.Text(), nullable=True),
        sa.Column("remediation", sa.Text(), nullable=True),
        sa.Column("dedupe_key", sa.String(length=255), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["auth_context_id"], ["auth_contexts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["endpoint_id"], ["endpoints.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["engagement_id", "primary_evidence_id"],
            ["evidence_anchors.engagement_id", "evidence_anchors.id"],
            name="fk_findings_primary_evidence",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_findings"),
    )
    op.create_index("ix_findings_dedupe_key", "findings", ["dedupe_key"], unique=False)
    op.create_index(
        "ix_findings_status_severity",
        "findings",
        ["engagement_id", "status", "severity", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_findings_scope",
        "findings",
        ["engagement_id", "endpoint_id", "auth_context_id"],
        unique=False,
    )
    op.execute(
        "CREATE UNIQUE INDEX ux_findings_dedupe ON findings (engagement_id, dedupe_key) WHERE dedupe_key IS NOT NULL"
    )

    op.create_table(
        "attack_plan_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("engagement_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("checklist_item_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("endpoint_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("auth_context_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("seed_evidence_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("objective", sa.Text(), nullable=False),
        sa.Column("guidance", sa.Text(), nullable=False),
        sa.Column("sequence_no", sa.Integer(), nullable=False),
        sa.Column("status", attack_step_status, nullable=False),
        sa.Column("prerequisites", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["auth_context_id"], ["auth_contexts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["checklist_item_id"], ["checklist_items.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["endpoint_id"], ["endpoints.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["engagement_id"], ["engagements.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seed_evidence_id"], ["evidence_anchors.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_attack_plan_steps"),
    )
    op.create_index(
        "ix_attack_plan_steps_sequence",
        "attack_plan_steps",
        ["engagement_id", "sequence_no"],
        unique=False,
    )

    op.create_table(
        "endpoint_taxonomy_tags",
        sa.Column("endpoint_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("taxonomy_term_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source", tag_source, nullable=False),
        sa.Column("confidence", sa.Numeric(3, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["endpoint_id"], ["endpoints.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["taxonomy_term_id"], ["taxonomy_terms.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("endpoint_id", "taxonomy_term_id", name="pk_endpoint_taxonomy_tags"),
    )
    op.create_index(
        "ix_endpoint_taxonomy_tags_term",
        "endpoint_taxonomy_tags",
        ["taxonomy_term_id", "endpoint_id"],
        unique=False,
    )

    op.create_table(
        "finding_taxonomy_tags",
        sa.Column("finding_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("taxonomy_term_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source", tag_source, nullable=False),
        sa.Column("confidence", sa.Numeric(3, 2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["taxonomy_term_id"], ["taxonomy_terms.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("finding_id", "taxonomy_term_id", name="pk_finding_taxonomy_tags"),
    )
    op.create_index(
        "ix_finding_taxonomy_tags_term",
        "finding_taxonomy_tags",
        ["taxonomy_term_id", "finding_id"],
        unique=False,
    )

    op.create_table(
        "engagement_checklist_evidence",
        sa.Column("engagement_checklist_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relation_type", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(
            ["engagement_checklist_item_id"],
            ["engagement_checklist_items.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint(
            "engagement_checklist_item_id",
            "evidence_id",
            name="pk_engagement_checklist_evidence",
        ),
    )

    op.create_table(
        "finding_evidence",
        sa.Column("finding_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relation_type", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["finding_id"], ["findings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("finding_id", "evidence_id", name="pk_finding_evidence"),
    )

    op.create_table(
        "attack_plan_step_evidence",
        sa.Column("attack_plan_step_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("evidence_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("relation_type", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["attack_plan_step_id"], ["attack_plan_steps.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence_anchors.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint(
            "attack_plan_step_id",
            "evidence_id",
            name="pk_attack_plan_step_evidence",
        ),
    )

    op.create_foreign_key(
        "fk_http_exchanges_endpoint_id_endpoints",
        "http_exchanges",
        "endpoints",
        ["endpoint_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_http_exchanges_web_app_id_web_apps",
        "http_exchanges",
        "web_apps",
        ["web_app_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_http_exchanges_web_app_id_web_apps", "http_exchanges", type_="foreignkey")
    op.drop_constraint("fk_http_exchanges_endpoint_id_endpoints", "http_exchanges", type_="foreignkey")

    op.drop_table("attack_plan_step_evidence")
    op.drop_table("finding_evidence")
    op.drop_table("engagement_checklist_evidence")
    op.drop_index("ix_finding_taxonomy_tags_term", table_name="finding_taxonomy_tags")
    op.drop_table("finding_taxonomy_tags")
    op.drop_index("ix_endpoint_taxonomy_tags_term", table_name="endpoint_taxonomy_tags")
    op.drop_table("endpoint_taxonomy_tags")
    op.drop_index("ix_attack_plan_steps_sequence", table_name="attack_plan_steps")
    op.drop_table("attack_plan_steps")
    op.execute("DROP INDEX IF EXISTS ux_findings_dedupe")
    op.drop_index("ix_findings_scope", table_name="findings")
    op.drop_index("ix_findings_status_severity", table_name="findings")
    op.drop_index("ix_findings_dedupe_key", table_name="findings")
    op.drop_table("findings")
    op.execute("DROP INDEX IF EXISTS ux_engagement_checklist_items_scope")
    op.drop_index("ix_engagement_checklist_items_scope", table_name="engagement_checklist_items")
    op.drop_index("ix_engagement_checklist_items_status", table_name="engagement_checklist_items")
    op.drop_table("engagement_checklist_items")
    op.drop_table("taxonomy_terms")
    op.drop_table("checklist_items")
    op.drop_index("ix_endpoints_lookup", table_name="endpoints")
    op.drop_index("ix_endpoints_web_app_id", table_name="endpoints")
    op.drop_index("ix_endpoints_engagement_id", table_name="endpoints")
    op.drop_table("endpoints")
    op.drop_index("ix_http_exchanges_host_path", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_status", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_web_app_id", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_tool_run_id", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_response_status_code", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_occurred_at", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_host", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_engagement_id", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_endpoint_id", table_name="http_exchanges")
    op.drop_index("ix_http_exchanges_auth_context_id", table_name="http_exchanges")
    op.drop_table("http_exchanges")
    op.drop_index("ix_tool_runs_tool_started", table_name="tool_runs")
    op.drop_index("ix_tool_runs_tool_name", table_name="tool_runs")
    op.drop_table("tool_runs")
    op.drop_index("ix_evidence_blobs_sha256", table_name="evidence_blobs")
    op.drop_table("evidence_blobs")
    op.drop_index("ix_evidence_anchors_lookup", table_name="evidence_anchors")
    op.drop_index("ix_evidence_anchors_engagement_id", table_name="evidence_anchors")
    op.drop_index("ix_evidence_anchors_anchor_type", table_name="evidence_anchors")
    op.drop_table("evidence_anchors")
    op.drop_index("ix_auth_contexts_engagement_role", table_name="auth_contexts")
    op.drop_index("ix_auth_contexts_role", table_name="auth_contexts")
    op.drop_index("ix_auth_contexts_engagement_id", table_name="auth_contexts")
    op.drop_table("auth_contexts")
    op.drop_index("ix_web_apps_service_id", table_name="web_apps")
    op.drop_index("ix_web_apps_host_header", table_name="web_apps")
    op.drop_table("web_apps")
    op.drop_index("ix_services_port", table_name="services")
    op.drop_index("ix_services_asset_id", table_name="services")
    op.drop_table("services")
    op.drop_index("ix_engagement_assets_scope", table_name="engagement_assets")
    op.drop_index("ix_engagement_assets_engagement_id", table_name="engagement_assets")
    op.drop_index("ix_engagement_assets_asset_id", table_name="engagement_assets")
    op.drop_table("engagement_assets")
    op.drop_table("assets")
    op.drop_index("ix_engagements_status", table_name="engagements")
    op.drop_table("engagements")

    bind = op.get_bind()
    for enum_name in (
        "attack_step_status",
        "finding_status",
        "finding_severity",
        "tag_source",
        "taxonomy_type",
        "checklist_status",
        "evidence_type",
        "auth_role",
        "transport_protocol",
        "asset_type",
        "engagement_status",
    ):
        postgresql.ENUM(name=enum_name).drop(bind, checkfirst=True)
