class Counter:
    def __init__(self):
        self.n = 0

    def reset(self):
        self.n = 0
        return None
        # 返回值语义尚未定义

    def snapshot(self):
        return {"n": self.n}
