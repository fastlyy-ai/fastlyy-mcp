# Fastlyy Chrome Extension Setup & AI Fallback Plan

Use this guide alongside Fastlyy MCP (especially `get_extension_context`) so your AI assistant can inspect your setup state, guide you through missing profile fields, and apply reliably whether or not the Fastlyy Chrome extension is installed.

---

## State A: Extension Not Installed

1. **Chrome Web Store (when published):** Install the **Fastlyy** extension directly from the Chrome Web Store and pin it to your toolbar.
2. **Load unpacked from source (local / early access):**
   - If you don't have a built bundle yet, build it from the repo root:
     ```bash
     cd fastlyy-extension
     npm install
     npm run build
     ```
   - Open `chrome://extensions` in Chrome.
   - Enable **Developer mode** (top-right toggle).
   - Click **Load unpacked** and select `fastlyy-extension/.output/chrome-mv3`.
   - Pin the Fastlyy icon in your browser toolbar.

---

## State B: Installed, But Not Signed In / Not Set Up

1. Click the **Fastlyy** extension icon and sign in with your Fastlyy account (or sign in on `fastlyy.com` first so the extension can sync).
2. Run **Cloud Sync** to pull your saved profile from Fastlyy.
3. Verify every required field and complete anything flagged by `get_extension_context` → `extension_status.missing_fields`:
   - **Contact & links:** full name, email, phone, location, LinkedIn / GitHub / portfolio.
   - **Resume PDF:** upload your active resume PDF (and keep it attached to the right profile variant).
   - **Country code & work authorization:** verify country code, legal authorization to work, and visa sponsorship needs.
   - **Relocation, salary & notice period:** confirm preferences match your real constraints.
   - **EEO / demographics:** set accurate values or `"Decline to self-identify"`.
   - **Q&A bank / custom responses:** review saved answers for recurring application questions.
4. **Alternative — hydrate from MCP `get_extension_context`:**
   - Call `get_extension_context` via MCP to inspect the sanitized `active_profile`, `profiles`, `saved_qa`, and `extension_json`.
   - Use the returned values to populate/verify your extension profile (note: `get_extension_context` intentionally strips secrets, tokens, cookies, and raw `base64Data` PDF blobs, so upload the actual PDF file directly in the extension or Fastlyy dashboard).

---

## State C: Installed & Ready

Before starting an auto-apply batch:
1. Confirm `get_extension_context` reports `extension_status.is_profile_complete: true` and `has_resume: true`.
2. Confirm the **active profile** matches the role family you are targeting (e.g., Backend vs. Fullstack / US vs. India).
3. Verify the right **resume variant** is selected.
4. If you recently rebuilt or updated the extension, click the **reload** button for Fastlyy on `chrome://extensions` and refresh any open job tabs.

---

## State D: No Extension Fallback (MCP-Only Apply)

If the Fastlyy Chrome extension is unavailable (e.g., headless browser, unsupported browser, or extension temporarily disabled), the AI can still complete applications end-to-end:

1. Call `get_extension_context` (and `get_resume_summary` if needed) to load your sanitized profile, work auth, preferences, saved Q&A, and resume download URL.
2. Call `get_job_details` to read the full job description and confirm fit.
3. Call `prepare_application_packet` with the job ID and any custom form questions on the page to get grounded, first-person answers in one call.
4. Use browser automation tools to fill each form field directly using those grounded values, and attach your active resume PDF.
5. Verify all required fields, watch for validation errors or placeholder text, respect CAPTCHAs/anti-bot/2FA walls (pause and mark blocked), and ask for human confirmation on ambiguous legal/EEO/visa attestations.
6. After submitting (or skipping/blocking), call `track_application` with the accurate status (`applied` / `needs_review` / `blocked` / `skipped`) and brief notes.

---

## Copy-Pasteable Prompt: Setup & Verify Extension

```text
Check whether my Fastlyy Chrome extension and candidate profile are ready for auto-applying.

Steps:
1. Call `get_extension_context` first and inspect `extension_status`, `missing_fields`, `active_profile`, and `setup_plan`.
2. Check whether the Fastlyy Chrome extension is installed and signed in in my browser:
   - Not installed: give me the short steps to install it (Chrome Web Store when published, or load unpacked from `fastlyy-extension/.output/chrome-mv3` after `npm run build`).
   - Installed but empty / not signed in: guide me to sign in, run cloud sync, upload my resume PDF, and verify any missing fields (country code, work auth, sponsorship, relocation, EEO, Q&A bank) using `get_extension_context`.
   - Installed and ready: confirm the active profile, resume metadata, and that the extension is up to date.
   - No-extension fallback: let me know we can still apply directly using MCP `get_extension_context` + `prepare_application_packet` + `get_job_details` + browser tools.
3. Never print secrets, tokens, cookies, or raw base64 blobs, and never fabricate missing profile facts. Finish with a concise readiness checklist.
```
