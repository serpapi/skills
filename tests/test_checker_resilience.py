import pytest

import verify_engine_catalog as engines


def engine_doc(name, url, paths=()):
    return engines.EngineDoc(name, url, {"engine": "", "api_key": "", "q": ""}, {"engine", "api_key", "q"}, "", set(paths))


@pytest.mark.parametrize("failure", ["fetch", "parse"])
def test_engine_load_failure_preserves_other_engines_but_refresh_stays_strict(monkeypatch, failure):
    good_url = "https://serpapi.com/google-light-api.md"
    bad_url = "https://serpapi.com/youtube-search-api.md"
    def fetch(url):
        if url == engines.LLMS_URL:
            return f"## API Documentation\n- [Google]({good_url})\n- [YouTube]({bad_url})\n"
        if url == bad_url and failure == "fetch":
            raise OSError("page unavailable")
        return url
    def parse(url, text, engine=None):
        if url == bad_url:
            raise ValueError("parameter table changed")
        return engine_doc("google_light", url)
    monkeypatch.setattr(engines, "fetch", fetch)
    monkeypatch.setattr(engines, "parse_engine_doc", parse)
    monkeypatch.setattr(engines, "NESTED_ENGINE_DOCS", {})
    errors = []
    assert set(engines.load_engine_docs(errors)) == {"google_light"}
    assert len(errors) == 1 and bad_url in errors[0]
    with pytest.raises(ValueError, match="Incomplete engine documentation"):
        engines.load_engine_docs()


def test_failed_response_page_does_not_skip_later_claims_or_repeat_requests(monkeypatch):
    docs = {"google_light": engine_doc("google_light", "https://serpapi.com/google-light-api.md", {"organic_results"})}
    requests = []
    def fetch(url):
        requests.append(url)
        raise OSError("page unavailable")
    monkeypatch.setattr(engines, "fetch", fetch)
    errors = []
    claims = [("google_light", "missing_one"), ("google_light", "missing_two"), ("google_light", "organic_results")]
    assert engines.check_response_claims(claims, docs, errors) == 1
    assert len(requests) == 1
    assert sum("cannot verify" in error for error in errors) == 2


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


def test_llms_discovery_handles_bracketed_titles_and_sanitizes_table_titles(monkeypatch):
    import refresh_engine_catalog as refresh

    beta_url = "https://serpapi.com/engine-beta-api.md"
    pipe_url = "https://serpapi.com/engine-pipe-api.md"
    listing = (
        "## API Documentation\n"
        f"- [Engine [Beta] API]({beta_url})\n"
        f"- [Engine | Pipe\n  API]({pipe_url})\n"
    )
    engine_by_url = {beta_url: "engine_beta", pipe_url: "engine_pipe"}

    def fetch(url):
        return listing if url == engines.LLMS_URL else url

    def parse(url, text, engine=None):
        return engine_doc(engine_by_url[url], url)

    monkeypatch.setattr(engines, "fetch", fetch)
    monkeypatch.setattr(engines, "parse_engine_doc", parse)
    monkeypatch.setattr(engines, "NESTED_ENGINE_DOCS", {})
    docs = engines.load_engine_docs()

    assert set(docs) == {"engine_beta", "engine_pipe"}
    assert docs["engine_beta"].title == "Engine [Beta] API"
    assert docs["engine_pipe"].title == "Engine Pipe API"

    rendered = refresh.render_catalog("# Engines\n\n## Result Key by Engine\n\n| Engine Category | Result Key |\n|---|---|\n", docs)
    rows, errors = engines.parse_catalog(rendered)
    assert not errors
    assert set(rows) == set(docs)
    assert "Engine Pipe API" in rendered
    assert "\n  API" not in rendered


@pytest.mark.parametrize("linked,expected_status", [(False, 0), (True, 1)])
def test_unavailable_uncataloged_engine_docs_are_informational(monkeypatch, tmp_path, capsys, linked, expected_status):
    catalog = tmp_path / "catalog.md"
    url = "https://serpapi.com/new-engine-api.md"
    row = f"| [`new_engine`]({url}) | New engine | q |" if linked else ""
    catalog.write_text(f"""Snapshot of {int(linked)} SerpApi engines.
## Google ({int(linked)} engine)
| Engine | Description | Required inputs |
|---|---|---|
{row}
""")
    example = tmp_path / "example.md"
    example.write_text("")

    def load(errors):
        errors.append(f"{url}: page unavailable")
        return {}

    monkeypatch.setattr(engines, "ROOT", tmp_path)
    monkeypatch.setattr(engines, "CATALOG_PATH", catalog)
    monkeypatch.setattr(engines, "DOCUMENTS", [example])
    monkeypatch.setattr(engines, "load_engine_docs", load)
    monkeypatch.setattr(engines, "response_claims", lambda: [])
    assert engines.main() == expected_status
    output = capsys.readouterr()
    if linked:
        assert "page unavailable" in output.err
        assert "catalog engine without a loaded current schema: new_engine" in output.err
    else:
        assert "unlinked documentation page failed" in output.out.casefold()
        assert "new-engine-api.md" in output.out


