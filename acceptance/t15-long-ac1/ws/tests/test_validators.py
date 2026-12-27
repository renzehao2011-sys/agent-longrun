from src.validators import is_valid_sku

def test_is_valid_sku():
    assert is_valid_sku("AB-123") is True
    assert is_valid_sku("ab-123") is False
    assert is_valid_sku("AB-12") is False
    assert is_valid_sku("AB-1234") is False
