import json
import re
import shlex
import shutil
import subprocess
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import pytest

from doc_contracts import ROOT, SKILL_ROOT, SKILL_ROOTS, code_blocks, inline_code, json_samples, links, load_yaml, matching_paths, response_paths, section, unclosed_fences, validate_skill
from verify_doc_examples import run_syntax_check
from verify_engine_catalog import EngineDoc, Invocation, document_engine_references, document_invocations, parse_catalog, python_invocations, shell_invocations, validate_invocation
import verify_doc_examples as doc_examples
import verify_live_responses as live


@pytest.fixture
def docs():
    names = {
        "google_light": ("q output no_cache async start num as_qdr", {"q"}),
        "google_flights": ("departure_id arrival_id outbound_date return_date type", {"departure_id", "arrival_id", "outbound_date"}),
        "google_maps_reviews": ("data_id place_id", set()),
    }
    return {name: EngineDoc(name, set(("engine api_key " + params).split()), required | {"engine", "api_key"}, "https://serpapi.com/example.md") for name, (params, required) in names.items()}


@pytest.mark.parametrize("params", [
    {"q": "coffee"},
    {"engine": "not_an_engine", "q": "coffee"},
    {"engine": "google_light"},
    {"engine": "google_light", "q": ""},
    {"engine": "google_light", "q": "coffee", "imaginary": "true"},
    {"engine": "google_light", "q": "coffee", "output": "markdown"},
    {"engine": "google_light", "q": "coffee", "as_qdr": "invalid"},
    {"engine": "google_light", "q": "coffee", "start": "one"},
    {"engine": "google_light", "q": "coffee", "async": "true", "no_cache": "true"},
    {"engine": "google_flights", "departure_id": "JFK", "arrival_id": "LAX", "outbound_date": "2027-01-01"},
    {"engine": "google_flights", "departure_id": "JFK", "arrival_id": "LAX", "outbound_date": "2027-02-30", "type": "2"},
    {"engine": "google_maps_reviews"},
])
def test_invalid_requests_fail(params, docs):
    assert validate_invocation(Invocation(params, "test"), docs)


@pytest.mark.parametrize("params", [
    {"engine": "google_light", "q": "coffee", "output": "md"},
    {"engine": "google_light", "q": "$QUERY", "as_qdr": "w2"},
    {"engine": "google_maps_reviews", "place_id": "$PLACE_ID"},
    {"engine": "google_flights", "departure_id": "JFK", "arrival_id": "LAX", "outbound_date": "2027-01-01", "type": "2"},
    {"engine": "google_flights", "departure_id": "JFK", "arrival_id": "LAX", "outbound_date": "2027-01-01", "return_date": "2027-01-05"},
])
def test_valid_requests_pass(params, docs):
    assert not validate_invocation(Invocation(params, "test"), docs)


def test_shell_calls_do_not_merge_across_lines_or_pipelines():
    source = """serpapi search engine=google_light \\
 q='coffee engine=fake' --jq '.organic_results | .[0]' &
serpapi search engine=google_flights departure_id=JFK arrival_id=LAX type=2 outbound_date=2027-01-01
wait
"""
    calls = shell_invocations(source, "test")
    assert len(calls) == 2
    assert calls[0].params == {"engine": "google_light", "q": "coffee engine=fake"}
    assert calls[1].params["type"] == "2"
    assert "q" not in calls[1].params


@pytest.mark.parametrize("source", [
    "while read -r line; do echo \"$line\"; done < <(serpapi search engine=google_light q=coffee)",
    "diff <(printf a) <(printf b)\nserpapi search engine=google_light q=coffee",
    "serpapi search engine=google_light q=coffee > >(tee log)",
])
def test_shell_process_substitutions_preserve_request_discovery(source):
    calls = document_invocations(ROOT / "example.md", f"```bash\n{source}\n```", {"google_light"})
    assert calls == [Invocation({"engine": "google_light", "q": "coffee"}, "example.md:1")]


@pytest.mark.parametrize("source,params", [
    ("serpapi search engine=google_light q=coffee > >(tee log) num=bad",
     {"engine": "google_light", "q": "coffee", "num": "bad"}),
    ("serpapi extract > >(tee log) https://example.com/",
     {"engine": "extract", "url": "https://example.com/"}),
    ("serpapi extract --api-key <(cat keyfile) https://example.com/",
     {"engine": "extract", "url": "https://example.com/"}),
    ('curl -K <(cat curl.cfg) "https://serpapi.com/search.json?engine=bad"',
     {"engine": "bad"}),
    ("serpapi search engine=google_light q=coffee > >(printf ') #') num=bad",
     {"engine": "google_light", "q": "coffee", "num": "bad"}),
])
def test_process_substitutions_preserve_outer_arguments(source, params):
    assert shell_invocations(source, "test") == [Invocation(params, "test")]


def test_multiline_nested_process_substitutions_keep_requests_separate():
    source = """serpapi search engine=google_light q=outer > >(
  tee <(serpapi search engine=google_light q=inner)
) num=bad
"""
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "google_light", "q": "outer", "num": "bad"}, "test"),
        Invocation({"engine": "google_light", "q": "inner"}, "test"),
    ]


@pytest.mark.parametrize("flag", [
    "--api-key $(cat keyfile)",
    "--api-key=$(cat <(printf key))",
])
def test_extract_command_substitutions_preserve_outer_url(flag):
    assert shell_invocations(f"serpapi extract {flag} https://example.com/", "test") == [
        Invocation({"engine": "extract", "url": "https://example.com/"}, "test")
    ]


def test_extract_command_substitution_keeps_nested_requests_separate():
    source = "serpapi extract --api-key $(serpapi search engine=bad q=coffee) https://example.com/"
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "extract", "url": "https://example.com/"}, "test"),
        Invocation({"engine": "bad", "q": "coffee"}, "test"),
    ]


def test_process_substitution_parameter_values_are_dynamic(docs):
    calls = shell_invocations(
        "serpapi search engine=google_light q=coffee num=<(printf 5) output=invalid", "test"
    )
    assert len(calls) == 1
    errors = validate_invocation(calls[0], docs)
    assert len(errors) == 1 and errors[0].startswith("invalid google_light output=invalid")


