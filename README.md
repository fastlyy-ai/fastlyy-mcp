# Fastlyy MCP Server & Bridge

Connect any MCP-compatible AI assistant (Claude Desktop, Cursor, Windsurf, Antigravity, ChatGPT, or custom HTTP MCP clients) to your Fastlyy profile, live job feed, AI answer engine, and application tracker.

- **Remote MCP Endpoint (Authenticated):** `https://api.fastlyy.com/api/v1/mcp`
- **Public MCP Endpoint (Read-Only, No Key Needed):** `https://api.fastlyy.com/api/v1/mcp/public`
- **Transport:** Streamable HTTP (JSON-RPC 2.0) — or stdio via the zero-dependency bridge [`fastlyy_mcp_bridge.py`](./fastlyy_mcp_bridge.py)
- **Authentication:** `Authorization: Bearer fstl_...` (or `X-MCP-API-Key: fstl_...`) — required on `/api/v1/mcp`, not needed on `/api/v1/mcp/public`

---

## Try Without an API Key (Public MCP)

If you want to explore Fastlyy jobs before signing up or creating an API key, connect directly to the **read-only, rate-limited public MCP endpoint** using [`configs/public_http_mcp_config.json`](./configs/public_http_mcp_config.json). Note: **Public MCP only returns jobs posted more than 3 days ago** (`public_feed_delay_days: 3`). Paid subscribers using the authenticated `/api/v1/mcp` endpoint get **real-time access with no delay** to both their personalized `get_job_feed` AND global `search_jobs` / `get_job_details` (including brand-new roles outside their feed).

```json
{
  "mcpServers": {
    "fastlyy-public": {
      "transport": "http",
      "url": "https://api.fastlyy.com/api/v1/mcp/public"
    }
  }
}
```

The public endpoint exposes **only 3 non-personal, non-LLM tools**:
- `search_jobs` — search Fastlyy's public job catalog (capped at 25 results per request)
- `get_job_details` — fetch public job descriptions and direct application URLs
- `get_fastlyy_info` — overview of Fastlyy plans, the Chrome extension, and how to connect the full MCP server

All **8 private tools** (`get_candidate_profile`, `get_extension_context`, `get_job_feed`, `answer_application_question`, `prepare_application_packet`, `track_application`, `list_applications`, and `get_resume_summary`) always require authentication on `/api/v1/mcp` (and are rejected on `/api/v1/mcp/public`) to protect your personal profile, resume, application history, and AI usage quota.

---

## 1. Subscribe & Create an API Key