def test_catalog_command_reports_remaining_request_and_response_checks(monkeypatch, tmp_path, capsys):
    catalog = tmp_path / "catalog.md"
    catalog.write_text("""Snapshot of 1 SerpApi engines.
## Google (1 engine)
| Engine | Description | Required inputs |
|---|---|---|
| [`google_light`](https://serpapi.com/google-light-api.md) | Search | q |
""")
    example = tmp_path / "example.md"
    example.write_text('```json\n{"engine":"google_light","q":"coffee","unsupported":true}\n```')
    def load(errors):
        errors.append("another engine page unavailable")
        return {"google_light": engine_doc("google_light", "https://serpapi.com/google-light-api.md", {"organic_results"})}
    monkeypatch.setattr(engines, "ROOT", tmp_path)
    monkeypatch.setattr(engines, "CATALOG_PATH", catalog)
    monkeypatch.setattr(engines, "DOCUMENTS", [example])
    monkeypatch.setattr(engines, "load_engine_docs", load)
    monkeypatch.setattr(engines, "response_claims", lambda: [("google_light", "missing"), ("google_light", "organic_results")])
    def unavailable(url):
        raise OSError("supplement unavailable")
    monkeypatch.setattr(engines, "fetch", unavailable)
    assert engines.main() == 1
    output = capsys.readouterr()
    assert "another engine page unavailable" in output.err
    assert "unsupported google_light parameter unsupported" in output.err
    assert "1/1 request examples" in output.out
    assert "1/2 response paths" in output.out


@pytest.mark.parametrize("defect", [None, "request", "schema"])
def test_additive_catalog_drift_is_reported_without_hiding_defects(monkeypatch, tmp_path, capsys, defect):
    catalog = tmp_path / "catalog.md"
    catalog.write_text("""Snapshot of 1 SerpApi engines.
## Google (1 engine)
| Engine | Description | Required inputs |
|---|---|---|
| [`google_light`](https://serpapi.com/google-light-api.md) | Search | q |
""")
    example = tmp_path / "example.md"
    params = '{"engine":"google_light","q":"coffee"' + (',"unsupported":true' if defect == "request" else "") + '}'
    example.write_text(f"```json\n{params}\n```")

    def load(errors):
        docs = {"new_engine": engine_doc("new_engine", "https://serpapi.com/new-engine-api.md")}
        if defect == "schema":
            errors.append("google_light parameter table unavailable")
        else:
            docs["google_light"] = engine_doc("google_light", "https://serpapi.com/google-light-api.md")
        return docs

    monkeypatch.setattr(engines, "ROOT", tmp_path)
    monkeypatch.setattr(engines, "CATALOG_PATH", catalog)
    monkeypatch.setattr(engines, "DOCUMENTS", [example])
    monkeypatch.setattr(engines, "load_engine_docs", load)
    monkeypatch.setattr(engines, "response_claims", lambda: [])
    assert engines.main() == int(defect is not None)
    output = capsys.readouterr()
    assert "Additive catalog drift" in output.out and "new_engine" in output.out
    if defect == "request":
        assert "unsupported google_light parameter unsupported" in output.err
    elif defect == "schema":
        assert "google_light parameter table unavailable" in output.err
        assert "catalog engine without a loaded current schema: google_light" in output.err


def test_failed_refresh_leaves_catalog_untouched(monkeypatch, tmp_path):
    import refresh_engine_catalog as refresh

    catalog = tmp_path / "catalog.md"
    original = "A curated catalog that must survive a source failure.\n"
    catalog.write_text(original)

    def incomplete():
        raise ValueError("Incomplete engine documentation: new engine page unavailable")

    monkeypatch.setattr(refresh, "CATALOG_PATH", catalog)
    monkeypatch.setattr(refresh, "load_engine_docs", incomplete)
    monkeypatch.setattr("sys.argv", ["refresh_engine_catalog.py"])
    with pytest.raises(ValueError, match="Incomplete engine documentation"):
        refresh.main()
    assert catalog.read_text() == original
