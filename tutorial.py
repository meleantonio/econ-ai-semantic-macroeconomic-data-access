from __future__ import annotations

import io
from dataclasses import dataclass

import pandas as pd
import requests

FRED_CPI_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL"
FRED_UNRATE_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE"


@dataclass(frozen=True)
class SemanticQuestion:
    series_id: str
    label: str
    transform: str
    unit: str


def fetch_fred_series(url: str, series_id: str) -> pd.DataFrame:
    """Fetch one official FRED graph CSV and return DATE/value columns."""
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    if "DATE" not in df.columns or series_id not in df.columns:
        raise ValueError(f"Unexpected columns from {url}: {list(df.columns)}")
    df["DATE"] = pd.to_datetime(df["DATE"])
    df = df.rename(columns={series_id: "value"}).sort_values("DATE").reset_index(drop=True)
    return df


def latest_nonmissing(df: pd.DataFrame) -> tuple[pd.Timestamp, float]:
    clean = df.dropna(subset=["value"])
    row = clean.iloc[-1]
    return pd.Timestamp(row["DATE"]), float(row["value"])


def yoy_percent_change(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["yoy_pct_change"] = out["value"].pct_change(12) * 100.0
    return out


def answer_question(question: SemanticQuestion, url: str) -> dict[str, object]:
    df = fetch_fred_series(url, question.series_id)
    latest_date, latest_level = latest_nonmissing(df)

    if question.transform == "level":
        return {
            "series_id": question.series_id,
            "date": latest_date.date().isoformat(),
            "answer": latest_level,
            "unit": question.unit,
        }

    if question.transform == "yoy_pct_change":
        yoy = yoy_percent_change(df).dropna(subset=["yoy_pct_change"])
        row = yoy.iloc[-1]
        return {
            "series_id": question.series_id,
            "date": pd.Timestamp(row["DATE"]).date().isoformat(),
            "answer": float(row["yoy_pct_change"]),
            "unit": question.unit,
        }

    raise ValueError(f"Unsupported transform: {question.transform}")


def main() -> None:
    cpi_question = SemanticQuestion(
        series_id="CPIAUCSL",
        label="U.S. CPI inflation, year over year",
        transform="yoy_pct_change",
        unit="percent",
    )
    unrate_question = SemanticQuestion(
        series_id="UNRATE",
        label="U.S. unemployment rate",
        transform="level",
        unit="percent",
    )

    cpi = fetch_fred_series(FRED_CPI_URL, "CPIAUCSL")
    unrate = fetch_fred_series(FRED_UNRATE_URL, "UNRATE")

    cpi_date, cpi_level = latest_nonmissing(cpi)
    cpi_yoy = yoy_percent_change(cpi).dropna(subset=["yoy_pct_change"]).iloc[-1]
    unrate_date, unrate_level = latest_nonmissing(unrate)

    wrong_number = cpi_level
    correct_inflation = float(cpi_yoy["yoy_pct_change"])

    print("Semantic contract demo")
    print("----------------------")
    print(f"CPIAUCSL latest level ({cpi_date.date()}): {cpi_level:.2f}")
    print(f"CPIAUCSL 12-month change ({pd.Timestamp(cpi_yoy['DATE']).date()}): {correct_inflation:.2f}%")
    print(f"UNRATE latest level ({unrate_date.date()}): {unrate_level:.2f}%")
    print()
    print("Naive path:")
    print(
        "If you answer 'inflation' with the CPI level, the wrong number is "
        f"{wrong_number:.2f} — an index level, not a percent rate."
    )
    print("Correct path:")
    print(
        f"Ask for the transform explicitly: CPIAUCSL with yoy_pct_change gives {correct_inflation:.2f}%"
    )
    print()
    print("Contract answers:")
    print(answer_question(cpi_question, FRED_CPI_URL))
    print(answer_question(unrate_question, FRED_UNRATE_URL))


if __name__ == "__main__":
    main()
