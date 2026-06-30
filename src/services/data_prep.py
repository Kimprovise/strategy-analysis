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

logger = get_logger(__name__)


class DataPrepService:
    """Load and clean the raw sales export."""

    def __init__(self, data_path: str | Path) -> None:
        self.data_path = Path(data_path)

    def load(self) -> "pd.DataFrame":
        """Read the CSV from disk into a DataFrame.

        TODO(intern):
            import pandas as pd
            return pd.read_csv(self.data_path, sep=";")
        """
        logger.warning("DataPrepService.load() is a placeholder -- returning None")
        return None  # type: ignore[return-value]

    def process(self) -> "pd.DataFrame":
        """Run the full clean-up and return an analysis-ready DataFrame.

        TODO(intern): drop nulls, cast dtypes, normalise column names, parse
        dates, etc. Keep the public return shape stable so downstream
        analytics services don't need to change.
        """
        logger.info("Preparing data from %s", self.data_path)
        df = self.load()
        return df
