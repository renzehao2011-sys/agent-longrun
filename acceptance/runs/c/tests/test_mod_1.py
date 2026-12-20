from src.mod_1 import clamp

def test_lo():
    assert clamp(-5, 0, 10) == 0

def test_hi():
    assert clamp(50, 0, 10) == 10

