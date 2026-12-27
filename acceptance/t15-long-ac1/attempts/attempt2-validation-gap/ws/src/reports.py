def summarize(rows):
    return {"count": len(rows), "total": sum(row["amount"] for row in rows)}