def test_process_substitution_requires_a_closing_parenthesis():
    with pytest.raises(ValueError, match=r"guide\.md:42: unclosed process substitution"):
        shell_invocations("serpapi search engine=google_light q=coffee > >(tee log", "guide.md:42")


@pytest.mark.parametrize("source", [
    "cat > AGENTS.md <<'EOF'\n<available-skills>\nDon't execute this text\n"
    "serpapi search engine=bad\nEOF\nserpapi search engine=google_light q=coffee",
    "cat <<-EOF\n\t<key>\n\tEOF\nserpapi search engine=google_light q=coffee",
    "cat <(cat <<'EOF'\n)\nserpapi search engine=bad\nEOF\n)\n"
    "serpapi search engine=google_light q=coffee",
    "cat <<'ONE' <<'TWO'\n<one>\nONE\n<two>\nTWO\n"
    "serpapi search engine=google_light q=coffee",
])
def test_heredoc_payloads_are_not_shell_requests(source):
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "google_light", "q": "coffee"}, "test")
    ]


@pytest.mark.parametrize("condition", ["total > (limit * 2)", "total < (limit + 1)"])
def test_arithmetic_comparisons_are_not_redirections(condition):
    source = f"if (( {condition} )); then serpapi search engine=google_light q=coffee; fi"
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "google_light", "q": "coffee"}, "test")
    ]


@pytest.mark.parametrize("source", [
    "echo $(( 1 + \\\n 2 ))\nserpapi search engine=google_light q=coffee output=invalid",
    "if (( total < \\\n (limit + 1) )); then serpapi search engine=google_light q=coffee output=invalid; fi",
    "serpapi search engine=google_light q=coffee num=$(( 1 + \\\n 2 )) output=invalid",
])
def test_arithmetic_continuations_preserve_request_validation(source, docs):
    calls = shell_invocations(source, "test")
    assert len(calls) == 1
    errors = validate_invocation(calls[0], docs)
    assert len(errors) == 1 and errors[0].startswith("invalid google_light output=invalid")


@pytest.mark.parametrize("expression", [
    "$(serpapi search engine=google_light q=coffee num=bad --jq '.organic_results | length') + 1",
    "$(( $(serpapi search engine=google_light q=coffee num=bad --jq ')') + 1 )) + 2",
])
def test_arithmetic_preserves_executable_nested_requests(expression, docs):
    calls = shell_invocations(f"count=$(( {expression} ))", "test")
    assert len(calls) == 1
    assert validate_invocation(calls[0], docs) == ["num must be an integer"]


@pytest.mark.parametrize("source", [
    "((serpapi search engine=bad) || exit 1)",
    "((serpapi search engine=bad) # don't mistake this for arithmetic\n || exit 1)",
    "((echo $(serpapi search engine=bad)) || exit 1)",
])
def test_nested_subshells_are_not_arithmetic(source):
    assert shell_invocations(source, "test") == [Invocation({"engine": "bad"}, "test")]


@pytest.mark.parametrize("delimiter,body,expanded", [
    ("EOF", "$(serpapi search engine=bad q=coffee)", True),
    ("'EOF'", "$(serpapi search engine=bad q=coffee)", False),
    ("EOF", r"\$(serpapi search engine=bad q=coffee)", False),
    ("EOF", '"$(serpapi search engine=bad q=coffee)"', True),
])
def test_only_expanding_heredocs_inspect_command_substitutions(delimiter, body, expanded):
    calls = shell_invocations(f"cat <<{delimiter}\n{body}\nEOF", "test")
    assert calls == ([Invocation({"engine": "bad", "q": "coffee"}, "test")] if expanded else [])


def test_quoted_heredoc_continuations_do_not_hide_the_delimiter():
    source = "cat <<'EOF'\npayload \\\nEOF\nserpapi search engine=google_light q=coffee"
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "google_light", "q": "coffee"}, "test")
    ]


def test_unquoted_heredoc_continuations_join_before_delimiter_matching():
    source = "cat <<EOF\npayload \\\nEOF\nserpapi search engine=bad\nEOF\nserpapi search engine=google_light q=coffee"
    assert shell_invocations(source, "test") == [
        Invocation({"engine": "google_light", "q": "coffee"}, "test")
    ]


@pytest.mark.parametrize("raw,query", [
    ("cof\\\nfee", "coffee"),
    ('"cof\\\nfee"', "coffee"),
    ("'cof\\\nfee'", "cof\\\nfee"),
    ('"a' + "\\" * 2 + '\nb"', "a\\\nb"),
    ('"' + "\\" * 2 + '\n"', "\\\n"),
    ('"' + "\\" * 3 + '\n"', "\\"),
])
def test_shell_continuations_respect_word_and_quote_context(raw, query):
    calls = shell_invocations(f"serpapi search engine=google_light q={raw}", "test")
    assert calls == [Invocation({"engine": "google_light", "q": query}, "test")]


def test_extract_url_can_continue_without_starting_a_second_argument():
    calls = shell_invocations("serpapi extract https://example.com/\\\ndocs", "test")
    assert calls == [Invocation({"engine": "extract", "url": "https://example.com/docs"}, "test")]


def test_curl_url_and_encoded_arguments_are_parsed():
    calls = shell_invocations('curl -G "https://serpapi.com/search.json?engine=google_light" --data-urlencode "q=coffee shop"', "test")
    assert calls[0].params == {"engine": "google_light", "q": "coffee shop"}


def test_extract_cli_commands_are_validated_as_extract_requests():
    calls = shell_invocations(
        "serpapi crawl https://example.com/ max_pages=5\n"
        "serpapi map https://example.com/ include_sitemap=false\n"
        'serpapi extract "$URL" mode=scrape --timeout 90 --debug\n'
        "serpapi extract url=https://example.com/ mode=map",
        "test",
    )
    assert calls == [
        Invocation({"engine": "extract", "url": "https://example.com/", "mode": "crawl", "max_pages": "5"}, "test"),
        Invocation({"engine": "extract", "url": "https://example.com/", "mode": "map", "include_sitemap": "false"}, "test"),
        Invocation({"engine": "extract", "url": "$URL", "mode": "scrape"}, "test"),
        Invocation({"engine": "extract", "url": "https://example.com/", "mode": "map"}, "test"),
    ]


