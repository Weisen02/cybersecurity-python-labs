from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import pandas as pd

from labs.lab05.analysis import CalculationError, analyze_dataset
from labs.lab05.parsing import PageStructureError, parse_page
from shared.student import VARIANT_NUMBER

EXPECTED_VARIANT = 6
THRESHOLD = 20000
INPUT_FILENAMES = ("page_1.html", "page_2.html")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input-dir",
        type=Path,
        required=True,
        help="Каталог із файлами page_1.html та page_2.html.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Новий або порожній каталог для збереження результатів.",
    )
    return parser


def _validate_output_dir(output_dir: Path) -> None:
    if output_dir.exists():
        if not output_dir.is_dir():
            raise ValueError(
                f"Шлях для результатів '{output_dir}' існує, але не є каталогом."
            )
        if any(output_dir.iterdir()):
            raise ValueError(
                f"Каталог результатів '{output_dir}' не порожній. "
                "Вкажіть новий або порожній каталог, щоб уникнути перезапису."
            )


def _read_and_parse_inputs(input_dir: Path) -> pd.DataFrame:
    if not input_dir.exists() or not input_dir.is_dir():
        raise FileNotFoundError(f"Каталог вхідних даних не знайдено: '{input_dir}'.")

    all_records: list[dict[str, str | int]] = []
    for filename in INPUT_FILENAMES:
        file_path = input_dir / filename
        if not file_path.is_file():
            raise FileNotFoundError(f"Відсутній обов'язковий файл: '{file_path}'.")
        try:
            html_content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise UnicodeDecodeError(
                exc.encoding,
                exc.object,
                exc.start,
                exc.end,
                f"Неправильне кодування UTF-8 у файлі '{file_path}'.",
            ) from exc
        except OSError as exc:
            raise OSError(f"Не вдалося прочитати файл '{file_path}': {exc}") from exc

        all_records.extend(parse_page(html_content, source_file=filename))

    return pd.DataFrame(all_records)


def run_pipeline(input_dir: Path, output_dir: Path) -> None:
    if VARIANT_NUMBER != EXPECTED_VARIANT:
        raise ValueError(
            f"Очікується VARIANT_NUMBER={EXPECTED_VARIANT} у shared/student.py, "
            f"але отримано {VARIANT_NUMBER}."
        )

    _validate_output_dir(output_dir)
    raw_df = _read_and_parse_inputs(input_dir)

    clean_df, rejected_df, group_summary_df, summary_payload = analyze_dataset(
        raw_df=raw_df,
        variant=VARIANT_NUMBER,
        threshold=THRESHOLD,
    )

    if clean_df.empty:
        raise ValueError(
            f"Після очищення даних із '{input_dir}' не залишилося жодного придатного рядка."
        )

    summary_json_text = json.dumps(
        summary_payload,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        clean_df.to_csv(
            output_dir / "clean.csv",
            index=False,
            encoding="utf-8",
            date_format="%Y-%m-%d",
        )
        rejected_df.to_csv(
            output_dir / "rejected.csv",
            index=False,
            encoding="utf-8",
        )
        group_summary_df.to_csv(
            output_dir / "group_summary.csv",
            index=False,
            encoding="utf-8",
        )
        (output_dir / "summary.json").write_text(
            summary_json_text + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise OSError(
            f"Помилка запису результатів у '{output_dir}' (результат може бути неповним): {exc}"
        ) from exc


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        run_pipeline(input_dir=args.input_dir, output_dir=args.output_dir)
    except (
        FileNotFoundError,
        UnicodeDecodeError,
        PageStructureError,
        CalculationError,
        ValueError,
        OSError,
    ) as exc:
        print(f"Помилка: {exc}", file=sys.stderr)
        return 1

    print(f"Успішно збережено 4 файли звіту у каталозі: {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
