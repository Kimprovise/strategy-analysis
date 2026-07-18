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
        """Read the CSV from disk into a DataFrame.
        """
        return pd.read_csv(self.data_path, sep=';')
        
        logger.warning("DataPrepService.load() is a placeholder -- returning None")
        return None  # type: ignore[return-value]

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
        """Handle non-positive values"""
        # Filter out items with negative prices
        # Check which items have negative price, cross-reference with name
        for col in df.columns:
            if any(p in col for p in potential_cols):
                negative_price_items=df.loc[df[col]<0]
        if negative_price_items['name']:
        return df
    
    def _parse_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle columns with type datetime"""
        for col in df.columns:
            # Identify potential column names
            if any(k in col for k in ['date', 'time', 'timestamp', 'year', 'month']):
                df[col] = pd.to_datetime(df[col], errors='coerce')
        return df
    
    def clean_na_and_duplicates(self, df: pd.DataFrame)->pd.DataFrame:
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
        df = self.clean_missing_and_duplicates(df)
        #Add inventory column, default value for each row is 1
        df['inventory']=1
        return df
