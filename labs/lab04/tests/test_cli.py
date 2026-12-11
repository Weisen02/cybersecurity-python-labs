import json
from pathlib import Path
from typing import Any

import pytest

from labs.lab04 import main as cli_main


def test_cli_local_input_success(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    sample_payload: dict[str, Any],
) -> None:
    json_file = tmp_path / "sample.json"
    json_file.write_text(json.dumps(sample_payload), encoding="utf-8")

    monkeypatch.setattr(cli_main, "VARIANT_NUMBER", 1)

    def fail_if_called(cve_id: str) -> Any:
        raise AssertionError("Мережевий запит не має виконуватись у локальному режимі")

    monkeypatch.setattr(cli_main.api_client, "fetch_response", fail_if_called)

    exit_code = cli_main.main(["--cve", "CVE-2099-10001", "--input", str(json_file)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert captured.err == ""
    report = json.loads(captured.out)
    assert report["cve_id"] == "CVE-2099-10001"
    assert report["decision"] == "review"


def test_cli_invalid_json_file(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad_file = tmp_path / "broken.json"
    bad_file.write_text("{not valid json", encoding="utf-8")
    monkeypatch.setattr(cli_main, "VARIANT_NUMBER", 1)

    exit_code = cli_main.main(["--cve", "CVE-2099-10001", "--input", str(bad_file)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert captured.err != ""


def test_cli_missing_file(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    missing_file = tmp_path / "does_not_exist.json"
    monkeypatch.setattr(cli_main, "VARIANT_NUMBER", 6)

    exit_code = cli_main.main(["--cve", "CVE-2099-10001", "--input", str(missing_file)])
    captured = capsys.readouterr()

    assert exit_code == 1
    assert captured.out == ""
    assert captured.err != ""


def test_cli_invalid_cve_format(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli_main, "VARIANT_NUMBER", 6)

    exit_code = cli_main.main(["--cve", "cve-2099-10001"])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.err != ""


def test_cli_invalid_variant_number(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cli_main, "VARIANT_NUMBER", True)

    exit_code = cli_main.main(["--cve", "CVE-2099-10001"])
    captured = capsys.readouterr()

    assert exit_code == 2
    assert captured.err != ""
