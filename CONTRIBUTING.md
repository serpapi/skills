# Contributing

This repository contains the setup, search, and extract skills plus tools for validating their instructions. Read [AGENTS.md](AGENTS.md) for editing rules and the repository map. For installing and using the skills, follow the [README](README.md).

## Local development

Use Python 3.12 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/). CI uses Python 3.12. Run commands from the repository root:

```bash
uv sync --locked
uv run --locked pytest
uv run --locked scripts/verify_engine_catalog.py --offline
uv run --locked scripts/verify_doc_examples.py --offline
```

Install Bash and jq for the POSIX shell and extraction checks, and PowerShell (`pwsh`) for PowerShell syntax and request checks. Missing jq or PowerShell causes relevant tests to report skips. To require PowerShell syntax coverage, use:

```bash
uv run --locked scripts/verify_doc_examples.py --offline --require-powershell
```

The Python dependencies support contributor checks. Installing the skills does not require this Python environment. The CLI embeds its query evaluator; host jq is used by the extraction tests. Native Windows DPAPI tests run only on Windows, while POSIX credential tests run on macOS and Linux. The hidden-input test needs a terminal that permits PTY control; run it in an ordinary local terminal if a sandbox blocks `stty`.

## Python configuration and dependencies

[pyproject.toml](pyproject.toml) defines the check environment:

| Setting | Purpose |
|---|---|
| `[project]` | Names the check project, requires Python 3.12+, and declares the parsers used by the scripts. |
| `beautifulsoup4` | Reads HTML parameter tables and JSON examples from official API pages. |
| `json5` | Parses upstream JSON examples that contain comments or trailing commas. |
| `markdown-it-py` | Parses Markdown fences, links, and inline code. |
| `pyyaml` | Parses skill frontmatter and YAML examples with duplicate-key rejection. |
| `[dependency-groups].dev` | Adds pytest for regression tests. uv includes this group by default. |
| `[tool.pytest.ini_options]` | Discovers tests under `tests/` and makes `scripts/` importable by those tests. |
| `[tool.uv].package = false` | Tells uv to install dependencies without building or installing this repository as a Python package. |

[uv.lock](uv.lock) records resolved dependency versions. `uv sync --locked` prepares `.venv/` from that lockfile, and `uv run --locked` runs commands in the project environment. Both reject a stale lockfile instead of updating it. See uv's [locking and syncing guide](https://docs.astral.sh/uv/concepts/projects/sync/) and [package configuration](https://docs.astral.sh/uv/concepts/projects/config/#project-packaging).

Use `uv add` for a script dependency or `uv add --dev` for a test dependency. If you edit dependency requirements in `pyproject.toml` directly, run `uv lock`, then `uv sync --locked` and the affected checks. Include both dependency files in the change. Keep dependency upgrades separate from unrelated skill edits. There is no Python package build or publishing step in the workflow.

## What each check does

| Command, after `uv run --locked` | Coverage | Network and key requirements |
|---|---|---|
| `pytest` | Credential handling, documented requests and recipes, skill-folder portability, and checker regression tests. | Fake keys and mocked requests; no SerpApi key or live API calls. |
| `scripts/verify_doc_examples.py --offline` | Skill frontmatter and line limits, local Markdown links, fenced-code syntax, and unclosed fences. Covers README, AGENTS, this guide, and all skill Markdown. | Local only after dependencies are installed. |
| `scripts/verify_doc_examples.py --require-powershell` | The same checks, plus public-link reachability and required PowerShell syntax coverage. | Public websites; no SerpApi key. Retry transport failures and HTTP 500/502/503/504 once after two seconds. HTTP 403/429 remain warnings without retries. |
| `scripts/verify_engine_catalog.py --offline` | Catalog format, plus hand-written request examples checked for known engines, required inputs, and selected value and conditional rules against the bundled catalog. Skips supported-parameter lookup, drift, and response paths. | Local only after dependencies are installed. |
| `scripts/verify_engine_catalog.py` | The offline checks, plus supported parameters and documented response paths. Reports a stale generated catalog as drift without failing. | The SerpApi Playground and official documentation pages; no key or search credits. |
| `scripts/verify_live_responses.py` | Selected response fields, alternate result sections, echoed parameter values, and JSON Restrictor behavior using real searches. | Requires `SERPAPI_KEY`; requests can use credits. |

For the upstream documentation checks, run:

```bash
uv run --locked scripts/verify_engine_catalog.py
uv run --locked scripts/verify_doc_examples.py --require-powershell
```

In online mode, the catalog checker reads engines, parameters, and required inputs from the SerpApi Playground (`https://serpapi.com/playground`) in one request, and response examples from the documentation page each catalog row links to. The bundled catalog is a snapshot. Engines the snapshot lacks, rows for engines the Playground no longer lists, and changed required inputs are reported as drift without failing, because the weekly refresh corrects them. Malformed rows, an unreadable Playground, and hand-written examples that name an unknown engine, use an unsupported parameter, or omit a required input still fail. Response-path claims must occur in parsed JSON examples; matching a word in prose does not establish a response contract. Offline mode uses the bundled snapshot. If a documented engine is new upstream, add or refresh its catalog row in the same change.

