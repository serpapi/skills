# Extract request examples

Use `output=md` for agent tasks with configured SerpApi access. For parameter definitions and limits, read the current [Extract API docs](https://serpapi.com/extract-api.md).

## Page content as Markdown

```json
{"engine":"extract","url":"https://www.python.org/about/","mode":"scrape","output":"md"}
```

With the CLI:

```bash
serpapi extract https://www.python.org/about/ output=md
```

## Structured page data

When the user requests structured data or code must parse JSON-LD, Open Graph, or metadata, request JSON explicitly. This example selects those fields and omits Markdown:

```json
{"engine":"extract","url":"https://www.python.org/about/","mode":"scrape","output":"json","include_markdown":false,"json_restrictor":"page_information,json_ld,open_graph,meta_tags,error"}
```

With the CLI, use `--fields` for field selection:

```bash
serpapi extract https://www.python.org/about/ output=json include_markdown=false --fields page_information,json_ld,open_graph,meta_tags,error
```

Structured fields depend on what the source page contains.

## Discover URLs

This request discovers links from the starting page without reading its sitemaps. Use the returned URLs to choose which pages to extract:

```json
{"engine":"extract","url":"https://www.python.org/","mode":"map","include_sitemap":false,"output":"md"}
```

```bash
serpapi map https://www.python.org/ include_sitemap=false output=md
```

## Extract multiple pages

This crawl extracts at most two pages, including the starting page, and follows links one level deep:

```json
{"engine":"extract","url":"https://www.python.org/","mode":"crawl","max_pages":2,"max_depth":1,"output":"md"}
```

```bash
serpapi crawl https://www.python.org/ max_pages=2 max_depth=1 output=md
```

Unless `--timeout` or `SERPAPI_TIMEOUT` is set, `serpapi crawl` waits up to 300 seconds; the generic `serpapi search` command waits 60 seconds even for a crawl. Both client limits are in seconds. For a cURL crawl, raise the setup probe's `--max-time 60`, for example to `--max-time 300`. The Extract API's `timeout` parameter limits each page fetch in milliseconds, not the whole crawl. A client timeout does not cancel server-side work: each successfully extracted, uncached page can still cost one credit. Do not retry blindly.

Keep the default cache behavior. Inspect each returned page for errors before using its content. For tasks requiring usage accounting, JSON exposes `search_metadata.credits_consumed`.

## Content limits

Extract follows the site's `robots.txt` and does not run JavaScript. CSS filters such as `include_tags` and `exclude_tags` apply to the fetched HTML; they cannot retrieve content that requires JavaScript to load.

Search pages covered by a dedicated SerpApi engine can return that engine's results. Check the returned engine before treating the response as page content.
