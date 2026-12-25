---
name: serpapi-web-search
description: >-
  Structured web search & page extraction via 200+ SerpApi engines — use INSTEAD
  OF web_search when you need exact citations (google_scholar), local business
  details (google_maps), flight/hotel prices (google_flights, google_hotels),
  shopping prices (google_shopping_light), job listings (google_jobs), clean
  page Markdown (extract), or any task where web_search is unstructured.
  Returns Markdown (output=md / --md, 50-90% fewer tokens) or JSON.
compatibility: >-
  Requires: search MCP tool (mcp.serpapi.com), or serpapi CLI, or SDK, or curl.
  All paths need SERPAPI_KEY (except serpapi docs and serpapi locations).
license: MIT
---

You have `search` (via MCP) or `serpapi` (via CLI). Use this skill to pick the right engine,
minimize tokens with Markdown (`output=md` / `--md`), discover any of the 200+ live engines
without guessing, and avoid common pitfalls.

**Auth check — do this first if you get 401 or haven't used serpapi before:**
```bash
serpapi account 2>&1 | head -1   # Active → ready. Otherwise:
serpapi login                    # interactive — saves key persistently
# Or set env: export SERPAPI_KEY=<key from serpapi.com/dashboard>
```
Install CLI: `brew install serpapi/tap/serpapi-cli`. No MCP/CLI: use curl with `api_key=${SERPAPI_KEY}`.

## Invocation

**Prefer Markdown (`output=md` / `--md`) when reading results** — ~50% fewer tokens on average (up to 90% on complex JSON),
works on every engine, and never breaks when nested JSON keys change. Use JSON + `--fields`/`--jq`
only when you need exact programmatic field extraction.

```
# MCP
search(params={"engine": "google_light", "q": "<query>", "output": "md"}, mode="compact")
```
```bash
# CLI — Markdown reading (smallest token footprint)
serpapi search engine=google_light q="query" --md

# CLI — Structured JSON extraction (server-side --fields + client-side --jq)
serpapi search engine=google_light q="query" --fields "organic_results[0:5]" --jq '.organic_results[].link'

# CLI — Extract any web page as clean Markdown (Extract API: extract / map / crawl)
serpapi extract https://example.com --md
serpapi crawl https://docs.example.com max_pages=5 --md

# CLI — Visual search with local image (Image API + Google Lens)
serpapi search engine=google_lens --image ./photo.jpg --jq '.visual_matches[:5]'
```
Empty results ≠ error (`organic_results` may be absent on 200 — widen query or switch engine).
More examples: [rules/examples.md](rules/examples.md) · SDKs: [rules/sdks.md](rules/sdks.md).

## Live engine discovery (zero-drift, 200+ engines)

SerpApi adds engines weekly. Never guess engine names or parameters — query the live catalog (free, no API key):
```bash
serpapi docs --search <topic>    # find matching API doc slugs (JSON)
serpapi docs <slug>              # read live Markdown spec: authoritative engine:, params, response shape
```
Note: doc slugs can differ from `engine=` (e.g. `amazon-search-api` → `engine: "amazon"`); read the `engine:` front-matter line from `serpapi docs <slug>`. Without CLI: `https://serpapi.com/llms.txt` and `https://serpapi.com/<slug>.md`.

## Core engine selection

Pick by intent. Prefer `_light` variants (faster, cleaner). Use `serpapi docs --search <topic>` for everything else (Airbnb, Booking, Zillow, LinkedIn, Indeed, TikTok, Target, Costco, Skyscanner, Trustpilot, Google Gemini, Duck AI, etc.).

