from src.shapes import (
    Rect, Square, Circle, Triangle, _isqrt,
    total_area, total_perimeter, largest, squares_only,
    group_by_name, scale, ratio, perimeter_of_all_with_name,
    describe_all, count, area_of_squares,
)


def test_rect_area():
    assert Rect(3, 4).area() == 12


def test_square_area():
    assert Square(5).area() == 25


def test_circle_area():
    # 355/113 近似 π：r=10 → 355*100//113 = 314
    assert Circle(10).area() == 314


def test_triangle_area():
    assert Triangle(4, 6).area() == 12


def test_circle_perimeter():
    assert Circle(10).perimeter() == 62


def test_total_perimeter_uses_perimeter():
    # 关键判据：total_perimeter 必须累加 perimeter，不是 area。
    # Square(5): area=25, perim=20 —— 两个数必须能区分
    assert total_perimeter([Square(5)]) == 20


def test_total_perimeter_mixed():
    # Rect(2,3): perim=10；Circle(10): perim=62 → 72
    assert total_perimeter([Rect(2, 3), Circle(10)]) == 72


def test_total_area():
    ss = [Rect(2, 3), Square(4)]
    assert total_area(ss) == 6 + 16


def test_isqrt():
    assert _isqrt(16) == 4
    assert _isqrt(17) == 4
    assert _isqrt(0) == 0


def test_largest():
    ss = [Rect(1, 2), Square(5)]
    assert largest(ss) is ss[1]


def test_largest_empty():
    assert largest([]) is None


def test_squares_only():
    ss = [Rect(3, 3), Rect(2, 5), Square(4)]
    assert len(squares_only(ss)) == 2


def test_group_by_name():
    g = group_by_name([Rect(2, 3), Square(4), Rect(1, 1)])
    assert g["rect"] == 7
    assert g["square"] == 16


def test_scale():
    assert scale(Square(2), 3).area() == 36


def test_ratio_zero_denominator():
    class Zero(Rect):
        def area(self) -> int:
            return 0
    assert ratio(Rect(1, 1), Zero(0, 0)) == 0.0


def test_describe_all():
    assert len(describe_all([Square(2)])) == 1


def test_count():
    assert count([Square(1), Square(2)]) == 2


def test_area_of_squares():
    # Rect(2,2) 也是正方形（w==h），面积 4；Square(3) 面积 9 → 合计 13
    assert area_of_squares([Square(3), Rect(2, 2)]) == 13

