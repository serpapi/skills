import html
import json

import pytest

import refresh_engine_catalog as refresh
import verify_engine_catalog as engines

LIGHT = ("Google Light Search API", "https://serpapi.com/google-light-api.md")
NEWS = ("Google News Light API", "https://serpapi.com/google-news-light-api.md")
CATALOG = f"""Snapshot of 2 SerpApi engines.
## Google (2 engines)
| Engine | Description | Required inputs |
|---|---|---|
| [`google_light`]({LIGHT[1]}) | Search | q |
| [`google_news_light`]({NEWS[1]}) | News | q |

## Result Key by Engine

| Engine Category | Result Key |
|---|---|
| Web (`google_light`) | `organic_results` |
"""


def engine_doc(name, required=("q",), url="", paths=()):
    return engines.EngineDoc(name, {"engine", "api_key", *required}, {"engine", "api_key", *required}, url, set(paths))


def current_docs():
    return {name: engine_doc(name) for name in ("google_light", "google_news_light")}


def playground_page(extra=None, padding=100):
    query = {"search_query": {"parameters": {"q": {"required": True}}}}
    data = {f"padding_{index}": query for index in range(padding)}
    data.update({"google": query, "google_light": query}, **(extra or {}))
    return f'<div data-react-props="{html.escape(json.dumps({"parameters": data}))}"></div>'


def index(*entries):
    return "## API Documentation\n" + "".join(f"- [{title}]({url}): description\n" for title, url in entries)


def run_checker(monkeypatch, tmp_path, load, example="", claims=(), catalog_text=CATALOG, offline=False):
    catalog = tmp_path / "catalog.md"
    catalog.write_text(catalog_text)
    document = tmp_path / "example.md"
    document.write_text(example)
    monkeypatch.setattr(engines, "ROOT", tmp_path)
    monkeypatch.setattr(engines, "CATALOG_PATH", catalog)
    monkeypatch.setattr(engines, "DOCUMENTS", [catalog, document])
    monkeypatch.setattr(engines, "load_playground", load if callable(load) else lambda: load)
    monkeypatch.setattr(engines, "response_claims", lambda: list(claims))
    return engines.main(offline=True) if offline else engines.main()


def run_refresh(monkeypatch, tmp_path, docs, pages, catalog_text=CATALOG, argv=()):
    catalog = tmp_path / "catalog.md"
    catalog.write_bytes(catalog_text.encode("utf-8"))
    requests = []

    def fetch(url):
        requests.append(url)
        if url not in pages:
            raise OSError("page unavailable")
        return pages[url]

    monkeypatch.setattr(refresh, "CATALOG_PATH", catalog)
    monkeypatch.setattr(refresh, "fetch", fetch)
    monkeypatch.setattr(refresh, "load_playground", docs if callable(docs) else lambda: docs)
    monkeypatch.setattr("sys.argv", ["refresh_engine_catalog.py", *argv])
    refresh.main()
    return catalog.read_text(encoding="utf-8"), requests


def test_playground_parsing_collects_parameters_and_required_inputs():
    page = playground_page({
        "google_trends_trending_now": {
            "search_query": {"icon": "search", "parameters": {"geo": {"required": True}, "hours": {"required": False}}},
            "old_version_parameters": {"parameters": {"frequency": {"required": True}}},
            "serpapi_parameters": {"parameters": {"engine": {"required": True}, "api_key": {"required": True}, "json_restrictor": {"hidden_from_playground": True}}},
        },
        "google_scholar_profiles": {"search_query": {"parameters": {"mauthors": {"required": True}}}},
    })
    docs = engines.parse_playground(page)
    trending = docs["google_trends_trending_now"]
    assert trending.supported == {"engine", "api_key", "geo", "hours", "json_restrictor"}
    assert trending.required == {"engine", "api_key", "geo"}
    assert "google_scholar_profiles" not in docs


@pytest.mark.parametrize("page", [
    "<html>maintenance</html>",
    '<div data-react-props="{&quot;playground&quot;: true}"></div>',
    playground_page(padding=50),
    playground_page().replace("google_light", "google_lite"),
])
def test_playground_guards_reject_incomplete_pages(page):
    with pytest.raises(ValueError):
        engines.parse_playground(page)


