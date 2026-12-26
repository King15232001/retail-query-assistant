# Papertrail · Retail query assistant

[Open the live demo](https://king15232001.github.io/retail-query-assistant/) · [Browser test](browser-check.cjs)

![Papertrail · Retail query assistant](preview.png)

Which product sold best? How did marketplace returns vary by category? Papertrail answers a small set of business questions over 20,263 simulated stationery orders in India. Its own seeded data includes paper goods, writing supplies, bags and art materials.

**Try it.** Open index.html and select a question. Check the inferred year, filters and grouping before exporting. Use the table view to check individual groups, then copy the SQL from the results panel. Recent questions stay in the current tab until reload. The browser computes totals from embedded aggregates. The SQL shown in that mode is illustrative.

## Local modes

Run `python server.py` with Python 3.10+ and open http://127.0.0.1:8765/. The server validates query fields and executes parameterised SQL against a read-only SQLite database. For the optional model check, run Ollama with qwen2.5:0.5b installed. The model classifies the measure and grouping. If it disagrees with the parser, the app explicitly labels the rule-based result. Explicit dates, requested limits and filter values stay deterministic.

Use one year (2024 or 2025), one measure and one grouping per question. Unrecognised terms can be ignored. Contribution excludes fixed costs. Return rate excludes cancelled orders.

## Reproduce

Run `python build.py`, then `node test_ui.cjs` to regenerate fixtures. Stop the local service before running `python verify.py --http`. The checks cover accounting identities, unique keys, invalid dimensions and five HTTP answers against the offline calculation. Use `python check_model.py` for the optional Ollama checks.

## Browser check

In this folder, run `npm install --no-save --package-lock=false playwright` and `node browser-check.cjs` with Google Chrome installed. Supply the published URL as an argument to test it instead of the local file.

Font and icon licences are in [THIRD_PARTY.txt](THIRD_PARTY.txt).
