# Credential storage and retrieval

Reuse the credential source already working for the chosen route. The skill can use a key through the user's process or MCP connection without displaying it. Do not extract a key from a working MCP connector to create a second store.

For new storage, prefer the client's sensitive credential input or an available OS secret store. Explain the prompt and launch it when the host lets the user interact with it. Otherwise give the exact command for their terminal and wait for completion. A tool's stdin or allocated PTY is not necessarily visible or writable by the user. Secret reads must happen inside a variable assignment or pipe, never as a standalone tool call that prints the key. Disable shell tracing before reading secrets. Do not put literal keys in commands, chat, `.env` files in repositories, or shell profiles.

The load functions return a failure without exiting your terminal and clear a stale environment key when loading fails. Stop on that failure; do not make a request. An environment variable lasts only in that process and its children. Load the key again for later agent commands, or launch the client from the process that loaded it. A desktop app already running will not inherit an export from an unrelated terminal. Cloud connectors cannot read the local keychain or filesystem.

| Environment | Preferred source | Retrieval |
|---|---|---|
| Connected MCP | Client-managed credential | Invoke the connected tool; no local key copy |
| macOS | Keychain | Assignment below in the requesting process |
| Linux desktop | Existing Secret Service | `secret-tool` assignment below |
| Native Windows | DPAPI-protected user file | PowerShell load step below |
| Headless/CI | Host secret manager | Inject `SERPAPI_KEY` into the job |
| No secret store | Private file outside Git | Helper below; permission-protected plaintext |

## macOS Keychain

Use service `serpapi` and the current login account. Check for an existing item with output redirected before adding one. Have the user run this command in their terminal, with `-w` last so `security` prompts for the password:

```bash
security add-generic-password -a "$USER" -s serpapi -w
```

Do not add `-A` or broaden the item's access controls. Keychain can ask the user to unlock or approve access. Load the key in the process that will run the CLI or cURL:

```bash
serpapi_load_key() {
  set +x
  SERPAPI_KEY="$(security find-generic-password -a "$USER" -s serpapi -w)" || { unset SERPAPI_KEY; return 1; }
  test -n "$SERPAPI_KEY" || { unset SERPAPI_KEY; printf 'Stored key is empty.\n' >&2; return 1; }
  export SERPAPI_KEY
}
serpapi_load_key
```

Then run the selected route in that same process. Verify access with a real request; successful retrieval alone does not validate the key.

## Linux Secret Service

If `secret-tool` and an unlocked Secret Service are already available, have the user store the key through its hidden terminal prompt:

```bash
secret-tool store --label=SerpApi service serpapi
```

