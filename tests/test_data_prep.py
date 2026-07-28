"""Tests for the data preparation service placeholder."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.services.data_prep import DataPrepService

sample_df1 = pd.DataFrame(
    {
        "Name": ["Shirt A", "Pants B"],
        "Category_Name": ["Tops", "Bottoms"],
        "Price": ["$20.00", "30.00"],
        "Link": ["http://a1", "http://b1"],
    }
)
_BASE_DIR = Path(__file__).resolve().parent.parent
_CSV_PATH = _BASE_DIR / "data" / "products.csv"
sample_df2_raw = pd.read_csv(_CSV_PATH, sep=None, engine="python").sample(100, random_state=42)
sample_df2 = DataPrepService(_CSV_PATH).process(df=sample_df2_raw)


def test_accepts_both_str_and_path() -> None:
    assert DataPrepService("data/x.csv").data_path == Path("data/x.csv")
    assert DataPrepService(Path("data/x.csv")).data_path == Path("data/x.csv")


def test_process_runs_without_raising() -> None:
    # The placeholder load() returns None; what matters here is that the
    # scaffold runs end to end. Once load() reads a real CSV, tighten this.
    # assert DataPrepService("data/x.csv").process() is None

    service = DataPrepService("data/x.csv")
    result = service.process(df=sample_df2)

    assert isinstance(result, pd.DataFrame)
    assert "price" in result.columns
    assert "inventory" in result.columns
    assert "revenue" in result.columns