1. Sign in to [Fastlyy](https://fastlyy.com) and make sure you have an **active paid plan** (pass or subscription).
   - Unsubscribed accounts can still inspect server metadata (`GET /api/v1/mcp`), `initialize`, `ping`, and `tools/list`, but creating an API key and executing `tools/call` require an active paid plan.
2. Open **MCP Connect** in your Fastlyy dashboard (or call `POST /api/v1/mcp/keys` with your session token).
3. Enter a label (e.g. `Claude Desktop` or `Cursor`) and generate a key.
4. **Copy the `fstl_...` key immediately.** It is stored hashed (SHA-256) on the server and is only shown once.
5. You can revoke any key anytime from the dashboard (or `DELETE /api/v1/mcp/keys/{key_id}`).

---

## 2. Available MCP Tools (10 Tools)

| Tool | Description |
| --- | --- |
| `get_candidate_profile` | Fetch your Fastlyy profile, skills, work authorization, sponsorship needs, experience, education, and saved Q&A. |
| `get_extension_context` | Retrieve your sanitized Fastlyy Chrome extension profile/sync JSON (secrets and `base64Data` PDF blobs stripped), readiness status, missing fields, saved Q&A, and setup checklist. |
| `get_job_feed` | Pull your personalized Fastlyy Job Feed (same matched roles shown on `/dashboard`) with match scores, posted date, dream-company flag, saved/applied status, and apply URL. |
| `search_jobs` | Search active jobs in Fastlyy's catalog by keyword query, location, remote preference, and result limit. |
| `get_job_details` | Retrieve full job description, company, role details, work arrangement, and direct application URL. |
| `answer_application_question` | Generate an authentic, grounded answer to an application question using Fastlyy's AI answer logic, saved Q&A cache, and guardrails. |
| `prepare_application_packet` | Fetch job details, tailored answers for optional form questions, and active resume metadata/URL in a single call. |
| `track_application` | Create or update an application's status and notes in your Fastlyy tracker. |
| `list_applications` | List your tracked job applications and current statuses to avoid duplicates. |
| `get_resume_summary` | Fetch your active resume metadata, download URL, and parsed text snippet. |

Need to install, sync, or verify the Chrome extension (or run without it)? See [`EXTENSION_SETUP.md`](./EXTENSION_SETUP.md).

---

## 3. Connect Your AI Client

### Option A: Zero-Dependency Stdio Bridge (Works Everywhere)

[`fastlyy_mcp_bridge.py`](./fastlyy_mcp_bridge.py) uses **only the Python standard library** (`json`, `os`, `sys`, `urllib.request`, `urllib.error`). No `pip install` or virtual environment required.

Environment variables:
- `FASTLYY_API_KEY` **(required)**: Your `fstl_...` API key
- `FASTLYY_MCP_URL` *(optional)*: Defaults to `https://api.fastlyy.com/api/v1/mcp`
- `FASTLYY_MCP_TIMEOUT` *(optional)*: Request timeout in seconds (default: `60`)

Replace `/ABS/PATH/TO/fastlyy/mcp-server/fastlyy_mcp_bridge.py` with the absolute path on your machine.

### Claude Desktop

Edit:
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

Use [`configs/claude_desktop_config.json`](./configs/claude_desktop_config.json):

```json
{
  "mcpServers": {
    "fastlyy": {
      "command": "python3",
      "args": ["/ABS/PATH/TO/fastlyy/mcp-server/fastlyy_mcp_bridge.py"],
      "env": {
        "FASTLYY_API_KEY": "fstl_YOUR_FASTLYY_API_KEY",
        "FASTLYY_MCP_URL": "https://api.fastlyy.com/api/v1/mcp"
      }
    }
  }
}
```

Restart Claude Desktop after saving.

### Cursor

Save to `.cursor/mcp.json` in your project or `~/.cursor/mcp.json` globally using [`configs/mcp.json`](./configs/mcp.json):

```json
{
  "mcpServers": {
    "fastlyy": {
      "command": "python3",
      "args": ["/ABS/PATH/TO/fastlyy/mcp-server/fastlyy_mcp_bridge.py"],
      "env": {
        "FASTLYY_API_KEY": "fstl_YOUR_FASTLYY_API_KEY",
        "FASTLYY_MCP_URL": "https://api.fastlyy.com/api/v1/mcp"
      }
    }
  }
}
```

### Windsurf

Open Windsurf MCP settings (`~/.codeium/windsurf/mcp_config.json`) and add the same `fastlyy` server block:

```json
{
  "mcpServers": {
    "fastlyy": {
      "command": "python3",
      "args": ["/ABS/PATH/TO/fastlyy/mcp-server/fastlyy_mcp_bridge.py"],
      "env": {
        "FASTLYY_API_KEY": "fstl_YOUR_FASTLYY_API_KEY",
        "FASTLYY_MCP_URL": "https://api.fastlyy.com/api/v1/mcp"
      }
    }
  }
}
```

*(If your Windsurf version supports remote HTTP MCP directly, you can also use the HTTP config below.)*

### Antigravity

Antigravity uses `"serverUrl"` (instead of `"url"`) for remote HTTP MCP servers. Use [`configs/antigravity_mcp_config.json`](./configs/antigravity_mcp_config.json):

```json
{
  "mcpServers": {
    "fastlyy": {
      "serverUrl": "https://api.fastlyy.com/api/v1/mcp",
      "headers": {
        "Authorization": "Bearer fstl_YOUR_FASTLYY_API_KEY"
      }
    }
  }
}
```

Alternatively, you can run the stdio bridge:

```json
{
  "mcpServers": {
    "fastlyy": {
      "command": "python3",
      "args": ["/ABS/PATH/TO/fastlyy/mcp-server/fastlyy_mcp_bridge.py"],
      "env": {
        "FASTLYY_API_KEY": "fstl_YOUR_FASTLYY_API_KEY",
        "FASTLYY_MCP_URL": "https://api.fastlyy.com/api/v1/mcp"
      }
    }
  }
}
```

### ChatGPT & Generic Remote HTTP MCP Clients

For clients that support Streamable HTTP MCP servers directly, use [`configs/http_mcp_config.json`](./configs/http_mcp_config.json):

```json
{
  "mcpServers": {
    "fastlyy": {
      "transport": "http",
      "url": "https://api.fastlyy.com/api/v1/mcp",
      "headers": {
        "Authorization": "Bearer fstl_YOUR_FASTLYY_API_KEY"
      }
    }
  }
}
```

In ChatGPT / OpenAI MCP connectors, enter:
- **Server URL:** `https://api.fastlyy.com/api/v1/mcp`
- **Authentication:** Bearer token (`fstl_YOUR_FASTLYY_API_KEY`) or custom header `X-MCP-API-Key: fstl_YOUR_FASTLYY_API_KEY`

---

## 4. End-to-End Safe Auto-Apply Workflow Prompt

Copy and paste this prompt into your AI assistant when asking it to help find, autofill, verify, and apply to jobs using Fastlyy MCP (and optionally the Fastlyy Chrome extension):

```text
You are helping me discover, autofill, verify, and apply to software/tech roles using my Fastlyy MCP tools.

Follow this end-to-end workflow strictly:
1. Call `get_extension_context` and `list_applications` first so we confirm profile/extension readiness and skip roles I already applied to.
2. Pull my personalized matches with `get_job_feed` (or discover roles with `search_jobs`). For each target role, call `get_job_details` to read the full job description and confirm fit (location, work auth, seniority). Skip clear mismatches.
3. Open the application tab(s) for each strong match and let the Fastlyy Chrome extension autofill the form. If the extension is not installed, fall back gracefully to filling the form directly using MCP `get_extension_context` + `prepare_application_packet` + `answer_application_question`. For any unfilled or custom screening questions, call `prepare_application_packet` or `answer_application_question`.
4. Wait for autofill to finish, then carefully verify every field before submitting:
   - Correct resume PDF is attached.
   - No empty required fields, validation errors, or placeholder/refusal text.
   - Work authorization, visa sponsorship, relocation, salary, and experience answers strictly match my real Fastlyy profile and resume. Never fabricate facts or metrics — if required info is missing, stop and ask me.
5. Respect CAPTCHAs, Cloudflare Turnstile, anti-bot gates, and login/2FA walls. Never attempt to bypass or solve them — stop on that tab, mark it blocked, and move to the next role.
6. If all checks pass, submit the application (or pause for my explicit human confirmation on ambiguous legal, background-check, disability/EEO, visa, or attestation/signature fields) and confirm a receipt/thank-you page appears.
7. Call `track_application` after each role to record company, role, apply_url, status (`applied` / `needs_review` / `blocked` / `skipped`), and brief notes in Fastlyy, then give me a summary table.
```

---

## 5. Quick Smoke Test (Optional)

You can test the bridge locally without any third-party packages:

```bash
chmod +x mcp-server/fastlyy_mcp_bridge.py

FASTLYY_API_KEY="fstl_YOUR_FASTLYY_API_KEY" \
  python3 mcp-server/fastlyy_mcp_bridge.py <<'EOF'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-03-26","capabilities":{},"clientInfo":{"name":"smoke-test","version":"1.0"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
EOF
```

Expected behavior:
- `initialize` and `tools/list` each return one single-line JSON-RPC 2.0 response on stdout.
- `notifications/initialized` produces **no** stdout output (no blank lines or errors).
- Diagnostics go strictly to stderr.
