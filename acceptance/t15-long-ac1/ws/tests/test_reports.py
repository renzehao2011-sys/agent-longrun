from src.reports import summarize

def test_summarize():
    assert summarize([{"amount": 100}, {"amount": 200}]) == {"count": 2, "total": 300}
    assert summarize([]) == {"count": 0, "total": 0}
