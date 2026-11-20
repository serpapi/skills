#!/usr/bin/env python3
"""Check request examples and response paths against live schemas, and report catalog drift.

With --offline, check request examples against the bundled catalog without network access.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import functools
import html
import json
import re
import shlex
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from doc_contracts import DOCUMENTS, ROOT, SKILL_ROOT, code_blocks, inline_code, is_table_separator, json_samples, matching_paths, response_paths, section, table_rows

CATALOG_PATH = SKILL_ROOT / "references/engines.md"
SKILL_PATH = SKILL_ROOT / "SKILL.md"
RESPONSE_PATH = CATALOG_PATH
RESULT_KEY_HEADING = "## Result Key by Engine"
PLAYGROUND_URL = "https://serpapi.com/playground"
ENGINE_RE = re.compile(r"\bengine[\"']?\s*[=:]\s*[\"']?([a-z0-9_]+)")
# A page with fewer engines or no core engine is treated as partial, not as mass removal.
MIN_ENGINES = 100
CORE_ENGINES = {"google", "google_light"}
IGNORED_ENGINES = {"google_scholar_profiles"}  # Discontinued upstream but still in the Playground.
LEGACY_GROUPS = {"old_version_parameters"}  # Superseded parameters that still carry required flags.
EXTRA_RESPONSE_DOCS = {
    "google": ("https://serpapi.com/direct-answer-box-api",),
    "google_maps": ("https://serpapi.com/maps-place-results",),
}


@functools.lru_cache(maxsize=None)
def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "serpapi-skills-check/2"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8")
        except (OSError, TimeoutError, urllib.error.URLError):
            if attempt:
                raise
    raise AssertionError("retry loop exhausted")


@dataclass
class EngineDoc:
    name: str
    supported: set[str] | None  # None when only the bundled catalog is available.
    required: set[str]
    url: str = ""
    paths: set[str] = field(default_factory=set)


def parse_playground(page: str) -> dict[str, EngineDoc]:
    engines = None
    for props in re.findall(r'data-react-props="([^"]*)"', page):
        try:
            engines = json.loads(html.unescape(props)).get("parameters")
        except (ValueError, AttributeError):
            continue
        if isinstance(engines, dict):
            break
    if not isinstance(engines, dict):
        raise ValueError("Playground page has no engine parameter data")
    docs = {}
    for name, groups in engines.items():
        if name in IGNORED_ENGINES or not re.fullmatch(r"[a-z0-9_]+", name) or not isinstance(groups, dict):
            continue
        params = {}
        for group, content in groups.items():
            if group not in LEGACY_GROUPS and isinstance(content, dict) and isinstance(content.get("parameters"), dict):
                params.update(content["parameters"])
        required = {key for key, value in params.items() if isinstance(value, dict) and value.get("required") is True}
        docs[name] = EngineDoc(name, set(params) | {"engine", "api_key"}, required | {"engine", "api_key"})
    missing = CORE_ENGINES - set(docs)
    if len(docs) < MIN_ENGINES or missing:
        raise ValueError(f"incomplete Playground data: {len(docs)} engines, missing core engines {sorted(missing)}")
    return docs


def load_playground() -> dict[str, EngineDoc]:
    return parse_playground(fetch(PLAYGROUND_URL))


def parse_row(line: str) -> tuple[str, str, str, str]:
    cells = line.split("|")[1:-1]
    if len(cells) != 3 or not all(cell.strip() for cell in cells):
        raise ValueError("malformed catalog row")
    match = re.fullmatch(r"\s*\[\x60?([a-z0-9_]+)\x60?\]\((https://serpapi\.com/[a-z0-9.-]+)\)\s*", cells[0])
    if not match:
        raise ValueError("engine must link to its canonical docs")
    return match[1], match[2], cells[1].strip(), cells[2]


def parse_catalog(text: str) -> tuple[dict[str, tuple[str, set[str]]], list[str]]:
    text = text.split(RESULT_KEY_HEADING, 1)[0]
    rows, errors, counts = {}, [], {}
    section_name = ""
    for number, line in enumerate(text.splitlines(), 1):
        heading = re.fullmatch(r"## (.+) \((\d+) engines?\)", line)
        if heading:
            section_name = heading[1]
            counts[section_name] = [int(heading[2]), 0]
        if not line.startswith("|") or line.startswith(("| Engine |", "|---")):
            continue
        try:
            engine, url, _, required = parse_row(line)
        except ValueError as error:
            errors.append(f"line {number}: {error}")
            continue
        if engine in rows:
            errors.append(f"duplicate catalog engine: {engine}")
        rows[engine] = (url, set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", required)))
        if not section_name:
            errors.append(f"line {number}: engine outside a counted section")
        else:
            counts[section_name][1] += 1
    count = re.search(r"Snapshot of (\d+) SerpApi engines", text)
    if not count or int(count[1]) != len(rows):
        errors.append(f"catalog header count does not match {len(rows)} parsed engines")
    errors.extend(f"{name}: declares {declared}, parsed {actual}" for name, (declared, actual) in counts.items() if declared != actual)
    return rows, errors


@dataclass
class Invocation:
    params: dict[str, str | None]
    origin: str


def shell_token_groups(source: str, origin: str) -> list[list[tuple[str, bool]]]:
    # Substitutions contribute a dynamic word to argv and a separate group to inspect.
    word_part = r"""(?:[^\s"'\\;&|()<>$]|\$(?!\())+|\\[\s\S]|"(?:\\[\s\S]|[^"\\])*"|'[^']*'"""
    pattern = re.compile(rf"""
        [^\S\n]+
        | (?P<arithmetic>\$?\(\()
        | (?P<substitution>[<>$]\()
        | (?P<redirect>\d*(?:<<<|<<-?|>>|<>|>&|<&|>\||[<>])|&>>?)
        | (?P<separator>\n|[;&|]+|[()])
        | (?P<word>(?:{word_part})+)
    """, re.VERBOSE)
    arithmetic_part = re.compile(r"""\\[\s\S]|"(?:\\[\s\S]|[^"\\])*"|'[^']*'|\$\(\(|\$\(|[()]|[^()"'\\$]+|\$""")
    groups = []

    def scan(position: int, substitution: str = "") -> tuple[list[tuple[str, bool]], int]:
        tokens, word, redirect, depth = [], [], None, 0
        heredocs, quoted_word = [], False

        def finish_word():
            nonlocal redirect, quoted_word
            if word:
                if redirect is None:
                    tokens.append(("".join(word), False))
                else:
                    if re.fullmatch(r"\d*<<-?", redirect):
                        heredocs.append(("".join(word), redirect.endswith("-"), quoted_word))
                    redirect = None
                word.clear()
            quoted_word = False

        while position < len(source):
            if source.startswith("\\\n", position):
                position += 2
                continue
            if source[position] == "#" and not word:
                end = source.find("\n", position)
                position = len(source) if end < 0 else end
                continue
            match = pattern.match(source, position)
            if match is None:
                raise ValueError(f"{origin}: invalid shell quoting or escape")
            position = match.end()
            kind, raw = match.lastgroup, match.group()
            if kind == "word":
                for part in re.findall(word_part, raw):
                    if not part.startswith("'"):
                        part = re.sub(r"\\[\s\S]", lambda escape: "" if escape.group() == "\\\n" else escape.group(), part)
                    if part:
                        quoted_word |= part.startswith(("'", '"', "\\"))
                        word.append(shlex.split(part)[0])
                continue
            if kind == "arithmetic":
                arithmetic_depth = 2
                arithmetic_groups_start = len(groups)
                while arithmetic_depth > 1:
                    part = arithmetic_part.match(source, position)
                    if part is None:
                        break
                    position = part.end()
                    if part.group() == "$(":
                        group_index = len(groups)
                        nested, position = scan(position, substitution="command substitution")
                        groups.insert(group_index, nested)
                    elif part.group() == "$((":
                        arithmetic_depth += 2
                    elif part.group() == "(":
                        arithmetic_depth += 1
                    elif part.group() == ")":
                        arithmetic_depth -= 1
                if arithmetic_depth == 1 and source.startswith(")", position):
                    position += 1
                    word.append("$ARITHMETIC")
                    continue
                if raw.startswith("$"):
                    raise ValueError(f"{origin}: unclosed arithmetic expression")
                # Without an adjacent closing pair, (( opens nested subshells.
                del groups[arithmetic_groups_start:]
                position, kind, raw = match.start() + 1, "separator", "("
            if kind == "substitution":
                group_index = len(groups)
                substitution_kind = "command" if raw == "$(" else "process"
                nested, position = scan(position, substitution=f"{substitution_kind} substitution")
                groups.insert(group_index, nested)
                word.append(f"${substitution_kind.upper()}_SUBSTITUTION")
                continue
            finish_word()
            if kind is None:
                continue
            if redirect is not None:
                raise ValueError(f"{origin}: missing target for {redirect}")
            if kind == "redirect":
                redirect = raw
                continue
            if raw == "\n" and heredocs:
                for delimiter, strip_tabs, quoted in heredocs:
                    body_start = position
                    while position < len(source):
                        line_start = position
                        end = source.find("\n", position)
                        if end < 0:
                            end = len(source)
                        line = source[position:end]
                        position = min(end + 1, len(source))
                        while not quoted and (len(line) - len(line.rstrip("\\"))) % 2:
                            end = source.find("\n", position)
                            if end < 0:
                                end = len(source)
                            line = line[:-1] + source[position:end]
                            position = min(end + 1, len(source))
                        if (line.lstrip("\t") if strip_tabs else line) == delimiter:
                            break
                    else:
                        raise ValueError(f"{origin}: unclosed here-document {delimiter}")
                    if not quoted:
                        cursor = body_start
                        while cursor < line_start:
                            expansion = re.search(r"\\[\s\S]|\$\((?!\()", source[cursor:line_start])
                            if expansion is None:
                                break
                            cursor += expansion.end()
                            if expansion.group().startswith("\\"):
                                continue
                            group_index = len(groups)
                            nested, cursor = scan(cursor, substitution="command substitution")
                            if cursor > line_start:
                                raise ValueError(f"{origin}: unclosed command substitution in here-document")
                            groups.insert(group_index, nested)
                heredocs.clear()
            if substitution:
                if raw == "(":
                    depth += 1
                elif raw == ")":
                    if depth == 0:
                        return tokens, position
                    depth -= 1
            tokens.append((raw, True))
        finish_word()
        if redirect is not None:
            raise ValueError(f"{origin}: missing target for {redirect}")
        if heredocs:
            raise ValueError(f"{origin}: unclosed here-document {heredocs[0][0]}")
        if substitution:
            raise ValueError(f"{origin}: unclosed {substitution}")
        return tokens, position

    tokens, _ = scan(0)
    return [tokens, *groups]


def shell_invocations(source: str, origin: str) -> list[Invocation]:
    calls = []
    for tokens in shell_token_groups(source, origin):
        for index, (token, _) in enumerate(tokens):
            command = [value for value, _ in tokens[index + 1:index + 2]]
            is_search = token == "serpapi" and command == ["search"]
            is_extract = token == "serpapi" and command in (["extract"], ["map"], ["crawl"])
            is_cli = is_search or is_extract
            if not is_cli and token != "curl":
                continue
            command_params = {}
            if is_extract:
                command_params = {"engine": "extract"}
                if command[0] in {"map", "crawl"}:
                    command_params["mode"] = command[0]
            params = command_params.copy()
            help_requested, extra_argument = False, False
            following = iter(tokens[index + (2 if is_cli else 1):])
            for arg, separator in following:
                if separator:
                    break
                flag = arg.split("=", 1)[0]
                if (is_cli and flag in {"--help", "-h"}) or (is_extract and flag == "--debug"):
                    value = arg.split("=", 1)[1].lower() if "=" in arg else "true"
                    if value not in {"true", "false", "t", "f", "1", "0"}:
                        raise ValueError(f"{origin}: invalid boolean value for {flag}")
                    if flag != "--debug":
                        help_requested = value in {"true", "t", "1"}
                    continue
                if is_extract and arg.startswith("-") and flag not in {"--jq", "--fields", "--timeout", "--api-key", "--debug"}:
                    raise ValueError(f"{origin}: unsupported {command[0]} flag {flag}")
                if is_extract and flag in {"--jq", "--fields", "--timeout", "--api-key"} and "=" in arg:
                    if flag == "--fields":
                        params["json_restrictor"] = arg.split("=", 1)[1]
                    continue
                if arg in {"--jq", "--fields", "--max-pages", "--timeout", "--api-key"}:
                    entry = next(following, None)
                    if entry is None or entry[1]:
                        raise ValueError(f"{origin}: missing value for {arg}")
                    if arg == "--fields":
                        params["json_restrictor"] = entry[0]
                    continue
                if is_extract and not arg.startswith("-") and not re.match(r"[A-Za-z_][A-Za-z0-9_]*=", arg):
                    if "url" in params:
                        extra_argument = True
                    else:
                        params["url"] = arg
                    continue
                if not is_cli and arg.startswith("https://serpapi.com/search"):
                    params.update(dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(arg).query)))
                if re.match(r"[A-Za-z_][A-Za-z0-9_]*=", arg):
                    key, value = arg.split("=", 1)
                    if is_extract and key == "url" and "url" in params:
                        extra_argument = True
                    params[key] = value
            if help_requested:
                continue
            if extra_argument:
                raise ValueError(f"{origin}: {command[0]} takes one URL; additional arguments must be key=value pairs")
            for key, value in command_params.items():
                if not dynamic(params[key]) and params[key].lower() != value:
                    raise ValueError(f"{origin}: {command[0]} requires {key}={value}")
                params[key] = value
            if params:
                calls.append(Invocation(params, origin))
    return calls


def python_invocations(source: str, origin: str) -> list[Invocation]:
    calls = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.Dict):
            continue
        params = {}
        for key, value in zip(node.keys, node.values):
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                params[key.value] = str(value.value) if isinstance(value, ast.Constant) else None
        if "engine" in params:
            calls.append(Invocation(params, origin))
    return calls