def test_fetch_retries_a_failed_document_once(monkeypatch):
    import io

    calls = []

    def open_url(request, timeout):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise OSError("transient network failure")
        return io.BytesIO(b"ok")

    monkeypatch.setattr(engines.urllib.request, "urlopen", open_url)
    engines.fetch.cache_clear()
    try:
        assert engines.fetch("https://serpapi.com/retry-test") == "ok"
        assert len(calls) == 2
    finally:
        engines.fetch.cache_clear()


@pytest.mark.parametrize("drift", [None, "added", "removed", "required"])
def test_generated_catalog_drift_is_reported_without_failing(monkeypatch, tmp_path, capsys, drift):
    docs = current_docs()
    if drift == "added":
        docs["new_engine"] = engine_doc("new_engine")
    elif drift == "removed":
        del docs["google_news_light"]
    elif drift == "required":
        docs["google_news_light"] = engine_doc("google_news_light", required=("q", "gl"))
    assert run_checker(monkeypatch, tmp_path, docs) == 0
    output = capsys.readouterr()
    assert not output.err
    if drift is None:
        assert "drift" not in output.out
    else:
        assert "reported without failing" in output.out
        assert ("new_engine" if drift == "added" else "google_news_light") in output.out


@pytest.mark.parametrize("example,message", [
    ('```json\n{"engine":"google_light","q":"coffee","unsupported":true}\n```', "unsupported google_light parameter unsupported"),
    ('```json\n{"engine":"google_news_light","q":"coffee"}\n```', "unknown engine google_news_light"),
    ("| Engine | Result key |\n|---|---|\n| `google_news_light` | `news_results` |\n", "unknown engine google_news_light"),
])
def test_hand_written_errors_still_fail_alongside_drift(monkeypatch, tmp_path, capsys, example, message):
    docs = {"google_light": engine_doc("google_light"), "new_engine": engine_doc("new_engine")}
    assert run_checker(monkeypatch, tmp_path, docs, example) == 1
    output = capsys.readouterr()
    assert message in output.err
    assert "reported without failing" in output.out


def run_offline(monkeypatch, tmp_path, example, catalog_text=CATALOG):
    def network(*args):
        raise AssertionError("offline mode used the network")

    monkeypatch.setattr(engines, "fetch", network)
    return run_checker(monkeypatch, tmp_path, network, example, claims=[("google_light", "organic_results")], catalog_text=catalog_text, offline=True)


def test_offline_mode_checks_examples_against_the_bundled_catalog(monkeypatch, tmp_path, capsys):
    example = '```json\n{"engine":"google_news_light","q":"coffee","not_in_snapshot":"x"}\n```'
    assert run_offline(monkeypatch, tmp_path, example) == 0
    output = capsys.readouterr()
    assert not output.err
    assert "Skipped Playground drift, supported-parameter lookup, and upstream response-path verification" in output.out


@pytest.mark.parametrize("example,catalog_text,message", [
    ('```json\n{"engine":"google_light"}\n```', CATALOG, "google_light requires q"),
    ('```json\n{"engine":"bing","q":"coffee"}\n```', CATALOG, "unknown engine bing"),
    ('```json\n{"engine":"google_light","q":"coffee","output":"xml"}\n```', CATALOG, "invalid google_light output=xml"),
    ("", CATALOG.replace("2 engines)", "3 engines)"), "declares 3, parsed 2"),
], ids=["required", "unknown-engine", "enum", "malformed-catalog"])
def test_offline_mode_still_fails_hand_written_errors(monkeypatch, tmp_path, capsys, example, catalog_text, message):
    assert run_offline(monkeypatch, tmp_path, example, catalog_text) == 1
    assert message in capsys.readouterr().err


def test_malformed_catalog_fails_the_check_even_when_engines_are_current(monkeypatch, tmp_path, capsys):
    assert run_checker(monkeypatch, tmp_path, current_docs(), catalog_text=CATALOG.replace("2 engines)", "3 engines)")) == 1
    assert "declares 3, parsed 2" in capsys.readouterr().err


def test_unreachable_playground_fails_the_check(monkeypatch, tmp_path, capsys):
    def unavailable():
        raise OSError("Playground unavailable")

    assert run_checker(monkeypatch, tmp_path, unavailable) == 1
    assert "Playground unavailable" in capsys.readouterr().err


