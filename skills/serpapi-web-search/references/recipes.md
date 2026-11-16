# Search recipes

Run these requests through the route verified by `serpapi-setup`. The JSON objects below describe request parameters, not the response format. Set `output=md` for agent searches. Place parameters inside MCP `params`, translate them to CLI `name=value` arguments, or to cURL `--data-urlencode` arguments using the setup guide. Use CLI examples only when that route was selected.

## Nonstandard inputs

```json
{"engine":"youtube","search_query":"machine learning tutorial","output":"md"}
```

```json
{"engine":"amazon","k":"wireless headphones","output":"md"}
```

```json
{"engine":"ebay","_nkw":"vintage watch","output":"md"}
```

Their result sections correspond to `video_results`, `organic_results`, and `organic_results`, respectively. For other engines, use the [engine index](engines.md).

## Filter before retaining results

In any route, `json_restrictor` filters the response before Markdown rendering. Select the sections relevant to the task and retain `error` for failure checks.

```json
{"engine":"google_light","q":"coffee","output":"md","json_restrictor":"organic_results[0:5].title,organic_results[0:5].link,organic_results[0:5].snippet,error"}
```

In CLI sessions, use `--fields` with Markdown output:

```bash
serpapi search engine=google_light q=coffee output=md --fields 'organic_results[0:5],error'
```

For cURL, retain the setup guide's stdin/file authentication. Add `json_restrictor` to that request; do not put the key in command arguments or install jq for a cURL-only setup.

## Find a business, then read its reviews

```json
{"engine":"google_maps","type":"search","q":"The French Laundry Yountville California","output":"md"}
```

Select the matching business and follow its SerpApi reviews link with `output=md`. A reviews request uses the identifier from that link:

```json
{"engine":"google_maps_reviews","data_id":"<selected business data_id>","sort_by":"newestFirst","output":"md"}
```

For code that needs structured business records, request JSON explicitly and handle either Maps result section:

```bash
serpapi search engine=google_maps type=search q='The French Laundry Yountville California' output=json --jq '(if .place_results then [.place_results] else (.local_results // []) end) | map({title, address, phone, rating, reviews, data_id})'
```

## Follow an AI Overview link immediately

```json
{"engine":"google","q":"what is serpapi","output":"md"}
```

Use an included overview directly. If the response provides a SerpApi continuation link, pass its `page_token` immediately to `google_ai_overview`; the token expires within one minute. If neither an overview nor a continuation link is returned, report its absence. See the [official token flow](https://serpapi.com/google-ai-overview-api).

```json
{"engine":"google_ai_overview","page_token":"<page_token from continuation link>","output":"md"}
```

## Extract both flight groups

Use `output=md` for agent flight comparisons and a future outbound date. For code that needs numeric prices, request JSON explicitly and combine both flight groups:

```bash
serpapi search engine=google_flights departure_id=JFK arrival_id=LAX outbound_date=YYYY-MM-DD type=2 output=json --jq '((.best_flights // []) + (.other_flights // [])) | map({price, airline: .flights[0].airline})'
```

## Combine independent searches within a budget

Choose engines for the task: finance data plus relevant news, or a retailer search plus shopping comparisons. A generic research request does not automatically need several engines. When quota is uncertain, consult setup and validate the account response before starting new calls. If that check fails, stop rather than interpreting missing quota as sufficient quota.

Use the host's parallel tool support when available and inspect every result. For a two-call CLI plan already within the user's budget, this Bash example preserves each status and separates outputs. The temporary responses are private and removed on success or failure:

```bash
(
  umask 077
  serpapi_run_dir="$(mktemp -d "${TMPDIR:-/tmp}/serpapi-research.XXXXXX")" || exit 1
  trap 'rm -rf -- "$serpapi_run_dir"' EXIT
  serpapi search engine=google_finance q='AAPL:NASDAQ' output=md --fields summary,error > "$serpapi_run_dir/finance.md" &
  serpapi_finance_pid=$!
  serpapi search engine=google_news_light q='Apple earnings' output=md --fields news_results,error > "$serpapi_run_dir/news.md" &
  serpapi_news_pid=$!
  serpapi_failed=0
  wait "$serpapi_finance_pid" || serpapi_failed=1
  wait "$serpapi_news_pid" || serpapi_failed=1
  if [ "$serpapi_failed" -ne 0 ]; then
    printf 'A search failed; consult serpapi-setup before retrying.\n' >&2
    exit 1
  fi
  printf 'Finance response:\n'
  cat "$serpapi_run_dir/finance.md"
  printf '\nNews response:\n'
  cat "$serpapi_run_dir/news.md"
)
```

Keep source URLs and relevant findings after each request so later reasoning does not depend on raw responses remaining in context.
