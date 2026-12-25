#!/usr/bin/env python3
"""Zero-dependency stdio-to-HTTP bridge for the Fastlyy MCP server.

Reads newline-delimited JSON-RPC 2.0 messages from stdin, forwards them via
HTTP POST to FASTLYY_MCP_URL with Authorization: Bearer <FASTLYY_API_KEY>,
and writes JSON-RPC 2.0 responses back to stdout.

Environment variables:
  FASTLYY_API_KEY      (optional) Fastlyy MCP API key (starts with fstl_). If omitted, connects in public read-only mode.
  FASTLYY_MCP_URL      (optional) Default: https://api.fastlyy.com/api/v1/mcp
  FASTLYY_MCP_TIMEOUT  (optional) Request timeout in seconds (default: 60)

Uses only the Python standard library so it can run with `python3` directly.
"""

import json
import os
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_MCP_URL = "https://api.fastlyy.com/api/v1/mcp"
DEFAULT_TIMEOUT_SECONDS = 60.0
MAX_RESPONSE_BYTES = 10 * 1024 * 1024  # 10 MiB safety cap
LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
USER_AGENT = "fastlyy-mcp-bridge/1.0"


def log_stderr(message):
    sys.stderr.write("[fastlyy-mcp-bridge] " + str(message) + "\n")
    sys.stderr.flush()


