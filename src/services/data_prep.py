"""Data preparation service: raw CSV in, clean DataFrame out.

The rest of the pipeline depends only on the *shape* of the DataFrame this
service returns -- never on how the file was read or cleaned. That keeps the
messy I/O and dtype-wrangling contained in one place.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.logger import get_logger

# `pandas` is only needed once the placeholders below are implemented. Keeping
# the import under TYPE_CHECKING means the scaffold runs before `pip install`,
# while type checkers (mypy/pyright) still see the real `pd.DataFrame` type.
# TODO(intern): once you implement `load()`, promote this to a normal
#   top-level `import pandas as pd`.
# if TYPE_CHECKING:
#     import pandas as pd
#     import numpy as np

logger = get_logger(__name__)


class DataPrepService:
    """Load and clean the raw sales export."""

    def __init__(self, data_path: str | Path) -> None:
        self.data_path = Path(data_path)

    def load(self) -> pd.DataFrame:
        """Read the CSV from disk into a DataFrame."""
        path = self.data_path
        # Let python find the default delimiter
        return pd.read_csv(path, sep=None, engine="python")

    def _standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        # Standardize column names with lowercase and stripped whitespaces
        df.columns = df.columns.str.lower().str.strip()
        return df

    def _clean_numeric_strings(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle columns with prices but string type"""
        # Identify potential column names
        potential_cols = ["price", "cost", "fee", "fare"]
        for col in df.columns:
            if any(p in col for p in potential_cols) and pd.api.types.is_string_dtype(df[col]):
                # Delete characters that are not numeric and different from decimal point ($, commas)
                df[col] = df[col].astype(str).str.replace(r"[^\d.\-]", "", regex=True)
                df[col] = pd.to_numeric(df[col], errors="coerce")
                # Rename the column to 'price'
                df.rename(columns={col: "price"}, inplace=True)
        return df

    def _clean_invalid_prices(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle non-positive values: cross-reference the price of products with same name.
        If there are many positive prices, take the median one.
        If there are no references, replace the negative price with the postive value of the category name.
        Replace by the global median if two cases above fail.
        """
        # Filter out items with negative prices
        valid_prices_df = df[df["price"] > 0]

        # Create lookup maps according to priority orders
        # 1. Median price according to product name
        name_map = valid_prices_df.groupby("name")["price"].median()
        # 2. Median price according to category_name
        cat_map = valid_prices_df.groupby("category_name")["price"].median()
        # 3. Replace by global median
        global_median = valid_prices_df["price"].median()
        # In case there is no global median
        if pd.isna(global_median):
            global_median = 0.0

        # Identify rows with negative prices
        negative_prices_mask = df["price"] <= 0
        # Replace by 1st priority
        fill_values = df["name"].map(name_map)
        # After replacement, NaN values mean no reference found->replace by 2nd priority
        fill_values = fill_values.fillna(df["category_name"].map(cat_map))
        # Fill na by global median if 2nd case fails
        fill_values = fill_values.fillna(global_median)

        # Apply calculated values to the orginal price column
        df.loc[negative_prices_mask, "price"] = fill_values[negative_prices_mask]
        return df

    def _parse_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle columns with type datetime"""
        for col in df.columns:
            # Identify potential column names
            if any(k in col for k in ["date", "time", "timestamp", "year", "month"]):
                df[col] = pd.to_datetime(df[col], errors="coerce")
        return df

    def _clean_na_and_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle nulls and duplicates of numeric and categorical columns"""
        # Drop duplicates
        df = df.drop_duplicates()

        # Fill missing values by median in numeric columns, instead of deleting them
        num_cols = df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            df[col] = df[col].fillna(df[col].median())

        # Fill missing values in categorical columns and standardize them (lowercase)
        cat_cols = df.select_dtypes(include=["str", "object"]).columns
        for col in cat_cols:
            df[col] = df[col].fillna("Unknown")
            df[col] = df[col].astype(str).str.lower().str.strip()
        return df

    def _handle_inventory(
        self, df: pd.DataFrame, inventory_pre_existing: bool = False
    ) -> pd.DataFrame:
        """
        Handle the inventory issues (SKU/Variant level and Product level) for later pricing analysis.
        Case 1: There is already an inventory column->sum all
        Case 2: No inventory column->remove link column and SKU duplicates, generate randomized inventories
        """
        # Define the distinct columns of a product
        identity_cols = ["name", "category_name", "category_section", "price"]
        # Ensure the identity columns exist before groupby
        identity_cols = [col for col in identity_cols if col in df.columns]

        if inventory_pre_existing and "inventory" in df.columns:
            # Case 1: There is already an inventory column->sum all
            df = df.groupby(identity_cols, as_index=False).agg({"inventory": "sum"})
            # Remove link column
            df = df.drop(columns=["link"], errors="ignore")
        else:
            # Case 2: No inventory column->remove link column and SKU duplicates, generate randomized inventories
            df = df.drop(columns=["link"], errors="ignore")
            df = df.groupby(identity_cols, as_index=False).first()  # keep the first occurrence
            # Generate randomized inventories by numpy
            df["inventory"] = np.random.randint(10, 150, size=len(df))
        return df

    def _calculate_revenue(
        self, df: pd.DataFrame, inventory_pre_existing: bool = False
    ) -> pd.DataFrame:
        # Identify possible names for revenue
        possible_cols = ["revenue", "sales", "income", "profit"]
        revenue_col = [col for col in possible_cols if col in df.columns]
        # Check if there is revenue column in dataframe
        if revenue_col:
            return df
        # If there isn't, calculate it by multiplying price and inventory
        elif "price" in df.columns and "inventory" in df.columns:
            df["revenue"] = df["price"] * df["inventory"]
        return df

    def process(
        self, df: pd.DataFrame | None = None, inventory_pre_existing: bool = False
    ) -> pd.DataFrame:
        """Run the full clean-up and return an analysis-ready DataFrame.

        TODO(intern): drop nulls, cast dtypes, normalise column names, parse
        dates, etc. Keep the public return shape stable so downstream
        analytics services don't need to change.
        """
        logger.info("Preparing data from %s", self.data_path)
        if df is None:
            df = self.load()
        else:
            df = df.copy()
        df = self._standardize_columns(df)
        df = self._clean_numeric_strings(df)
        df = self._parse_dates(df)
        df = self._clean_na_and_duplicates(df)
        df = self._clean_invalid_prices(df)
        df = self._handle_inventory(df, inventory_pre_existing=inventory_pre_existing)
        df = self._calculate_revenue(df, inventory_pre_existing=inventory_pre_existing)
        return df
