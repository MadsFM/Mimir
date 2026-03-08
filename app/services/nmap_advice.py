from __future__ import annotations

from datetime import datetime, timezone
from html import unescape
import re
from typing import Literal
from xml.etree import ElementTree

from pydantic import BaseModel, Field


WEB_PORT_HINTS = {80, 81, 443, 3000, 3001, 5000, 8000, 8080, 8443, 8888}
DATABASE_PORT_HINTS = {1433, 1521, 27017, 3306, 5432, 6379, 9200}
REMOTE_ADMIN_PORT_HINTS = {22, 2375, 2376, 3389, 5900, 6443}

WSTG_WEB_CORE = [
    "WSTG-INFO",
    "WSTG-CONF",
    "WSTG-ATHN",
    "WSTG-ATHZ",
    "WSTG-SESS",
    "WSTG-INPV",
    "WSTG-ERRH",
    "WSTG-CRYP",
]

_XML_BLOCK_PATTERN = re.compile(r"<\?xml[\s\S]*</nmaprun>")


class NmapPortObservation(BaseModel):
    host: str
    protocol: str
    port: int
    state: str
    service_name: str | None = None
    normalized_service: str | None = None
    product: str | None = None
    version: str | None = None
    tunnel: str | None = None
    fingerprint: str | None = None
    script_ids: list[str] = Field(default_factory=list)
    is_web: bool = False


class NmapScanSummary(BaseModel):
    """High-level scan metadata used for dashboard summaries."""

    tool_name: str = "nmap"
    tool_version: str | None = None
    command: str | None = None
    started_at: datetime | None = None
    hosts_total: int = 0
    hosts_up: int = 0
    open_port_count: int = 0


class NmapAdvice(BaseModel):
    category: Literal[
        "web_testing",
        "service_exposure",
        "remote_admin",
        "database_exposure",
        "discovery",
        "hardening",
    ]
    priority: Literal["low", "medium", "high"]
    title: str
    rationale: str
    actions: list[str]
    related_ports: list[int] = Field(default_factory=list)
    wstg_focus: list[str] = Field(default_factory=list)


class NmapAdviceResult(BaseModel):
    """Structured Nmap analysis result used by API responses."""

    summary: NmapScanSummary
    observations: list[NmapPortObservation]
    advice: list[NmapAdvice]


def build_nmap_advice(scan_content: str) -> NmapAdviceResult:
    """Parse Nmap output and generate advisory guidance."""

    summary = parse_nmap_scan(scan_content)
    observations = extract_open_port_observations(scan_content)
    advice = generate_nmap_advice(observations)
    return NmapAdviceResult(summary=summary, observations=observations, advice=advice)


def parse_nmap_scan(scan_content: str) -> NmapScanSummary:
    """Parse Nmap scan metadata and return a summary object."""

    observations = extract_open_port_observations(scan_content)
    xml_text = _extract_xml_payload(scan_content)
    root = ElementTree.fromstring(xml_text)

    started_at = _parse_unix_ts(root.attrib.get("start"))
    tool_version = root.attrib.get("version")
    command = unescape(root.attrib.get("args", "")) or None

    hosts_total = 0
    hosts_up = 0
    for host_el in root.findall("host"):
        hosts_total += 1
        status = host_el.find("status")
        host_state = status.attrib.get("state") if status is not None else None
        if host_state == "up":
            hosts_up += 1

    return NmapScanSummary(
        tool_version=tool_version,
        command=command,
        started_at=started_at,
        hosts_total=hosts_total,
        hosts_up=hosts_up,
        open_port_count=len(observations),
    )


