def shipping_fee(weight_g):
    if weight_g <= 1000:
        return 0
    excess = weight_g - 1000
    return ((excess + 499) // 500) * 500
