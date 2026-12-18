"""Shared session-scoped fixtures for heavy cohort enrichment suites."""

import pytest

from animetop.core.enricher import enrich_dataset_to_cqi3
from animetop.data_catalog.raw_historical_catalog import get_summer_2026_canonical, get_year_top_raw


@pytest.fixture(scope="session")
def enriched_summer_2026():
    """Returns enriched canonical Summer 2026 cohort once per worker session."""
    return enrich_dataset_to_cqi3(get_summer_2026_canonical())


@pytest.fixture(scope="session")
def enriched_year_2026():
    """Returns enriched 2026 annual cohort once per worker session."""
    return enrich_dataset_to_cqi3(get_year_top_raw(2026))
