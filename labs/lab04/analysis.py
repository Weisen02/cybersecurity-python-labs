import math
from typing import Any

VARIANT_RULES: dict[int, dict[str, Any]] = {
    1: {"threshold": 7.0, "field": "attackVector", "expected": "NETWORK"},
    2: {"threshold": 8.0, "field": "attackComplexity", "expected": "LOW"},
    3: {"threshold": 7.0, "field": "privilegesRequired", "expected": "NONE"},
    4: {"threshold": 8.0, "field": "userInteraction", "expected": "NONE"},
    5: {"threshold": 7.0, "field": "confidentialityImpact", "expected": "HIGH"},
    6: {"threshold": 7.0, "field": "integrityImpact", "expected": "HIGH"},
    7: {"threshold": 7.0, "field": "availabilityImpact", "expected": "HIGH"},
    8: {"threshold": 9.0, "field": "scope", "expected": "CHANGED"},
    9: {"threshold": 5.0, "field": "attackVector", "expected": "LOCAL"},
    10: {"threshold": 6.0, "field": "privilegesRequired", "expected": "LOW"},
    11: {"threshold": 6.0, "field": "userInteraction", "expected": "REQUIRED"},
    12: {"threshold": 6.0, "field": "confidentialityImpact", "expected": "LOW"},
    13: {"threshold": 6.0, "field": "integrityImpact", "expected": "LOW"},
    14: {"threshold": 6.0, "field": "availabilityImpact", "expected": "LOW"},
    15: {"threshold": 8.0, "field": "attackComplexity", "expected": "HIGH"},
}

ALLOWED_CVSS_VALUES: dict[str, set[str]] = {
    "attackVector": {"NETWORK", "ADJACENT_NETWORK", "LOCAL", "PHYSICAL"},
    "attackComplexity": {"LOW", "HIGH"},
    "privilegesRequired": {"NONE", "LOW", "HIGH"},
    "userInteraction": {"NONE", "REQUIRED"},
    "scope": {"UNCHANGED", "CHANGED"},
    "confidentialityImpact": {"NONE", "LOW", "HIGH"},
    "integrityImpact": {"NONE", "LOW", "HIGH"},
    "availabilityImpact": {"NONE", "LOW", "HIGH"},
}


