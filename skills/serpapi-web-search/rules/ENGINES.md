# SerpApi Search Engines — Live Discovery & Core Reference

SerpApi ships new engines weekly (200+ live APIs across search, e-commerce, travel, jobs, social, AI modes, and page extraction). Instead of maintaining a static list that drifts out of date, **query SerpApi's live catalog directly** (free, no API key required).

## Live Discovery (Zero-Drift)

```bash
# List all 200+ live engines as JSON (cached locally 24h; add --refresh to force)
serpapi docs

# Search by topic, site, or keyword
serpapi docs --search flights
serpapi docs --search jobs
serpapi docs --search amazon

# Read any engine's full Markdown spec (parameters, example request, response JSON)
serpapi docs google_flights
serpapi docs extract
serpapi docs tiktok_shop
```

**Without `serpapi-cli` (curl / HTTP):**
- Full catalog index: `https://serpapi.com/llms.txt`
- Any engine's Markdown spec: `https://serpapi.com/<slug>.md` (e.g. `https://serpapi.com/google-flights-api.md`)
- Online catalog: [serpapi.com/search-engine-apis](https://serpapi.com/search-engine-apis)

## High-Frequency Core Engines

Prefer `_light` variants when available (faster, smaller). Pass `--md` (`output=md`) for LLM-optimized Markdown (50–90% fewer tokens).

| Category | Core Engines | Non-Standard Query Param |
|---|---|---|
| **Web & LLM Index** | `google_light` (default), `google`, `search_index` (SerpApi's LLM-first web index), `bing`, `duckduckgo`, `duckduckgo_light`, `brave`, `startpage`, `wikipedia` | `yahoo` (`p`), `yandex` (`text`), `naver` (`query`) |
| **Page Extraction** | `extract` (`mode=scrape`, `mode=map`, `mode=crawl` — CLI shortcuts: `serpapi extract`, `serpapi map`, `serpapi crawl`) | `url` |
| **AI Search Modes** | `google_ai_mode`, `google_ai_overview`, `google_gemini`, `bing_copilot`, `brave_ai_mode`, `duck_ai`, `naver_ai_mode` | `google_ai_overview` (`page_token`), `naver_*` (`query`) |
| **News, Images, Video** | `google_news_light`, `google_images_light`, `google_lens` (CLI `--image`), `google_videos_light`, `youtube`, `youtube_video_transcript`, `tiktok_discover`, `tiktok_explore`, `tiktok_video` | `youtube` (`search_query`), `youtube_video_transcript` (`v`), `google_lens` (`url` or `image_id`) |
| **Shopping & E-Commerce** | `google_shopping_light`, `amazon`, `amazon_product`, `ebay`, `walmart`, `home_depot`, `target`, `best_buy`, `costco`, `etsy`, `tiktok_shop` | `amazon` (`k`), `ebay` (`_nkw`), `walmart` (`query`) |
| **Travel & Local** | `google_maps`, `google_maps_reviews`, `google_flights`, `google_hotels`, `airbnb`, `booking`, `expedia_flights`, `expedia_hotels`, `skyscanner_flights`, `tripadvisor`, `yelp`, `apple_maps` | `google_flights` (`departure_id`, `arrival_id`, `outbound_date`), `google_maps_reviews` (`data_id`), `yelp` (`find_desc`, `find_loc`) |
| **Finance, Academic, Legal** | `google_finance`, `yahoo_finance`, `google_scholar`, `google_scholar_case_law`, `google_patents`, `researchgate_publications`, `google_trends` | `google_scholar_case_law` (`case_id`) |
| **Jobs, Real Estate, Social** | `google_jobs`, `linkedin_jobs`, `indeed_jobs`, `glassdoor_jobs`, `upwork_jobs`, `zillow`, `realtor`, `linkedin_profile`, `instagram_profile`, `facebook_profile`, `trustpilot_reviews`, `crunchbase_profile` | Run `serpapi docs <engine>` for exact params |
| **App Stores** | `apple_app_store`, `apple_product`, `apple_reviews`, `google_play`, `google_play_product`, `chrome_web_store` | `apple_app_store` (`term`), `apple_product`/`apple_reviews` (`product_id`) |

---
Response keys: [response.md](response.md) · Usage: [SKILL.md](../SKILL.md) · Live catalog: `serpapi docs` / [serpapi.com/llms.txt](https://serpapi.com/llms.txt)