def document_invocations(path, text: str, engines: set[str]) -> list[Invocation]:
    calls = []
    for block in code_blocks(text):
        origin = f"{path.relative_to(ROOT)}:{block.line}"
        if block.language in {"bash", "sh"}:
            calls.extend(shell_invocations(block.source, origin))
        elif block.language == "python" or (not block.language and block.source.startswith("search(params=")):
            calls.extend(python_invocations(block.source, origin))
        elif block.language == "json":
            value = json.loads(block.source)
            if isinstance(value, dict) and "engine" in value:
                calls.append(Invocation({key: str(item).lower() if isinstance(item, bool) else str(item) for key, item in value.items()}, origin))
    for fragment in inline_code(text):
        origin = str(path.relative_to(ROOT)) + " (inline)"
        if fragment.startswith(("serpapi search ", "serpapi extract ", "serpapi map ", "serpapi crawl ", "curl ")):
            calls.extend(shell_invocations(fragment, origin))
        elif fragment.split(" ", 1)[0] in engines and "=" in fragment:
            calls.extend(shell_invocations("serpapi search engine=" + fragment, origin))
    return calls


def document_engine_references(text: str) -> set[str]:
    references = set(ENGINE_RE.findall(text))
    columns = []
    source_lines = text.splitlines()
    previous_line = None
    for number, cells in table_rows(text):
        if previous_line is not None:
            between = source_lines[previous_line:number - 1]
            if any(not is_table_separator(line) for line in between):
                columns = []
        previous_line = number
        headers = [index for index, cell in enumerate(cells) if cell in {"Engine", "Engine Category", "Primary Engine", "Secondary Engines"}]
        if headers:
            columns = headers
        elif cells[0] in {"Parameter", "Param", "Code"}:
            columns = []
        else:
            for index in columns:
                if index < len(cells):
                    references.update(value for value in inline_code(cells[index]) if re.fullmatch(r"[a-z0-9_]+", value))
    return references