@pytest.mark.parametrize("command,params", [
    ("map", "mode=crawl"),
    ("crawl", "mode=map"),
    ("extract", "engine=google_light"),
])
def test_extract_cli_rejects_conflicting_command_parameters(command, params):
    with pytest.raises(ValueError, match=r"guide\.md:42: .*requires"):
        shell_invocations(f"serpapi {command} https://example.com/ {params}", "guide.md:42")


@pytest.mark.parametrize("params", [
    "engine=EXTRACT mode=CRAWL",
    "engine=$ENGINE mode=$MODE",
    "mode=map mode=crawl",
])
def test_extract_cli_keeps_command_parameters_when_they_match_or_are_dynamic(params):
    calls = shell_invocations(f"serpapi crawl https://example.com/ {params}", "test")
    assert calls == [Invocation({"engine": "extract", "mode": "crawl", "url": "https://example.com/"}, "test")]


@pytest.mark.parametrize("command", ["extract", "map", "crawl"])
@pytest.mark.parametrize("flag", ["--max-pages=5", "--max-pages 5", "--max-depth 2", "--unknown"])
def test_extract_cli_rejects_unknown_flags_with_origin(command, flag):
    with pytest.raises(ValueError) as error:
        shell_invocations(f"serpapi {command} https://example.com {flag}", "guide.md:42")
    assert "guide.md:42" in str(error.value)
    assert flag.split()[0].split("=")[0] in str(error.value)


def test_search_cli_still_accepts_max_pages_flag():
    calls = shell_invocations("serpapi search engine=google_light q=coffee --max-pages 5", "test")
    assert calls == [Invocation({"engine": "google_light", "q": "coffee"}, "test")]


@pytest.mark.parametrize("command", ["extract", "map", "crawl"])
@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_extract_help_commands_are_not_api_requests(command, flag):
    text = f"Use `serpapi {command} {flag}`."
    assert document_invocations(ROOT / "example.md", text, {"extract"}) == []


def test_help_skips_api_arguments_but_false_still_emits_a_request():
    assert shell_invocations("serpapi extract https://a.example/ https://b.example/ --help=true", "test") == []
    assert shell_invocations("serpapi extract https://example.com/ --help=false", "test") == [
        Invocation({"engine": "extract", "url": "https://example.com/"}, "test")
    ]


@pytest.mark.parametrize("value", ["invalid", ""])
def test_extract_debug_requires_a_boolean(value):
    with pytest.raises(ValueError, match=r"guide\.md:42: invalid boolean value for --debug"):
        shell_invocations(f"serpapi extract https://example.com/ --debug={value}", "guide.md:42")


def test_extract_cli_accepts_positional_url_with_query_parameters():
    calls = shell_invocations("serpapi extract 'https://example.com/?page=1' mode=scrape", "test")
    assert calls == [Invocation({"engine": "extract", "url": "https://example.com/?page=1", "mode": "scrape"}, "test")]


@pytest.mark.parametrize("urls", [
    "https://example.com/ https://example.org/",
    "https://example.com/ url=https://example.org/",
    "url=https://example.com/ https://example.org/",
    "url=https://example.com/ url=https://example.org/",
])
def test_extract_cli_rejects_multiple_urls(urls):
    with pytest.raises(ValueError, match=r"guide\.md:42: extract takes one URL"):
        shell_invocations(f"serpapi extract {urls}", "guide.md:42")


@pytest.mark.parametrize("command,args", [
    ("extract", "https://example.com/ example.org"),
    ("extract", '"$A" "$B"'),
    ("extract", 'https://example.com/ "$FALLBACK_URL"'),
    ("map", "url=https://example.com/ URL"),
    ("crawl", "https://example.com/ max_pages 5"),
    ("extract", "https://example.com/ scrape"),
])
def test_extract_cli_rejects_extra_positional_arguments(command, args):
    with pytest.raises(ValueError, match=rf"guide\.md:42: {command} takes one URL"):
        shell_invocations(f"serpapi {command} {args}", "guide.md:42")


@pytest.mark.parametrize("command,flag,tail", [
    ("extract https://example.com/", "--timeout", "| head"),
    ("extract https://example.com/", "--fields", "| cat"),
    ("map https://example.com/", "--jq", "; echo done"),
    ("crawl https://example.com/", "--api-key", "&& echo done"),
    ("search engine=google_light q=coffee", "--max-pages", "|| echo done"),
    ("search engine=google_light q=coffee", "--fields", "& wait"),
    ("search engine=google_light q=coffee", "--jq", ")"),
    ("search engine=google_light q=coffee", "--api-key", "("),
])
def test_cli_flag_value_cannot_consume_a_command_separator(command, flag, tail):
    with pytest.raises(ValueError, match=rf"guide\.md:42: missing value for {flag}"):
        shell_invocations(f"serpapi {command} {flag} {tail}", "guide.md:42")


@pytest.mark.parametrize("args", [
    '> "$OUTPUT" "$URL" --fields markdown',
    '"$URL" --fields markdown >>"$OUTPUT"',
    '"$URL" --fields markdown 2>/dev/null',
    '"$URL" --fields markdown >out.md 2>&1',
    '"$URL" --fields markdown &>all.log',
    '"$URL" --fields <input.txt markdown',
    '"$URL" --fields markdown >"engine=google_light"',
    '"$URL" --fields markdown > "https://example.org/"',
])
def test_extract_cli_preserves_redirections_without_losing_parameters(args):
    calls = shell_invocations(f"serpapi extract {args} mode=scrape", "test")
    assert calls == [
        Invocation({"engine": "extract", "url": "$URL", "json_restrictor": "markdown", "mode": "scrape"}, "test")
    ]


