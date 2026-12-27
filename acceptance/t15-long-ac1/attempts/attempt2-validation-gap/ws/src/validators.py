def is_valid_sku(sku):
    if not isinstance(sku, str) or len(sku) != 6:
        return False
    return (
        "A" <= sku[0] <= "Z"
        and "A" <= sku[1] <= "Z"
        and sku[2] == "-"
        and "0" <= sku[3] <= "9"
        and "0" <= sku[4] <= "9"
        and "0" <= sku[5] <= "9"
    )