def test_failed_response_page_does_not_skip_later_claims_or_repeat_requests(monkeypatch):
    docs = {"google_light": engine_doc("google_light", url=LIGHT[1], paths={"organic_results"})}
    requests = []

    def fetch(url):
        requests.append(url)
        raise OSError("page unavailable")

    monkeypatch.setattr(engines, "fetch", fetch)
    errors = []
    claims = [("google_light", "missing_one"), ("google_light", "missing_two"), ("google_light", "organic_results")]
    assert engines.check_response_claims(claims, docs, errors) == 1
    assert sorted(requests) == [LIGHT[1].removesuffix(".md"), LIGHT[1]]
    assert sum("cannot verify" in error for error in errors) == 2


def test_response_claims_use_the_catalog_link_and_must_appear_in_its_examples(monkeypatch):
    example = '```json\n{"organic_results": [{"title": "Coffee"}]}\n```'
    pages = {LIGHT[1]: example, LIGHT[1].removesuffix(".md"): example}
    monkeypatch.setattr(engines, "fetch", pages.__getitem__)
    docs = {"google_light": engine_doc("google_light", url=LIGHT[1]), "new_engine": engine_doc("new_engine")}
    errors = []
    claims = [("google_light", "organic_results.title"), ("google_light", "organic_results.price"), ("new_engine", "organic_results"), ("gone", "organic_results")]
    assert engines.check_response_claims(claims, docs, errors) == 2
    assert sum("organic_results.price not found in structured official examples" in error for error in errors) == 1
    assert sum("without a catalog row" in error for error in errors) == 2
    assert len(errors) == 3


def test_refresh_adds_a_new_engine_with_its_indexed_link_and_title(monkeypatch, tmp_path):
    new_url = "https://serpapi.com/new-engine-api.md"
    docs = current_docs() | {"new_engine": engine_doc("new_engine", required=("query",))}
    pages = {refresh.LLMS_URL: index(LIGHT, NEWS, ("New Engine API", new_url)), new_url: '---\nengine: "new_engine"\n---\n# New Engine API\n'}
    text, requests = run_refresh(monkeypatch, tmp_path, docs, pages)
    assert f"| [`new_engine`]({new_url}) | New Engine API | query |" in text
    assert "## New (1 engine)" in text and "Snapshot of 3 SerpApi engines" in text
    assert requests == [refresh.LLMS_URL, new_url]
    assert not engines.parse_catalog(text)[1]


def test_refresh_repairs_a_renamed_link_but_keeps_an_indexed_one(monkeypatch, tmp_path, capsys):
    renamed = "https://serpapi.com/google-news-light-search-api.md"
    duplicate = "https://serpapi.com/google-light-organic-results-api.md"
    pages = {
        refresh.LLMS_URL: index(LIGHT, (NEWS[0], renamed), ("Google Light Organic Results API", duplicate)),
        renamed: "---\nengine: google_news_light\n---\n",
        duplicate: "---\nengine: google_light\n---\n",
    }
    text, _ = run_refresh(monkeypatch, tmp_path, current_docs(), pages)
    assert f"| [`google_news_light`]({renamed}) | News | q |" in text
    assert NEWS[1] not in text
    assert f"| [`google_light`]({LIGHT[1]}) | Search | q |" in text
    assert f"Ignored {duplicate}" in capsys.readouterr().out


def test_refresh_drops_a_removed_engine_but_refuses_a_mass_removal(monkeypatch, tmp_path):
    docs = {"google_light": engine_doc("google_light")}
    pages = {refresh.LLMS_URL: index(LIGHT, NEWS)}
    text, _ = run_refresh(monkeypatch, tmp_path, docs, pages)
    assert "google_news_light" not in text and "Snapshot of 1 SerpApi engines" in text
    monkeypatch.setattr(refresh, "MAX_REMOVED", 0)
    with pytest.raises(ValueError, match="Refusing to drop 1 of 2 rows"):
        run_refresh(monkeypatch, tmp_path, docs, pages)
    assert (tmp_path / "catalog.md").read_text() == CATALOG


