import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))

from app.services.nmap_advice import extract_open_port_observations


def test_normalized_service_uses_http_evidence_while_preserving_raw_name() -> None:
    scan_xml = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up" />
    <address addr="10.0.0.1" addrtype="ipv4" />
    <ports>
      <port protocol="tcp" portid="3000">
        <state state="open" />
        <service name="ppp" servicefp="HTTP/1.1 200 OK" />
        <script id="http-title" output="ok" />
      </port>
      <port protocol="tcp" portid="22">
        <state state="closed" />
        <service name="ssh" />
      </port>
    </ports>
  </host>
</nmaprun>
"""

    observations = extract_open_port_observations(scan_xml)

    assert len(observations) == 1
    observation = observations[0]
    assert observation.service_name == "ppp"
    assert observation.normalized_service == "http"
    assert observation.is_web is True


def test_normalized_service_falls_back_to_raw_when_no_better_signal() -> None:
    scan_xml = """<?xml version="1.0"?>
<nmaprun>
  <host>
    <status state="up" />
    <address addr="10.0.0.2" addrtype="ipv4" />
    <ports>
      <port protocol="tcp" portid="9999">
        <state state="open" />
        <service name="customsvc" />
      </port>
    </ports>
  </host>
</nmaprun>
"""

    observations = extract_open_port_observations(scan_xml)

    assert len(observations) == 1
    observation = observations[0]
    assert observation.service_name == "customsvc"
    assert observation.normalized_service == "customsvc"