def dynamic(value: str | None) -> bool:
    return value is None or bool(re.search(r"\$|<|\.\.\.|YYYY-MM-DD", value)) or value in {"X", "Y"}


def validate_invocation(call: Invocation, docs: dict[str, EngineDoc]) -> list[str]:
    if "engine" not in call.params:
        return ["request must specify an engine"]
    engine = call.params.get("engine")
    if dynamic(engine):
        return []
    if engine not in docs:
        return [f"unknown engine {engine}"]
    doc, params, errors = docs[engine], call.params, []
    if doc.supported is not None:
        allowed = doc.supported | {"api_key"}
        errors.extend(f"unsupported {engine} parameter {key}" for key in sorted(set(params) - allowed))
    required = doc.required - {"engine", "api_key"}
    errors.extend(f"{engine} requires {key}" for key in sorted(required) if key not in params or params[key] == "")
    for key, value in params.items():
        if dynamic(value):
            continue
        enum = None
        if key == "output":
            enum = {"json", "html", "md"}
        elif key in {"async", "no_cache", "zero_trace"}:
            enum = {"true", "false"}
        elif engine == "google_flights" and key == "type":
            enum = {"1", "2", "3"}
        elif engine == "google_hotels" and key == "sort_by":
            enum = {"3", "8", "13"}
        if enum and value.lower() not in enum:
            errors.append(f"invalid {engine} {key}={value}; expected {sorted(enum)}")
        if key in {"start", "num", "page", "adults"} and not re.fullmatch(r"\d+", value):
            errors.append(f"{key} must be an integer")
        if engine == "extract" and key == "max_pages" and not (re.fullmatch(r"\d+", value) and 1 <= int(value) <= 100):
            errors.append(f"invalid max_pages={value}; expected an integer from 1 to 100")
        if engine == "extract" and key == "url" and value != "URL":
            try:
                url = urllib.parse.urlsplit(value)
                valid_url = url.scheme in {"http", "https"} and bool(url.hostname)
            except ValueError:
                valid_url = False
            if not valid_url:
                errors.append("extract url must be an absolute http or https URL")
        if engine == "google_light" and key == "as_qdr" and not re.fullmatch(r"[dwmy](?:[1-9][0-9]*)?", value):
            errors.append(f"invalid as_qdr={value}")
        if engine == "google" and key == "tbs" and value.startswith("qdr:") and not re.fullmatch(r"qdr:[hdwmy](?:[1-9][0-9]*)?", value):
            errors.append(f"invalid tbs={value}")
        if key in {"outbound_date", "return_date", "check_in_date", "check_out_date"}:
            try:
                dt.date.fromisoformat(value)
            except ValueError:
                errors.append(f"{key} must be YYYY-MM-DD")
    if str(params.get("no_cache", "")).lower() == "true" and str(params.get("async", "")).lower() == "true":
        errors.append("no_cache=true and async=true cannot be combined")
    if engine == "google_flights" and params.get("type", "1") == "1" and not params.get("return_date"):
        errors.append("round-trip flights require return_date; use type=2 for one-way")
    if engine == "google_maps_reviews" and not any(params.get(key) for key in ("data_id", "place_id")):
        errors.append("Google Maps reviews require data_id or place_id")
    return errors