def write_stdout_json(payload):
    sys.stdout.write(json.dumps(payload, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def make_error_response(req_id, code, message, data=None):
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": error,
    }


def is_notification_message(payload):
    if isinstance(payload, dict):
        return "id" not in payload
    if isinstance(payload, list):
        if not payload:
            return True
        return all(isinstance(item, dict) and "id" not in item for item in payload)
    return False


def get_request_id(payload):
    if isinstance(payload, dict):
        return payload.get("id")
    return None


def parse_bool_env(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes")


def validate_mcp_url(mcp_url, allow_insecure_http=False):
    """Ensure FASTLYY_MCP_URL uses HTTPS except for loopback hosts or explicit opt-in."""
    parsed = urllib.parse.urlparse(mcp_url)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()

    if scheme not in ("https", "http") or not host:
        return False, f"Invalid FASTLYY_MCP_URL: {mcp_url!r} (expected https:// URL)."

    if scheme == "http" and host not in LOOPBACK_HOSTS and not allow_insecure_http:
        return (
            False,
            "Refusing to send FASTLYY_API_KEY over insecure HTTP to non-loopback host "
            f"{host!r}. Use https:// (or set FASTLYY_MCP_ALLOW_INSECURE_HTTP=1 to override).",
        )

    return True, None


def parse_timeout(raw_value):
    if not raw_value:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        timeout = float(raw_value)
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        return timeout
    except ValueError:
        log_stderr(
            f"Invalid FASTLYY_MCP_TIMEOUT={raw_value!r}; "
            f"falling back to {DEFAULT_TIMEOUT_SECONDS}s."
        )
        return DEFAULT_TIMEOUT_SECONDS


def parse_sse_events(body_text):
    """Extract JSON payloads from a text/event-stream response body."""
    events = []
    data_lines = []

    for line in body_text.splitlines():
        if line == "":
            if data_lines:
                raw_data = "\n".join(data_lines).strip()
                data_lines = []
                if raw_data:
                    events.append(json.loads(raw_data))
            continue
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip())

    if data_lines:
        raw_data = "\n".join(data_lines).strip()
        if raw_data:
            events.append(json.loads(raw_data))

    return events


def extract_error_detail(raw_body):
    if not raw_body:
        return ""
    try:
        parsed = json.loads(raw_body)
        if isinstance(parsed, dict):
            if "detail" in parsed:
                return str(parsed["detail"])
            if "message" in parsed:
                return str(parsed["message"])
            if isinstance(parsed.get("error"), dict) and "message" in parsed["error"]:
                return str(parsed["error"]["message"])
            if "error" in parsed:
                return str(parsed["error"])
        return raw_body.strip()[:500]
    except (ValueError, TypeError):
        return raw_body.strip()[:500]


def forward_message(payload, mcp_url, api_key, timeout):
    body_bytes = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": USER_AGENT,
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = urllib.request.Request(
        url=mcp_url,
        data=body_bytes,
        method="POST",
        headers=headers,
    )

    is_notification = is_notification_message(payload)
    req_id = get_request_id(payload)

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            content_type = resp.headers.get("Content-Type", "").lower()
            raw_bytes = resp.read(MAX_RESPONSE_BYTES + 1)

            if is_notification:
                return

            if len(raw_bytes) > MAX_RESPONSE_BYTES:
                log_stderr(f"Response exceeded {MAX_RESPONSE_BYTES} byte limit for request id={req_id!r}.")
                write_stdout_json(
                    make_error_response(
                        req_id,
                        -32603,
                        f"MCP server response exceeded {MAX_RESPONSE_BYTES // (1024 * 1024)}MB safety limit.",
                    )
                )
                return

            raw_body = raw_bytes.decode("utf-8", errors="replace").strip()

            if status in (202, 204) or not raw_body:
                log_stderr(f"Server returned HTTP {status} with empty body for request id={req_id!r}.")
                write_stdout_json(
                    make_error_response(
                        req_id,
                        -32603,
                        f"MCP server returned empty response (HTTP {status}).",
                    )
                )
                return

            if "text/event-stream" in content_type:
                events = parse_sse_events(raw_body)
                if not events:
                    log_stderr(f"Empty SSE response for request id={req_id!r}.")
                    write_stdout_json(
                        make_error_response(
                            req_id,
                            -32603,
                            "MCP server returned an empty event stream.",
                        )
                    )
                    return
                for event in events:
                    write_stdout_json(event)
                return

            parsed = json.loads(raw_body)
            write_stdout_json(parsed)

    except urllib.error.HTTPError as exc:
        raw_error = ""
        try:
            raw_error = exc.read(MAX_RESPONSE_BYTES).decode("utf-8", errors="replace").strip()
        except Exception:
            pass

        log_stderr(f"HTTP {exc.code} from MCP server: {extract_error_detail(raw_error)}")
        if is_notification:
            return

        if raw_error:
            try:
                parsed_error = json.loads(raw_error)
                if isinstance(parsed_error, dict) and parsed_error.get("jsonrpc") == "2.0" and "error" in parsed_error:
                    if parsed_error.get("id") is None and req_id is not None:
                        parsed_error["id"] = req_id
                    write_stdout_json(parsed_error)
                    return
            except (ValueError, TypeError):
                pass

        detail = extract_error_detail(raw_error) or exc.reason or f"HTTP {exc.code}"
        code = -32001 if exc.code in (401, 403) else -32000
        write_stdout_json(
            make_error_response(
                req_id,
                code,
                f"Fastlyy MCP HTTP {exc.code}: {detail}",
            )
        )

    except (socket.timeout, TimeoutError):
        log_stderr(f"Request timed out after {timeout}s contacting MCP server.")
        if is_notification:
            return
        write_stdout_json(
            make_error_response(
                req_id,
                -32000,
                f"Fastlyy MCP request timed out after {timeout}s.",
            )
        )

    except urllib.error.URLError as exc:
        log_stderr(f"Network error contacting MCP server: {exc.reason}")
        if is_notification:
            return
        write_stdout_json(
            make_error_response(
                req_id,
                -32000,
                f"Unable to reach Fastlyy MCP server: {exc.reason}",
            )
        )

    except (ValueError, TypeError) as exc:
        log_stderr(f"Invalid JSON response from MCP server: {exc}")
        if is_notification:
            return
        write_stdout_json(
            make_error_response(
                req_id,
                -32603,
                f"Invalid JSON response from Fastlyy MCP server: {exc}",
            )
        )

    except Exception as exc:
        log_stderr(f"Unexpected bridge error: {exc}")
        if is_notification:
            return
        write_stdout_json(
            make_error_response(
                req_id,
                -32603,
                f"Unexpected bridge error: {exc}",
            )
        )


def main():
    api_key = os.environ.get("FASTLYY_API_KEY", "").strip()
    if not api_key:
        log_stderr(
            "FASTLYY_API_KEY is not set; running in public read-only mode "
            "(search_jobs, get_job_details, get_fastlyy_info)."
        )

    mcp_url = os.environ.get("FASTLYY_MCP_URL", DEFAULT_MCP_URL).strip() or DEFAULT_MCP_URL
    allow_insecure = parse_bool_env("FASTLYY_MCP_ALLOW_INSECURE_HTTP")
    is_valid_url, url_error = validate_mcp_url(mcp_url, allow_insecure_http=allow_insecure)
    if not is_valid_url:
        log_stderr(url_error)
        return 1

    timeout = parse_timeout(os.environ.get("FASTLYY_MCP_TIMEOUT", "").strip())

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue

        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            log_stderr(f"Invalid JSON-RPC input on stdin: {exc}")
            write_stdout_json(
                make_error_response(None, -32700, f"Parse error: {exc.msg}")
            )
            continue

        forward_message(payload, mcp_url, api_key, timeout)

    return 0


if __name__ == "__main__":
    sys.exit(main())
