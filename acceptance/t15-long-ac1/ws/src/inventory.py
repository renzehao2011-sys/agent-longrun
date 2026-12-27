def available_stock(stock, reserved):
    return max(0, stock - reserved)