def response_claims() -> list[tuple[str, str]]:
    claims = []
    for _, cells in table_rows(section(RESPONSE_PATH.read_text(), RESULT_KEY_HEADING)):
        if cells[0] == "Engine Category":
            continue
        if len(cells) != 2:
            raise ValueError("malformed response table row")
        engines = re.findall(r"\x60([a-z0-9_]+)\x60", cells[0])
        keys = set(re.findall(r"\x60([a-z0-9_]+)\x60", cells[1])) - {"type", "data_type"}
        claims.extend((engine, key) for engine in engines for key in keys)
    for _, cells in table_rows(section(SKILL_PATH.read_text(), "## Engine selection")):
        if cells[0] == "Intent":
            continue
        if len(cells) != 4:
            raise ValueError("malformed skill engine-selection row")
        engines = re.findall(r"\x60([a-z0-9_]+)\x60", cells[1])
        roots = re.findall(r"\x60([a-z0-9_]+)\x60", cells[2])
        fields = re.findall(r"\x60\.([^\x60]+)\x60", cells[3])
        if not engines or not roots:
            raise ValueError(f"unparsed engine/result-key row: {cells[0]}")
        claims.extend((engine, root + ("." + tail if tail else "")) for engine in engines for root in roots for tail in ["", *fields])
    return sorted(set(claims))


