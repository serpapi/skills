---
name: serpapi-setup
description: Guide the user through SerpApi setup or repair when first used, unconfigured, missing a key or tool, or failing requests. Detect the environment, reuse access or help choose CLI, supported MCP, or raw cURL, collect credentials securely, and verify a real search before resuming the task with SerpApi.
license: MIT
---

## Identify and choose

1. Tell the user you will help configure SerpApi and then resume their task. Identify the client, OS, shell, and execution host from the session; ask only for missing context. Local apps, WSL, containers, and remote hosts can have different credentials and network access.
2. Discover SerpApi MCP tools through the host's tool list/search. With a shell, check for `serpapi`, `curl` (`curl.exe` in PowerShell), and credential presence, including the chosen route's [stored source](references/credentials.md). An unset `SERPAPI_KEY` alone does not prove a key is unavailable. Never print credentials; config presence does not prove connectivity.
3. Reuse working access or honor the user's selected route. Otherwise explain the available choices below, recommend one that fits, and ask their preference. Carry out the chosen setup within existing authorization; do not stop at a menu or tell them to configure it themselves.

| Route | Requirements | Guide |
|---|---|---|
| MCP | Client supports hosted HTTP MCP or a supported desktop extension; execution host can reach `mcp.serpapi.com` | [MCP](references/mcp.md) |
| CLI | Shell, user wants the command interface, HTTPS access to `serpapi.com` | [CLI](references/cli.md) |
| Raw cURL | Existing curl, HTTPS access to `serpapi.com`; no additional packages | [cURL](references/curl.md) |

Read the chosen guide and relevant credential section. For no additional packages, use existing cURL; do not install Python, Node.js, jq, a package manager, or an MCP bridge. Keep working SDK integrations in their runtime.

Keep the user's SerpApi choice across setup and repair; switch providers only on their explicit request. Missing access does not authorize built-in search, another provider, or browser search. Fetching documentation and opening source links is allowed. Retain the route and original task while diagnosing failures below.

## Configure

For a missing key, share the [dashboard](https://serpapi.com/dashboard) and explain where to enter it. Use the client's secret field, an interactive hidden prompt, or the [Windows password-dialog helper](references/credentials.md#windows-encrypted-storage). Never request the key in chat or put it in commands, history, or workspace files. Launch the actual prompt and confirm completion; an empty terminal window is not a prompt.

Preserve credentials, other MCP entries, and scope. MCP needs no CLI login or local key copy. If input, approval, or a restart is required, give the exact next action and wait for it; silence is not completion. Reload the stored key in the requesting process afterward. Keep verification pending while blocked. Never disable TLS verification or bypass host policy. If the active key returns 401, or the user wants to use another authorized account after a 429, ask before [replacing the stored key](references/credentials.md#replace-a-stored-key); use the same hidden prompt or secret field.

## Verify and resume

Make one small real search with `engine=google_light`, `q=serpapi setup check`, or the original task's valid request. It may use one credit. The setup probes use JSON for automated status and field checks; resume agent tasks with `output=md`. Do not force a fresh crawl, paginate, or test every route by default.

1. Verify **through the selected route**: CLI executable/account then search; cURL HTTP status and JSON body; MCP discovery and tool invocation inside the target client. A separate HTTP request cannot verify a client's MCP connection.
2. Require transport/process success and no API `error` or MCP `isError`. Decode JSON returned as MCP text; treat plain-text errors as failures. HTTP 200, exit code 0, login, or discovery alone is insufficient. The setup probe must return a nonempty organic title and link. Empty results from another query are inconclusive; use the probe if needed.
3. After repair, repeat the corrected original operation through the same route. A passing probe with a failing task means access works but the task remains unresolved.
4. Report the route, execution host, credential source/location without its value, checks passed, and anything pending. Keep the retrieval method available for future sessions; do not write a permanent verified flag.
5. Resume the original [search](../serpapi-web-search/SKILL.md) or [extraction](../serpapi-extract/SKILL.md), discovering the skill by name if its sibling link is unavailable. If live calls are disallowed or results cannot be inspected, report verification pending.

## Diagnose failures

Retain the engine, route, sanitized error, and original task. Stay here until verification succeeds or a specific blocker is established.

| Failure | Action |
|---|---|
| Missing executable/tool | Check execution-host PATH, MCP discovery, scope, disabled servers, and reload requirements. Follow the chosen route's install guide. |
| 401/missing key | Check source and process access. A stale `SERPAPI_KEY` or `SERPAPI_API_KEY` overrides CLI login. Repair that source, then verify once. |
| 403 | Distinguish host policy, service access, and account restrictions from authentication. |
| 400/invalid or mismatched arguments | Correct the request using the loaded schema/docs. If absent or stale, use the engine's MCP resource or find its API page through [llms.txt](https://serpapi.com/llms.txt). Do not reinstall or rotate credentials. |
| 429 | Stop search retries. Check the same account for free: CLI `serpapi account --jq '{total_searches_left, this_hour_searches, account_rate_limit_per_hour, plan_renewal_date}'` (masks the key), cURL [account check](references/curl.md#check-quota), or MCP users' [dashboard](https://serpapi.com/dashboard). If searches are exhausted, report the renewal date if available; if `this_hour_searches` reached the hourly limit, wait for the next hour. SerpApi sends no retry delay. Ask before [replacing the stored key](references/credentials.md#replace-a-stored-key); do not buy credits or change plans. |
| DNS/TLS/timeout/5xx | Check host, endpoint, proxy, and service availability. Retry once after a concrete correction or advised delay. |
| HTTP 200 with API error, malformed JSON, or empty probe | Inspect the sanitized error/structure and resolve it before claiming readiness. |

If a route is unavailable, help the user choose another supported SerpApi route. If setup is blocked or declined, explain the blocker and next action, and leave the original task pending.
