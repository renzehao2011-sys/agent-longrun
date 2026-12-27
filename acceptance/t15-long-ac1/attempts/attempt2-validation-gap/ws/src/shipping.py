def shipping_fee(weight_g):
    if weight_g <= 1000:
        return 0
    extra = weight_g - 1000
    return ((extra + 499) // 500) * 500