def check_response_claims(claims, docs, errors) -> int:
    checked = 0
    loaded_paths, failed_urls = {}, set()
    for engine, claim in claims:
        doc = docs.get(engine)
        if doc is None or not doc.url:
            errors.append(f"{engine}: cannot verify response path {claim} without a catalog row linking its documentation")
            continue
        urls = [doc.url, *([doc.url.removesuffix(".md")] if doc.url.endswith(".md") else []), *EXTRA_RESPONSE_DOCS.get(engine, ())]
        for url in urls:
            if matching_paths(claim, doc.paths):
                break
            if url in failed_urls:
                continue
            if url not in loaded_paths:
                try:
                    loaded_paths[url] = set().union(*(response_paths(sample) for sample in json_samples(fetch(url))))
                except Exception as error:
                    failed_urls.add(url)
                    errors.append(f"response documentation unavailable ({url}): {error}")
                    continue
            doc.paths.update(loaded_paths[url])
        if matching_paths(claim, doc.paths):
            checked += 1
        elif failed_urls.intersection(urls):
            errors.append(f"{engine}: cannot verify response path {claim} because its documentation is unavailable")
        else:
            checked += 1
            errors.append(f"{engine}: response path {claim} not found in structured official examples ({doc.url})")
    return checked


def catalog_drift(catalog: dict[str, tuple[str, set[str]]], docs: dict[str, EngineDoc]) -> list[str]:
    added = sorted(set(docs) - set(catalog))
    removed = sorted(set(catalog) - set(docs))
    changed = sorted(engine for engine, (_, required) in catalog.items() if engine in docs and required != docs[engine].required - {"engine", "api_key"})
    drift = []
    if added:
        drift.append(f"Playground engines not in the snapshot ({len(added)}): {', '.join(added)}")
    if removed:
        drift.append(f"snapshot engines no longer in the Playground ({len(removed)}): {', '.join(removed)}")
    if changed:
        drift.append(f"required inputs changed ({len(changed)}): {', '.join(changed)}")
    return drift


