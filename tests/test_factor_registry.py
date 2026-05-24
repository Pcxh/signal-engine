import pytest
from factors.registry import FactorRegistry, FACTOR_LIBRARY
from factors.base import Factor

@pytest.fixture
def registry():
    r = FactorRegistry()
    r.discover()
    return r

def test_registry_discovers_factors(registry):
    names = registry.list()
    # No factors written yet, should be empty
    assert isinstance(names, list)

def test_registry_list_by_category(registry):
    names = registry.list(category="price")
    assert isinstance(names, list)

def test_registry_get_raises_keyerror(registry):
    with pytest.raises(KeyError):
        registry.get("nonexistent")