Reuse an existing item; to replace it, see [Replace a stored key](#replace-a-stored-key). Retrieve in the process that makes the request:

```bash
serpapi_load_key() {
  set +x
  SERPAPI_KEY="$(secret-tool lookup service serpapi)" || { unset SERPAPI_KEY; return 1; }
  test -n "$SERPAPI_KEY" || { unset SERPAPI_KEY; printf 'Stored key is empty.\n' >&2; return 1; }
  export SERPAPI_KEY
}
serpapi_load_key
```

See the [secret-tool manual](https://manpages.debian.org/bookworm/libsecret-tools/secret-tool.1.en.html). Headless hosts may have no unlocked collection. Use an injected secret or the private-file fallback rather than installing a desktop keyring for a cURL-only workflow.

## Windows encrypted storage

On native Windows, `ConvertFrom-SecureString` uses DPAPI when no encryption key is supplied. Keep the encrypted file in the current user's local application data. Do not assume the same protection on other platforms.

Use [save-key.ps1](../scripts/save-key.ps1) for a masked Windows password dialog when an agent's terminal cannot accept user input. Resolve the helper's absolute path inside the installed skill, then launch it directly on the user's Windows desktop:

```powershell
powershell.exe -NoProfile -STA -File 'C:\absolute\path\to\serpapi-setup\scripts\save-key.ps1'
```

This invokes the script in a single-threaded apartment for the dialog. Do not launch bare `powershell.exe` or send a later command to an unrelated new window. Tell the user to paste the key into **SerpApi API key** and select **Save**. Wait for the helper's result; a spawned process or visible window does not prove storage. Cancellation leaves setup pending. If execution policy blocks the script, use a supported client credential UI or ask the user to run an approved copy; do not add an execution-policy bypass.

When Python or another intermediate process launches `powershell.exe` from a PowerShell 7 environment, remove `PSModulePath` from the child environment only. Otherwise Windows PowerShell 5.1 can try to load incompatible PowerShell 7 modules and fail at `ConvertTo-SecureString`. See [Microsoft's module-path guidance](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_psmodulepath#starting-windows-powershell-from-powershell-7). A direct PowerShell 7 launch handles this itself.

The helper writes DPAPI ciphertext to `%LOCALAPPDATA%\SerpApi\api-key.dpapi` and refuses blank input, keys containing whitespace, existing files, and symbolic links or junctions in the path. It accepts no plaintext key argument. For a real user-operated console, append `-Terminal` to use `Read-Host -AsSecureString`. Windows PowerShell 5.1 and Windows `pwsh -STA` can run it. Remote, service, and headless sessions may have no interactive desktop; use their secret input mechanism instead.

The helper stores the key without changing the parent agent's environment. Load it in the PowerShell process that will issue the request. Trim the serialized text so files created with a trailing newline remain readable:

```powershell
$ErrorActionPreference = 'Stop'
$env:SERPAPI_KEY = $null
$serpapiSecret = $null
$serpapiKeyFile = Join-Path $env:LOCALAPPDATA 'SerpApi/api-key.dpapi'
try {
  $serpapiSecret = (Get-Content -LiteralPath $serpapiKeyFile -Raw).Trim() | ConvertTo-SecureString
  $env:SERPAPI_KEY = [System.Net.NetworkCredential]::new('', $serpapiSecret).Password
  if ([string]::IsNullOrWhiteSpace($env:SERPAPI_KEY) -or $env:SERPAPI_KEY -match '\s') { throw 'Stored key is empty or invalid.' }
}
catch {
  $env:SERPAPI_KEY = $null
  throw 'Could not load the stored SerpApi key for this Windows user and machine; resume serpapi-setup.'
}
finally {
  if ($null -ne $serpapiSecret) { $serpapiSecret.Dispose() }
}
```

The file belongs to that Windows user and machine. Supply credentials separately inside WSL, containers, and remote hosts. Do not log the decrypted environment or run secret-loading commands under a debugger that prints values.

## Private file on macOS, Linux, or WSL

If an OS secret store is unavailable or the user prefers a file, use `${XDG_CONFIG_HOME:-$HOME/.config}/serpapi/api_key`. This is **permission-protected plaintext, not encrypted storage**. Use an OS store or managed secret if encryption is required. Ensure the chosen config directory is outside the repository and is not a shared or synced location.

Run [save-key.sh](../scripts/save-key.sh) with Bash, resolving its path relative to this installed skill. It prompts with hidden terminal input; pass `--from-env` to store an existing `SERPAPI_KEY` instead. It creates a `700` directory and `600` file, and refuses overwrites and symlinks at the store location. It resolves existing ancestors to reject Git worktrees, dot components, and a config parent writable by other users. Synced directories cannot be detected reliably; choose a local, unshared location. The helper stores the key; setup must still verify it with the API.

```bash
bash /absolute/path/to/serpapi-setup/scripts/save-key.sh
```

Later commands can use cURL's `api_key@filename` form without loading the value into command arguments. For CLI or a client that inherits environment variables:

```bash
serpapi_load_key() {
  set +x
  SERPAPI_KEY="$(cat "${XDG_CONFIG_HOME:-$HOME/.config}/serpapi/api_key")" || { unset SERPAPI_KEY; return 1; }
  test -n "$SERPAPI_KEY" || { unset SERPAPI_KEY; printf 'Stored key is empty.\n' >&2; return 1; }
  export SERPAPI_KEY
}
serpapi_load_key
```

Check ownership and permissions before reuse; require directory mode `700` and key-file mode `600`, and reject symlinks. Read with `cat` only inside the assignment above. To replace it, see [Replace a stored key](#replace-a-stored-key).

## Existing CLI login

`serpapi login` stores `config.toml` under the OS config directory's `serpapi` subdirectory:

| OS | Location |
|---|---|
| macOS | `~/Library/Application Support/serpapi/config.toml` |
| Linux | `${XDG_CONFIG_HOME:-$HOME/.config}/serpapi/config.toml` |
| Windows | `%APPDATA%\serpapi\config.toml` |

Use the path reported by the installed CLI if its version differs. The file contains plaintext. The Unix implementation creates the directory with mode `700` and files with `600`; verify existing permissions. On Windows, verify the file's user ACL rather than assuming Unix mode bits provide protection. For encrypted storage, load an OS-stored key into `SERPAPI_KEY` instead of saving a second copy with `login`.

The CLI reads its own config. Do not `source` a TOML file or print it to recover a key. If an authorized route switch requires reusing that file, parse it locally with an available TOML parser and pass the key directly into the requesting process without displaying it.

## Replace a stored key

Replace a key only after the user confirms. Collect the new key through the same hidden prompt or secret field, then verify it through the selected route. For CLI login, check both environment overrides by presence only. After replacement, verify that the requesting process uses the new credential, not an earlier override.

| Store | Replacement |
|---|---|
| macOS Keychain | Have the user run `security add-generic-password -U -a "$USER" -s serpapi -w`; `-U` updates the existing item, and `-w` stays last so it prompts. |
| Linux Secret Service | Rerun the `secret-tool store` command above; an item with the same attributes is replaced. |
| Private file or DPAPI file | Recheck ownership and link protections; proceed only for a regular credential file. Move it to a fresh name in the same private directory, then rerun the helper in prompt mode. Use a move that fails if the destination exists, both for backup and restore. If saving fails, restore without overwriting. If verification fails or restore is blocked, keep the backup. Delete it only after the replacement verifies. |
| CLI login | Rerun `serpapi login`; answer `y` only if it asks to replace a still-valid key, then enter the new key at the hidden prompt. |
| Client secret field | Update the same field. |

## CI and remote agents

Use the host's secret manager to inject `SERPAPI_KEY` into the job or agent process. Record only the secret's name and scope. Do not copy local key files into a repository, image, or artifact. Confirm that the actual job or MCP client receives the variable before testing access.