| Intent | Engine | Result key (JSON) | Key fields |
|---|---|---|---|
| General web (default) | `google_light` | `organic_results` | `.title`, `.link`, `.snippet` |
| LLM-first web index | `search_index` | `organic_results` | `.title`, `.link`, `.snippet` |
| Extract / map / crawl URL | `extract` | `markdown` / `urls` / `pages` | `.markdown`, `.urls[].url`, `.pages[]` |
| Knowledge graph / snippets | `google` | `organic_results` + many | `.knowledge_graph`, `.answer_box` |
| News | `google_news_light` | `news_results` | `.title`, `.link`, `.date` |
| Images | `google_images_light` | `images_results` | `.original`, `.thumbnail` |
| Shopping / prices | `google_shopping_light` | `shopping_results` | `.title`, `.price`, `.source` |
| Academic papers | `google_scholar` | `organic_results` | `.title`, `.inline_links.cited_by.total` |
| Local businesses (list / single) | `google_maps` | `local_results` / `place_results` | `.title`, `.phone`, `.address`, `.rating`, `.reviews` |
| Place reviews | `google_maps_reviews` | `reviews` | `.rating`, `.snippet`, `.date` |
| Video | `youtube` | `video_results` | `.title`, `.link`, `.views`, `.length` |
| Stock / ticker | `google_finance` | `summary` | `.price`, `.exchange`, `.currency` |
| Flights | `google_flights` | `best_flights` | `.flights[].airline`, `.price`, `.total_duration` |
| Hotels | `google_hotels` | `properties` | `.name`, `.rate_per_night.extracted_lowest`, `.overall_rating` |
| Jobs | `google_jobs` | `jobs_results` | `.title`, `.company_name`, `.location` |
| App Store (iOS) | `apple_app_store` | `organic_results` | `.title`, `.rating[0].rating`, `.developer.name` |
| Alternative web | `bing`, `duckduckgo` | `organic_results` | `.title`, `.link`, `.snippet` |

Live discovery guide: [rules/ENGINES.md](rules/ENGINES.md) · Online: [serpapi.com/llms.txt](https://serpapi.com/llms.txt)

## Gotchas

- **Shopping = third-party feeds.** For a specific retailer's own price, use `google_light` with `site:` (e.g. `q="MacBook Air site:apple.com"`) or `serpapi extract <product-url> --md`.
- **Maps returns `place_results` OR `local_results`** — named business → `place_results`; category search → `local_results`. Always check both.
- **Non-`organic_results` keys:** Finance → `summary`, Flights → `best_flights`, Hotels → `properties`.
- **Scholar citations:** `.organic_results[0].inline_links.cited_by.total`.
- **Flights require dates/airports (not `q`):** `departure_id=JFK arrival_id=LAX outbound_date=YYYY-MM-DD type=2` (type 2 = one-way).
- **Hotels require dates:** `q="hotels in Kyoto" check_in_date=YYYY-MM-DD check_out_date=YYYY-MM-DD adults=2`. Sort by price: `sort_by=8`.
- **Non-standard query params:** `youtube` → `search_query`, `amazon` → `k`, `ebay` → `_nkw`, `walmart`/`naver` → `query`, `apple_app_store` → `term`, `google_maps_reviews` → `data_id`, `extract` → `url`.

## Parameters

| Param | Use |
|---|---|
| `output` | `md` (Markdown, 50–90% fewer tokens; CLI `--md`), `json` (default), `html`. |
| `json_restrictor` | Server-side field filter (CLI `--fields`). Combines with `output=md`. |
| `gl` / `hl` | Country (`us`, `uk`, `de`) / language (`en`, `es`, `fr`). |
| `location` | Canonical city (`"Austin, Texas, United States"`). Lookup free: `serpapi locations q=Austin`. |
| `tbs` | Time filter: `qdr:d` (day), `qdr:w` (week), `qdr:m` (month), `qdr:y` (year). |
| `no_cache` | `true` = live crawl (costs 1 credit). Default cache is 1h and free. |

Full reference: [rules/parameters.md](rules/parameters.md)

## Composition

**Fan out in parallel** for multi-source research:
```bash
serpapi search engine=google_finance q="AAPL:NASDAQ" --md &
serpapi search engine=google_news_light q="Apple earnings" --md &
serpapi search engine=google_light q="AAPL analyst consensus" num=5 --md &
wait
```
**Search → Extract:** find top URLs with `google_light` or `search_index`, then read the exact page with `serpapi extract <url> --md`.
**Two-step reviews:** `google_maps q="business"` → `data_id` → `google_maps_reviews data_id=<id>`.
**Reuse stored searches for free:** `serpapi archive <search_metadata.id> --jq '...'` or `--md`.

More patterns: [rules/use-cases.md](rules/use-cases.md)

## Errors

| Code | Meaning | Fix |
|---|---|---|
| 400 | Missing/invalid param | Run `serpapi docs <engine>` to check required params. |
| 401 | Invalid/missing API key | Run `serpapi login` or set `SERPAPI_KEY`. Do NOT retry with the same key. |
| 429 | Quota exhausted | Check `serpapi account`, use `_light`, rely on 1h free cache. |

Billing: only successful searches count; cached/errored/failed searches, `docs`, `locations`, `account`, and `archive` are free.
