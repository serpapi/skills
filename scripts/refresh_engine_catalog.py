#!/usr/bin/env python3
"""Refresh engines and required inputs from the Playground, and links for new engines from the documentation index."""

import argparse
import re

from doc_contracts import MARKDOWN, load_yaml, section
from verify_engine_catalog import CATALOG_PATH, RESULT_KEY_HEADING, fetch, load_playground, parse_row

LLMS_URL = "https://serpapi.com/llms.txt"
DOC_URL_RE = re.compile(r"https://serpapi\.com/[a-z0-9-]+\.md")
MAX_REMOVED = 10  # A larger drop is more likely a partial Playground page than real removals.


def documentation_titles(text: str) -> dict[str, str]:
    titles = {}
    for token in MARKDOWN.parse(text):
        if token.type != "inline" or not token.children:
            continue
        children = token.children
        for index, child in enumerate(children):
            if child.type != "link_open":
                continue
            url = child.attrGet("href")
            if not url or not DOC_URL_RE.fullmatch(url):
                continue
            label = []
            for part in children[index + 1:]:
                if part.type == "link_close":
                    break
                if part.type in {"text", "code_inline"}:
                    label.append(part.content)
                elif part.type in {"softbreak", "hardbreak"}:
                    label.append(" ")
            titles[url] = re.sub(r"\s+", " ", "".join(label).replace("|", "")).strip()
    return titles


def read_rows(head: str) -> dict[str, tuple[str, str]]:
    # The checker's row grammar, so a row that passes review never stalls the scheduled refresh.
    rows = {}
    for line in head.splitlines():
        if not line.startswith("|") or line.startswith(("| Engine |", "|---")):
            continue
        try:
            engine, url, description, _ = parse_row(line)
        except ValueError as error:
            raise ValueError(f"{error}: {line}") from None
        rows[engine] = (url, description)
    return rows


def page_engine(text: str) -> str | None:
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    meta = load_yaml(match[1]) if match else None
    return meta.get("engine") if isinstance(meta, dict) else None


def resolve_links(rows, engines):
    # Rows already carry their links, so only index pages that no row links to are fetched.
    links = {engine: url for engine, (url, _) in rows.items()}
    documentation = section(fetch(LLMS_URL), "## API Documentation")
    urls = set(DOC_URL_RE.findall(documentation))
    if not urls:
        raise ValueError("llms.txt contains no API Markdown links")
    notes = []
    for url in sorted(urls - set(links.values())):
        try:
            engine = page_engine(fetch(url))
        except Exception as error:
            notes.append(f"Skipped unreadable documentation page {url}: {error}")
            continue
        if engine not in engines:
            continue
        # An indexed link is kept, so two pages naming one engine cannot swap the row every run.
        if links.get(engine) in urls:
            notes.append(f"Ignored {url}: {engine} already links to {links[engine]}")
        else:
            links[engine] = url
    return links, documentation_titles(documentation), notes


def render_catalog(existing, engines, links, titles):
    # Curated descriptions and the result-key table survive; every other field is regenerated.
    head, mapping = existing.split(RESULT_KEY_HEADING, 1)
    descriptions = {engine: description for engine, (_, description) in read_rows(head).items()}
    groups = {}
    for name in sorted(set(engines) & set(links)):
        groups.setdefault(name.split("_", 1)[0].title(), []).append(name)
    total = sum(len(names) for names in groups.values())
    lines = ["# SerpApi engine catalog", "", f"Snapshot of {total} SerpApi engines. Prefer `_light` variants for faster, smaller responses. Read the selected engine's MCP resource or linked docs for conditional requirements and optional parameters. A dash means no unconditional input besides engine and authentication.", "", "Engines, required inputs, and counts are refreshed from the SerpApi Playground by `scripts/refresh_engine_catalog.py` in the source repository. Descriptions and result mappings are curated. Discover newer engines through [the live documentation index](https://serpapi.com/llms.txt)."]
    for group, names in groups.items():
        count = len(names)
        lines += ["", f"## {group} ({count} {'engine' if count == 1 else 'engines'})", "", "| Engine | Description | Required inputs |", "|---|---|---|"]
        for name in names:
            old_description = descriptions.get(name)
            normalized_name = re.sub(r"[^a-z0-9]", "", name.casefold())
            curated = old_description and re.sub(r"[^a-z0-9]", "", old_description.casefold()) != normalized_name
            purpose = old_description if curated else (titles.get(links[name]) or old_description or name.replace("_", " ").capitalize())
            required = ", ".join(sorted(engines[name].required - {"engine", "api_key"})) or "—"
            lines.append(f"| [`{name}`]({links[name]}) | {purpose} | {required} |")
    return "\n".join(lines) + f"\n\n{RESULT_KEY_HEADING}\n\n" + mapping.strip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report drift without writing")
    args = parser.parse_args()
    existing = CATALOG_PATH.read_text()
    rows = read_rows(existing.split(RESULT_KEY_HEADING, 1)[0])
    engines = load_playground()
    links, titles, notes = resolve_links(rows, engines)
    removed = sorted(set(rows) - set(engines))
    if len(removed) > MAX_REMOVED:
        raise ValueError(f"Refusing to drop {len(removed)} of {len(rows)} rows in one refresh (limit {MAX_REMOVED}): {', '.join(removed)}")
    updated = render_catalog(existing, engines, links, titles)
    changes = {
        "Added": sorted((set(engines) & set(links)) - set(rows)),
        "Removed": removed,
        "In the Playground but missing from the documentation index (add a linked row by hand to include)": sorted(set(engines) - set(links)),
    }
    for label, names in changes.items():
        if names:
            print(f"{label}: {', '.join(names)}")
    for note in notes:
        print(note)
    if args.check:
        if existing != updated:
            raise SystemExit("Engine index drifted; run scripts/refresh_engine_catalog.py")
        print("Engine index matches the current Playground and documentation index.")
    else:
        CATALOG_PATH.write_text(updated)
        print("Refreshed engine index; curated descriptions and response mappings preserved.")


if __name__ == "__main__":
    main()