def _validate_optional_nonempty_str(container: dict[str, Any], key: str) -> str | None:
    if key not in container:
        return None
    value = container[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Поле '{key}' має бути непорожнім рядком.")
    return value


def _extract_english_description(cve: dict[str, Any]) -> str | None:
    if "descriptions" not in cve:
        return None

    descriptions = cve["descriptions"]
    if not isinstance(descriptions, list):
        raise ValueError("Поле 'descriptions' має бути списком.")

    english_description: str | None = None
    for item in descriptions:
        if not isinstance(item, dict):
            raise ValueError("Кожен елемент 'descriptions' має бути словником.")
        lang = item.get("lang")
        value = item.get("value")
        if not isinstance(lang, str) or not isinstance(value, str):
            raise ValueError(
                "Елемент 'descriptions' має містити рядкові поля 'lang' і 'value'."
            )
        if english_description is None and lang == "en" and value.strip():
            english_description = value

    return english_description


def _validate_base_score(cvss_data: dict[str, Any]) -> int | float:
    if "baseScore" not in cvss_data:
        raise ValueError("У cvssData відсутнє обов'язкове поле 'baseScore'.")
    score = cvss_data["baseScore"]
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        raise ValueError("Поле 'baseScore' має бути числом (не bool).")
    if not math.isfinite(score) or not (0.0 <= score <= 10.0):
        raise ValueError(
            "Поле 'baseScore' має бути скінченним числом у межах від 0 до 10."
        )
    return score


def extract_record(payload: Any, cve_id: str) -> dict[str, Any] | None:
    if not isinstance(payload, dict):
        raise ValueError("Відповідь NVD має бути словником.")

    if "vulnerabilities" not in payload or not isinstance(
        payload["vulnerabilities"], list
    ):
        raise ValueError("Поле 'vulnerabilities' має бути списком.")

    vulnerabilities = payload["vulnerabilities"]
    if len(vulnerabilities) == 0:
        return None
    if len(vulnerabilities) > 1:
        raise ValueError("Список 'vulnerabilities' має містити нуль або один елемент.")

    entry = vulnerabilities[0]
    if not isinstance(entry, dict) or not isinstance(entry.get("cve"), dict):
        raise ValueError("Елемент 'vulnerabilities' має містити словник 'cve'.")

    cve = entry["cve"]
    if cve.get("id") != cve_id:
        raise ValueError("Ідентифікатор cve.id не збігається із запитаним CVE.")

    vuln_status = _validate_optional_nonempty_str(cve, "vulnStatus")
    description = _extract_english_description(cve)

    base_record: dict[str, Any] = {
        "description": description,
        "vuln_status": vuln_status,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "cvss_data": None,
    }

    if vuln_status is None or vuln_status == "Rejected":
        return base_record

    if "metrics" not in cve:
        return base_record

    metrics = cve["metrics"]
    if not isinstance(metrics, dict):
        raise ValueError("Поле 'metrics' має бути словником.")

    if "cvssMetricV31" not in metrics:
        return base_record

    cvss_list = metrics["cvssMetricV31"]
    if not isinstance(cvss_list, list):
        raise ValueError("Поле 'cvssMetricV31' має бути списком.")

    if not cvss_list:
        return base_record

    for metric_item in cvss_list:
        if not isinstance(metric_item, dict):
            raise ValueError("Елементи 'cvssMetricV31' мають бути словниками.")

    selected = next(
        (item for item in cvss_list if item.get("type") == "Primary"),
        cvss_list[0],
    )

    cvss_data = selected.get("cvssData")
    if not isinstance(cvss_data, dict):
        raise ValueError("Поле 'cvssData' вибраної оцінки має бути словником.")

    score = _validate_base_score(cvss_data)
    version = _validate_optional_nonempty_str(cvss_data, "version")
    if version is not None and version != "3.1":
        raise ValueError("Поле 'cvssData.version' має дорівнювати '3.1'.")

    vector = _validate_optional_nonempty_str(cvss_data, "vectorString")
    score_source = _validate_optional_nonempty_str(selected, "source")

    base_record.update(
        {
            "cvss_version": version,
            "score": score,
            "score_source": score_source,
            "vector": vector,
            "cvss_data": dict(cvss_data),
        }
    )
    return base_record


def build_report(
    record: dict[str, Any] | None, cve_id: str, variant: int
) -> dict[str, Any]:
    if (
        isinstance(variant, bool)
        or not isinstance(variant, int)
        or variant not in VARIANT_RULES
    ):
        raise ValueError("Номер варіанта має бути цілим числом від 1 до 15.")

    rule = dict(VARIANT_RULES[variant])
    report: dict[str, Any] = {
        "cve_id": cve_id,
        "variant": variant,
        "description": None,
        "vuln_status": None,
        "cvss_version": None,
        "score": None,
        "score_source": None,
        "vector": None,
        "rule": rule,
        "observed": None,
        "decision": "not_found",
    }

    if record is None:
        return report

    report["description"] = record["description"]
    report["vuln_status"] = record["vuln_status"]

    if record["vuln_status"] == "Rejected":
        report["decision"] = "rejected"
        return report

    if (
        record["vuln_status"] is None
        or record["score"] is None
        or record["cvss_data"] is None
    ):
        report["decision"] = "insufficient_data"
        return report

    report["cvss_version"] = record["cvss_version"]
    report["score"] = record["score"]
    report["score_source"] = record["score_source"]
    report["vector"] = record["vector"]

    field_name: str = rule["field"]
    cvss_data: dict[str, Any] = record["cvss_data"]

    if field_name not in cvss_data:
        report["decision"] = "insufficient_data"
        return report

    observed_value = cvss_data[field_name]
    if (
        not isinstance(observed_value, str)
        or observed_value not in ALLOWED_CVSS_VALUES[field_name]
    ):
        raise ValueError(f"Недопустиме значення поля '{field_name}' у cvssData.")

    report["observed"] = observed_value

    if record["score"] >= rule["threshold"] and observed_value == rule["expected"]:
        report["decision"] = "review"
    else:
        report["decision"] = "other"

    return report