The tests in [tests/](tests/) cover different boundaries:

- `test_setup_credentials.py` exercises private-file permissions, hidden input, exact key storage, overwrite handling, concurrent writers, symlinks, Git worktrees, and shell tracing with synthetic keys.
- `test_setup_requests.py` executes the documented cURL and credential-loading snippets with mocked commands, tests the CLI verification filter, and checks PowerShell syntax, HTTP, API, JSON, and cleanup behavior. Native Windows also tests the credential helper's DPAPI round trip, rejected input, cancellation, overwrite refusal, and junction refusal. POSIX cURL still requires the documented JSON inspection after transport success.
- `test_skill_recipes.py` copies all skill folders into an isolated directory, checks that their links stay within the bundle, and exercises parallel request failures, cleanup, and Maps extraction. Flights extraction is covered in `test_documentation_checks.py`.
- `test_documentation_checks.py` and `test_checker_resilience.py` test malformed documentation, request validation, response paths, Playground parsing and its guards, catalog drift and refresh behavior, and live-response assertions.

Shell request checks reject extra Extract arguments and missing CLI flag values. Both inline and fenced commands treat unquoted `<` and `>` as shell operators; quote angle-bracket placeholders. Unquoted command substitutions retain outer arguments and expose nested requests. Heredocs, process substitution, arithmetic, and backticks outside single quotes fail as unsupported syntax; simplify such examples. Help-only commands are not request examples. Requests embedded in double-quoted command substitutions are not discovered.

Host jq tests do not establish the behavior of the CLI's embedded evaluator. Copying skill folders does not exercise an IDE's loader or register an MCP server. Verify those changes in the affected client and record the result in your PR. Syntax checks do not validate every prose instruction, dynamic token, parameter combination, or engine's live availability.

For setup changes, use a fresh client session with neither a SerpApi connection nor a stored key. Ask for a search using SerpApi and check that the agent starts setup, asks only for needed choices, waits for secret input, verifies the selected route, and resumes the original search. It should keep the task pending if setup is declined or blocked. On Windows, also launch the helper from the actual agent host and confirm the masked dialog is usable, Save stores the key, and Cancel leaves setup pending. Automated credential tests replace console input and do not prove that a desktop dialog is visible or usable from a client.

### Refreshing the engine catalog

Check for drift without writing:

```bash
uv run --locked scripts/refresh_engine_catalog.py --check
```

To update engines, required inputs, and counts:

```bash
uv run --locked scripts/refresh_engine_catalog.py
uv run --locked scripts/verify_engine_catalog.py
```

The refresh takes engines and required inputs from the Playground and keeps each row's documentation link. It looks up a link in `llms.txt` only for an engine with no row, or with a link the index does not list, by reading the `engine` front matter of index pages that no row links to. It preserves curated descriptions and response mappings, gives a new engine its documentation title as the description, and drops rows for engines the Playground no longer lists.

It refuses to write when the Playground or `llms.txt` cannot be read, when the Playground has fewer than 100 engines or lacks `google` or `google_light`, when a row cannot be parsed, or when more than 10 rows would be dropped in one run. Do not remove an assertion merely to hide an upstream outage.

The refresh prints engines that are in the Playground but have no page in the documentation index. To include one, add a row with its documentation link by hand; the refresh fills in its required inputs and counts, and maintains it from then on. `google_scholar_profiles` is skipped because SerpApi marks it discontinued.

The Monday schedule also refreshes the catalog on upstream `serpapi/skills`. After validating the refreshed snapshot, it commits `engines.md` to the default branch as `github-actions[bot]` when there is a diff. Forks skip the scheduled refresh; their ordinary verification still runs. A manual run refreshes any repository's default branch when **Refresh the engine catalog and commit it to the default branch** is enabled; it defaults off.

## API keys and live checks

