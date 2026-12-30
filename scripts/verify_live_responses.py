#!/usr/bin/env python3
"""Run live, credential-safe checks for response structures used in the docs."""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

import yaml

SEARCH_URL = "https://serpapi.com/search.json"


@dataclass(frozen=True)
class Check:
    name: str
    params: dict[str, str]
    required_paths: tuple[str, ...]
    any_paths: tuple[str, ...] = ()
    max_lengths: tuple[tuple[str, int], ...] = ()
    exact_top_level_keys: tuple[str, ...] = ()
    alternative_item_paths: tuple[tuple[str, tuple[str, ...]], ...] = ()
    expected_values: tuple[tuple[str, Any], ...] = ()
    required_item_paths: tuple[tuple[str, tuple[str, ...]], ...] = ()
    response_format: str = "json"


@dataclass(frozen=True)
class NoResults:
    detail: str

    def __str__(self) -> str:
        return self.detail


def first(value: Any) -> Any:
    if not isinstance(value, list) or not value:
        raise KeyError("expected a non-empty list")
    return value[0]


def resolve(data: Any, path: str) -> Any:
    value = data
    for part in path.split("."):
        list_item = part.endswith("[]")
        key = part[:-2] if list_item else part
        if not isinstance(value, dict) or key not in value:
            raise KeyError(path)
        value = value[key]
        if list_item:
            value = first(value)
    if value is None or value == "" or value == [] or value == {}:
        raise KeyError(path)
    return value


def has_path(data: Any, path: str) -> bool:
    try:
        resolve(data, path)
    except (KeyError, TypeError):
        return False
    return True


def lookup(data: Any, path: str) -> Any:
    value = data
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            raise KeyError(path)
        value = value[key]
    return value


def item_problem(data: Any, collection: str, paths: tuple[str, ...]) -> str | NoResults | None:
    try:
        values = lookup(data, collection)
    except KeyError:
        values = None
    if not isinstance(values, list):
        return f"expected a list at {collection}"
    if not values:
        return NoResults(f"empty collection: {collection}")
    if any(isinstance(item, dict) and item and all(has_path(item, path) for path in paths) for item in values):
        return None
    if not paths:
        return f"no nonempty result object in {collection}"
    return f"no item in {collection} has all required paths: {', '.join(paths)}"