def extract_open_port_observations(scan_content: str) -> list[NmapPortObservation]:
    """Extract open-port observations from Nmap output.

    Only ports reported with state='open' are returned.
    """
    xml_text = _extract_xml_payload(scan_content)
    root = ElementTree.fromstring(xml_text)

    open_ports: list[NmapPortObservation] = []
    for host_el in root.findall("host"):
        host_label = _extract_host_label(host_el)
        ports_el = host_el.find("ports")
        if ports_el is None:
            continue

        for port_el in ports_el.findall("port"):
            state_el = port_el.find("state")
            if state_el is None or state_el.attrib.get("state") != "open":
                continue

            port_number = int(port_el.attrib["portid"])
            service_el = port_el.find("service")
            service_name = service_el.attrib.get("name") if service_el is not None else None
            product = service_el.attrib.get("product") if service_el is not None else None
            version = service_el.attrib.get("version") if service_el is not None else None
            tunnel = service_el.attrib.get("tunnel") if service_el is not None else None
            fingerprint = service_el.attrib.get("servicefp") if service_el is not None else None

            script_ids = [script.attrib.get("id", "") for script in port_el.findall("script")]
            filtered_script_ids = [script_id for script_id in script_ids if script_id]
            normalized_service = _normalize_service(
                port=port_number,
                service_name=service_name,
                tunnel=tunnel,
                fingerprint=fingerprint,
                script_ids=filtered_script_ids,
            )
            is_web = _is_probable_web_service(
                port=port_number,
                normalized_service=normalized_service,
                service_name=service_name,
                fingerprint=fingerprint,
                script_ids=filtered_script_ids,
            )

            open_ports.append(
                NmapPortObservation(
                    host=host_label,
                    protocol=port_el.attrib.get("protocol", "tcp"),
                    port=port_number,
                    state=state_el.attrib.get("state", "open"),
                    service_name=service_name,
                    normalized_service=normalized_service,
                    product=product,
                    version=version,
                    tunnel=tunnel,
                    fingerprint=fingerprint,
                    script_ids=filtered_script_ids,
                    is_web=is_web,
                )
            )

    return open_ports


def generate_nmap_advice(observations: list[NmapPortObservation]) -> list[NmapAdvice]:
    """Generate methodology-driven guidance from open-port observations."""

    advice: list[NmapAdvice] = []
    ports = observations

    if not ports:
        return advice

    web_ports = sorted(
        {
            port.port
            for port in ports
            if port.is_web or port.normalized_service in {"http", "https"}
        }
    )
    if web_ports:
        advice.append(
            NmapAdvice(
                category="web_testing",
                priority="high",
                title="Run full web security test plan on exposed HTTP services",
                rationale=(
                    "Nmap indicates one or more web-exposed services. Prioritize WSTG-aligned "
                    "coverage before exploit-specific checks."
                ),
                actions=[
                    "Map all reachable routes and auth contexts for each web port.",
                    "Run baseline WSTG checklist status tracking for each endpoint group.",
                    "Tag discovered attack surface with OWASP Top 10 and PortSwigger categories.",
                ],
                related_ports=web_ports,
                wstg_focus=WSTG_WEB_CORE,
            )
        )

    database_ports = sorted({port.port for port in ports if port.port in DATABASE_PORT_HINTS})
    if database_ports:
        advice.append(
            NmapAdvice(
                category="database_exposure",
                priority="high",
                title="Validate database service exposure and auth boundaries",
                rationale=(
                    "Database-like ports are reachable. Confirm whether exposure is intentional "
                    "and enforce network/auth segmentation."
                ),
                actions=[
                    "Verify exposure is in engagement scope and required for business flow.",
                    "Test authentication, least privilege, and default-credential resistance.",
                    "Record service-to-asset ownership and access-control assumptions as evidence.",
                ],
                related_ports=database_ports,
                wstg_focus=["WSTG-CONF", "WSTG-ATHN", "WSTG-ATHZ"],
            )
        )

    remote_admin_ports = sorted({port.port for port in ports if port.port in REMOTE_ADMIN_PORT_HINTS})
    if remote_admin_ports:
        advice.append(
            NmapAdvice(
                category="remote_admin",
                priority="high",
                title="Assess remote administration attack surface",
                rationale=(
                    "Administrative service ports are open. These are high-impact paths for "
                    "privilege escalation and lateral movement."
                ),
                actions=[
                    "Confirm administrative interfaces are restricted to authorized networks.",
                    "Review MFA/strong-auth requirements and lockout controls.",
                    "Add focused checks for horizontal/vertical auth bypass where applicable.",
                ],
                related_ports=remote_admin_ports,
                wstg_focus=["WSTG-CONF", "WSTG-ATHN", "WSTG-ATHZ"],
            )
        )

    non_web_open_ports = sorted(
        {
            port.port
            for port in ports
            if (not port.is_web and port.normalized_service not in {"http", "https"})
            and port.port not in DATABASE_PORT_HINTS
            and port.port not in REMOTE_ADMIN_PORT_HINTS
        }
    )
    if non_web_open_ports:
        advice.append(
            NmapAdvice(
                category="service_exposure",
                priority="medium",
                title="Review non-web open services for unnecessary exposure",
                rationale=(
                    "Open ports beyond the web stack expand attack surface and may bypass web-layer controls."
                ),
                actions=[
                    "Confirm each service has a business owner and explicit security controls.",
                    "Document expected auth model and verify it under each auth context.",
                    "Create follow-up reconnaissance tasks for unknown/ambiguous service fingerprints.",
                ],
                related_ports=non_web_open_ports,
                wstg_focus=["WSTG-INFO", "WSTG-CONF"],
            )
        )

    advice.append(
        NmapAdvice(
            category="hardening",
            priority="medium",
            title="Anchor scan evidence to engagement coverage tracking",
            rationale=(
                "Nmap results should feed methodology coverage rather than remain standalone output."
            ),
            actions=[
                "Link this scan to a ToolRun and preserve raw XML as EvidenceBlob.",
                "Map detected services into Asset/Service/WebApp inventory records.",
                "Create or update AttackPlanStep items based on the advice categories above.",
            ],
            related_ports=sorted({port.port for port in ports}),
            wstg_focus=[],
        )
    )

    return advice


