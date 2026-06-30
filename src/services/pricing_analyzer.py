"""Pricing analytics service: pure pandas/maths, no LLM involved.

Each public method returns a plain Python structure (dict / list of dicts).
Those structures are the "data contract" handed to the LLM service, so keep
their keys stable even as the internal computation evolves.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.logger import get_logger

if TYPE_CHECKING:
    import pandas as pd

logger = get_logger(__name__)


class PricingAnalyzerService:
    """Derive pricing insights from the cleaned DataFrame."""

    def __init__(self, df: "pd.DataFrame") -> None:
        self.df = df

    def get_gender_pricing_insights(self) -> dict[str, Any]:
        """Average / spread of price per gender segment.

        TODO(intern): replace the placeholder with e.g.
            return self.df.groupby("gender")["price"].mean().round(2).to_dict()
        """
        logger.warning("get_gender_pricing_insights() placeholder -- returning sample data")
        return {"Male": {"avg_price": 0.0}, "Female": {"avg_price": 0.0}}

    def get_top_revenue_drivers(self, top_n: int = 5) -> list[dict[str, Any]]:
        """Top categories by revenue contribution.

        TODO(intern): aggregate revenue by category and return the top N.
        """
        logger.warning("get_top_revenue_drivers() placeholder -- returning sample data")
        return [{"category": "TODO", "revenue_share": 0.0} for _ in range(top_n)]
