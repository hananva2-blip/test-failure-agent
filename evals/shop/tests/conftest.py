import os

import pytest
import requests

from shop import create_app

STOCK_URL = os.environ.get("STOCK_URL", "http://stock.staging.invalid")


@pytest.fixture
def client():
    return create_app().test_client()


@pytest.fixture
def stock():
    """The amount of each product in the shared staging stock service."""
    return requests.get(f"{STOCK_URL}/stock", timeout=5).json()
