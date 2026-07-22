"""Tests for the data preparation service placeholder."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.services.data_prep import DataPrepService


def test_accepts_both_str_and_path() -> None:
    assert DataPrepService("data/x.csv").data_path == Path("data/x.csv")
    assert DataPrepService(Path("data/x.csv")).data_path == Path("data/x.csv")


def test_process_runs_without_raising() -> None:
    # The placeholder load() returns None; what matters here is that the
    # scaffold runs end to end. Once load() reads a real CSV, tighten this.
    # assert DataPrepService("data/x.csv").process() is None
    sample_df1 = pd.DataFrame({
        "Name": ["Shirt A", "Pants B"],
        "Category_Name": ["Tops", "Bottoms"],
        "Price": ["$20.00", "30.00"],
        "Link": ["http://a1", "http://b1"]
    })
    sample_df2=pd.read_csv('tests\test_data_prep.py').head(100)

    service = DataPrepService("data/x.csv")
    result = service.process(df=sample_df2)
    
    assert isinstance(result, pd.DataFrame)
    assert "price" in result.columns
    assert "inventory" in result.columns
    assert "revenue" in result.columns
