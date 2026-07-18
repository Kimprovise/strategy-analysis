"""Data preparation service: raw CSV in, clean DataFrame out.

The rest of the pipeline depends only on the *shape* of the DataFrame this
service returns -- never on how the file was read or cleaned. That keeps the
messy I/O and dtype-wrangling contained in one place.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from src.utils.logger import get_logger

# `pandas` is only needed once the placeholders below are implemented. Keeping
# the import under TYPE_CHECKING means the scaffold runs before `pip install`,
# while type checkers (mypy/pyright) still see the real `pd.DataFrame` type.
# TODO(intern): once you implement `load()`, promote this to a normal
#   top-level `import pandas as pd`.
if TYPE_CHECKING:
    import pandas as pd
    import numpy as np

logger = get_logger(__name__)


class DataPrepService:
    """Load and clean the raw sales export."""
    import pandas as pd
    import numpy as np
    
    def __init__(self, data_path: str | Path) -> None:
        self.data_path = Path(data_path)

    def load(self) -> pd.DataFrame:
        """Read the CSV from disk into a DataFrame."""
        return pd.read_csv(self.data_path, sep=';')

    def _standardize_columns(self, df:pd.DataFrame)->pd.DataFrame:
        #Standardize column names with lowercase and stripped whitespaces
        df.columns=df.columns.str.lower().str.strip()
        return df
    
    def _clean_numeric_strings(self, df:pd.DataFrame)->pd.DataFrame:
        """Handle columns with prices but string type"""
        # Identify potential column names
        potential_cols=['price', 'amount', 'revenue', 'quantity', 'sales']
        for col in df.columns:
            if any(p in col for p in potential_cols) and df[col].dtype == 'object':
                # Delete characters that are not numeric and different from decimal point ($, commas)
                df[col] = df[col].astype(str).str.replace(r'[^\d.]', '', regex=True)
                df[col] = pd.to_numeric(df[col], errors='coerce')
                
    def _clean_invalid_prices(df: pd.DataFrame)->pd.DataFrame:
        """
        Handle non-positive values: cross-reference the price of products with same name.
        If there are many positive prices, take the median one.
        If there are no references, replace the negative price with the postive value of the category name.
        Replace by the global median if two cases above fail.
        """
        # Filter out items with negative prices
        valid_prices_df=df[df['price']>0]
        
        # Create lookup maps according to priority orders
        # 1. Median price according to product name
        name_map=valid_prices_df.groupby('name')['price'].median()
        # 2. Median price according to category_name
        cat_map=valid_prices_df.groupby('category_name')['price'].median()
        # 3. Replace by global median
        global_median=valid_prices_df['price'].median()
        # In case there is no global median
        if pd.isna(global_median): global_median=0.0
        
        # Identify rows with negative prices
        negative_prices_mask=df['price']<=0
        # Replace by 1st priority
        fill_values=df['name'].map(name_map)
        # After replacement, NaN values mean no reference found->replace by 2nd priority
        fill_values = fill_values.fillna(df['category_name'].map(cat_map))
        # Fill na by global median if 2nd case fails
        fill_values = fill_values.fillna(global_median)
        
        # Apply calculated values to the orginal price column
        df.loc[negative_prices_mask, 'price']=fill_values[negative_prices_mask]
        return df
    
    def _parse_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle columns with type datetime"""
        for col in df.columns:
            # Identify potential column names
            if any(k in col for k in ['date', 'time', 'timestamp', 'year', 'month']):
                df[col] = pd.to_datetime(df[col], errors='coerce')
        return df
    
    def _clean_na_and_duplicates(self, df: pd.DataFrame)->pd.DataFrame:
        # Drop duplicates
        df=df.drop_duplicates()
        
        # Fill missing values by median in numeric columns, instead of deleting them
        num_cols=df.select_dtypes(include=[np.number]).columns
        for col in num_cols:
            df[col]=df[col].fillna(df[col].median())
        
        # Fill missing values in categorical columns and standardize them (lowercase)
        cat_cols=df.select_dtypes(include=['object']).columns
        for col in cat_cols:
            df[col]=df[col].fillna('Unknown')
            df[col]=df[col].astype(str).str.lower().str.strip()
            
        return df
    def process(self) -> pd.DataFrame:
        """Run the full clean-up and return an analysis-ready DataFrame.

        TODO(intern): drop nulls, cast dtypes, normalise column names, parse
        dates, etc. Keep the public return shape stable so downstream
        analytics services don't need to change.
        """
        logger.info("Preparing data from %s", self.data_path)
        data = self.load()
        df = data.copy()
        df = self._standardize_columns(df)
        df = self._clean_numeric_strings(df)
        df = self._parse_dates(df)
        df = self._clean_na_and_duplicates(df)
        df = self._clean_invalid_prices
        #Add inventory column, default value for each row is 1
        df['inventory']=1
        return df