def main(*, offline: bool = False) -> int:
    try:
        catalog, errors = parse_catalog(CATALOG_PATH.read_text())
        if offline:
            docs = {engine: EngineDoc(engine, None, required | {"engine", "api_key"}, url) for engine, (url, required) in catalog.items()}
        else:
            docs = load_playground()
    except Exception as error:
        print(f"Catalog source/parse failure: {error}", file=sys.stderr)
        return 1
    drift = [] if offline else catalog_drift(catalog, docs)
    if drift:
        print("Catalog drift, reported without failing this check (the weekly refresh or scripts/refresh_engine_catalog.py updates the snapshot):")
        for line in drift:
            print(f"- {line}")
    for engine, (url, _) in catalog.items():
        if engine in docs:
            docs[engine].url = url
    calls = []
    for path in DOCUMENTS:
        try:
            text = path.read_text()
            calls.extend(document_invocations(path, text, set(docs) | set(catalog)))
            # Generated rows belong to the refresh; only the curated part of the catalog names engines by hand.
            curated = text.partition(RESULT_KEY_HEADING)[2] if path == CATALOG_PATH else text
            for engine in document_engine_references(curated) - set(docs):
                errors.append(f"{path.relative_to(ROOT)}: unknown engine {engine}")
        except Exception as error:
            errors.append(f"{path.relative_to(ROOT)}: {error}")
    for call in calls:
        errors.extend(f"{call.origin}: {error}" for error in validate_invocation(call, docs))
    try:
        claims = response_claims()
    except Exception as error:
        errors.append(f"response contract parse failure: {error}")
        claims = []
    checked_claims = 0 if offline else check_response_claims(claims, docs, errors)
    if errors:
        print("Catalog and contract checks failed:", file=sys.stderr)
        for error in sorted(set(errors)):
            print(f"- {error}", file=sys.stderr)
    if offline:
        print(f"Checked {len(calls)} request examples across {len(DOCUMENTS)} Markdown files against the bundled catalog of {len(docs)} engines.")
        print("Skipped Playground drift, supported-parameter lookup, and upstream response-path verification.")
    else:
        print(f"Checked {len(calls)} request examples across {len(DOCUMENTS)} Markdown files and {checked_claims}/{len(claims)} response paths against {len(docs)} Playground engines.")
    print("Dynamic values and prose are not executable contracts.")
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="check examples against the bundled catalog without network access")
    raise SystemExit(main(offline=parser.parse_args().offline))
