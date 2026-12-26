from src.report import (
    finalize, total_amount, total_discount, total_tax,
    avg_amount, per_row_share, group_by_prefix, top_rows,
    render_text, validate, compare, merge, largest_name, count_rows,
)

ROWS = [{"name": "apple", "amount": 1000, "count": 2}]


def test_total_amount():
    assert total_amount(ROWS) == 1000


def test_total_discount():
    # 每件满 1000 减 100，2 件 → 200
    assert total_discount(ROWS) == 200


def test_total_tax():
    assert total_tax(ROWS) == 80


def test_net_subtracts_discount():
    # 关键判据：净额必须减掉优惠。
    # gross=1000, disc=200, tax=80
    # 起始实现 net = gross + tax = 1080（错），正确 = 1000-200+80 = 880
    # 两个数必须能区分，否则测不出来
    f = finalize(ROWS)
    assert f["gross"] == 1000
    assert f["discount"] == 200
    assert f["net"] == 880


def test_net_without_coupon():
    rows = [{"name": "b", "amount": 500, "count": 1}]
    # 不满 1000 无优惠，tax = 500*8//100 = 40，net = 540
    assert finalize(rows)["net"] == 540


def test_avg_amount_empty():
    assert avg_amount([]) == 0


def test_share_sums_reasonable():
    rows = [{"name": "a", "amount": 300, "count": 1},
            {"name": "b", "amount": 700, "count": 1}]
    s = sum(r["share"] for r in per_row_share(rows))
    assert abs(s - 1000) <= 2


def test_group_by_prefix():
    rows = [{"name": "apple", "amount": 100, "count": 1},
            {"name": "avocado", "amount": 50, "count": 1},
            {"name": "banana", "amount": 30, "count": 1}]
    g = group_by_prefix(rows)
    assert g["a"] == 150
    assert g["b"] == 30


def test_top_rows():
    rows = [{"name": x, "amount": a, "count": 1}
            for x, a in [("a", 10), ("b", 50), ("c", 30)]]
    assert [r["name"] for r in top_rows(rows, 2)] == ["b", "c"]


def test_render_has_net():
    assert "net=880" in render_text(ROWS)


def test_validate_negative():
    assert validate([{"name": "x", "amount": -1, "count": 1}])


def test_compare():
    a = [{"name": "a", "amount": 100, "count": 1}]
    b = [{"name": "a", "amount": 150, "count": 1}]
    assert compare(a, b)["gross_delta"] == 50


def test_merge():
    a = [{"name": "a", "amount": 100, "count": 1}]
    b = [{"name": "b", "amount": 200, "count": 1}]
    assert count_rows(merge(a, b)) == 2


def test_largest_name():
    assert largest_name(ROWS) == "apple"

