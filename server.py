"""Local retail question service. Only validated plans can reach the SQL compiler."""

import json, os, sqlite3, urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent


def connect():
    return sqlite3.connect((ROOT / "data/retail.db").as_uri() + "?mode=ro", uri=True)


metrics = dict(
    revenue="SUM(revenue)",
    profit="SUM(profit)",
    orders="SUM(status='Kept')",
    returns="SUM(status='Returned')",
    margin="100.0*SUM(profit)/NULLIF(SUM(revenue),0)",
    rate="100.0*SUM(status='Returned')/NULLIF(SUM(status!='Cancelled'),0)",
)
dimensions = ["region", "city", "channel", "category", "product"]
with connect() as c:
    options = {
        k: [x[0] for x in c.execute("select distinct " + k + " from orders")]
        for k in dimensions + ["year"]
    }


def plan(question, parsed):
    # Small local models only classify the requested measure and grouping.
    # Keep exact names, dates and limits from the deterministic parser.
    schema = {
        "type": "object",
        "properties": {
            "metric": {"type": "string", "enum": list(metrics)},
            "dimension": {"type": "string", "enum": dimensions},
        },
        "required": ["metric", "dimension"],
        "additionalProperties": False,
    }
    prompt = "Identify the measure and grouping. Use rate for return rate, profit for contribution, orders for order counts. Example: Sales by city means revenue and city."
    payload = {
        "model": os.getenv("RETAIL_MODEL", "qwen2.5:0.5b"),
        "stream": False,
        "format": schema,
        "options": {"temperature": 0, "num_predict": 60},
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": question},
        ],
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat",
        json.dumps(payload).encode(),
        {"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        label = json.loads(json.load(r)["message"]["content"])
    if not isinstance(label, dict) or any(
        label.get(k) != parsed[k] for k in ("metric", "dimension")
    ):
        return parsed, "Model disagreement · rule-based result"
    return dict(
        parsed, metric=label["metric"], dimension=label["dimension"]
    ), "Ollama + rule check"


def query(p):
    d, m, f, a, n = [
        p[k] for k in ("dimension", "metric", "filters", "ascending", "limit")
    ]
    if (
        d not in dimensions
        or m not in metrics
        or type(n) != int
        or not 1 <= n <= 20
        or type(a) != bool
        or not isinstance(f, dict)
        or "year" not in f
        or any(k not in options or v not in options[k] for k, v in f.items())
    ):
        raise ValueError()
    sql = (
        f"SELECT {d}, {metrics[m]} AS value FROM orders WHERE "
        + " AND ".join(k + " = ?" for k in f)
        + f" GROUP BY {d} ORDER BY value "
        + ("ASC" if a else "DESC")
        + f", {d} LIMIT ?"
    )
    args = [*f.values(), n]
    with connect() as c:
        rows = c.execute(sql, args).fetchall()
    return dict(plan=p, sql=sql + "\n" + json.dumps(args), rows=rows)


class Handler(BaseHTTPRequestHandler):
    def reply(self, b, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path not in ["/", "/index.html"]:
            return self.send_error(404)
        self.reply((ROOT / (self.path[1:] or "index.html")).read_bytes(), "text/html")

    def do_POST(self):
        if (
            self.path != "/analyse"
            or self.headers.get_content_type() != "application/json"
            or self.headers.get("Host") != "127.0.0.1:8765"
        ):
            return self.send_error(403)
        try:
            obj = json.loads(
                self.rfile.read(min(4096, int(self.headers["Content-Length"])))
            )
            if "question" in obj:
                parsed, source = plan(obj["question"], obj["plan"])
                result = dict(query(parsed), source=source)
            else:
                result = query(obj["plan"])
        except OSError:
            result = {
                "error": "Local model unavailable. Check Ollama or choose Python + SQLite."
            }
        except (ValueError, KeyError, TypeError):
            result = {"error": "Unsupported query plan. Try one of the examples."}
        self.reply(json.dumps(result).encode(), "application/json")


if __name__ == "__main__":
    print("Open http://127.0.0.1:8765", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
