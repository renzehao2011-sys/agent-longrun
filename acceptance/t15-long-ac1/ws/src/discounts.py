def discounted_total(price_cents, pct):
    return price_cents * (100 - pct) // 100
