"""Tests for the placeholder analytics services.

These lock in the *shape* of each service's return value -- the data contract
the LLM service depends on. When the intern replaces the placeholder bodies
with real pandas/sklearn logic, these tests guard the public contract.
"""

from __future__ import annotations

from src.services.pricing_analyzer import PricingAnalyzerService
from src.services.tier_classifier import TierClassifierService


class TestPricingAnalyzer:
    def test_gender_pricing_insights_has_both_segments(self) -> None:
        result = PricingAnalyzerService(df=None).get_gender_pricing_insights()
        assert set(result) == {"Male", "Female"}

    def test_top_revenue_drivers_respects_top_n(self) -> None:
        drivers = PricingAnalyzerService(df=None).get_top_revenue_drivers(top_n=3)
        assert len(drivers) == 3
        assert all("category" in d and "revenue_share" in d for d in drivers)


class TestTierClassifier:
    def test_classify_tiers_returns_three_tiers(self) -> None:
        result = TierClassifierService(df=None).classify_tiers()
        assert set(result) == {"budget", "core", "premium"}
