"""Pricing analytics service: pure pandas/maths, no LLM involved.

Each public method returns a plain Python structure (dict / list of dicts).
Those structures are the "data contract" handed to the LLM service, so keep
their keys stable even as the internal computation evolves.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from src.utils.logger import get_logger
import pandas as pd

# if TYPE_CHECKING:
#     import pandas as pd

logger = get_logger(__name__)


class PricingAnalyzerService:
    """Derive pricing insights from the cleaned DataFrame."""

    def __init__(self, df: pd.DataFrame) -> None:
        self.df = df

    def get_gender_pricing_insights(self, df: pd.DataFrame) -> dict[str, Any]:
        """Average / spread of price per gender segment."""
        df = df if df is not None else self.df
        # Safeguard
        if df is None or df.empty:
            logger.warning("get_gender_pricing_insights() placeholder -- returning sample data")
            return {"Male": {"avg_price": 0.0}, "Female": {"avg_price": 0.0}}
        
        #Identify potential naming conventions for gender column
        gender_col=None
        potential_cols=['category_section', 'gender', 'sex', 'audience', 'gender_group']
        
        for col in df.columns:
            if col in potential_cols:
                gender_col=col
                break
        # In case if the dataset has no gender or price columns
        if not gender_col or 'price' not in df.columns:
            logger.warning("get_gender_pricing_insights() placeholder -- returning sample data")
            return {"Male": {"avg_price": 0.0}, "Female": {"avg_price": 0.0}}

        
        insights={}
        grouped=df.groupby(gender_col)['price']
        
        for gender, group in grouped:
        # Remove any NaN (if any) in prices
            valid_prices = group.dropna()
            if len(valid_prices) == 0: continue
            
            mean_val = valid_prices.mean()
            median_val = valid_prices.median()
            min_val = valid_prices.min()
            max_val = valid_prices.max()
        
            # Calculate the skewness of mean and median prices 
            # If mean/median > 1.2 and high skewness -> chance of many high-priced products
            # (1.2 is just an heuristic for examining the skewness, can change depends on product type)
            mean_median_ratio = mean_val / median_val if median_val > 0 else 1.0
            skewness = valid_prices.skew() 
        
            insights[str(gender).capitalize()] = {
                "avg_price": round(mean_val, 2),
                "median_price": round(median_val, 2),
                "min_price": round(min_val, 2),
                "max_price": round(max_val, 2),
                "total_products": int(len(valid_prices)),
                "premium_focus_index": round(mean_median_ratio, 2), 
                "price_skewness": round(skewness, 2) if not pd.isna(skewness) else 0.0
            }
        return insights

    def get_top_revenue_drivers(self, df: pd.DataFrame, top_n: int = 5) -> list[dict[str, Any]]:
        """Top categories by revenue contribution.
        TODO(intern): aggregate revenue by category and return the top N.
        """
        df = df if df is not None else self.df
        if df is None or df.empty or 'revenue' not in df.columns or 'category_name' not in df.columns:
            logger.warning("get_top_revenue_drivers() placeholder -- returning sample data")
            return [{"category": "TODO", "revenue_share": 0.0} for _ in range(top_n)]

        
        # Identify potential columns for category name
        category_col = None
        possible_cat_cols = ['category_name', 'category', 'product_type', 'class', 'segment']
        for col in df.columns:
            if col in possible_cat_cols:
                category_col = col
                break
        # No category found
        if not category_col: return []
        
        temp_df = df.copy()
        if category_col != 'category_name':
            temp_df.rename(columns={category_col: 'category_name'}, inplace=True)
        
        # Group by category name and calculate the total revenue of each category
        category_data = (
            temp_df.groupby('category_name')['revenue']
            .sum()
            .reset_index()
        )
        # Calculate the total revenue of the products
        total_product_revenue = category_data['revenue'].sum()
        if total_product_revenue == 0: return []
        # Calculate the revenue share and sort them
        category_data['revenue_share'] = category_data['revenue'] / total_product_revenue
        category_data = category_data.sort_values(by='revenue_share', ascending=False)
    
        revenue_drivers = []
        for _, row in category_data.head(top_n).iterrows():
            revenue_drivers.append({
                "category": str(row['category_name']).title(),
                "revenue_share": round(float(row['revenue_share']), 4)
            })
            
        return revenue_drivers