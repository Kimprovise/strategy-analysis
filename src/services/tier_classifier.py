"""Product tiering service: classify SKUs into price tiers.

This is where a scikit-learn model (clustering / classification) will live.
For now it returns a placeholder so the pipeline runs end to end.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.logger import get_logger
import pandas as pd
import numpy as np
from sklearn.cluster import KMeans

# if TYPE_CHECKING:
#     import pandas as pd

logger = get_logger(__name__)


class TierClassifierService:
    """Assign each product to a pricing tier (e.g. budget / core / premium)."""

    def __init__(self, df: pd.DataFrame) -> None:
        self.df = df

    def classify_tiers(self) -> dict[str, Any]:
        """Return the tier breakdown.

        TODO(intern): fit/apply a scikit-learn model (e.g. KMeans on price)
        and summarise the resulting clusters here.
        """
        df = self.df
        if df is None or 'price' not in df.columns or df.empty:
            logger.warning("No price column or data found. Returning empty tier shares.")
            return {
                    "budget": {"share": 0.0},
                    "core": {"share": 0.0},
                    "premium": {"share": 0.0},
                    }
            
        # 1. Prepare Data: Drop NaNs and reshape for scikit-learn (requires 2D array)
        valid_prices = df['price'].dropna().values
        
        # Safety check: If there are fewer than 3 unique prices, KMeans will fail.
        if len(np.unique(valid_prices)) < 3:
            logger.warning("Not enough unique prices to form 3 clusters.")
            return {
                    "budget": {"share": 0.0},
                    "core": {"share": 0.0},
                    "premium": {"share": 0.0},
                    }
        X = valid_prices.reshape(-1, 1)

        # 2. Fit the Model
        # random_state ensures reproducibility, n_init handles initialization warnings
        kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
        kmeans.fit(X)

        # 3. Sort the Clusters to map them correctly
        # Extract cluster centers (e.g., [[15.5], [200.0], [55.0]])
        centers = kmeans.cluster_centers_.flatten()
        
        # np.argsort returns the indices that would sort the array.
        # e.g., if centers are [15, 200, 55], argsort returns [0, 2, 1]
        sorted_indices = np.argsort(centers)
        
        # Create a dynamic mapping: lowest center is budget, highest is premium
        tier_names = ['budget', 'core', 'premium']
        label_to_tier_map = {sorted_indices[i]: tier_names[i] for i in range(3)}

        # 4. Map the labels back to the DataFrame
        tier_labels = [label_to_tier_map[label] for label in kmeans.labels_]
        
        # We only assign tiers to rows with valid prices
        valid_mask = self.df['price'].notna()
        self.df.loc[valid_mask, 'tier'] = tier_labels

        # 5. Calculate Revenue/Volume Share
        # Calculate the proportion of products in each tier
        total_valid = len(tier_labels)
        tier_counts = pd.Series(tier_labels).value_counts()

        tier_breakdown = {
            "budget": {"share": round(tier_counts.get('budget', 0) / total_valid, 4)},
            "core": {"share": round(tier_counts.get('core', 0) / total_valid, 4)},
            "premium": {"share": round(tier_counts.get('premium', 0) / total_valid, 4)},
        }

        logger.info(f"Tier boundaries identified dynamically. Breakdown: {tier_breakdown}")
        return tier_breakdown