def _extract_xml_payload(raw_content: str) -> str:
    """Extract normalized XML from raw Nmap export content."""

    content = raw_content.strip()

    if content.startswith("{\\rtf"):
        match = _XML_BLOCK_PATTERN.search(content)
        if not match:
            raise ValueError("Could not locate XML payload inside RTF-wrapped scan content")
        content = match.group(0)

    content = re.sub(r"\\\r?\n", "\n", content)
    content = "\n".join(line.rstrip("\\") for line in content.splitlines())

    return content.strip()


def _extract_host_label(host_el: ElementTree.Element) -> str:
    """Select the best available host identifier from Nmap host data."""

    hostnames_el = host_el.find("hostnames")
    if hostnames_el is not None:
        for hostname_el in hostnames_el.findall("hostname"):
            name = hostname_el.attrib.get("name")
            if name:
                return name

    for addr_el in host_el.findall("address"):
        if addr_el.attrib.get("addr"):
            return addr_el.attrib["addr"]

    return "unknown-host"


def _is_probable_web_service(
    port: int,
    normalized_service: str | None,
    service_name: str | None,
    fingerprint: str | None,
    script_ids: list[str],
) -> bool:
    """Heuristic to identify web-like services from scan details."""

    if normalized_service in {"http", "https"}:
        return True

    if port in WEB_PORT_HINTS:
        return True

    if service_name and "http" in service_name.lower():
        return True

    if fingerprint and "HTTP/" in fingerprint:
        return True

    if any(script_id.startswith("http-") for script_id in script_ids):
        return True

    return False


def _normalize_service(
    port: int,
    service_name: str | None,
    tunnel: str | None,
    fingerprint: str | None,
    script_ids: list[str],
) -> str | None:
    """Return Mimir's best-effort normalized service protocol for an observed port."""

    raw_service = service_name.strip() if service_name else None
    raw_service_lower = raw_service.lower() if raw_service else None

    http_signal = False
    if raw_service_lower and "http" in raw_service_lower:
        http_signal = True
    if fingerprint and "HTTP/" in fingerprint.upper():
        http_signal = True
    if any(script_id.startswith("http-") for script_id in script_ids):
        http_signal = True

    if http_signal:
        if (tunnel and tunnel.lower() == "ssl") or (raw_service_lower and "https" in raw_service_lower):
            return "https"
        return "http"

    if port in WEB_PORT_HINTS and raw_service_lower in {None, "unknown"}:
        return "https" if tunnel and tunnel.lower() == "ssl" else "http"

    return raw_service


def _parse_unix_ts(value: str | None) -> datetime | None:
    """Convert UNIX timestamp strings to timezone-aware datetimes."""

    if value is None:
        return None

    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc)
    except (TypeError, ValueError):
        return None
