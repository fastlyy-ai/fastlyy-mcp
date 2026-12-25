# Fastlyy MCP Server & Bridge

Connect any MCP-compatible AI assistant (Claude Desktop, Cursor, Windsurf, Antigravity, ChatGPT, or custom HTTP MCP clients) to your Fastlyy profile, live job feed, AI answer engine, and application tracker.

- **Remote MCP Endpoint (Unified — OAuth, API Key, or Anonymous Read-Only):** `https://api.fastlyy.com/api/v1/mcp`
- **Transport:** Streamable HTTP (JSON-RPC 2.0) — or stdio via the zero-dependency bridge [`fastlyy_mcp_bridge.py`](./fastlyy_mcp_bridge.py)
- **Authentication:** Mixed mode — optional anonymous read-only access for public job search, or `OAuth 2.1` (PKCE S256 + DCR) / `Authorization: Bearer fstl_...` (`X-MCP-API-Key: fstl_...`) for full account access

---

## Try Without an API Key (Anonymous Mixed Mode)

If you want to explore Fastlyy jobs before signing up or creating an API key, connect directly to `https://api.fastlyy.com/api/v1/mcp` with no auth header using [`configs/public_http_mcp_config.json`](./configs/public_http_mcp_config.json). Clients like ChatGPT can select **OAuth or no authentication** to use both anonymous search and signed-in tools on one endpoint.

### 3-Tier Access Model

| Tier | Endpoint & Auth | Jobs & Feed Access | AI Answers & Tools |
| --- | --- | --- | --- |
| **Anonymous (No Login)** | `/api/v1/mcp` (no auth header, read-only) | Jobs **>3 days old** (`public_feed_delay_days: 3`, max 25 results per search) | 3 read-only tools: `search_jobs`, `get_job_details`, `get_fastlyy_info` (with current plans and pricing). |
| **Free Account** | `/api/v1/mcp` (API key or OAuth 2.1) | Jobs **>3 days old** (sees `fresh_jobs_locked_count` without leaking fresh JDs/URLs) | Profile sync, Chrome extension autofill, application tracking, saved jobs, dream companies, deterministic resume matching, **unlimited saved Q&A cache**, and **50 AI answers/day** (shared with the Chrome extension). |
| **3-Day Free Trial & Fastlyy Pro** | `/api/v1/mcp` (API key or OAuth 2.1) | **Full real-time personalized Job Feed**, brand-new postings (**<3 days old**), and `posted_within_hours` freshness filter | Everything in Free plus **unlimited daily AI answers** (rate-limited at 20 req/min for stability). |

Pairing MCP with the **Fastlyy Chrome extension** is strongly recommended: without it, AI browser agents fill fields one-by-one (much slower and far higher token cost); with it, autofill and resume upload run locally in ~1 second.

```json
{
  "mcpServers": {
    "fastlyy": {
      "transport": "http",
      "url": "https://api.fastlyy.com/api/v1/mcp"
    }
  }
}
```

When called without authentication, `/api/v1/mcp` exposes **only 3 non-personal, non-LLM tools**:
- `search_jobs` — search Fastlyy's public job catalog (capped at 25 results per request; jobs >3 days old)
- `get_job_details` — fetch public job descriptions and direct application URLs
- `get_fastlyy_info` — overview of Fastlyy plans, the Chrome extension, how to connect MCP, and current pricing

All account, profile, tracking, resume-matching, saved-job, dream-company, usage, and AI-answer tools require OAuth 2.1 or an API key on `/api/v1/mcp` (unauthenticated calls receive a JSON-RPC `auth_required` error) to protect your personal profile, resume, application history, and AI usage quota.

---

## 1. Sign In & Connect (API Key or OAuth 2.1)