def items(collection: str, *paths: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    return ((collection, paths),)


def build_checks() -> list[Check]:
    today = dt.date.today()
    flight_date = (today + dt.timedelta(days=30)).isoformat()
    check_in = (today + dt.timedelta(days=30)).isoformat()
    check_out = (today + dt.timedelta(days=32)).isoformat()
    return [
        Check("Setup probe", {"engine": "google_light", "q": "serpapi setup check"}, ("organic_results[].title", "organic_results[].link")),
        Check("Google Light fields", {"engine": "google_light", "q": "coffee"}, (), required_item_paths=items("organic_results", "title", "link", "snippet")),
        Check("Google fields", {"engine": "google", "q": "SerpApi"}, (), required_item_paths=items("organic_results", "title", "link", "snippet")),
        Check("Google Light time filter", {"engine": "google_light", "q": "AI", "as_qdr": "w"}, (), expected_values=(("search_parameters.as_qdr", "w"),), required_item_paths=items("organic_results")),
        Check("Google News Light", {"engine": "google_news_light", "q": "technology"}, (), required_item_paths=items("news_results", "title", "link", "date")),
        Check("Google Images Light", {"engine": "google_images_light", "q": "sunset"}, (), required_item_paths=items("images_results", "original", "thumbnail")),
        Check("Google Images", {"engine": "google_images", "q": "sunset"}, (), required_item_paths=items("images_results", "original", "thumbnail")),
        Check("Google Shopping Light", {"engine": "google_shopping_light", "q": "headphones"}, (), required_item_paths=items("shopping_results", "title", "price", "source")),
        Check("Google Shopping", {"engine": "google_shopping", "q": "headphones"}, (), required_item_paths=items("shopping_results", "title", "price", "source")),
        Check("Google Scholar citation", {"engine": "google_scholar", "q": "attention is all you need"}, (), required_item_paths=items("organic_results", "inline_links.cited_by.total")),
        Check("Google Maps place", {"engine": "google_maps", "type": "search", "q": "The French Laundry Yountville California"}, ("place_results.phone", "place_results.address", "place_results.rating", "place_results.reviews")),
        Check("Google Maps list", {"engine": "google_maps", "type": "search", "q": "coffee shops Austin Texas"}, (), required_item_paths=items("local_results", "title", "address", "rating", "reviews")),
        Check("Google Maps reviews", {"engine": "google_maps_reviews", "data_id": "0x89c25090129c363d:0x40c6a5770d25022b"}, (), required_item_paths=items("reviews", "rating", "snippet", "date")),
        Check("YouTube", {"engine": "youtube", "search_query": "machine learning tutorial"}, (), required_item_paths=items("video_results", "title", "link", "views", "length")),
        Check("Google Finance", {"engine": "google_finance", "q": "AAPL:NASDAQ"}, ("summary.price", "summary.extracted_price", "summary.exchange", "summary.currency", "graph[]")),
        Check("Google Flights", {"engine": "google_flights", "departure_id": "JFK", "arrival_id": "LAX", "outbound_date": flight_date, "type": "2"}, (), alternative_item_paths=tuple((root, ("price", "total_duration", "flights[].airline")) for root in ("best_flights", "other_flights"))),
        Check("Google Hotels", {"engine": "google_hotels", "q": "hotels in Kyoto", "check_in_date": check_in, "check_out_date": check_out, "adults": "2", "sort_by": "8"}, (), required_item_paths=items("properties", "name", "rate_per_night.extracted_lowest", "total_rate.extracted_lowest", "overall_rating")),
        Check("Google Jobs", {"engine": "google_jobs", "q": "software engineer"}, (), required_item_paths=items("jobs_results", "title", "company_name", "location")),
        Check("Apple App Store", {"engine": "apple_app_store", "term": "Notion"}, (), required_item_paths=items("organic_results", "title", "rating[].rating", "rating[].count", "developer.name")),
        Check("Bing", {"engine": "bing", "q": "coffee"}, (), required_item_paths=items("organic_results", "title", "link", "snippet")),
        Check("Bing News", {"engine": "bing_news", "q": "technology"}, (), required_item_paths=items("organic_results", "title", "link", "date")),
        Check("DuckDuckGo", {"engine": "duckduckgo", "q": "coffee"}, (), required_item_paths=items("organic_results", "title", "link", "snippet")),
        Check("DuckDuckGo News", {"engine": "duckduckgo_news", "q": "technology"}, (), required_item_paths=items("news_results", "title", "link", "date")),
        Check("Amazon", {"engine": "amazon", "k": "wireless headphones"}, (), required_item_paths=items("organic_results", "title")),
        Check("Walmart", {"engine": "walmart", "query": "wireless headphones"}, (), required_item_paths=items("organic_results", "title")),
        Check("eBay", {"engine": "ebay", "_nkw": "vintage watch"}, (), required_item_paths=items("organic_results", "title")),
        Check("Google Videos Light", {"engine": "google_videos_light", "q": "coffee"}, (), required_item_paths=items("video_results", "title")),
        Check("Google Trends", {"engine": "google_trends", "q": "coffee"}, ("interest_over_time",)),
        Check("Google Sports game", {"engine": "google_sports", "kgmid": "/g/11yf4mtmkl", "sp": "ft", "type": "game"}, ("game_results",)),
        Check("Search Index", {"engine": "search_index", "q": "serpapi documentation"}, (), required_item_paths=items("organic_results", "title", "link", "snippet", "position")),
        Check("JSON Restrictor", {"engine": "google_light", "q": "coffee", "json_restrictor": "organic_results[0:3]"}, ("organic_results[]",), max_lengths=(("organic_results", 3),), exact_top_level_keys=("organic_results",)),
        Check("Extract scrape", {"engine": "extract", "url": "https://www.python.org/about/", "mode": "scrape"}, ("markdown", "page_information.title")),
        Check("Google Light Markdown", {"engine": "google_light", "q": "coffee", "output": "md"}, (), response_format="markdown"),
    ]


def fetch(params: dict[str, str], api_key: str, response_format: str = "json") -> Any:
    query = urllib.parse.urlencode({**params, "api_key": api_key})
    headers = {"User-Agent": "serpapi-skills-live-check/1"}
    request = urllib.request.Request(f"{SEARCH_URL}?{query}", headers=headers)
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                body = response.read()
                if response_format == "markdown":
                    text = body.decode("utf-8")
                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        return text
                return json.loads(body)
        except urllib.error.HTTPError as error:
            detail = f"HTTP {error.code}"
            try:
                body_error = json.load(error).get("error")
            except Exception:
                body_error = None
            if body_error:
                detail += f": {body_error}"
            if error.code == 429:
                detail += " (hourly limit or exhausted searches; not retried)"
            if error.code not in {500, 502, 503, 504} or attempt == 1:
                raise RuntimeError(detail) from None
        except (OSError, http.client.IncompleteRead) as error:
            if attempt == 1:
                raise RuntimeError(type(error).__name__) from None
        time.sleep(2)
    raise AssertionError("retry loop exhausted")


def validate(check: Check, data: Any) -> str | NoResults | None:
    if isinstance(data, dict) and "error" in data:
        if "hasn't returned any results" in str(data["error"]):
            return NoResults(str(data["error"]))
        return str(data["error"])
    if check.response_format == "markdown":
        if not isinstance(data, str):
            return "expected a Markdown response body"
        text = data.strip()
        match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)", text, re.DOTALL)
        if not match:
            return "missing YAML frontmatter"
        try:
            metadata = yaml.safe_load(match.group(1))
        except yaml.YAMLError:
            return "invalid YAML frontmatter"
        if not isinstance(metadata, dict):
            return "invalid YAML frontmatter"
        search_metadata = metadata.get("search_metadata")
        if not isinstance(search_metadata, dict) or search_metadata.get("status") != "Success":
            return "missing successful search_metadata.status"
        if metadata.get("error") or search_metadata.get("error"):
            return "API error in Markdown response"
        body = text[match.end():]
        heading = re.search(r"(?m)^(#{1,6})[ \t]+Organic Results[ \t]*#*[ \t]*$", body)
        if not heading:
            return "missing Organic Results section"
        level = len(heading[1])
        next_heading = re.search(rf"(?m)^#{{1,{level}}}[ \t]+", body[heading.end():])
        end = heading.end() + next_heading.start() if next_heading else len(body)
        results = body[heading.end():end]
        if not re.search(r"(?<!!)\[[^\]\n]+\]\(https?://[^)\s]+\)", results):
            return "Organic Results section has no linked result"
        return None
    if not isinstance(data, dict):
        return "expected a JSON object response"
    missing = [path for path in check.required_paths if not has_path(data, path)]
    if missing:
        return f"missing or empty paths: {', '.join(missing)}"
    if check.any_paths and not any(has_path(data, path) for path in check.any_paths):
        return f"none of these paths exist: {', '.join(check.any_paths)}"
    for path, expected in check.expected_values:
        if not has_path(data, path) or resolve(data, path) != expected:
            return f"unexpected value at {path}; expected {expected!r}"
    if check.alternative_item_paths:
        problems = [item_problem(data, collection, paths) for collection, paths in check.alternative_item_paths]
        if None not in problems:
            present = [problem for (collection, _), problem in zip(check.alternative_item_paths, problems) if collection in data]
            if present and all(isinstance(problem, NoResults) for problem in present):
                return NoResults("; ".join(map(str, present)))
            return "no complete item in " + " or ".join(collection for collection, _ in check.alternative_item_paths)
    for collection, paths in check.required_item_paths:
        problem = item_problem(data, collection, paths)
        if problem is not None:
            return problem
    for path, maximum in check.max_lengths:
        try:
            value = resolve(data, path)
        except KeyError:
            return f"missing path: {path}"
        if not hasattr(value, "__len__") or len(value) > maximum:
            return f"{path} exceeds length {maximum}"
    if check.exact_top_level_keys and set(data) != set(check.exact_top_level_keys):
        return f"top-level keys differ: {', '.join(sorted(data))}"
    return None