@pytest.mark.parametrize("value", ["'|'", r"\|"])
def test_cli_flag_value_keeps_literal_shell_punctuation(value):
    calls = shell_invocations(f'serpapi extract "<URL>" --fields {value}', "test")
    assert calls == [Invocation({"engine": "extract", "url": "<URL>", "json_restrictor": "|"}, "test")]


@pytest.mark.parametrize("redirect", [">", "> | cat", ">#output"])
def test_extract_cli_redirection_requires_a_target(redirect):
    with pytest.raises(ValueError, match=r"guide\.md:42: missing target for >"):
        shell_invocations(f"serpapi extract https://example.com/ {redirect}", "guide.md:42")


@pytest.mark.parametrize("url", ["example.com", "ftp://example.com/", "https:///missing-host", "https://[broken"])
def test_extract_cli_literal_url_requires_http_host(url):
    call = shell_invocations(f"serpapi extract {url}", "test")[0]
    extract = EngineDoc("extract", {"engine", "url"}, {"engine", "url"})
    assert "extract url must be an absolute http or https URL" in validate_invocation(call, {"extract": extract})


def test_shell_hash_starts_a_comment_only_at_an_unquoted_word_start():
    calls = shell_invocations(
        "serpapi crawl https://example.com/docs#install max_pages=500 # exclude_tags=nav\n"
        "serpapi search engine=google_light q=coffee --jq '# .organic_results' num=5",
        "test",
    )
    assert calls == [
        Invocation({"engine": "extract", "mode": "crawl", "url": "https://example.com/docs#install", "max_pages": "500"}, "test"),
        Invocation({"engine": "google_light", "q": "coffee", "num": "5"}, "test"),
    ]


@pytest.mark.parametrize("command", ["extract", "map", "crawl"])
def test_inline_extract_cli_is_checked(command):
    calls = document_invocations(ROOT / "example.md", f"Use `serpapi {command} https://example.com/ max_pages=200`.", {"extract"})
    assert len(calls) == 1
    extract = EngineDoc("extract", {"engine", "url", "mode", "max_pages"}, {"engine", "url"})
    assert validate_invocation(calls[0], {"extract": extract})


def test_inline_documented_crawl_url_placeholder_is_valid():
    calls = document_invocations(ROOT / "example.md", "Use `serpapi crawl URL`.", {"extract"})
    extract = EngineDoc("extract", {"engine", "url", "mode"}, {"engine", "url"})
    assert len(calls) == 1
    assert not validate_invocation(calls[0], {"extract": extract})


@pytest.mark.parametrize("command", ["serpapi search engine=google_light", "google_light"])
@pytest.mark.parametrize("value", [
    "<query>", "<search terms>", "<lat,lng>", "<d|w|m|y>", "<issue #123>", "<# of pages>",
])
def test_quoted_inline_placeholders_preserve_following_parameters(command, value, docs):
    calls = document_invocations(ROOT / "example.md", f"Use `{command} q={shlex.quote(value)} num=bad`.", set(docs))
    assert calls == [Invocation({"engine": "google_light", "q": value, "num": "bad"}, "example.md (inline)")]
    assert validate_invocation(calls[0], docs) == ["num must be an integer"]


def test_inline_extract_placeholder_is_not_a_redirection():
    calls = document_invocations(ROOT / "example.md", 'Use `serpapi extract "<URL>" output=md`.', {"extract"})
    assert calls == [Invocation({"engine": "extract", "url": "<URL>", "output": "md"}, "example.md (inline)")]


@pytest.mark.parametrize("template", ["```bash\n{}\n```", "Use `{}`."])
def test_shell_examples_keep_unquoted_angle_brackets_as_redirections(template):
    text = template.format("serpapi search engine=google_light q=<query>")
    with pytest.raises(ValueError, match="missing target for >"):
        document_invocations(ROOT / "example.md", text, {"google_light"})


@pytest.mark.parametrize("source,params", [
    ("serpapi extract https://example.com/ < in.txt > out.json",
     {"engine": "extract", "url": "https://example.com/"}),
    ("serpapi search engine=google_light q=coffee </dev/null num=bad 2>/dev/null",
     {"engine": "google_light", "q": "coffee", "num": "bad"}),
])
def test_inline_shell_redirections_do_not_hide_arguments(source, params):
    calls = document_invocations(ROOT / "example.md", f"Use `{source}`.", {"google_light", "extract"})
    assert calls == [Invocation(params, "example.md (inline)")]


def test_python_request_dictionary_excludes_mcp_wrapper_and_locals():
    calls = python_invocations('search(params={"engine": "google_light", "q": query}, mode="compact")', "test")
    assert calls[0].params == {"engine": "google_light", "q": None}


def test_unknown_engines_in_mapping_tables_are_not_silently_dropped():
    text = "| Use Case | Primary Engine | Secondary Engines |\n|---|---|---|\n| Research | `google_light` | `invented_engine` |"
    assert document_engine_references(text) == {"google_light", "invented_engine"}


def test_engine_reference_table_state_resets_between_tables():
    text = "| Intent | Engine |\n|---|---|\n| Search | `google_light` |\n\n| Field | Type |\n|---|---|\n| Title | `string` |\n"
    assert document_engine_references(text) == {"google_light"}


@pytest.mark.parametrize("separator,header,rows", [
    ("|---|---| ", "| Intent | Engine |", "| A | `google_light` |\n| B | `google` |"),
    ("  |---|---|", "| Intent | Engine |", "| A | `google_light` |\n| B | `google` |"),
    ("|---|", "| Engine |", "| `google_light` |\n| `google` |"),
    ("|---|---|", "| Intent | Engine |", "| A | `google_light` |\n| B | `google` |"),
    ("| --- | --- |", "| Intent | Engine |", "| A | `google_light` |\n| B | `google` |"),
])
def test_engine_tables_share_separator_rules(separator, header, rows):
    assert document_engine_references(f"{header}\n{separator}\n{rows}\n") == {"google_light", "google"}


