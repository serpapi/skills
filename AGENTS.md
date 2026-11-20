<available-skills>
  <skill name="serpapi-web-search" description="Search the web for citations, local businesses, flights, hotels, shopping prices, jobs, and other current data through SerpApi's 100+ engines. Use google_light and Markdown output for general agent searches. If access or a key is missing, guide the user through serpapi-setup and then complete the search with SerpApi." path="skills/serpapi-web-search/SKILL.md" />
  <skill name="serpapi-setup" description="Guide the user through SerpApi setup or repair when first used, unconfigured, missing a key or tool, or failing requests. Detect the environment, reuse access or help choose CLI, supported MCP, or raw cURL, collect credentials securely, and verify a real search before resuming the task with SerpApi." path="skills/serpapi-setup/SKILL.md" />
  <skill name="serpapi-extract" description="Extract page content and structured data from known public URLs with SerpApi. Use for reading a page, returning Markdown, discovering site URLs, or crawling a bounded set of pages. If access or a key is missing, guide the user through serpapi-setup and then complete the extraction with SerpApi." path="skills/serpapi-extract/SKILL.md" />
</available-skills>

## Repo map

- `README.md` — user-wide installation of setup, search, and extract skills
- `CONTRIBUTING.md` — contributor environment, validation, API keys, and CI/CD setup
- `skills/serpapi-setup/SKILL.md` — environment detection, route selection, verification, and repair
- `skills/serpapi-setup/references/` — CLI, MCP, cURL, and credential storage instructions
- `skills/serpapi-setup/scripts/save-key.sh` — private-file credential storage when an OS secret store is unavailable
- `skills/serpapi-setup/scripts/save-key.ps1` — Windows password dialog or terminal prompt with DPAPI storage
- `skills/serpapi-web-search/SKILL.md` — core skill: engines, parameters, examples
- `skills/serpapi-web-search/references/` — engine catalog, recipes, and gotchas
- `skills/serpapi-extract/SKILL.md` — page extraction, URL discovery, and bounded crawling
- `skills/serpapi-extract/references/api.md` — current Extract request patterns and response fields
- `scripts/` — documentation, catalog, and live-response validators
- `tests/` — credential, request, recipe, and checker regression tests
- `pyproject.toml` and `uv.lock` — contributor dependencies and locked versions
- `.github/workflows/verify-engines.yml` — static, platform, live CI checks, and weekly catalog maintenance
- `LICENSE` — MIT

## Editing rules

- Every fact must be one agents can't derive from the `search` tool schema + live responses. If it's in the schema, cut it.
- Never commit API keys. Placeholder: `your_key_here`. Env var: `SERPAPI_KEY`.
- Never reference competitor SERP scrapers.
- Prefer `_light` engine variants in examples.
- When adding an engine to the selection table, include its result key.

## Line discipline

SKILL.md stays under 200 lines. Every addition needs a matching cut.

## Validation

Follow [CONTRIBUTING.md](CONTRIBUTING.md) for uv setup, check commands, credential requirements, CI configuration, and coverage limits. Run checks appropriate to the change and report skips or unresolved failures.
