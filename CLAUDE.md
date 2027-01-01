# CLAUDE.md

An MCP server for the [Desk365](https://www.desk365.io) helpdesk API (v3), written in Python with FastMCP. It is meant to run as a remote HTTP server, with the Desk365 API key set as an environment variable on the server. MCP clients never supply or see the key. It must stay client-agnostic: Claude, Claude Code and Open WebUI (often with local Ollama models) are the priority clients; ChatGPT is low priority.

See `README.md` for the tool list and user-facing setup.

If `DECISIONS.md` exists, read it for past project decisions and why they were made. When the user makes a new one, add it there with the date and reason. It is kept local and ignored by git, so never commit it.

## Commands

```sh
uv sync                          # install dependencies
uv run pytest                    # run all tests (Desk365 is mocked; no key or network needed)
uv run pytest tests/test_api.py  # run one file
uv run desk365-mcp               # serve at http://localhost:8000/, loading .env if present
uv run desk365-mcp --stage dev   # load dev.env instead
```

## Configuration

`API_KEY` and `SUBDOMAIN` are required; `DEFAULT_AGENT_EMAIL` and the `MCP_*` server settings (see `README.md`) are optional. Each can be a real environment variable or come from an env file in the repo root. Real environment variables win over the file, so a deployed server needs no env file (don't pass `--stage` there: it requires one).

Never commit env files. Never log the API key, `MCP_AUTH_TOKEN`, contact emails or search text.

## Layout

- `desk365_mcp/main.py`: CLI entry point and `--stage`.
- `desk365_mcp/config.py`: loads and validates configuration.
- `desk365_mcp/auth.py`: shared bearer token check.
- `desk365_mcp/server.py`: tool definitions, LLM-facing docstrings, logging, tool selection, `run_server`.
- `desk365_mcp/api.py`: Desk365 HTTP calls, input validation, and mapping to Desk365's parameter names and codes.
- `Dockerfile`, `compose.yaml`, `Caddyfile`: deployment to a self-managed server, with Caddy providing HTTPS.
- `tests/`: one test file each for `api`, `config` and `server`.

## Adding or changing a tool

1. Put the HTTP call and validation in `api.py`, using `_get`, `_post` or `_put`. Functions take `env_config` first.
2. Add a thin `@mcp.tool(annotations=...)` wrapper, marked `READ`, `CREATE` or `UPDATE`, in `server.py` that logs and delegates to `api.py`.
3. Add tests to both `tests/test_api.py` and `tests/test_server.py`. Add write tools to `WRITE_TOOLS` in the latter.
4. Update the tools table in `README.md`.

Docstrings are the tool's interface for the LLM. FastMCP sends the text before `Args:` as the description and each `Args:` entry as that parameter's description. It drops other sections such as `Returns:`, so describe return values in the main text. For tools that write, say when to call them and what can't be undone.

## Desk365 API quirks

- Published schemas don't always match real responses, so check field names against a real response.
- Create and update take `assign_to` and `sub_category`; responses use `assigned_to` and `subcategory`.
- Boolean query parameters are sent as `'1'`/`'0'`.
- Omit unset fields from request bodies. Desk365 then applies defaults on create and keeps current values on update.
- Rate limits are as low as 100 calls per hour, and each search counts as 5 calls.
- Replies and public notes are emailed to the contact and can't be unsent. Don't call write tools against a real account without the user's approval.

## Security model

- Clients authenticate with one shared token, `MCP_AUTH_TOKEN`. The server refuses to listen beyond localhost without it. Keep that check.
- `MCP_READ_ONLY` and `MCP_ENABLED_TOOLS` are enforced in `select_tools`. Read-only mode serves only tools marked `READ`, so unmarked tools stay hidden.
- Without a token, Host and Origin checks stop websites from reaching a local server through the browser.
- The server speaks plain HTTP; HTTPS has to come from a proxy or hosting platform.

## Not done yet

- OAuth, which ChatGPT and per-person logins need. FastMCP's `MultiAuth` can accept it alongside the shared token.
- CI.
