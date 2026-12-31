from src.a import Counter

def test_snapshot_returns_dict():
    c = Counter(); c.n = 2
    assert c.snapshot() == {"n": 2}