def test_refresh_reports_engines_and_pages_it_cannot_link(monkeypatch, tmp_path, capsys):
    unreadable = "https://serpapi.com/unreadable-api.md"
    docs = current_docs() | {"unindexed_engine": engine_doc("unindexed_engine")}
    text, _ = run_refresh(monkeypatch, tmp_path, docs, {refresh.LLMS_URL: index(LIGHT, NEWS, ("Unreadable API", unreadable))})
    output = capsys.readouterr().out
    assert "unindexed_engine" not in text and "Snapshot of 2 SerpApi engines" in text
    assert "missing from the documentation index" in output and "unindexed_engine" in output
    assert unreadable in output


def test_refresh_keeps_a_hand_added_row_and_fixes_its_counts(monkeypatch, tmp_path):
    link = "https://serpapi.com/google-event-details-api"
    # A hand-written row can use any spacing the checker accepts; the refresh normalizes it.
    row = f"|  [google_event_details]({link})  |  Event details  | — |\n"
    catalog = CATALOG.replace("\n## Result Key", row + "\n## Result Key")
    docs = current_docs() | {"google_event_details": engine_doc("google_event_details", required=("event_token",))}
    text, requests = run_refresh(monkeypatch, tmp_path, docs, {refresh.LLMS_URL: index(LIGHT, NEWS)}, catalog)
    assert f"| [`google_event_details`]({link}) | Event details | event_token |" in text
    assert "## Google (3 engines)" in text and "Snapshot of 3 SerpApi engines" in text
    assert requests == [refresh.LLMS_URL]


def test_refresh_preserves_utf8_descriptions_and_writes_lf(monkeypatch, tmp_path):
    catalog = CATALOG.replace("| News | q |", "| Café — search | q |").replace("\n", "\r\n")
    text, _ = run_refresh(monkeypatch, tmp_path, current_docs(), {refresh.LLMS_URL: index(LIGHT, NEWS)}, catalog)
    assert f"| [`google_news_light`]({NEWS[1]}) | Café — search | q |" in text
    assert (tmp_path / "catalog.md").read_bytes() == text.encode("utf-8")


def test_refresh_is_idempotent_and_check_only_reports(monkeypatch, tmp_path):
    pages = {refresh.LLMS_URL: index(LIGHT, NEWS)}
    text, _ = run_refresh(monkeypatch, tmp_path, current_docs(), pages)
    assert run_refresh(monkeypatch, tmp_path, current_docs(), pages, text, ["--check"])[0] == text
    with pytest.raises(SystemExit, match="drifted"):
        run_refresh(monkeypatch, tmp_path, {"google_light": engine_doc("google_light")}, pages, text, ["--check"])
    assert (tmp_path / "catalog.md").read_text() == text


@pytest.mark.parametrize("source", ["playground", "index", "row"])
def test_failed_refresh_leaves_catalog_untouched(monkeypatch, tmp_path, source):
    def incomplete():
        raise ValueError("incomplete Playground data")

    docs = incomplete if source == "playground" else current_docs()
    pages = {} if source == "index" else {refresh.LLMS_URL: index(LIGHT, NEWS)}
    catalog = CATALOG.replace("| News | q |", "| News |") if source == "row" else CATALOG
    with pytest.raises((ValueError, OSError)):
        run_refresh(monkeypatch, tmp_path, docs, pages, catalog)
    assert (tmp_path / "catalog.md").read_text() == catalog


def test_index_titles_with_brackets_pipes_and_line_breaks_render_valid_rows(monkeypatch, tmp_path):
    beta_url = "https://serpapi.com/engine-beta-api.md"
    pipe_url = "https://serpapi.com/engine-pipe-api.md"
    listing = f"## API Documentation\n- [Engine [Beta] API]({beta_url})\n- [Engine | Pipe\n  API]({pipe_url})\n"
    pages = {refresh.LLMS_URL: listing, beta_url: "---\nengine: engine_beta\n---\n", pipe_url: "---\nengine: engine_pipe\n---\n"}
    docs = {"engine_beta": engine_doc("engine_beta"), "engine_pipe": engine_doc("engine_pipe")}
    empty = "# Engines\n\n## Result Key by Engine\n\n| Engine Category | Result Key |\n|---|---|\n"
    rendered, _ = run_refresh(monkeypatch, tmp_path, docs, pages, empty)
    rows, errors = engines.parse_catalog(rendered)
    assert not errors
    assert set(rows) == set(docs)
    assert "| Engine [Beta] API |" in rendered and "| Engine Pipe API |" in rendered
