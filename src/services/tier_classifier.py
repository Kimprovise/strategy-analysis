"""Product tiering service: classify SKUs into price tiers.

This is where a scikit-learn model (clustering / classification) will live.
For now it returns a placeholder so the pipeline runs end to end.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.logger import get_logger

if TYPE_CHECKING:
    import pandas as pd

logger = get_logger(__name__)


class TierClassifierService:
    """Assign each product to a pricing tier (e.g. budget / core / premium)."""

    def __init__(self, df: "pd.DataFrame") -> None:
        self.df = df

    def classify_tiers(self) -> dict[str, Any]:
        """Return the tier breakdown.

        TODO(intern): fit/apply a scikit-learn model (e.g. KMeans on price)
        and summarise the resulting clusters here.
        """
        logger.warning("classify_tiers() placeholder -- returning sample data")
        return {
            "budget": {"share": 0.0},
            "core": {"share": 0.0},
            "premium": {"share": 0.0},
        }
