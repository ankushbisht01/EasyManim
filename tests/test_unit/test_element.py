import pytest

from easymanim.element import Element, as_element
from easymanim.errors import EquationMatchError


def test_element_initialization():
    elem = Element(raw="mock", kind="test", name="my_elem")
    assert elem.raw == "mock"
    assert elem.kind == "test"
    assert elem.name == "my_elem"
    assert elem.label == "my_elem"

def test_element_label_fallback():
    elem = Element(raw="mock", kind="test_kind", id="id_123")
    assert elem.label == "id_123"
    
    elem2 = Element(raw="mock", kind="test_kind")
    assert elem2.label == "test_kind"

def test_element_part_access():
    child1 = Element(raw="c1")
    child2 = Element(raw="c2")
    elem = Element(raw="parent", parts={"p1": "raw_p1", "p2": child2})
    
    # Accessing raw part
    p1 = elem.part("p1")
    assert isinstance(p1, Element)
    assert p1.raw == "raw_p1"
    assert p1.name == "p1"
    
    # Accessing Element part (returns the Element itself)
    p2 = elem.part("p2")
    assert p2 is child2
    
    # Dictionary lookup via __getitem__
    assert elem["p1"].raw == "raw_p1"
    
def test_element_part_missing():
    elem = Element(raw="mock")
    with pytest.raises(EquationMatchError):
        elem.part("missing", required=True)
        
    missing = elem.part("missing", required=False)
    assert missing.kind.endswith(".missing")
    assert missing.raw is None

def test_element_children_access():
    child1 = Element(raw="c1")
    child2 = Element(raw="c2")
    elem = Element(raw="parent", children=[child1, child2])
    
    assert elem[0] is child1
    assert elem[1] is child2
    
    sub = elem[0:2]
    assert isinstance(sub, Element)
    assert sub.kind.endswith(".slice")
    assert len(sub.children) == 2

def test_as_element():
    elem = Element(raw="mock")
    assert as_element(elem) is elem
    
    e2 = as_element("raw_string", kind="str")
    assert e2.raw == "raw_string"
    assert e2.kind == "str"
    
    e3 = as_element(["a", "b"], kind="group")
    assert len(e3.children) == 2
    assert e3.children[0].raw == "a"
    assert e3.children[1].raw == "b"

def test_element_update_raw():
    elem = Element(raw="mock", parts={"a": 1})
    e2 = elem.update_raw("new_mock", parts={"b": 2})
    assert e2 is elem
    assert e2.raw == "new_mock"
    assert "b" in e2.parts
    assert "a" not in e2.parts

def test_element_named():
    elem = Element(raw="mock")
    e2 = elem.named("new_name")
    assert e2 is elem
    assert e2.name == "new_name"

def test_element_copy_handle():
    elem = Element(raw="mock", kind="k1")
    e2 = elem.copy_handle(kind="k2")
    assert e2 is not elem
    assert e2.raw == "mock"
    assert e2.kind == "k2"
