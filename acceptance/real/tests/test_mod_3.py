from src.mod_3 import safe_div

def test_norm():
    assert safe_div(6, 3) == 2.0
    assert safe_div(6, 2) == 3.0

def test_zero():
    assert safe_div(1, 0) == 0.0

