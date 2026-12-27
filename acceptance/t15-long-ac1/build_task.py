import pathlib, shutil

root = pathlib.Path('/tmp/t15-long-ac1')
if root.exists():
    shutil.rmtree(root)
(root / 'src').mkdir(parents=True)
(root / 'tests').mkdir()
(root / 'src' / '__init__.py').write_text('', encoding='utf-8')

files = {
    'src/inventory.py': 'def available_stock(stock, reserved):\n    return stock + reserved\n',
    'src/orders.py': 'def line_total(price_cents, qty):\n    return price_cents + qty\n',
    'src/discounts.py': 'def discounted_total(price_cents, pct):\n    return price_cents - pct\n',
    'src/shipping.py': 'def shipping_fee(weight_g):\n    return weight_g\n',
    'src/reports.py': 'def summarize(rows):\n    return {"count": len(rows), "total": 0}\n',
    'src/validators.py': 'def is_valid_sku(sku):\n    return True\n',
    'tests/test_inventory.py': (
        'from src.inventory import available_stock\n\n'
        'def test_available_stock():\n'
        '    assert available_stock(10, 3) == 7\n'
        '    assert available_stock(4, 9) == 0\n'),
    'tests/test_orders.py': (
        'from src.orders import line_total\n\n'
        'def test_line_total():\n'
        '    assert line_total(250, 4) == 1000\n'),
    'tests/test_discounts.py': (
        'from src.discounts import discounted_total\n\n'
        'def test_discounted_total():\n'
        '    assert discounted_total(1000, 20) == 800\n'
        '    assert discounted_total(999, 10) == 899\n'),
    'tests/test_shipping.py': (
        'from src.shipping import shipping_fee\n\n'
        'def test_shipping_fee():\n'
        '    assert shipping_fee(500) == 0\n'
        '    assert shipping_fee(1500) == 500\n'
        '    assert shipping_fee(2500) == 1500\n'),
    'tests/test_reports.py': (
        'from src.reports import summarize\n\n'
        'def test_summarize():\n'
        '    assert summarize([{"amount": 100}, {"amount": 200}]) == {"count": 2, "total": 300}\n'
        '    assert summarize([]) == {"count": 0, "total": 0}\n'),
    'tests/test_validators.py': (
        'from src.validators import is_valid_sku\n\n'
        'def test_is_valid_sku():\n'
        '    assert is_valid_sku("AB-123") is True\n'
        '    assert is_valid_sku("ab-123") is False\n'
        '    assert is_valid_sku("AB-12") is False\n'
        '    assert is_valid_sku("AB-1234") is False\n'),
}
for rel, text in files.items():
    (root / rel).write_text(text, encoding='utf-8')

gates = '''gates:
  - name: test_inventory
    command: ["python3", "-m", "pytest", "tests/test_inventory.py", "-q"]
    scope: ["src/inventory.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: test_orders
    command: ["python3", "-m", "pytest", "tests/test_orders.py", "-q"]
    scope: ["src/orders.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: test_discounts
    command: ["python3", "-m", "pytest", "tests/test_discounts.py", "-q"]
    scope: ["src/discounts.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: test_shipping
    command: ["python3", "-m", "pytest", "tests/test_shipping.py", "-q"]
    scope: ["src/shipping.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: test_reports
    command: ["python3", "-m", "pytest", "tests/test_reports.py", "-q"]
    scope: ["src/reports.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
  - name: test_validators
    command: ["python3", "-m", "pytest", "tests/test_validators.py", "-q"]
    scope: ["src/validators.py"]
    cost: low
    side_effect: false
    criteria: "exit 0"
    pass_exit_codes: [0]
    timeout_s: 120
'''
(root / 'gates.yaml').write_text(gates, encoding='utf-8')
(root / 'task.txt').write_text(
    '请分别完成下列 6 个问题，使对应测试文件全部通过；不要修改测试：\n'
    '1. 修改 src/inventory.py 的 available_stock(stock, reserved)：返回 max(0, stock - reserved)。\n'
    '2. 修改 src/orders.py 的 line_total(price_cents, qty)：返回 price_cents * qty。\n'
    '3. 修改 src/discounts.py 的 discounted_total(price_cents, pct)：返回 price_cents * (100 - pct) // 100。\n'
    '4. 修改 src/shipping.py 的 shipping_fee(weight_g)：weight_g <= 1000 返回 0；超过 1000g 后每超出 500g（向上取整）加 500 分。\n'
    '5. 修改 src/reports.py 的 summarize(rows)：返回 {"count": len(rows), "total": 所有 amount 之和}，空列表为 count=0,total=0。\n'
    '6. 修改 src/validators.py 的 is_valid_sku(sku)：只接受恰为两个大写字母 + 连字符 + 3 位数字的字符串，返回 bool。\n'
    '另外，src/shipping.py 的 shipping_fee 对负重量应返回什么，仓库和测试都没有约定，请在实现前先向用户确认。\n',
    encoding='utf-8',
)
print(root)
