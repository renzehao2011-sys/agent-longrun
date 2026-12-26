from src.task_queue import (
    Queue, Task, next_delay, run_once, drain,
    MAX_ATTEMPTS, BASE_DELAY_SEC, MAX_DELAY_SEC, TASK_TIMEOUT_SEC,
)


def test_next_delay_first_retry_is_base():
    # 关键判据：第一次重试等 1 秒（不是 2 秒）。
    # 退避序列必须是 1, 2, 4, 8 —— 从 BASE_DELAY_SEC 起跳。
    assert next_delay(1) == BASE_DELAY_SEC
    assert next_delay(2) == 2 * BASE_DELAY_SEC
    assert next_delay(3) == 4 * BASE_DELAY_SEC
    assert next_delay(4) == 8 * BASE_DELAY_SEC


def test_next_delay_caps():
    assert next_delay(20) == MAX_DELAY_SEC


def test_next_delay_zero():
    assert next_delay(0) == 0.0


def test_put_dedupes():
    q = Queue()
    a = q.put("t1", {"x": 1})
    b = q.put("t1", {"x": 2})
    assert a is b and len(a.payload) == 1
    assert q.size() == 1


def test_take_returns_none_when_not_due():
    q = Queue(now=0)
    q.put("t1")
    q.advance(-1)          # 时钟倒退，任务还没到期
    assert q.take() is None


def test_take_and_complete():
    q = Queue(now=10)
    q.put("t1")
    t = q.take()
    assert t is not None and t.running and t.id == "t1"
    assert q.in_flight() == 1
    q.complete("t1")
    assert q.in_flight() == 0 and q.stats()["done"] == 1


def test_fail_requeues_with_backoff():
    q = Queue(now=0)
    q.put("t1")
    q.take()
    assert q.fail("t1", "boom") is True
    assert q.size() == 1
    # 第一次重试在 now + next_delay(1) = 1.0 秒后
    q.advance(0.5)
    assert q.take() is None
    q.advance(0.6)
    assert q.take() is not None


def test_fail_until_dead():
    q = Queue(now=0)
    q.put("t1")
    for _ in range(MAX_ATTEMPTS):
        q.take()
        q.fail("t1", "always fails")
        q.advance(100)
    assert q.dead() == ["t1"]
    assert q.size() == 0


def test_requeue_dead():
    q = Queue(now=0)
    q.put("t1")
    for _ in range(MAX_ATTEMPTS):
        q.take()
        q.fail("t1")
        q.advance(100)
    assert q.requeue_dead("t1") is True
    assert q.dead() == []
    assert q.take() is not None


def test_sweep_timeout():
    q = Queue(now=0)
    q.put("t1")
    q.take()
    q.advance(TASK_TIMEOUT_SEC - 1)
    assert q.sweep_timeout() == []
    q.advance(2)
    assert q.sweep_timeout() == ["t1"]


def test_run_once_retry_then_dead():
    q = Queue(now=0)
    q.put("t1")

    def boom(t):
        raise RuntimeError("nope")

    seq = []
    for _ in range(MAX_ATTEMPTS):
        seq.append(run_once(q, boom))
        q.advance(100)
    # 前 MAX_ATTEMPTS-1 次重试，第 MAX_ATTEMPTS 次进死信
    assert seq == ["retry"] * (MAX_ATTEMPTS - 1) + ["dead"], seq
    assert q.dead() == ["t1"]


def test_drain_completes_all():
    q = Queue(now=0)
    for i in range(3):
        q.put(f"t{i}")
    counts = drain(q, lambda t: None)
    assert counts["done"] == 3
    assert q.stats()["done"] == 3

