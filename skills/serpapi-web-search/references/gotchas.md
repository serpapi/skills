# Request and response gotchas

Use the engine's current MCP resource (`serpapi://engines/<engine>`) when available, otherwise its [official documentation link](engines.md). The Search tool's generic parameter object does not describe every engine's requirements.

## Query and time filters

Do not substitute `q` for every engine's input: YouTube uses `search_query`, Amazon `k`, eBay `_nkw`, App Store `term`, and Facebook/Instagram profiles `profile_id`. Scholar Author uses `author_id`. Maps reviews require a place identifier, not a keyword. Required inputs appear in the engine index.

| Engine | Time filter | Values |
|---|---|---|
| `google_light` | [`as_qdr`](https://serpapi.com/advanced-google-query-parameters#api-parameters-advanced-search-query-parameters-as-qdr) | `d`, `w`, `m`, `y`; append a number, such as `w2` |
| `google` | `tbs` | `qdr:d`, `qdr:w`, `qdr:m`, `qdr:y` |

Resolve place names with the [Locations API](https://serpapi.com/locations-api) when a locale is ambiguous. For Maps, put the city in the query or use `ll`; a map center does not guarantee every result lies within a specific boundary.

## Output and pagination by route

| Route | Response handling |
|---|---|
| MCP | Set `params.output=md` for agent searches. Check the returned content and MCP error status. Use JSON only for explicitly requested structured output, programmatic parsing, or when a follow-up requires an identifier or pagination metadata. |
| CLI | Pass `output=md`; use `--fields` to select relevant sections. Reserve `output=json` with `--jq` for programmatic extraction. Check the process status before trusting output. |
| cURL / REST | Pass `output=md` for agent searches. Keep the setup guide's safe credential transport and check HTTP status plus the body. |

MCP's outer `mode` controls response compaction; it does not select Markdown. Set `output=md` inside `params`. For tasks requiring JSON metadata, `mode="compact"` removes `search_metadata`, `search_parameters`, `search_information`, `pagination`, and `serpapi_pagination`; use complete output for those tasks.

For manual pagination, use the returned next-page link when present. If another page is needed and Markdown has no usable link, request the current page as JSON with pagination fields retained (MCP: outer `mode="complete"`). Read `serpapi_pagination.next` or the engine's next-page token; stop if neither is present. Validate that a next URL is an HTTPS SerpApi Search API URL, then carry its query parameters into the next request through the same route, preserving `output=md` for agent searches and any required filters. Keep authentication in the selected credential source. Never pass a URL as the MCP `params` object or assume every engine uses `start`.

CLI `--all-pages` requires `output=json`; Markdown can paginate manually. Bound automatic pagination with `--max-pages` within the user's search budget; merged result arrays can be large. Stop when pagination is absent, repeats, or reaches the chosen limit.

## Conditional result sections

- Maps can return `place_results` or `local_results`. Inspect both before selecting a business; confirm the returned name and location before extracting contact details or a `data_id`.
- Flights can return `best_flights`, `other_flights`, or both. Combine available groups. Use future dates; one-way requests use `type=2`, while round trips also require `return_date`.
- Google Shopping aggregates retailer feeds; cross-check the retailer's current page when the task needs its exact price. Use `google_light` with a retailer `site:` query to find it.
- Scholar Author returns a page of publications, not necessarily the full list. Follow pagination when a complete bibliography is requested. See [Scholar Author documentation](https://serpapi.com/google-scholar-author-api.md).
- Empty results for a valid task query do not by themselves imply broken authentication. Setup uses a known general probe when it needs to distinguish these cases.

## Cache, archive, and incompatible options

Keep caching enabled unless the task requires a fresh crawl. An identical cached query can be free within one hour; `no_cache=true` forces a new search. Reducing response size does not reduce the number of searches. Only successful searches count toward the search quota. See [Search API behavior](https://serpapi.com/search-api).

Do not combine `no_cache=true` with `async=true`. Async submission is not supported for accounts with [Ludicrous Speed](https://serpapi.com/ludicrous-speed). ZeroTrace disables server-side retention; do not promise archive recovery for those requests.

For a task that requires archive access, retain the search ID from JSON metadata. The [Archive API](https://serpapi.com/search-archive-api) can retrieve retained searches for up to 31 days. Through the CLI, use `serpapi archive "$SEARCH_ID"`; through cURL, use the archive endpoint with the same protected credential method. A search-only MCP connection does not imply an archive tool exists.

On quota, transport, API, or tool failures, consult [serpapi-setup](../../serpapi-setup/SKILL.md) and follow its repair path. Keep the original route and task attached to the diagnostic.
