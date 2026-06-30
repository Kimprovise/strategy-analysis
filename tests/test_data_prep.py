"""Tests for the data preparation service placeholder."""

from __future__ import annotations

from pathlib import Path

from src.services.data_prep import DataPrepService


def test_accepts_both_str_and_path() -> None:
    assert DataPrepService("data/x.csv").data_path == Path("data/x.csv")
    assert DataPrepService(Path("data/x.csv")).data_path == Path("data/x.csv")


def test_process_runs_without_raising() -> None:
    # The placeholder load() returns None; what matters here is that the
    # scaffold runs end to end. Once load() reads a real CSV, tighten this.
    assert DataPrepService("data/x.csv").process() is None
