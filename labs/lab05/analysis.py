from datetime import date
import math
import re
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import pearsonr

VALID_GROUPS = {"group-1", "group-2", "group-3", "group-4"}
ALLOWED_MISSING_Y = {"", "-", "–", "—"}
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

RAW_COLUMNS = [
    "source_file",
    "card_index",
    "record_id",
    "observed_at",
    "group",
    "x",
    "y",
]
REJECTED_COLUMNS = [*RAW_COLUMNS, "reason"]
GROUP_SUMMARY_COLUMNS = [
    "group",
    "rows",
    "known_y",
    "missing_y",
    "mean_y",
    "median_y",
    "above_count",
]


class CalculationError(RuntimeError):
    """Помилка обчислення статистичних показників (NaN або нескінченність)."""


def _is_valid_date(value: str) -> bool:
    if not DATE_PATTERN.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _normalize_numeric_series(series: pd.Series) -> pd.Series:
    cleaned = (
        series.fillna("").astype(str).str.strip().str.replace(",", ".", regex=False)
    )
    return pd.to_numeric(cleaned, errors="coerce")


def clean_records(
    raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    if raw_df.empty:
        empty_clean = pd.DataFrame(columns=RAW_COLUMNS)
        empty_rejected = pd.DataFrame(columns=REJECTED_COLUMNS)
        quality = {
            "raw_count": 0,
            "rejected_count": 0,
            "duplicate_count": 0,
            "clean_count": 0,
            "missing_y_count": 0,
        }
        return empty_clean, empty_rejected, quality

    df = raw_df.copy()

    record_id_str = df["record_id"].fillna("").astype(str).str.strip()
    observed_at_str = df["observed_at"].fillna("").astype(str).str.strip()
    group_str = df["group"].fillna("").astype(str).str.strip()
    x_raw_str = df["x"].fillna("").astype(str).str.strip()
    y_raw_str = df["y"].fillna("").astype(str).str.strip()

    y_is_allowed_missing = y_raw_str.isin(ALLOWED_MISSING_Y)

    x_num = _normalize_numeric_series(x_raw_str)
    y_num = _normalize_numeric_series(y_raw_str)
    y_num = y_num.mask(y_is_allowed_missing, np.nan)

    reasons: list[str] = []
    for idx in df.index:
        if not record_id_str.loc[idx]:
            reasons.append("empty record_id")
            continue
        if not _is_valid_date(observed_at_str.loc[idx]):
            reasons.append("invalid observed_at")
            continue
        if group_str.loc[idx] not in VALID_GROUPS:
            reasons.append("invalid group")
            continue

        x_val = x_num.loc[idx]
        if not x_raw_str.loc[idx]:
            reasons.append("missing x")
            continue
        if pd.isna(x_val) or not math.isfinite(float(x_val)):
            reasons.append("invalid x")
            continue
        if float(x_val) < 0:
            reasons.append("negative x")
            continue

        if not y_is_allowed_missing.loc[idx]:
            y_val = y_num.loc[idx]
            if pd.isna(y_val) or not math.isfinite(float(y_val)):
                reasons.append("invalid y")
                continue
            if float(y_val) < 0:
                reasons.append("negative y")
                continue

        reasons.append("")

    reason_series = pd.Series(reasons, index=df.index)
    rejected_mask = reason_series != ""

    rejected_df = df.loc[rejected_mask, RAW_COLUMNS].copy()
    rejected_df["reason"] = reason_series.loc[rejected_mask].values
    rejected_df = rejected_df.reset_index(drop=True)

    valid_df = df.loc[~rejected_mask, RAW_COLUMNS].copy()
    valid_df["record_id"] = record_id_str.loc[~rejected_mask]
    valid_df["observed_at"] = pd.to_datetime(
        observed_at_str.loc[~rejected_mask], format="%Y-%m-%d"
    )
    valid_df["group"] = group_str.loc[~rejected_mask]
    valid_df["x"] = x_num.loc[~rejected_mask].astype(float)
    valid_df["y"] = y_num.loc[~rejected_mask].astype(float)

    valid_before_dedup = len(valid_df)
    clean_df = valid_df.drop_duplicates(subset=["record_id"], keep="first").reset_index(
        drop=True
    )
    duplicate_count = valid_before_dedup - len(clean_df)

    raw_count = len(df)
    rejected_count = len(rejected_df)
    clean_count = len(clean_df)
    missing_y_count = int(clean_df["y"].isna().sum())

    if raw_count != rejected_count + duplicate_count + clean_count:
        raise CalculationError("Порушено контрольну рівність кількості записів.")

    quality = {
        "raw_count": raw_count,
        "rejected_count": rejected_count,
        "duplicate_count": duplicate_count,
        "clean_count": clean_count,
        "missing_y_count": missing_y_count,
    }
    return clean_df, rejected_df, quality


def build_group_summary(clean_df: pd.DataFrame, threshold: float) -> pd.DataFrame:
    if clean_df.empty:
        return pd.DataFrame(columns=GROUP_SUMMARY_COLUMNS)

    rows: list[dict[str, Any]] = []
    for group_name, group_df in clean_df.groupby("group", sort=True):
        y_series = group_df["y"]
        total_rows = int(len(group_df))
        known_y = int(y_series.count())
        missing_y = total_rows - known_y

        if known_y == 0:
            mean_y: float | None = np.nan
            median_y: float | None = np.nan
            above_count = 0
        else:
            mean_y = float(y_series.mean())
            median_y = float(y_series.median())
            above_count = int((y_series >= threshold).sum())

        rows.append(
            {
                "group": str(group_name),
                "rows": total_rows,
                "known_y": known_y,
                "missing_y": missing_y,
                "mean_y": mean_y,
                "median_y": median_y,
                "above_count": above_count,
            }
        )

    return pd.DataFrame(rows, columns=GROUP_SUMMARY_COLUMNS)


def compute_numpy_summary(clean_df: pd.DataFrame) -> dict[str, float | None]:
    known_y = clean_df["y"].dropna().to_numpy(dtype=float)
    if known_y.size == 0:
        return {"mean_y": None, "std_y": None}

    if not np.all(np.isfinite(known_y)):
        raise CalculationError(
            "Масив відомих значень y містить нескінченні або NaN числа."
        )

    mean_val = float(np.mean(known_y))
    std_val = float(np.std(known_y, ddof=0))

    if not (math.isfinite(mean_val) and math.isfinite(std_val)):
        raise CalculationError(
            "Некоректний результат NumPy: середнє або стандартне відхилення нескінченне/NaN."
        )

    return {"mean_y": mean_val, "std_y": std_val}


def compute_pearson_correlation(
    x_series: pd.Series, y_series: pd.Series
) -> dict[str, Any]:
    complete_mask = x_series.notna() & y_series.notna()
    x_vals = x_series.loc[complete_mask].to_numpy(dtype=float)
    y_vals = y_series.loc[complete_mask].to_numpy(dtype=float)

    pairs = int(len(x_vals))
    if pairs < 3:
        return {"pairs": pairs, "r": None, "status": "insufficient_data"}

    if np.all(x_vals == x_vals[0]) or np.all(y_vals == y_vals[0]):
        return {"pairs": pairs, "r": None, "status": "constant_input"}

    result = pearsonr(x_vals, y_vals)
    r_value = float(result.statistic)
    if not math.isfinite(r_value):
        raise CalculationError(
            "scipy.stats.pearsonr повернула нескінченне або NaN значення."
        )

    return {"pairs": pairs, "r": r_value, "status": "ok"}


def analyze_dataset(
    raw_df: pd.DataFrame,
    variant: int,
    threshold: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    clean_df, rejected_df, quality = clean_records(raw_df)
    group_summary_df = build_group_summary(clean_df, threshold=threshold)
    numpy_summary = compute_numpy_summary(clean_df)

    overall_corr = compute_pearson_correlation(clean_df["x"], clean_df["y"])
    by_group_corr: dict[str, dict[str, Any]] = {}
    for group_name, group_df in clean_df.groupby("group", sort=True):
        by_group_corr[str(group_name)] = compute_pearson_correlation(
            group_df["x"], group_df["y"]
        )

    summary_payload: dict[str, Any] = {
        "variant": int(variant),
        "threshold": threshold,
        "quality": quality,
        "numpy_summary": numpy_summary,
        "correlation": {
            "overall": overall_corr,
            "by_group": by_group_corr,
        },
    }
    return clean_df, rejected_df, group_summary_df, summary_payload
