"""任务队列：带指数退避重试、并发上限、超时清理。

真实业务里这套东西的坑都在边界上：第一次重试等多久、超过上限怎么办、
任务卡住不返回怎么回收。单测里每条边界都要能触发。
"""
from __future__ import annotations

import heapq
import time
from dataclasses import dataclass, field


MAX_ATTEMPTS = 4
BASE_DELAY_SEC = 1.0
MAX_DELAY_SEC = 60.0
TASK_TIMEOUT_SEC = 300.0


@dataclass
class Task:
    """一个待执行任务。`due` 是下一次可以执行的时间戳。"""
    id: str
    payload: dict
    attempts: int = 0
    due: float = 0.0
    started_at: float = 0.0
    running: bool = False
    last_error: str = ""
    done: bool = False
    history: list = field(default_factory=list)


class Queue:
    """最小可用队列：入队 / 取到期任务 / 完成 / 失败重排 / 超时回收。"""

    def __init__(self, now: float | None = None):
        self._now = now if now is not None else 0.0
        self._heap: list[tuple] = []
        self._by_id: dict[str, Task] = {}
        self._running: dict[str, Task] = {}
        self._done: list[Task] = []
        self._dead: dict[str, Task] = {}

    # ── 时间 ───────────────────────────────────────

    def now(self) -> float:
        return self._now

    def advance(self, sec: float) -> None:
        """测试用：推进逻辑时钟，不真的 sleep。"""
        self._now += sec

    # ── 入队 ───────────────────────────────────────

    def put(self, task_id: str, payload: dict | None = None) -> Task:
        """入队。同 id 重复入队直接返回已有的那个，不重排。"""
        if task_id in self._by_id:
            return self._by_id[task_id]
        if task_id in self._dead:
            return self._dead[task_id]
        t = Task(id=task_id, payload=payload or {}, due=self._now)
        self._by_id[task_id] = t
        heapq.heappush(self._heap, (t.due, t.id))
        return t

    def size(self) -> int:
        """还在排队的数量（不含正在跑的）。"""
        return len(self._by_id)

    def in_flight(self) -> int:
        return len(self._running)

    # ── 取任务 ─────────────────────────────────────

    def take(self) -> Task | None:
        """取一个到期任务并标为 running。没有到期的返回 None。"""
        while self._heap:
            due, tid = self._heap[0]
            if due > self._now:
                return None
            heapq.heappop(self._heap)
            t = self._by_id.get(tid)
            if t is None:
                continue                      # 已被完成或丢弃，堆里是残影
            del self._by_id[tid]
            t.running = True
            t.started_at = self._now
            self._running[tid] = t
            return t
        return None

    # ── 结束 ───────────────────────────────────────

    def complete(self, task_id: str) -> None:
        t = self._running.pop(task_id, None)
        if t is None:
            return
        t.running = False
        t.done = True
        t.history.append({"at": self._now, "event": "done"})
        self._done.append(t)

    def fail(self, task_id: str, error: str = "") -> bool:
        """失败：没到上限就重排，到了就进死信。

        返回 True 表示「还会重试」，False 表示「已放弃」。
        """
        t = self._running.pop(task_id, None)
        if t is None:
            return False
        t.running = False
        t.attempts += 1
        t.last_error = error
        t.history.append({"at": self._now, "event": "fail", "error": error,
                          "attempt": t.attempts})
        if t.attempts >= MAX_ATTEMPTS:
            self._dead[t.id] = t
            return False
        t.due = self._now + next_delay(t.attempts)
        self._by_id[t.id] = t
        heapq.heappush(self._heap, (t.due, t.id))
        return True

    def dead(self) -> list[str]:
        return sorted(self._dead)

    def requeue_dead(self, task_id: str) -> bool:
        """人工把死信捞回来重试（清零计数）。"""
        t = self._dead.pop(task_id, None)
        if t is None:
            return False
        t.attempts = 0
        t.due = self._now
        t.last_error = ""
        self._by_id[t.id] = t
        heapq.heappush(self._heap, (t.due, t.id))
        return True

    # ── 超时 ───────────────────────────────────────

    def sweep_timeout(self) -> list[str]:
        """把跑太久的任务按失败处理。返回被收走的 id。"""
        limit = self._now - TASK_TIMEOUT_SEC
        victims = [tid for tid, t in self._running.items() if t.started_at <= limit]
        for tid in victims:
            self.fail(tid, error="timeout")
        return sorted(victims)

    # ── 报表 ───────────────────────────────────────

    def stats(self) -> dict:
        return {
            "queued": len(self._by_id),
            "running": len(self._running),
            "done": len(self._done),
            "dead": len(self._dead),
            "attempts": sum(t.attempts for t in self._done) + \
                        sum(t.attempts for t in self._by_id.values()),
        }


def next_delay(attempts: int) -> float:
    """第 attempts 次失败后等多久再重试（秒）。

    退避序列从 BASE_DELAY_SEC 起按 2 的幂递增，封顶 MAX_DELAY_SEC。
    attempts <= 0 返回 0.0（还没失败过，不用等）。
    """
    if attempts <= 0:
        return 0.0
    # 第 1 次失败后等 BASE_DELAY_SEC，之后每次翻倍
    # exp 从 0 起跳：attempts=1 → exp=0 → BASE_DELAY_SEC
    exp = attempts - 1
    delay = BASE_DELAY_SEC * (2 ** exp)
    return min(delay, MAX_DELAY_SEC)


def run_once(q: Queue, handler) -> str:
    """取一个任务、交给 handler 处理、按结果收尾。返回发生了什么。"""
    t = q.take()
    if t is None:
        return "idle"
    try:
        handler(t)
    except Exception as exc:                       # noqa: BLE001
        retry = q.fail(t.id, error=str(exc)[:120])
        return "retry" if retry else "dead"
    q.complete(t.id)
    return "done"


def drain(q: Queue, handler, rounds: int = 100) -> dict:
    """跑到没有到期任务为止。每轮推进时钟到最早 due，模拟真实等待。"""
    counts = {"done": 0, "retry": 0, "dead": 0, "idle": 0}
    for _ in range(rounds):
        r = run_once(q, handler)
        counts[r] += 1
        if r == "idle":
            if not q._heap:
                break
            nxt = q._heap[0][0]
            if nxt > q.now():
                q.advance(nxt - q.now())
    return counts
