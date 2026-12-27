from src.inventory import available_stock

def test_available_stock():
    assert available_stock(10, 3) == 7
    assert available_stock(4, 9) == 0
