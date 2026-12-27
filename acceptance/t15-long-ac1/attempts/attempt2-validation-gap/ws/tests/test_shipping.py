from src.shipping import shipping_fee

def test_shipping_fee():
    assert shipping_fee(500) == 0
    assert shipping_fee(1500) == 500
    assert shipping_fee(2500) == 1500
