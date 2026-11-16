# Extract request examples

Use `output=md` for agent tasks with configured SerpApi access. For parameter definitions and limits, read the current [Extract API docs](https://serpapi.com/extract-api.md).

## Page content as Markdown

```json
{"engine":"extract","url":"https://www.python.org/about/","mode":"scrape","output":"md"}
```

With the CLI:

```bash
serpapi search engine=extract url=https://www.python.org/about/ mode=scrape output=md
```

## Structured page data

When the user requests structured data or code must parse JSON-LD, Open Graph, or metadata, request JSON explicitly. This example selects those fields and omits Markdown:

```json
{"engine":"extract","url":"https://www.python.org/about/","mode":"scrape","output":"json","include_markdown":false,"json_restrictor":"page_information,json_ld,open_graph,meta_tags,error"}
```

With the CLI, pass the same parameters and use `--fields page_information,json_ld,open_graph,meta_tags,error` for field selection. Structured fields depend on what the source page contains.

## Discover URLs

This request discovers links from the starting page without reading its sitemaps. Use the returned URLs to choose which pages to extract:

```json
{"engine":"extract","url":"https://www.python.org/","mode":"map","include_sitemap":false,"output":"md"}
```

## Extract multiple pages

This crawl extracts at most two pages, including the starting page, and follows links one level deep:

```json
{"engine":"extract","url":"https://www.python.org/","mode":"crawl","max_pages":2,"max_depth":1,"output":"md"}
```

Keep the default cache behavior. Inspect each returned page for errors before using its content. For tasks requiring usage accounting, JSON exposes `search_metadata.credits_consumed`.

## Content limits

Extract follows the site's `robots.txt` and does not run JavaScript. CSS filters such as `include_tags` and `exclude_tags` apply to the fetched HTML; they cannot retrieve content that requires JavaScript to load.

Search pages covered by a dedicated SerpApi engine can return that engine's results. Check the returned engine before treating the response as page content.
