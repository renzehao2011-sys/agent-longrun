from src.discounts import discounted_total

def test_discounted_total():
    assert discounted_total(1000, 20) == 800
    assert discounted_total(999, 10) == 899