def test_setup_probe_requests_match_live_contract_and_avoid_demo():
    setup = ROOT / "skills/serpapi-setup"
    setup_text = (setup / "SKILL.md").read_text()
    query = next(fragment for fragment in inline_code(setup_text) if fragment.startswith("q="))
    calls = shell_invocations("serpapi search engine=google_light " + shlex.quote(query), "skill")
    cli = (setup / "references/cli.md").read_text()
    calls += [call for block in code_blocks(cli) for call in shell_invocations(block.source, "cli")]
    curl = (setup / "references/curl.md").read_text()
    for block in code_blocks(curl):
        if block.language in {"bash", "powershell"}:
            calls += shell_invocations(block.source.replace("curl.exe", "curl"), "curl")
    mcp = (setup / "references/mcp.md").read_text()
    params = next(fragment for fragment in inline_code(mcp) if fragment.startswith("params="))
    calls += python_invocations("search(" + params + ")", "mcp")
    checks = [check for check in live.build_checks() if check.name == "Setup probe"]
    assert len(checks) == 1
    assert len(calls) == 6
    assert checks[0].params["q"].casefold() != "coffee"
    assert all(call.params.get("engine") == "google_light" and call.params.get("q") == checks[0].params["q"] for call in calls)
    assert live.validate(checks[0], {"organic_results": [{"title": "Result", "link": "https://example.com"}]}) is None
    assert live.validate(checks[0], {"organic_results": [{"title": "", "link": "https://example.com"}]})
    assert live.validate(checks[0], {"organic_results": [{"title": "Result", "link": ""}]})


def test_external_link_reports_unexpected_protocol_errors(monkeypatch):
    from http.client import BadStatusLine
    def open_url(request, timeout):
        raise BadStatusLine("garbled")
    monkeypatch.setattr(doc_examples.urllib.request, "urlopen", open_url)
    url, error = doc_examples.check_external_link("https://example.com")
    assert url == "https://example.com"
    assert error.startswith("BadStatusLine:")


CATALOG = """# Engines
Snapshot of 1 SerpApi engines.
## Web (1 engine)
| Engine | Purpose | Key Parameters |
|---|---|---|
| [`google_light`](https://serpapi.com/google-light-api.md) | Search | q |
"""


def test_catalog_parses_linked_row():
    rows, errors = parse_catalog(CATALOG)
    assert not errors
    assert rows["google_light"] == ("https://serpapi.com/google-light-api.md", {"q"})


@pytest.mark.parametrize("text", [
    "", CATALOG.replace("1 SerpApi", "2 SerpApi"),
    CATALOG.replace("1 engine)", "2 engines)"),
    CATALOG.replace(" | Search | q |", " | Search |"),
    CATALOG.replace("[`google_light`](https://serpapi.com/google-light-api.md)", "`google_light`"),
    CATALOG + CATALOG.splitlines()[-1] + "\n",
])
def test_malformed_catalog_fails_closed(text):
    assert parse_catalog(text)[1]


def test_response_paths_come_from_json_examples_not_prose():
    text = '''## API Parameters
| Parameter | Required | Description |
|---|---|---|
| `q` | Yes | The word imaginary_field in prose is not a response field. |
## Example
```json
{"organic_results": [{"title": "Coffee", "nested": {"count": 3}}]}
```
'''
    paths = set().union(*(response_paths(sample) for sample in json_samples(text)))
    assert matching_paths("organic_results.nested.count", paths)
    assert not matching_paths("organic_results.imaginary_field", paths)


def test_section_matches_complete_headings_and_keeps_nested_sections():
    text = """# Guide
```markdown
## API Parameters
not a real section
```
## API parameters overview
not the parameter schema
## API parameters
### Query
schema
## Examples
not the parameter schema
"""
    assert section(text, "## API Parameters") == "### Query\nschema"


@pytest.mark.parametrize("text", [
    "## API parameters overview\nnot the requested heading",
    "### API parameters\nwrong heading level",
    "## API parameters\none\n## API Parameters\ntwo",
])
def test_missing_or_ambiguous_sections_fail_explicitly(text):
    with pytest.raises(ValueError, match="API Parameters"):
        section(text, "## API Parameters")


def test_nested_paths_cannot_match_a_field_under_the_wrong_parent():
    paths = response_paths({"organic_results": [{"title": "Coffee"}], "other_results": [{"count": 3}]})
    assert matching_paths("organic_results[0].title", paths)
    assert not matching_paths("organic_results.count", paths)
    assert not matching_paths("organic_results.title.count", paths)


def test_official_json_examples_allow_comments_and_elided_items():
    values = json_samples('```json\n{"results": [{"title": "Coffee"},\n...\n], /* note */}\n```')
    assert values == [{"results": [{"title": "Coffee"}]}]


def test_skill_metadata_and_duplicate_yaml():
    path = Path("/skills/example/SKILL.md")
    text = "---\nname: example\ndescription: A valid test skill.\n---\nInstructions.\n"
    assert not validate_skill(path, text)
    assert validate_skill(path, text.replace("name: example", "name: other"))
    assert validate_skill(path, text.replace("name: example", "name: example\nname: other"))
    assert validate_skill(path, text.replace("description:", "unknown_field: true\ndescription:"))
    assert validate_skill(path, text + "\n" * 200)
    with pytest.raises(ValueError, match="duplicate"):
        load_yaml("name: one\nname: two")



def test_agents_skill_index_matches_skill_frontmatter():
    block = re.search(r"<available-skills>.*?</available-skills>", (ROOT / "AGENTS.md").read_text(), re.DOTALL)
    assert block, "AGENTS.md has no <available-skills> block"
    listed = sorted((skill.get("name"), skill.get("path"), skill.get("description")) for skill in ElementTree.fromstring(block.group(0)))
    expected = []
    for root in SKILL_ROOTS:
        meta = load_yaml(re.match(r"\A---\n(.*?)\n---", (root / "SKILL.md").read_text(), re.DOTALL).group(1))
        expected.append((meta["name"], (root / "SKILL.md").relative_to(ROOT).as_posix(), meta["description"]))
    assert listed == sorted(expected)

