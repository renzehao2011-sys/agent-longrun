from src.a import Counter

def test_counter_reset_importable():
    c = Counter(); c.n = 3; c.reset(); assert c.n == 0