Only the live checker needs a real key. Get one from the [SerpApi dashboard](https://serpapi.com/dashboard) and make `SERPAPI_KEY` available in the process environment through your secret manager or the documented [credential-loading instructions](skills/serpapi-setup/references/credentials.md). The checker reads that variable directly; it does not discover CLI login files, OS secret stores, `.env` files, or MCP credentials on its own.

```bash
uv run --locked scripts/verify_live_responses.py
```

The current suite has 33 response contracts (31 search, one Extract scrape, and one Markdown search), with six requests in parallel. A result-list contract passes when any one item has all the documented fields. Travel dates are generated at runtime.

If a request fails in transit, returns HTTP 500/502/503/504, or fails response validation (including an API `error` in HTTP 200), the checker waits two seconds and retries only that check with `no_cache=true`. Each check gets at most two requests total, even if the failure changes. The retry can consume another credit. HTTP 4xx responses are never retried, including HTTP 429 (hourly limit or exhausted searches).

The final attempt determines the result. Empty result lists and persistent no-results errors are reported separately as inconclusive and still fail, because the contract was not verified. A missing key exits with status 2; a failed or inconclusive contract exits with status 1.

Walmart reviews is currently excluded from live checks after repeated upstream HTTP 503 responses. The offline checker validates its catalog row; the online catalog checker verifies its documented response paths.

Keep keys out of committed files, chat, shell history, screenshots, and test fixtures. Use `your_key_here` when a placeholder is needed. Tests use synthetic keys and temporary directories. The live checker redacts the configured key from reported errors; inspect any additional diagnostics before sharing them.

## CI/CD setup

The [Verify SerpApi documentation workflow](.github/workflows/verify-engines.yml) validates changes, reports upstream drift, and refreshes the engine catalog. It does not deploy a site, publish a package, or update installed skills.

### Configure a repository or fork

1. Enable GitHub Actions for the repository and allow the actions referenced by the workflow under your organization's policy.
2. For live checks, open **Settings > Secrets and variables > Actions > Secrets > New repository secret**. Name it `SERPAPI_KEY` and enter the key in GitHub's secret field. The workflow expects a repository-accessible secret; an environment secret alone is insufficient because its jobs do not select a GitHub environment. See [GitHub's secret instructions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets).
3. Open **Actions > Verify SerpApi documentation > Run workflow** and choose the branch. **Run live response checks that may use SerpApi credits** defaults to enabled. Disable it to skip the live job entirely. If left enabled on a fork without a key, the job warns and makes no live requests. **Refresh the engine catalog and commit it to the default branch** separately opts into catalog maintenance and defaults off. The workflow must exist on the default branch for manual dispatch, and running it requires write access. See [manual workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

Only the live job receives `${{ secrets.SERPAPI_KEY }}`. Static, online-contract, and platform checks need no repository secrets, and no separate GitHub API token is required. A local CLI login does not configure a CI runner. On upstream `serpapi/skills`, a missing key fails the live job. A fork without the secret skips live checks with a warning. An invalid key always fails.

Catalog maintenance needs the workflow on the default branch and a default branch that accepts pushes from `GITHUB_TOKEN`. Only that job requests `contents: write`; it needs no SerpApi key or additional token, and only its final step receives the token. If branch protection or an organization policy blocks the push, the job fails; allow the push or change the job to open a pull request. GitHub does not start workflows for commits pushed with `GITHUB_TOKEN`, so the job runs regression tests, catalog contracts, and offline document checks before it pushes; platform, live-response, and external-link jobs remain separate.

### Triggers and jobs

| Trigger | Checks |
|---|---|
| Pull request touching watched files | Offline static checks and platform credential tests. Online catalog, link, and live checks do not run, including for fork PRs. |
| Push to `master` touching watched files | Static, online-contract, platform, and live checks. Pushes to other branches do not start the workflow. |
| Weekly schedule | All checks plus upstream-only catalog maintenance, Mondays at 09:00 UTC. |
| Manual run | Offline and platform checks and online catalog/link checks run regardless of `run_live`. Live checks follow `run_live`; catalog maintenance follows `refresh_catalog`. |

Watched paths include README, AGENTS, CONTRIBUTING, all skill folders, `scripts/`, `tests/`, `pyproject.toml`, `uv.lock`, and the workflow itself.

The `static` matrix runs regression tests, snapshot-based request checks, and offline Markdown syntax and local-link checks on Ubuntu. The separate `online-contracts` matrix checks the Playground, documented response paths, and external-link reachability. It requires jq for regression tests and PowerShell for the document check. The `platform-credentials` matrix runs credential and request tests on macOS and Windows; Windows explicitly requires PowerShell. The `live` job runs on Ubuntu with the repository key. All jobs use Python 3.12 and `uv sync --locked`.

Matrix fail-fast is disabled so one failure does not hide other results. Push and pull-request runs share a cancellation group per event and ref, so a newer run of the same event/ref cancels the older one. Scheduled and manual runs have per-run groups and are not canceled by other workflow runs. Catalog-maintenance jobs also share a repository-wide concurrency group without cancellation, so refreshes do not overlap. Verification jobs retain read-only repository permissions; only catalog maintenance can push to the default branch.

## Submitting a change

Keep all skill folders self-contained and preserve their relative references. Follow the size and content rules in AGENTS.md. For simple wording changes, run the document checker; for scripts, request examples, or credential changes, run the affected behavioral tests. Run catalog or live checks when the changed claim needs that evidence.

Describe the resulting behavior and the checks you ran in the PR. Include skipped platforms, unavailable tools, unresolved external-link warnings, and any manual client verification. Use tests that exercise behavior or failure handling; avoid assertions that only repeat the wording of a document or workflow.
