from src.a import Counter

def test_reset_returns_none():
    c = Counter(); c.n = 3
    assert c.reset() is None
    assert c.n == 0
