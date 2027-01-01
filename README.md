# desk365-mcp

An [MCP](https://modelcontextprotocol.io) server for [Desk365](https://www.desk365.io), the help desk software. It lets any MCP client that supports streamable HTTP, such as Claude, Claude Code or Open WebUI (including with local models through Ollama), work with your Desk365 tickets, contacts, knowledge base and asset locations through the [Desk365 API (v3)](https://help.desk365.io/en/articles/desk365-api/).

It works with any Desk365 account. Everything specific to your account goes in an env file, so you don't need to change any code.

## Tools

| Tool | What it does |
| --- | --- |
| `ping` | Checks that the Desk365 API is up and reachable. It doesn't check your API key. |
| `list_tickets` | Lists tickets. It supports paging (30, 50 or 100 per page), sorting by created or updated time, `updated_since`, and filters on status, priority, type, group, assignee, category, subcategory, source, contact, company and custom dropdown fields. |
| `search_tickets` | Full-text search for tickets, sorted by relevance. It can search subjects and ticket numbers, descriptions, replies and notes, attachment names, custom fields, and contact and company names, and can include archived tickets. |
| `advanced_search_tickets` | Searches specific fields (subject, ticket number, or text custom fields) and returns tickets where every field matches. |
| `get_ticket_details` | Gets the full details of one ticket by ticket number, including its description and custom fields. |
| `get_ticket_conversations` | Gets a ticket's conversation history: contact and agent replies, public and private notes, and forwarded messages. Each type can be left out, and messages can be sorted oldest or newest first. |
| `create_ticket` | Creates a ticket for a contact's email address. It can set the description, status, priority, type, assignee, group, category, subcategory, form, custom fields, watchers and shared contacts. |
| `update_ticket` | Changes an existing ticket's contact, subject, description, SLA, status, priority, type, assignee, group, category, subcategory or custom fields, and adds or removes watchers and shared contacts. Fields that aren't set keep their current values. |
| `add_ticket_reply` | Sends a reply on a ticket, which is emailed to the contact. It supports CC/BCC, choosing the sending agent and from-address, notifying earlier CCs, and quoting earlier messages. |
| `add_ticket_note` | Adds a note to a ticket. Notes are private (agents only) by default; a public note is also sent to the contact. It can notify other agents and choose the agent the note is from. |
| `list_contacts` | Lists contacts 30 at a time, optionally only those in one company, sorted by name, title, company or email. |
| `get_contact_details` | Gets a contact's details by their primary or secondary email address. |
| `list_kb_articles` | Lists the titles of all live knowledge base articles. |
| `get_kb_article` | Gets a live knowledge base article's full content and links by its title. |
| `list_locations` | Lists all asset management locations (offices, sites, rooms) with their parent location, contact and address. |
| `get_location_details` | Gets one location's parent location, contact and address by its name. |
| `create_location` | Creates a location, optionally under a parent location, with a contact and address. |
| `update_location` | Renames a location or changes its contact or address. Fields that aren't set keep their current values. |

Each tool's docstring in `desk365_mcp/server.py` explains to the LLM when and how to use it.

## Requirements

- A Desk365 plan that includes API access (Standard, Plus or Premium).
- Your Desk365 API key, found under **Settings > Integrations > API** in Desk365. If you can't see it, ask your Desk365 administrator.
- Python 3.12+ and [uv](https://docs.astral.sh/uv/).

## Setup

```sh
git clone https://github.com/zachro/desk365-mcp.git
cd desk365-mcp
uv sync
cp .env.example .env
```

Then fill in `.env`:

| Variable | Description |
| --- | --- |
| `API_KEY` | Your Desk365 API key. |
| `SUBDOMAIN` | Your Desk365 subdomain: `yourcompany` in `https://yourcompany.desk365.io`. Each API key works only with its own subdomain. |

Both are required. You can also set these optional variables:

| Variable | Description |
| --- | --- |
| `DEFAULT_AGENT_EMAIL` | Email address of the agent that replies and notes are sent as when the LLM doesn't name one. If unset, they come from the owner of the API key. |
| `MCP_AUTH_TOKEN` | Shared token that MCP clients must send, at least 32 characters. Generate one with `openssl rand -hex 32`. Required unless the server only listens on localhost. |
| `MCP_HOST` | Address to listen on. Defaults to `127.0.0.1` (this machine only). Use `0.0.0.0` to accept connections from other machines. |
| `MCP_PORT` | Port to listen on. Defaults to `8000`. |
| `MCP_READ_ONLY` | Set to `true` to serve only the tools that can't change anything in Desk365. |
| `MCP_ENABLED_TOOLS` | Comma-separated names of the only tools to serve, e.g. `search_tickets,get_ticket_details`. Defaults to all of them. |

You can also set any of these as ordinary environment variables instead of using a file. Env files are ignored by git, so your key won't be committed.

## Running

```sh
uv run desk365-mcp
```

The server listens at `http://localhost:8000/` by default, using the streamable HTTP transport.

### Running remotely

Set `MCP_HOST=0.0.0.0` and `MCP_AUTH_TOKEN`; the server won't start without the token. Put it behind a reverse proxy or hosting platform that provides HTTPS, because the server itself only speaks HTTP and the token would otherwise travel unencrypted.

Everyone with the token has the same access, and Desk365 sees every action as coming from your API key. To change who has access, change the token and restart the server.

If a proxy or tunnel on the same machine exposes the server, set `MCP_AUTH_TOKEN` even though the server itself only listens on localhost.

### Deploying to your own server with Docker

`compose.yaml` runs the server behind [Caddy](https://caddyserver.com), which gets and renews an HTTPS certificate automatically. You need:

- Docker with the Compose plugin on the server.
- A hostname, such as `desk365.example.com`, whose DNS record points to the server.
- Ports 80 and 443 reachable from the internet and not used by anything else on the server.

On the server:

```sh
git clone https://github.com/zachro/desk365-mcp.git
cd desk365-mcp
cp .env.example .env
chmod 600 .env
```

Fill in `API_KEY`, `SUBDOMAIN`, `MCP_AUTH_TOKEN` and `DOMAIN` in `.env`. Consider `MCP_READ_ONLY=true` to begin with. Leave `MCP_HOST` and `MCP_PORT` empty, since Compose sets them. Then start it:

```sh
docker compose up -d --build
```

Check that it's reachable and asks for the token. This should print `401`:

```sh
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://desk365.example.com/
```

Use `docker compose logs -f` to see the logs. After changing `.env`, run `docker compose up -d` again. To update, run `git pull` and then `docker compose up -d --build`.

**If the server already has a reverse proxy**, skip Caddy. Add `ports: ["127.0.0.1:8000:8000"]` to the `desk365-mcp` service, remove the `caddy` service, and point your proxy at `http://127.0.0.1:8000`. Turn off response buffering for it, because MCP streams responses.

### Limiting tools

`MCP_READ_ONLY` and `MCP_ENABLED_TOOLS` are enforced by the server, so the model can't call a hidden tool. They're worth using with smaller local models, which can struggle to choose among many tools and may be less reliable about asking before they send a reply. If you set both, only enabled tools that are also read-only are served.

### Stages

To keep settings for more than one Desk365 account or environment, create one env file per stage and pass `--stage`:

```sh
uv run desk365-mcp --stage dev    # loads dev.env
uv run desk365-mcp --stage beta   # loads beta.env
uv run desk365-mcp                # loads .env
```

The server won't start if the named stage file doesn't exist.

## Connecting an MCP client

Replace the URL and `YOUR_TOKEN` with your own. Leave out the token if you haven't set `MCP_AUTH_TOKEN`.

**Claude Code**

```sh
claude mcp add --transport http desk365 https://desk365.example.com/ --header "Authorization: Bearer YOUR_TOKEN"
```

**Claude (web, desktop and mobile)**

Add a custom connector with the server's URL. Under **Request headers**, add `Authorization` with the value `Bearer YOUR_TOKEN`. Claude connects from Anthropic's servers, so the URL must be public and use HTTPS; `localhost` won't work. See [Claude's connector docs](https://claude.com/docs/connectors/custom/add-unlisted).

**Open WebUI (including Ollama models)**

In the admin settings, add a tool server with the type **MCP (Streamable HTTP)**, the server's URL, **Bearer** auth and your token as the key. See [Open WebUI's MCP docs](https://docs.openwebui.com/features/extensibility/mcp). Ollama doesn't connect to MCP servers itself; Open WebUI does that and passes the tools to the model, so choose a model that supports tool calling.

If Open WebUI runs in Docker and this server runs on the host, `localhost` means the container. With Docker Desktop, use `http://host.docker.internal:8000/` and set `MCP_AUTH_TOKEN`, since without a token the server only accepts requests addressed to localhost.

**Other clients**

Any client that supports streamable HTTP and can send an `Authorization: Bearer` header should work. Clients that only support OAuth, such as ChatGPT, can't use the token.

## Rate limits

Desk365 limits API calls by plan: 100 calls per hour on Standard, and 50 calls per minute on Plus and Premium. Every tool call makes one API request, and Desk365 counts each search request as 5 calls. The `list_tickets` docstring tells the LLM to use filters instead of paging through every ticket.

## Development

Run the tests:

```sh
uv run pytest
```

The tests mock the Desk365 API, so they need no API key or network access.

Project layout:

- `desk365_mcp/main.py`: command-line entry point (`desk365-mcp`) and `--stage` handling.
- `desk365_mcp/config.py`: loads and checks the settings.
- `desk365_mcp/auth.py`: checks the shared token.
- `desk365_mcp/server.py`: MCP tool definitions, their LLM-facing docstrings, and logging.
- `desk365_mcp/api.py`: Desk365 API calls and business logic.

To add a tool, put the API call in `api.py` and the tool in `server.py`, marked `READ`, `CREATE` or `UPDATE`. Write the tool's docstring for the LLM that will read it. FastMCP sends the text before `Args:` as the tool description and turns each `Args:` entry into that parameter's description. It drops any other section, such as `Returns:`. Desk365's published API schema doesn't always match real responses (for example, it lists `assign_to` where the API returns `assigned_to`), so check field names against a real response.

## License

[MIT](LICENSE)