def redact(message: str, api_key: str) -> str:
    return message.replace(api_key, "[REDACTED]").replace(urllib.parse.quote_plus(api_key), "[REDACTED]")


def run_check(check: Check, api_key: str) -> tuple[str, str | NoResults | None]:
    try:
        for attempt in range(2):
            params = {**check.params, "no_cache": "true"} if attempt else check.params
            data = fetch(params, api_key, "markdown") if check.response_format == "markdown" else fetch(params, api_key)
            error = validate(check, data)
            if (
                attempt == 0
                and isinstance(data, dict)
                and "hasn't returned any results" in str(data.get("error", ""))
            ):
                time.sleep(2)
                continue
            break
    except Exception as error:
        return check.name, redact(str(error) or type(error).__name__, api_key)
    if isinstance(error, NoResults):
        return check.name, NoResults(redact(error.detail, api_key))
    return check.name, redact(error, api_key) if error else None


def main() -> int:
    api_key = os.environ.get("SERPAPI_KEY", "")
    if not api_key:
        print("SERPAPI_KEY is required for live response checks.", file=sys.stderr)
        return 2
    checks = build_checks()
    failures: list[tuple[str, str]] = []
    inconclusive: list[tuple[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(run_check, check, api_key) for check in checks]
        for future in concurrent.futures.as_completed(futures):
            name, error = future.result()
            if isinstance(error, NoResults):
                print(f"NO RESULTS {name}")
                inconclusive.append((name, error.detail))
            else:
                print(f"{'FAIL' if error else 'PASS'} {name}")
                if error:
                    failures.append((name, error))
    if failures or inconclusive:
        print("\nLive response checks failed:", file=sys.stderr)
        for heading, group in (("Request or contract failures", failures), ("No results (inconclusive; the contract was not verified)", inconclusive)):
            if group:
                print(f"{heading}:", file=sys.stderr)
                for name, error in sorted(group):
                    print(f"- {name}: {error}", file=sys.stderr)
        return 1
    print(f"\nVerified {len(checks)} live documentation response contracts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
