def is_valid_sku(sku):
    if not isinstance(sku, str) or len(sku) != 6 or sku[2] != "-":
        return False
    return (
        "A" <= sku[0] <= "Z"
        and "A" <= sku[1] <= "Z"
        and all("0" <= c <= "9" for c in sku[3:])
    )
