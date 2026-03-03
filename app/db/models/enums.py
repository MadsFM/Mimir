from enum import Enum


def enum_values(enum_cls: type[Enum]) -> list[str]:
    return [member.value for member in enum_cls]


class EngagementStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    PAUSED = "paused"
    CLOSED = "closed"


class AssetType(str, Enum):
    DOMAIN = "domain"
    HOSTNAME = "hostname"
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    CIDR = "cidr"
    URL = "url"


class TransportProtocol(str, Enum):
    TCP = "tcp"
    UDP = "udp"


class AuthRole(str, Enum):
    ANON = "anon"
    USER = "user"
    MANAGER = "manager"
    ADMIN = "admin"
    SERVICE = "service"


class EvidenceType(str, Enum):
    BLOB = "blob"
    TOOL_RUN = "tool_run"
    HTTP_EXCHANGE = "http_exchange"


class ChecklistStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COVERED = "covered"
    BLOCKED = "blocked"
    NOT_APPLICABLE = "not_applicable"


class TaxonomyType(str, Enum):
    OWASP_TOP10 = "owasp_top10"
    PORTSWIGGER = "portswigger"


class TagSource(str, Enum):
    MANUAL = "manual"
    DERIVED = "derived"
    IMPORTED = "imported"


class FindingSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FindingStatus(str, Enum):
    OPEN = "open"
    TRIAGED = "triaged"
    ACCEPTED_RISK = "accepted_risk"
    FIXED = "fixed"
    INVALID = "invalid"


class AttackStepStatus(str, Enum):
    PLANNED = "planned"
    READY = "ready"
    BLOCKED = "blocked"
    DONE = "done"
    SKIPPED = "skipped"
