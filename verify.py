from server import *
import threading

with connect() as c:
    assert c.execute(
        "SELECT COUNT(*),COUNT(DISTINCT id),SUM(revenue),SUM(profit) FROM orders WHERE year=2025"
    ).fetchone()[2:] == (8484022, 1553581)
    assert (
        c.execute(
            "SELECT count(*) FROM orders WHERE profit<>revenue-cost-fees OR (status!='Kept' AND revenue<>0)"
        ).fetchone()[0]
        == 0
    )
    assert c.execute("select count(distinct id) from orders").fetchone()[0] == 20263
cases = json.loads(Path("examples.json").read_text())
for case in cases:
    assert json.loads(json.dumps(query(case["plan"])["rows"])) == case["rows"]
try:
    query(dict(cases[0]["plan"], dimension="invalid"))
except ValueError:
    pass
else:
    raise AssertionError
print(
    "All five browser results match SQLite. Totals, keys, contribution and validation OK."
)
if __name__ == "__main__" and "--http" in __import__("sys").argv:
    s = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    for case in cases:
        req = urllib.request.Request(
            "http://127.0.0.1:8765/analyse",
            json.dumps({"plan": case["plan"]}).encode(),
            {"Content-Type": "application/json"},
        )
        assert (
            json.load(
                urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                    req, timeout=3
                )
            )["rows"]
            == case["rows"]
        )
    print("HTTP tests passed")
    s.shutdown()
