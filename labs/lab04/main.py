import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import requests

from labs.lab04 import analysis, api_client
from shared.student import VARIANT_NUMBER

CVE_PATTERN = re.compile(r"CVE-[0-9]{4}-[0-9]{4,}")


def load_response(path: str | Path) -> Any:
    file_path = Path(path)
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def _is_valid_variant(variant: Any) -> bool:
    return (
        isinstance(variant, int)
        and not isinstance(variant, bool)
        and 1 <= variant <= 15
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Отримання та аналіз запису CVE з NVD API 2.0."
    )
    parser.add_argument(
        "--cve",
        required=True,
        help="Ідентифікатор CVE у форматі CVE-YYYY-NNNN (регістр має значення).",
    )
    parser.add_argument(
        "--input",
        dest="input_path",
        default=None,
        help="Шлях до локального JSON-файла з відповіддю NVD (без мережевих запитів).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if not _is_valid_variant(VARIANT_NUMBER):
        print(
            "Помилка конфігурації: номер варіанта має бути цілим числом від 1 до 15.",
            file=sys.stderr,
        )
        return 2

    parser = _build_parser()
    args = parser.parse_args(argv)

    cve_id: str = args.cve
    if not CVE_PATTERN.fullmatch(cve_id):
        print(
            "Помилка аргументу: --cve має відповідати формату CVE-YYYY-NNNN.",
            file=sys.stderr,
        )
        return 2

    try:
        if args.input_path is not None:
            payload = load_response(args.input_path)
        else:
            payload = api_client.fetch_response(cve_id)
    except (OSError, UnicodeDecodeError):
        print("Помилка читання локального файла відповіді.", file=sys.stderr)
        return 1
    except (requests.exceptions.JSONDecodeError, json.JSONDecodeError):
        print("Помилка декодування JSON: отримано некоректний формат.", file=sys.stderr)
        return 1
    except requests.exceptions.Timeout:
        print(
            "Мережева помилка: перевищено час очікування відповіді від NVD API.",
            file=sys.stderr,
        )
        return 1
    except requests.exceptions.ConnectionError:
        print(
            "Мережева помилка: не вдалося встановити з'єднання з NVD API.",
            file=sys.stderr,
        )
        return 1
    except requests.exceptions.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "невідомий"
        print(
            f"HTTP-помилка під час звернення до NVD API (статус: {status}).",
            file=sys.stderr,
        )
        return 1
    except api_client.UnexpectedStatusError as exc:
        print(
            f"Неочікуваний HTTP-статус відповіді від NVD API (статус: {exc.status_code}).",
            file=sys.stderr,
        )
        return 1
    except requests.exceptions.RequestException:
        print("Мережева помилка під час виконання запиту до NVD API.", file=sys.stderr)
        return 1

    try:
        record = analysis.extract_record(payload, cve_id)
        report = analysis.build_report(record, cve_id, VARIANT_NUMBER)
    except ValueError as exc:
        print(f"Помилка структури даних: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
