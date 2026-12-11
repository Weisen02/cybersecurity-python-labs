from typing import Any

import pytest

from labs.lab04 import analysis

CVE_ID = "CVE-2099-10001"
VARIANT = 6


@pytest.mark.parametrize(
    ("score", "integrityImpact", "expected_decision"),
    [
        (6.9, "HIGH", "other"),
        (7.0, "HIGH", "review"),
        (7.1, "HIGH", "review"),
        (9.8, "LOW", "other"),
    ],
)
def test_variant_rule_boundaries(
    sample_payload: dict[str, Any],
    score: float,
    integrityImpact: str,
    expected_decision: str,
) -> None:
    cvss_data = sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][
        0
    ]["cvssData"]
    cvss_data["baseScore"] = score
    cvss_data["integrityImpact"] = integrityImpact

    record = analysis.extract_record(sample_payload, CVE_ID)
    report = analysis.build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == expected_decision


def test_not_found() -> None:
    payload = {"vulnerabilities": []}
    record = analysis.extract_record(payload, CVE_ID)
    report = analysis.build_report(record, CVE_ID, VARIANT)

    assert record is None
    assert report["decision"] == "not_found"
    assert report["score"] is None
    assert report["observed"] is None


def test_rejected_ignores_score(sample_payload: dict[str, Any]) -> None:
    sample_payload["vulnerabilities"][0]["cve"]["vulnStatus"] = "Rejected"
    record = analysis.extract_record(sample_payload, CVE_ID)
    report = analysis.build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "rejected"
    assert report["vuln_status"] == "Rejected"
    assert report["score"] is None
    assert report["observed"] is None


def test_missing_score_gives_insufficient_data(sample_payload: dict[str, Any]) -> None:
    del sample_payload["vulnerabilities"][0]["cve"]["metrics"]
    record = analysis.extract_record(sample_payload, CVE_ID)
    report = analysis.build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "insufficient_data"
    assert report["score"] is None


def test_missing_variant_field_gives_insufficient_data(
    sample_payload: dict[str, Any],
) -> None:
    cvss_data = sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][
        0
    ]["cvssData"]
    del cvss_data["integrityImpact"]

    record = analysis.extract_record(sample_payload, CVE_ID)
    report = analysis.build_report(record, CVE_ID, VARIANT)

    assert report["decision"] == "insufficient_data"
    assert report["observed"] is None


@pytest.mark.parametrize("bad_value", [None, 123, "INTERNET"])
def test_invalid_variant_field_raises_value_error(
    sample_payload: dict[str, Any], bad_value: Any
) -> None:
    cvss_data = sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][
        0
    ]["cvssData"]
    cvss_data["integrityImpact"] = bad_value

    record = analysis.extract_record(sample_payload, CVE_ID)
    with pytest.raises(ValueError):
        analysis.build_report(record, CVE_ID, VARIANT)


def test_primary_metric_priority_over_secondary(sample_payload: dict[str, Any]) -> None:
    primary = sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][0]
    secondary = {
        "source": "secondary@example.com",
        "type": "Secondary",
        "cvssData": {
            "version": "3.1",
            "baseScore": 4.0,
            "integrityImpact": "LOW",
        },
    }
    sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"] = [
        secondary,
        primary,
    ]

    record = analysis.extract_record(sample_payload, CVE_ID)
    assert record is not None
    assert record["score"] == 9.8
    assert record["score_source"] == "nvd@nist.gov"


def test_fallback_to_first_metric_when_no_primary(
    sample_payload: dict[str, Any],
) -> None:
    first_secondary = {
        "source": "first@example.com",
        "type": "Secondary",
        "cvssData": {"version": "3.1", "baseScore": 5.5, "integrityImpact": "LOW"},
    }
    second_secondary = {
        "source": "second@example.com",
        "type": "Secondary",
        "cvssData": {"version": "3.1", "baseScore": 8.0, "integrityImpact": "HIGH"},
    }
    sample_payload["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"] = [
        first_secondary,
        second_secondary,
    ]

    record = analysis.extract_record(sample_payload, CVE_ID)
    assert record is not None
    assert record["score"] == 5.5
    assert record["score_source"] == "first@example.com"