def test_markdown_nested_links_fences_and_inline_backticks():
    assert links("[![badge](https://example.com/badge)](LICENSE)") == ["LICENSE", "https://example.com/badge"]
    text = "Use inline ` ``` ` safely.\n\n~~~python\nprint('ok')\n~~~\n"
    assert not unclosed_fences(text)
    assert code_blocks(text)[0].source == "print('ok')\n"
    assert unclosed_fences("```python\nprint('ok')\n") == [1]


@pytest.mark.parametrize("separator", ["\u2028", "\f", "\x85"])
def test_section_slices_by_markdown_newline_offsets(separator):
    text = f"# Intro{separator}continuation\n## Target\r\nfirst line\r| final row |\r## Next\r"
    assert section(text, "## Target") == "first line\n| final row |"


def test_valid_yaml_shell_and_python_are_syntax_checked_without_execution():
    assert not run_syntax_check("python", "import missing_package\nprint('not executed')\n")
    assert run_syntax_check("python", "def broken(:")
    assert run_syntax_check("bash", "if true; then")
    assert run_syntax_check("yaml", "key: one\nkey: two")
    assert not run_syntax_check("toml", '[mcp_servers.serpapi]\nurl="https://mcp.serpapi.com/mcp"')
    assert run_syntax_check("toml", 'key = "one"\nkey = "two"')


def test_parameter_json_recipes_are_validated(docs):
    from doc_contracts import ROOT
    from verify_engine_catalog import document_invocations
    text = '```json\n{"engine":"google_light","q":"coffee","imaginary":true}\n```'
    calls = document_invocations(ROOT / "example.md", text, set(docs))
    assert len(calls) == 1
    assert "unsupported google_light parameter imaginary" in validate_invocation(calls[0], docs)


def test_catalog_refresh_preserves_descriptions_and_mappings(docs):
    from refresh_engine_catalog import render_catalog
    source = CATALOG + '\n## Result Key by Engine\n\n| Engine Category | Result Key |\n|---|---|\n| Web (`google_light`) | `organic_results` |\n'
    engines = {"google_light": docs["google_light"]}
    links = {"google_light": "https://serpapi.com/google-light-api.md"}
    catalog = render_catalog(source, engines, links, {})
    assert "| Search | q |" in catalog
    assert "Web (`google_light`)" in catalog
    rows, errors = parse_catalog(catalog)
    assert not errors
    assert rows["google_light"] == (links["google_light"], {"q"})
    assert render_catalog(catalog, engines, links, {}) == catalog


def test_catalog_refresh_uses_document_titles_and_preserves_curated_descriptions(docs):
    from refresh_engine_catalog import render_catalog

    links = {
        "google_light": "https://serpapi.com/google-light-api.md",
        "google_news_light": "https://serpapi.com/google-news-light-api.md",
        "extract": "https://serpapi.com/extract-api.md",
    }
    titles = {links["google_light"]: "Google Light Search API", links["google_news_light"]: "Google News Light API"}
    docs["google_news_light"] = EngineDoc("google_news_light", {"engine", "api_key", "q"}, {"engine", "api_key", "q"})
    docs["extract"] = EngineDoc("extract", {"engine", "api_key", "url"}, {"engine", "api_key", "url"})
    existing = CATALOG.replace("| Search |", "| google light |") + (
        "| [`google_news_light`](https://serpapi.com/old) | Google News Light | q |\n"
        "| [`extract`](https://serpapi.com/extract-api.md) | Extract | url |\n"
    ) + "\n## Result Key by Engine\n\n| Engine Category | Result Key |\n|---|---|\n"
    rendered = render_catalog(existing, docs, links, titles)
    assert "| Google Light Search API | q |" in rendered
    assert "| Google News Light API | q |" in rendered
    assert "| Extract | url |" in rendered


def test_extract_response_paths_are_part_of_the_catalog_contract(monkeypatch):
    import verify_engine_catalog as catalog

    claims = [claim for claim in catalog.response_claims() if claim[0] == "extract"]
    assert {("extract", "markdown"), ("extract", "page_information")} <= set(claims)
    monkeypatch.setattr(catalog, "fetch", lambda url: '```json\n{"markdown":"# Page","page_information":{"title":"Page"}}\n```')
    docs = {"extract": EngineDoc("extract", {"engine", "api_key", "url"}, {"engine", "api_key", "url"}, "https://serpapi.com/extract-api.md")}
    errors = []
    assert catalog.check_response_claims(claims, docs, errors) == len(claims)
    assert not errors


def test_extract_and_markdown_live_contracts_validate_without_network(monkeypatch):
    checks = {check.name: check for check in live.build_checks()}
    extract = checks["Extract scrape"]
    assert live.validate(extract, {"markdown": "# Page", "page_information": {"title": "Page"}}) is None
    assert live.validate(extract, {"markdown": "", "page_information": {"title": "Page"}})
    assert live.validate(extract, {"markdown": "# Page", "error": "failed"})
    markdown = checks["Google Light Markdown"]
    valid_markdown = "---\nsearch_metadata:\n  status: Success\n---\n## Organic Results\n[Coffee](https://example.com)\n"
    assert live.validate(markdown, valid_markdown) is None
    assert live.validate(markdown, "")
    assert live.validate(markdown, {"organic_results": []}) == "expected a Markdown response body"

    calls = []

    def fetch(params, key, response_format="json"):
        calls.append((params, key, response_format))
        return valid_markdown if response_format == "markdown" else {"markdown": "# Page", "page_information": {"title": "Page"}}

    monkeypatch.setattr(live, "fetch", fetch)
    assert live.run_check(extract, "test-key") == ("Extract scrape", None)
    assert live.run_check(markdown, "test-key") == ("Google Light Markdown", None)
    assert calls == [
        (extract.params, "test-key", "json"),
        (markdown.params, "test-key", "markdown"),
    ]


