from src.order import settle, preview, tax, shipping_fee, total_savings

def test_tax_rounds_down():
    assert tax(100) == 8
    assert tax(12) == 0

def test_free_shipping_threshold():
    assert shipping_fee(99, []) == 0
    assert shipping_fee(98, []) == 12

def test_settle_basic():
    r = settle([{"price": 50, "qty": 2}], [], "normal")
    assert r["ok"]
    assert r["subtotal"] == 100
    assert r["shipping"] == 0
    assert r["tax"] == 8
    assert r["total"] == 108

def test_member_discount_applied_before_coupon():
    r = settle([{"price": 100, "qty": 1}], [], "gold")
    assert r["after_member"] == 90
    assert r["after_coupon"] == 90

def test_tax_includes_shipping():
    # 关键判据：运费要计税。
    # 60 元商品（不足 99 免运费）→ 运费 12，应税基数 = 60 + 12 = 72
    # 起始的 tax(60) = 4，正确的 tax(72) = 5 —— 数值必须能区分，否则测不出来
    r = settle([{"price": 60, "qty": 1}], [], "normal")
    assert r["shipping"] == 12
    assert r["tax"] == 5
    assert r["total"] == 77

def test_total_savings():
    r = total_savings([{"price": 100, "qty": 1}], [{"type": "amount", "value": 10}], "normal")
    assert r == 10

