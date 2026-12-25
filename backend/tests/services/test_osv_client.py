import httpx
import pytest

from app.services.osv_client import normalize_version_for_osv, query_osv


def test_normalize_version_for_osv_removes_comparison_prefix() -> None:
    assert normalize_version_for_osv("==1.2.3") == "1.2.3"
    assert normalize_version_for_osv(">=4.5.6") == "4.5.6"


def test_normalize_version_for_osv_rejects_ranges() -> None:
    assert normalize_version_for_osv("^1.2.3 || ^2.0.0") == ""


def _mock_osv(monkeypatch: pytest.MonkeyPatch, status_code: int, vulns: list[dict]) -> list[dict]:
    payloads: list[dict] = []

    def fake_post(self: httpx.Client, url: str, json: dict) -> httpx.Response:
        payloads.append(json)
        return httpx.Response(
            status_code, json={"vulns": vulns}, request=httpx.Request("POST", url)
        )

    monkeypatch.setattr(httpx.Client, "post", fake_post)
    return payloads


def test_query_osv_uses_the_ecosystem_of_the_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    payloads = _mock_osv(monkeypatch, 200, [])

    query_osv("Django", "3.2.5", "pypi")
    query_osv("axios", "0.21.0", "npm")

    assert [payload["package"] for payload in payloads] == [
        {"ecosystem": "PyPI", "name": "django"},
        {"ecosystem": "npm", "name": "axios"},
    ]


def test_query_osv_keeps_the_highest_severity_of_a_repeated_cve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ghsa = {
        "id": "GHSA-8c5j-9r9f-c6w8",
        "aliases": ["CVE-2021-45116"],
        "severity": [{"type": "CVSS_V3", "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N"}],
    }
    pysec = {"id": "PYSEC-2022-2", "aliases": ["CVE-2021-45116", "GHSA-8c5j-9r9f-c6w8"]}

    for vulns in ([ghsa, pysec], [pysec, ghsa]):
        _mock_osv(monkeypatch, 200, vulns)
        findings = query_osv("django", "3.2.5")
        assert findings is not None
        assert [(item.cve_id, item.severity) for item in findings] == [("CVE-2021-45116", "High")]


def test_query_osv_maps_moderate_to_medium(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_osv(
        monkeypatch,
        200,
        [
            {
                "id": "GHSA-cpwx-vrp4-4pq7",
                "severity": [
                    {"type": "CVSS_V4", "score": "CVSS:4.0/AV:L/AC:L/AT:P/PR:L/UI:P/VC:H/VI:H/VA:H"}
                ],
                "database_specific": {"severity": "MODERATE"},
            }
        ],
    )
    findings = query_osv("jinja2", "3.0.1")
    assert findings is not None
    assert findings[0].severity == "Medium"


def test_query_osv_returns_none_when_osv_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_osv(monkeypatch, 503, [])
    assert query_osv("django", "3.2.5") is None