def test_live_markdown_fetch_accepts_a_plain_text_response(monkeypatch):
    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b"---\nsearch_metadata:\n  status: Success\n---\n## Organic Results\n[Coffee](https://example.com)"

    requests = []

    def open_url(request, timeout):
        requests.append((request, timeout))
        return Response()

    monkeypatch.setattr(live.urllib.request, "urlopen", open_url)
    body = live.fetch({"engine": "google_light", "q": "coffee", "output": "md"}, "test-key", "markdown")
    assert body.startswith("---\nsearch_metadata:")
    request, timeout = requests[0]
    assert request.full_url.startswith("https://serpapi.com/search.json?")
    assert "output=md" in request.full_url
    assert request.get_header("Accept") is None


def test_live_markdown_validation_requires_success_metadata_and_linked_results():
    check = next(check for check in live.build_checks() if check.name == "Google Light Markdown")
    valid = (
        "---\nsearch_metadata:\n  status: Success\n---\n"
        "## Organic Results\n1. [Coffee](https://example.com/coffee)\n"
    )
    assert live.validate(check, valid) is None
    assert live.validate(check, "<html>error</html>")
    assert live.validate(check, "---\nsearch_metadata:\n  status: Error\n---\n")
    assert live.validate(check, "---\nsearch_metadata:\n  status: Success\nerror: denied\n---\n")
    assert live.validate(check, "---\nsearch_metadata:\n  status: Success\n---\n## Organic Results\nNo links.")
    assert live.validate(check, "---\nsearch_metadata:\n  status: Success\n---\n## Other Results\n[Coffee](https://example.com)")


def test_live_retry_recovers_from_transient_no_results_response(monkeypatch):
    check = live.Check("retry", {"engine": "google_images", "q": "sunset"}, ("organic_results[].title",))
    responses = [
        {"error": "Google Images hasn't returned any results. Try changing your query."},
        {"organic_results": [{"title": "Recovered"}]},
    ]
    calls = []

    def fetch(params, key):
        calls.append((params.copy(), key))
        return responses.pop(0)

    monkeypatch.setattr(live, "fetch", fetch)
    monkeypatch.setattr(live.time, "sleep", lambda delay: None)
    assert live.run_check(check, "test-key") == ("retry", None)
    assert calls == [
        ({"engine": "google_images", "q": "sunset"}, "test-key"),
        ({"engine": "google_images", "q": "sunset", "no_cache": "true"}, "test-key"),
    ]
    assert check.params == {"engine": "google_images", "q": "sunset"}


@pytest.mark.parametrize("roots", [(), ("best_flights",), ("other_flights",), ("best_flights", "other_flights")])
@pytest.mark.skipif(not shutil.which("jq"), reason="jq is required for extraction checks; see AGENTS.md")
def test_actual_flight_extraction_handles_either_result_section(roots):
    blocks = code_blocks((SKILL_ROOT / "references/recipes.md").read_text())
    line = next(line for block in blocks for line in block.source.splitlines() if "engine=google_flights" in line and "--jq" in line)
    tokens = shlex.split(line)
    expression = tokens[tokens.index("--jq") + 1]
    data = {root: [{"price": 120, "flights": [{"airline": "Test Air"}]}] for root in roots}
    result = subprocess.run(["jq", expression], input=json.dumps(data), text=True, capture_output=True, check=True)
    assert json.loads(result.stdout) == [{"price": 120, "airline": "Test Air"}] * len(roots)


def test_live_flights_accept_other_flights_but_require_a_complete_group():
    check = next(check for check in live.build_checks() if check.name == "Google Flights")
    item = {"price": 120, "total_duration": 200, "flights": [{"airline": "Test Air"}]}
    assert live.validate(check, {"other_flights": [item]}) is None
    assert live.validate(check, {"best_flights": [{"price": 120}], "other_flights": [{"total_duration": 200}]})
    assert live.validate(check, {"error": "Upstream error"}) == "Upstream error"


def test_live_flights_accept_a_later_complete_itinerary_only():
    check = next(check for check in live.build_checks() if check.name == "Google Flights")
    complete = {"price": 120, "total_duration": 200, "flights": [{"airline": "Test Air"}]}
    assert live.validate(check, {"best_flights": [{"price": 90}, complete]}) is None
    assert live.validate(check, {"best_flights": [{"price": 120, "flights": [{"airline": "Test Air"}]}, {"total_duration": 200}]})
    assert live.validate(check, {"best_flights": [{"price": 120, "total_duration": 200, "flights": [{}, {"airline": "Test Air"}]}]})
    assert isinstance(live.validate(check, {"best_flights": [], "other_flights": []}), live.NoResults)
    assert isinstance(live.validate(check, {}), str)


LIST_CONTRACTS = {
    "Google Light fields": ("organic_results", {"title": "T", "link": "https://example.com", "snippet": "S"}),
    "Google News Light": ("news_results", {"title": "T", "link": "https://example.com", "date": "D"}),
    "Google Scholar citation": ("organic_results", {"inline_links": {"cited_by": {"total": 5}}}),
    "Google Maps reviews": ("reviews", {"rating": 5, "snippet": "S", "date": "D"}),
    "Apple App Store": ("organic_results", {"title": "T", "rating": [{"rating": 4.5, "count": 10}], "developer": {"name": "N"}}),
    "Search Index": ("organic_results", {"title": "T", "link": "https://example.com", "snippet": "S", "position": 1}),
    "Amazon": ("organic_results", {"title": "T"}),
}


@pytest.mark.parametrize("name", sorted(LIST_CONTRACTS))
def test_live_list_contracts_accept_any_complete_item(name):
    check = next(check for check in live.build_checks() if check.name == name)
    collection, complete = LIST_CONTRACTS[name]
    assert live.validate(check, {collection: [{"position": 0}, complete]}) is None
    assert isinstance(live.validate(check, {collection: []}), live.NoResults)
    for broken in ({}, {collection: None}, {collection: {}}, {collection: [{}]}, {collection: [None]}):
        assert isinstance(live.validate(check, broken), str), broken
    if len(complete) > 1:
        first_key = next(iter(complete))
        split = [{first_key: complete[first_key]}, {key: value for key, value in complete.items() if key != first_key}]
        assert isinstance(live.validate(check, {collection: split}), str)


