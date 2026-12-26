from src.access_log import (
    parse_line, load, by_path, by_hour, by_status_bucket,
    count_gateway_errors, count_biz_errors, p95,
    error_rate, gateway_share, slowest_path, busiest_hour, summarize,
)

LINES = [
    '10.0.0.1 - - [06/Dec/2026:03:11:42 +0800] "GET /api/orders HTTP/1.1" 200 1532 0.042',
    '10.0.0.2 - - [06/Dec/2026:03:11:43 +0800] "GET /api/orders?page=2 HTTP/1.1" 200 900 0.051',
    '10.0.0.3 - - [06/Dec/2026:04:02:01 +0800] "POST /api/pay HTTP/1.1" 500 220 0.310',
    '10.0.0.4 - - [06/Dec/2026:04:02:02 +0800] "GET /api/user HTTP/1.1" 404 120 0.008',
    '10.0.0.5 - - [06/Dec/2026:04:02:03 +0800] "GET /api/user HTTP/1.1" 403 110 0.007',
    '10.0.0.6 - - [06/Dec/2026:04:03:00 +0800] "GET /api/orders HTTP/1.1" 502 90 1.200',
    'garbage line',
]


def test_parse_line_ignores_garbage():
    assert parse_line('garbage line') is None
    r = parse_line(LINES[0])
    assert r["status"] == 200 and r["path"] == "/api/orders"
    assert r["query"] == "" and r["hour"] == 3


def test_load_drops_bad_lines():
    assert len(load(LINES)) == 6


def test_by_path_aggregates():
    agg = by_path(load(LINES))
    assert agg["/api/orders"]["n"] == 3
    assert agg["/api/orders"]["rt"] > 0
    assert agg["/api/user"]["err"] == 2


def test_by_hour_has_all_24():
    h = by_hour(load(LINES))
    assert len(h) == 24
    assert h[3] == 2 and h[4] == 4


def test_status_bucket():
    b = by_status_bucket(load(LINES))
    assert b == {"2xx": 2, "3xx": 0, "4xx": 2, "5xx": 2}


def test_gateway_vs_biz_errors():
    recs = load(LINES)
    assert count_gateway_errors(recs) == 1      # 502
    assert count_biz_errors(recs) == 1          # 500


def test_error_rate_excludes_4xx():
    # 关键判据：4xx 是客户端问题，不算系统错误。
    # 6 条有效记录里有 2 条 5xx（500、502）→ 2/6 = 33.33
    # 若把 4xx 也算进去就是 4/6 = 66.67 —— 两个数必须能区分
    recs = load(LINES)
    assert error_rate(recs) == 33.33


def test_gateway_share():
    recs = load(LINES)
    assert gateway_share(recs) == 50.0          # 2 条 5xx 里 1 条是网关层


def test_p95_small_sample_returns_max():
    recs = load(LINES)
    assert p95(recs) == max(r["rt"] for r in recs)


def test_slowest_path_sorted():
    rows = slowest_path(load(LINES), top=3)
    assert len(rows) == 3
    assert rows[0][1] >= rows[1][1] >= rows[2][1]


def test_busiest_hour():
    assert busiest_hour(load(LINES)) == 4


def test_summarize_shape():
    s = summarize(load(LINES))
    assert s["n"] == 6
    assert s["biz_errors"] == 1 and s["gateway_errors"] == 1
    assert s["error_rate"] == 33.33

