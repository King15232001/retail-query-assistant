"""Run with the local Ollama service up. Compare each answer with its SQLite baseline."""

import json
from pathlib import Path
from server import plan, query

questions = [
    "Margin by channel",
    "Top 5 products by revenue",
    "Return rate by category on Marketplace",
    "Orders by city in 2024",
    "Lowest contribution by product in West",
]
examples = json.loads(Path("examples.json").read_text())
assert len(examples) == len(questions)
for q, example in zip(questions, examples):
    p, mode = plan(q, example["plan"])
    rows = query(p)["rows"]
    assert [list(row) for row in rows] == example["rows"]
    print(q, mode, rows[0], flush=True)
