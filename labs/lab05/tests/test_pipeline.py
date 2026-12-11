import pandas as pd
import pytest

from labs.lab05.analysis import (
    analyze_dataset,
    clean_records,
    compute_pearson_correlation,
)
from labs.lab05.parsing import parse_page


def test_parse_page_extracts_cards_inside_container_only() -> None:
    html = """
    <html>
      <body>
        <article class="measurement" data-id="OUT-001">
          <time datetime="2026-10-01">2026-10-01</time>
          <span class="group">group-1</span>
          <span class="x">5</span>
          <span class="y">15000</span>
        </article>
        <main id="measurements">
          <article class="measurement featured" data-id="V06-001">
            <h2>Tour <span>1</span></h2>
            <time datetime="2026-10-19">Date: 2026-10-19</time>
            <span class="group"> group-1 </span>
            <span class="x"> 7 </span>
            <span class="y"> 24500,50 </span>
          </article>
        </main>
      </body>
    </html>
    """
    records = parse_page(html, "page_1.html")

    assert len(records) == 1
    assert records[0] == {
        "source_file": "page_1.html",
        "card_index": 1,
        "record_id": "V06-001",
        "observed_at": "2026-10-19",
        "group": "group-1",
        "x": "7",
        "y": "24500,50",
    }


def test_clean_records_handles_decimal_comma_missing_y_and_invalid_y() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "V06-001",
                "observed_at": "2026-10-10",
                "group": "group-1",
                "x": "5,5",
                "y": "18500,75",
            },
            {
                "source_file": "page_1.html",
                "card_index": 2,
                "record_id": "V06-002",
                "observed_at": "2026-10-11",
                "group": "group-1",
                "x": "7",
                "y": "-",
            },
            {
                "source_file": "page_1.html",
                "card_index": 3,
                "record_id": "V06-003",
                "observed_at": "2026-10-12",
                "group": "group-2",
                "x": "4",
                "y": "abc",
            },
        ]
    )

    clean_df, rejected_df, quality = clean_records(raw_df)

    assert len(clean_df) == 2
    assert clean_df.loc[0, "x"] == pytest.approx(5.5)
    assert clean_df.loc[0, "y"] == pytest.approx(18500.75)
    assert pd.isna(clean_df.loc[1, "y"])

    assert len(rejected_df) == 1
    assert rejected_df.loc[0, "record_id"] == "V06-003"
    assert rejected_df.loc[0, "reason"] == "invalid y"

    assert quality == {
        "raw_count": 3,
        "rejected_count": 1,
        "duplicate_count": 0,
        "clean_count": 2,
        "missing_y_count": 1,
    }


def test_clean_records_deduplicates_keeping_first_valid_record() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "V06-010",
                "observed_at": "2026-10-10",
                "group": "group-1",
                "x": "7",
                "y": "21000",
            },
            {
                "source_file": "page_2.html",
                "card_index": 3,
                "record_id": "V06-010",
                "observed_at": "2026-10-15",
                "group": "group-2",
                "x": "10",
                "y": "35000",
            },
        ]
    )

    clean_df, rejected_df, quality = clean_records(raw_df)

    assert len(clean_df) == 1
    assert len(rejected_df) == 0
    assert clean_df.loc[0, "source_file"] == "page_1.html"
    assert clean_df.loc[0, "card_index"] == 1
    assert clean_df.loc[0, "y"] == pytest.approx(21000.0)
    assert quality["duplicate_count"] == 1
    assert quality["clean_count"] == 1


def test_control_example_section_6_2() -> None:
    raw_df = pd.DataFrame(
        [
            {
                "source_file": "page_1.html",
                "card_index": 1,
                "record_id": "C-1",
                "observed_at": "2026-10-01",
                "group": "group-1",
                "x": "1",
                "y": "10",
            },
            {
                "source_file": "page_1.html",
                "card_index": 2,
                "record_id": "C-2",
                "observed_at": "2026-10-02",
                "group": "group-1",
                "x": "2",
                "y": "",
            },
            {
                "source_file": "page_1.html",
                "card_index": 3,
                "record_id": "C-3",
                "observed_at": "2026-10-03",
                "group": "group-1",
                "x": "3",
                "y": "30",
            },
        ]
    )

    _, _, group_summary_df, summary = analyze_dataset(
        raw_df=raw_df,
        variant=6,
        threshold=30,
    )

    row = group_summary_df.iloc[0]
    assert row["group"] == "group-1"
    assert row["rows"] == 3
    assert row["known_y"] == 2
    assert row["missing_y"] == 1
    assert row["mean_y"] == pytest.approx(20.0)
    assert row["median_y"] == pytest.approx(20.0)
    assert row["above_count"] == 1

    assert summary["numpy_summary"]["mean_y"] == pytest.approx(20.0)
    assert summary["numpy_summary"]["std_y"] == pytest.approx(10.0)
    assert summary["correlation"]["overall"] == {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }
    assert summary["correlation"]["by_group"]["group-1"] == {
        "pairs": 2,
        "r": None,
        "status": "insufficient_data",
    }


def test_pearson_correlation_negative_one() -> None:
    res = compute_pearson_correlation(
        pd.Series([1.0, 2.0, 3.0]), pd.Series([3.0, 2.0, 1.0])
    )
    assert res["pairs"] == 3
    assert res["status"] == "ok"
    assert res["r"] == pytest.approx(-1.0)


def test_pearson_correlation_constant_input() -> None:
    res = compute_pearson_correlation(
        pd.Series([7.0, 7.0, 7.0]), pd.Series([15000.0, 20000.0, 25000.0])
    )
    assert res == {"pairs": 3, "r": None, "status": "constant_input"}
