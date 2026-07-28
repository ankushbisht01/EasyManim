import pytest
from easymanim.registry import registry
import easymanim.domains # Ensure domains are loaded

def test_registry_loading():
    # Try loading an existing component
    array_element = registry.resolve("elements", "array")
    assert array_element is not None
    
    # Try loading a non-existing component
    with pytest.raises(Exception):
        registry.resolve("elements", "non_existent_component")

def test_domain_loading():
    # Ensure domain components are successfully loaded
    tree_element = registry.resolve("elements", "tree")
    assert tree_element is not None
    
    matrix_element = registry.resolve("elements", "matrix")
    assert matrix_element is not None