1. Sign in to [Fastlyy](https://fastlyy.com) — **Free accounts can connect right away** via API key or OAuth 2.1. Upgrade to the **3-day Free Trial** or **Fastlyy Pro** anytime for the real-time personalized Job Feed, brand-new postings (<3 days old), and unlimited AI answers.
2. Open **MCP Connect** in your Fastlyy dashboard (or call `POST /api/v1/mcp/keys` with your session token).
3. Either connect through your client's **OAuth 2.1** flow, or enter a label (e.g. `Claude Desktop` or `Cursor`) and generate an API key.
4. **Copy the `fstl_...` key immediately.** It is stored hashed (SHA-256) on the server and is only shown once.
5. You can revoke any key anytime from the dashboard (or `DELETE /api/v1/mcp/keys/{key_id}`).

---

## 2. Available MCP Tools

Authenticated endpoint (`/api/v1/mcp`) tools:

| Tool | Tier | Description |
| --- | --- | --- |
| `get_candidate_profile` | Free+ | Fetch your Fastlyy profile, skills, work authorization, sponsorship needs, experience, education, and saved Q&A. |
| `get_extension_context` | Free+ | Retrieve your sanitized Fastlyy Chrome extension profile/sync JSON (secrets and `base64Data` PDF blobs stripped), readiness status, missing fields, saved Q&A, and setup checklist. |
| `update_extension_profile` | Free+ | Save or merge candidate profile details directly into your Fastlyy database. Returns an `extension_sync_hint` reminding you to open the Fastlyy Chrome extension once (signed in) to pull updates. |
| `get_job_feed` | Trial / Pro | Pull your personalized Fastlyy Job Feed (same matched roles shown on `/dashboard`) with match scores, posted date, dream-company flag, saved/applied status, and apply URL. Free users receive an upgrade nudge with locked fresh-job hints. |
| `search_jobs` | Public / Free+ | Search active jobs by keyword query, location, remote preference, `min_yoe`, `max_yoe`, `offset` pagination, and `limit` (Public max 25, >3 days old; Free >3 days old with `fresh_jobs_locked_count`; Trial/Pro adds real-time results and `posted_within_hours` freshness filtering). |
| `get_job_details` | Public / Free+ | Retrieve full job description, company, role details, work arrangement, and direct application URL. |
| `save_job` | Free+ | Bookmark/save a job to your Fastlyy account. |
| `unsave_job` | Free+ | Remove a job from your saved list. |
| `match_resume_to_job` | Free+ | Deterministically compare your Fastlyy skills/resume keywords against a `job_id` or raw `job_description` (zero LLM fabrication). Returns `match_score`, `matched_keywords`, and `missing_keywords`. |
| `get_daily_usage` | Free+ | Check your current `plan_tier`, `used_today`, `daily_limit`, `remaining_today`, `saved_qa_cache` (`"unlimited"`), and `upgrade_url`. |
| `answer_application_question` | Free+ | Generate an authentic, grounded answer using Fastlyy's AI answer logic, saved Q&A cache (unlimited, $0), and guardrails. Free: 50/day shared with extension. Trial/Pro: unlimited daily. |
| `prepare_application_packet` | Free+ | Fetch job details, tailored answers for optional form questions, and active resume metadata/URL in a single call. |
| `track_application` | Free+ | Create or update an application's status and notes in your Fastlyy tracker. |
| `list_applications` | Free+ | List your tracked job applications and current statuses to avoid duplicates. |
| `get_resume_summary` | Free+ | Fetch your active resume metadata, download URL, and parsed text snippet. |
| `get_fastlyy_info` | Public / Free+ | Overview of Fastlyy plans, Chrome extension setup, and current pricing. |

Need to install, sync, or verify the Chrome extension (or run without it)? See [`EXTENSION_SETUP.md`](./EXTENSION_SETUP.md). Want the full factual breakdown of supported ATS platforms, free vs. paid AI quotas, Q&A caching, permissions, and MCP synergy? See [`EXTENSION_GUIDE.md`](./EXTENSION_GUIDE.md).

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
