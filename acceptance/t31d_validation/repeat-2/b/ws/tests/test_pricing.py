from src.pricing import (
    tier_units, base_charge, service_fee, peak_surcharge, tax_of,
    subtotal, total_bill, with_discount, marginal_price, next_tier_in,
    avg_price, describe_tiers, is_high_usage, rebate, bill_diff,
    format_bill, round_to_yuan, tier_label, total_of_all, max_bill, count_high,
)


def test_tier_units():
    t = tier_units(150)
    assert t == {"tier1": 100, "tier2": 50, "tier3": 0}


def test_base_charge_tier1():
    assert base_charge(50) == 50 * 50


def test_base_charge_tier3():
    # 100*50 + 200*80 + 50*120 = 5000 + 16000 + 6000
    assert base_charge(350) == 27000


def test_service_fee():
    assert service_fee(50) == 5 * 5


def test_service_fee_high():
    assert service_fee(210) == 21 * 5 + 20


def test_peak_surcharge_is_proportional():
    # 尖峰附加 = base * ratio // 100
    b = base_charge(150)
    assert peak_surcharge(150, 10) == b * 10 // 100


def test_peak_includes_service():
    # 关键判据：尖峰附加的基数必须是「基础电费 + 服务费」，不是只有基础电费。
    # units=150: base=100*50+50*80=9000, svc=15*5=75
    # 正确 peak = (9000+75)*10//100 = 907
    # 起始实现 peak = 9000*10//100 = 900  —— 两个数必须能区分
    r = total_bill(150, 10)
    assert r["base"] == 9000
    assert r["service"] == 75
    assert r["peak"] == 907


def test_total_bill_tax():
    # 150 单位：subtotal=9075, peak=907 → tax=(9075+907)*8//100=798
    r = total_bill(150, 10)
    assert r["tax"] == 798
    assert r["total"] == 9075 + 907 + 798


def test_subtotal():
    assert subtotal(150) == base_charge(150) + service_fee(150)


def test_tax_of():
    assert tax_of(1000) == 80


def test_with_discount():
    t = total_bill(150)["total"]
    assert with_discount(150, 10) == t * 90 // 100


def test_marginal_price():
    assert marginal_price(50) == 50
    assert marginal_price(150) == 80
    assert marginal_price(400) == 120


def test_next_tier_in():
    assert next_tier_in(50) == 50
    assert next_tier_in(150) == 150
    assert next_tier_in(400) == 0


def test_avg_price():
    assert avg_price(0) == 0.0


def test_describe_tiers():
    assert "t1=100" in describe_tiers(150)


def test_is_high_usage():
    assert not is_high_usage(200)
    assert is_high_usage(301)


def test_rebate():
    assert rebate(150, 10) == base_charge(150) * 10 // 100


def test_bill_diff():
    assert bill_diff(100, 200) > 0


def test_format_bill():
    assert "base=" in format_bill(150)


def test_round_to_yuan():
    assert round_to_yuan(12345) == 123


def test_tier_label():
    assert tier_label(50) == "低"
    assert tier_label(150) == "中"
    assert tier_label(400) == "高"


def test_total_of_all():
    assert total_of_all([100]) == total_bill(100)["total"]


def test_max_bill():
    assert max_bill([]) == 0


def test_count_high():
    assert count_high([50, 400]) == 1

