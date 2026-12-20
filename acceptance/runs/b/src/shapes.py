"""几何形状：面积与周长。

所有长度单位统一为整数（毫米），避免浮点。
"""
from __future__ import annotations

from dataclasses import dataclass


class Shape:
    """形状基类。"""

    name = "shape"

    def area(self) -> int:
        """面积。子类必须覆盖。"""
        raise NotImplementedError

    def perimeter(self) -> int:
        """周长。子类必须覆盖。"""
        raise NotImplementedError

    def describe(self) -> str:
        return f"{self.name}: area={self.area()} perim={self.perimeter()}"

    def is_square(self) -> bool:
        return False


@dataclass
class Rect(Shape):
    """矩形。"""

    w: int
    h: int
    name = "rect"

    def area(self) -> int:
        return self.w * self.h

    def perimeter(self) -> int:
        return 2 * (self.w + self.h)

    def is_square(self) -> bool:
        return self.w == self.h


@dataclass
class Square(Shape):
    """正方形。"""

    side: int
    name = "square"

    def area(self) -> int:
        return self.side * self.side

    def perimeter(self) -> int:
        return 4 * self.side

    def is_square(self) -> bool:
        return True


@dataclass
class Circle(Shape):
    """圆。半径 r，面积用 355/113 近似 π（整数运算）。"""

    r: int
    name = "circle"

    def area(self) -> int:
        return 355 * self.r * self.r // 113

    def perimeter(self) -> int:
        return 2 * 355 * self.r // 113


@dataclass
class Triangle(Shape):
    """直角三角形，两直角边 a、b。"""

    a: int
    b: int
    name = "tri"

    def area(self) -> int:
        return self.a * self.b // 2

    def perimeter(self) -> int:
        # 斜边用整数平方根近似
        return self.a + self.b + _isqrt(self.a * self.a + self.b * self.b)


def _isqrt(n: int) -> int:
    """整数平方根（向下取整）。"""
    if n < 0:
        raise ValueError("负数没有平方根")
    if n == 0:
        return 0
    x = n
    y = (x + 1) // 2
    while y < x:
        x = y
        y = (x + n // x) // 2
    return x


def total_area(shapes: list[Shape]) -> int:
    """所有形状面积之和。"""
    return sum(s.area() for s in shapes)


def total_perimeter(shapes: list[Shape]) -> int:
    """所有形状周长之和。"""
    return sum(s.perimeter() for s in shapes)


def largest(shapes: list[Shape]) -> Shape | None:
    """面积最大的形状。"""
    if not shapes:
        return None
    return max(shapes, key=lambda s: s.area())


def squares_only(shapes: list[Shape]) -> list[Shape]:
    """只保留正方形。"""
    return [s for s in shapes if s.is_square()]


def group_by_name(shapes: list[Shape]) -> dict[str, int]:
    """按类型汇总面积。"""
    out: dict[str, int] = {}
    for s in shapes:
        out[s.name] = out.get(s.name, 0) + s.area()
    return out


def scale(s: Shape, k: int) -> Shape:
    """按比例缩放。"""
    if isinstance(s, Rect):
        return Rect(s.w * k, s.h * k)
    if isinstance(s, Square):
        return Square(s.side * k)
    if isinstance(s, Circle):
        return Circle(s.r * k)
    if isinstance(s, Triangle):
        return Triangle(s.a * k, s.b * k)
    raise TypeError(f"不支持缩放 {type(s).__name__}")


def ratio(a: Shape, b: Shape) -> float:
    """面积比。b 面积为 0 时返回 0。"""
    ba = b.area()
    return a.area() / ba if ba else 0.0


def perimeter_of_all_with_name(shapes: list[Shape], name: str) -> int:
    """某类形状的周长合计。"""
    return sum(s.perimeter() for s in shapes if s.name == name)


def describe_all(shapes: list[Shape]) -> list[str]:
    """每行一个描述。"""
    return [s.describe() for s in shapes]


def count(shapes: list[Shape]) -> int:
    """形状个数。"""
    return len(shapes)


def area_of_squares(shapes: list[Shape]) -> int:
    """正方形面积合计。"""
    return sum(s.area() for s in shapes if s.is_square())
