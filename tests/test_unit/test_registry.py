import pytest

from easymanim.errors import UnknownElementError
from easymanim.registry import registry


def test_registry_loading():
    # Try loading an existing component
    array_element = registry.resolve("elements", "array")
    assert array_element is not None

    # An unknown name raises the framework's typed error (with a hint listing
    # the registered names), not a bare KeyError.
    with pytest.raises(UnknownElementError):
        registry.resolve("elements", "non_existent_component")


def test_domain_loading():
    # Ensure domain components are successfully loaded
    tree_element = registry.resolve("elements", "tree")
    assert tree_element is not None

    matrix_element = registry.resolve("elements", "matrix")
    assert matrix_element is not None