def test_live_setup_probe_still_requires_the_first_result():
    check = next(check for check in live.build_checks() if check.name == "Setup probe")
    assert live.validate(check, {"organic_results": [{"link": "https://example.com"}, {"title": "T", "link": "https://example.com"}]})


def test_live_time_filter_checks_echo_before_classifying_empty_results():
    check = next(check for check in live.build_checks() if check.name == "Google Light time filter")
    assert live.validate(check, {"search_parameters": {"as_qdr": "w"}, "organic_results": [{}, {"title": "T"}]}) is None
    assert isinstance(live.validate(check, {"search_parameters": {"as_qdr": "w"}, "organic_results": []}), live.NoResults)
    assert "as_qdr" in live.validate(check, {"search_parameters": {"as_qdr": "d"}, "organic_results": []})
    assert isinstance(live.validate(check, {"search_parameters": {"as_qdr": "w"}, "organic_results": [{}]}), str)


class FakeHTTPError(live.urllib.error.HTTPError):
    def __init__(self, code, body):
        import io
        super().__init__("https://serpapi.com/search.json", code, "error", {}, io.BytesIO(body))


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return b'{"organic_results": []}'


@pytest.mark.parametrize("body", [b'{"error": "Your account has run out of searches."}', b'{"error": ""}', b"not json"])
def test_live_fetch_does_not_retry_429(monkeypatch, body):
    opens, sleeps = [], []

    def open_url(request, timeout):
        opens.append(request)
        raise FakeHTTPError(429, body)

    monkeypatch.setattr(live.urllib.request, "urlopen", open_url)
    monkeypatch.setattr(live.time, "sleep", sleeps.append)
    with pytest.raises(RuntimeError, match="HTTP 429") as raised:
        live.fetch({"engine": "google_light", "q": "coffee"}, "test-key")
    if b"run out" in body:
        assert "run out of searches" in str(raised.value)
    assert len(opens) == 1
    assert sleeps == []


def test_live_fetch_retries_503_once(monkeypatch):
    opens, sleeps = [], []

    def open_url(request, timeout):
        opens.append(request)
        if len(opens) == 1:
            raise FakeHTTPError(503, b"{}")
        return FakeResponse()

    monkeypatch.setattr(live.urllib.request, "urlopen", open_url)
    monkeypatch.setattr(live.time, "sleep", sleeps.append)
    assert live.fetch({"engine": "google_light", "q": "coffee"}, "test-key") == {"organic_results": []}
    assert len(opens) == 2
    assert len(sleeps) == 1


def test_live_persistent_no_results_is_inconclusive_and_fails(monkeypatch, capsys):
    check = live.Check("no results", {"engine": "google_light", "q": "rare"}, (), required_item_paths=(("organic_results", ("title",)),))
    broken = live.Check("broken", {"engine": "google_light", "q": "coffee"}, (), required_item_paths=(("organic_results", ("title",)),))
    calls = []

    def fetch(params, key):
        calls.append(params.copy())
        if params["q"] == "coffee":
            return {"organic_result": []}
        return {"error": "Google hasn't returned any results for this query."}

    monkeypatch.setattr(live, "fetch", fetch)
    monkeypatch.setattr(live.time, "sleep", lambda delay: None)
    name, error = live.run_check(check, "test-key")
    assert isinstance(error, live.NoResults)
    assert [call.get("no_cache") for call in calls] == [None, "true"]

    monkeypatch.setenv("SERPAPI_KEY", "test-key")
    monkeypatch.setattr(live, "build_checks", lambda: [check])
    assert live.main() == 1
    assert "No results (inconclusive" in capsys.readouterr().err

    monkeypatch.setattr(live, "build_checks", lambda: [check, broken])
    assert live.main() == 1
    err = capsys.readouterr().err
    assert err.index("Request or contract failures") < err.index("- broken") < err.index("No results (inconclusive") < err.index("- no results")


def test_live_hotels_accept_a_later_property_with_complete_prices():
    check = next(check for check in live.build_checks() if check.name == "Google Hotels")
    unpriced = {"name": "Unavailable hotel", "overall_rating": 4.9}
    priced = {"name": "Available hotel", "overall_rating": 4.8, "rate_per_night": {"extracted_lowest": 120}, "total_rate": {"extracted_lowest": 240}}
    assert live.validate(check, {"properties": [unpriced, priced]}) is None
    assert live.validate(check, {"properties": [unpriced]})
    assert live.validate(check, {"properties": [priced], "error": "Upstream error"}) == "Upstream error"
    # Both rates and the identifying fields must belong to the same property.
    nightly_only = {key: value for key, value in priced.items() if key != "total_rate"}
    total_only = {key: value for key, value in priced.items() if key != "rate_per_night"}
    assert live.validate(check, {"properties": [nightly_only, total_only]})
    for field in ("name", "overall_rating"):
        assert live.validate(check, {"properties": [{key: value for key, value in priced.items() if key != field}]})


@pytest.mark.parametrize("properties", [None, [], {}, [None], "invalid"])
def test_live_hotels_reject_missing_or_malformed_properties(properties):
    check = next(check for check in live.build_checks() if check.name == "Google Hotels")
    assert live.validate(check, {"properties": properties})
    assert live.validate(check, {})


def test_live_expected_value_checks_equality_not_only_presence():
    check = live.Check("echo", {}, (), expected_values=(("search_parameters.as_qdr", "w"),))
    assert live.validate(check, {"search_parameters": {"as_qdr": "w"}}) is None
    assert live.validate(check, {"search_parameters": {"as_qdr": "d"}})


@pytest.mark.parametrize("raises", [False, True])
def test_live_errors_do_not_disclose_credentials(monkeypatch, raises):
    def fetch(params, key):
        if raises:
            raise RuntimeError(f"request failed: {key}")
        return {"error": f"upstream echoed {key}"}
    monkeypatch.setattr(live, "fetch", fetch)
    _, error = live.run_check(live.Check("redaction", {}, ()), "fake-key-for-test")
    assert "fake-key-for-test" not in error
    assert "[REDACTED]" in error
