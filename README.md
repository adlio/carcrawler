# carcrawler

carcrawler is a Python-first, Botasaurus-oriented rewrite of the car crawler pieces from `tampermonkey-crawler`.

What was migrated
- CarMax
- Carvana
- Toyota
- Lexus
- Dealer platform support:
  - DealerOn
  - DealerFire
  - DealerInspire
  - Team Velocity
- AutoTrader

What was intentionally not migrated
- The old Fastify server
- The Tampermonkey runner
- The dashboard

Architecture
- `src/carcrawler/sites/`
  - one parser module per site/platform area
  - pure extraction functions over HTML strings / JSON payloads
- `src/carcrawler/html.py`
  - small BeautifulSoup helpers for robust selector-based extraction
- `src/carcrawler/live.py`
  - optional Botasaurus browser adapter for real browsing
- `src/carcrawler/cli.py`
  - simple CLI for parsing fixtures or running live crawls
- `tests/fixtures/`
  - migrated HTML fixtures from the source monorepo
- `tests/`
  - deterministic pytest coverage for fixture-driven extraction and JSON parsing

Why this design
- Most of the valuable logic in the TS repo was selector and payload extraction, not the Tampermonkey orchestration.
- The new package keeps extraction pure and testable.
- Live crawling is optional and separated behind a thin runtime adapter because production sites are volatile and anti-bot behavior can make CI end-to-end runs flaky.

Install
```bash
python3 -m pip install -e .[dev]
```

Optional live crawling support
```bash
python3 -m pip install -e .[dev,live]
```

Run tests
```bash
pytest
```

CLI examples
Parse a fixture with a site parser:
```bash
carcrawler parse-fixture carmax tests/fixtures/carmax/carmax-results.html
```

Run an optional live crawl with Botasaurus:
```bash
carcrawler crawl carmax https://www.carmax.com/cars
```

Notes on live crawling
- Live crawling is best-effort only.
- Tests do not depend on production sites.
- CI/local verification is intentionally fixture-driven and headless.
- If Botasaurus is not installed, the CLI will tell you to install the `live` extra.

Limitations
- Some selectors are still necessarily class-based because the live sites do not expose stable semantic hooks for every field.
- Dealer platforms vary heavily between dealerships; the platform parsers are designed around the patterns already captured in the source fixtures/tests.
- The Botasaurus adapter is intentionally thin and not a replacement for a full queueing/orchestration system.

Migrated test philosophy
- Prefer fixture and payload tests for deterministic coverage.
- Cover edge cases from the original TS tests: missing IDs, malformed JSON, recommendation/sponsored exclusion, JSON-LD parsing, detail-page payload parsing, and dealer platform detection.
