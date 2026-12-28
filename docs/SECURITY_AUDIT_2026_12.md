# 20-Point Application Security Audit (`power-of-now-os` — 2026-12-28)

> **Scope:** Full non-breaking audit and hardening across the static RTL web dashboards (`dashboard/`, `pon-hub/`, `pon-academy/`, `agent2-tracker/`), Python CLI/ETL scripts (`scripts/`), and live Supabase security advisors (`rgxpoeslvulyhrpztfwv`).
> **Constraint Preserved:** Zero destructive DB DDL executed without founder approval; zero secrets printed or committed.

---

## 1. 20-Point Security Summary Table

| # | Item | Status | Files & Notes |
|---|---|---|---|
| 1 | Secret keys | **Fixed** | Removed hardcoded Supabase JWT fallbacks from `scripts/backup_supabase.py`, `scripts/deep_scraper_v5.py`, `scripts/watchlist_reminders.py`; wired `.env` loading in `scripts/evidence_package_adapter.py`. Added `scripts/security_secret_guard.py`. |
| 2 | `.env` / `.git` exposure | **Fixed** | `.env`, `.env.*`, `*.key`, `*.pem`, `*.cookies`, `backups/` confirmed in `.gitignore` and untracked. Created `scripts/_secure_http.py` blocking dotfiles (`.env`, `.git`), path traversal (`..`), and directory listing on all 3 local HTTP servers. |
| 3 | Rotate keys | **Manual Infra** | Hardcoded anon JWTs were in prior Git history (public read-only key). Rotate `SUPABASE_SERVICE_ROLE_KEY` & `GEMINI_API_KEY` if ever shared externally; optional migration of `dashboard/index.html` anon JWT to `sb_publishable_...`. |
| 4 | 2FA (MFA) | **Manual Infra** | Static HTML dashboards have no local password login; enforce 2FA on **GitHub**, **Vercel**, and **Supabase** accounts + enable Leaked Password Protection flagged by Supabase Advisor. |
| 5 | Rate limit | **Needs Config** | No custom server API routes in this repo (static sites + Supabase PostgREST). Configure **Vercel Firewall / WAF** rate limiting if public endpoints are added later. |
| 6 | Roles (RBAC) | **Fixed / Verified** | Supabase RLS already active on all 11 tables; `anon` write revoked on automated tables (`T36`), `agent2_runs` / `agent2_deliverables` protected. One advisor warning (`public.set_agent2_updated_at` mutable `search_path`) awaits founder DDL approval. |
| 7 | IDOR | **Needs Config** | Current dashboards are single-agency internal tools (no multi-tenant user login). When adding multi-user client logins (`Agent 3` / client portal), enforce `brand_id` ownership predicates with `TO authenticated`. |
| 8 | HTTPS + HSTS | **Fixed** | Added `Strict-Transport-Security: max-age=31536000; includeSubDomains` across `dashboard/vercel.json`, `pon-hub/vercel.json`, `agent2-tracker/vercel.json`, and new `pon-academy/vercel.json`. Vercel auto-redirects HTTP → HTTPS. |
| 9 | CSP | **Fixed** | Added explicit `Content-Security-Policy` headers in all 4 `vercel.json` files and `scripts/_secure_http.py`. *Note:* `'unsafe-inline'` kept strictly for existing single-file inline scripts/styles to avoid breaking UIs; plan nonces/external scripts if migrating to Next.js. |
| 10 | Framing | **Fixed** | Enforced both `X-Frame-Options: DENY` and CSP `frame-ancestors 'none'` across all 4 `vercel.json` files and local server handler. |
| 11 | 3 security headers | **Fixed** | Confirmed `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and added `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` on all 4 dashboards + local servers. |
| 12 | Cookies | **N/A — Verified** | Repo sets zero authentication/session cookies (no custom auth server). Enable **Vercel Authentication** for mobile/private access instead of custom cookies. |
| 13 | Updates | **Needs Config** | Dependencies pinned in `requirements.txt`. Run `pip-audit` periodically in CI or locally before major scraper upgrades (avoid blind upgrades of Playwright/Patchright/Crawl4AI without smoke testing). |
| 14 | Unused | **Needs Config** | No debug HTTP routes or test auth bypasses found; local servers bind strictly to `127.0.0.1`. `Reset DB` button in `dashboard/index.html` is already locked to `localhost`/`127.0.0.1` (`D15`). |
| 15 | Nulled / null safety | **Fixed** | Added explicit empty-key `RuntimeError` guards in `backup_supabase.py`, `deep_scraper_v5.py`, `watchlist_reminders.py`, and `evidence_package_adapter.py` so missing env vars fail fast with clear messages. |
| 16 | Queries | **Verified** | All Supabase reads/writes use PostgREST structured query params (`params={...}`) and parameterized URL encoding (`requests`), zero raw SQL string concatenation. |
| 17 | Uploads | **Fixed** | Hardened `scripts/ingest_screenshots.py` with `MAX_IMAGE_BYTES = 15 MB` and `_has_valid_image_magic()` checking PNG, JPEG/JFIF, and WEBP magic bytes before reading full files. |
| 18 | Errors | **Fixed** | `scripts/_secure_http.py` overrides `send_error()` and `server_version` so local paths, Python versions, and stack traces are never leaked in HTTP responses. |
| 19 | Backups | **Verified / Manual Infra** | `scripts/backup_supabase.py` (all 11 tables, `--check-only` supported) and `scripts/restore_supabase.py` exist; `backups/` is git-ignored. Manual: schedule weekly local backups + verify restore on a test table quarterly + confirm Supabase Pro automated backups if upgrading tier. |
| 20 | SPF / DMARC | **Manual Infra** | Repo has no outbound email sender or custom domain yet. Add the DNS records below when a custom domain and transactional email provider are connected. |

---

## 2. False Positives Documented
- `scripts/backup_supabase.py`, `scripts/deep_scraper_v5.py`, `scripts/restore_supabase.py`, `scripts/sync_agent2_to_supabase.py` matched `sb_secret_` **only** in prefix checks (`startswith("sb_secret_")`), not actual secret literals.
- `docs/*.md`, `CHANGELOG.md`, and `pon-hub/hub-data.js` matched `sb_secret_` **only** as redacted prose documentation (`sb_secret_...`).
- `dashboard/index.html:2656` holds the **public browser-side Supabase `anon` key** (explicitly allowlisted in `scripts/security_secret_guard.py`; RLS restricts it to read-only public tables).

---

## 3. Manual / Infra Steps Required Outside the Repo
1. **Supabase Advisor Fix #1 (requires founder DDL approval):**
   ```sql
   ALTER FUNCTION public.set_agent2_updated_at() SET search_path = '';
   ```
2. **Supabase Advisor Fix #2 (Dashboard toggle):** Enable **Authentication → Password Protection → Leaked Password Protection (HaveIBeenPwned)** in Supabase project `rgxpoeslvulyhrpztfwv`.
3. **2FA / MFA:** Ensure 2FA is active on **GitHub**, **Vercel**, and **Supabase** accounts.
4. **Key Rotation Checklist (if keys were ever shared or copied outside `.env`):**
   - Regenerate `SUPABASE_SERVICE_ROLE_KEY` in Supabase Dashboard → Settings → API Keys and update local `.env`.
   - Regenerate `GEMINI_API_KEY` in Google AI Studio and update local `.env`.
   - *(Optional)* Replace `dashboard/index.html` legacy JWT `anon` key with the new `sb_publishable_...` key.
5. **Vercel Deployment Protection:** Keep **Vercel Authentication (All Deployments)** enabled on `power-of-now-dashboard`, `pon-hub`, `pon-academy`, and `agent2-tracker` projects.
6. **DNS Email Security (when connecting a custom domain):**
   - **SPF (`TXT @`):** `v=spf1 include:<email-provider-spf> ~all`
   - **DKIM (`TXT/CNAME <selector>._domainkey`):** copy exact key generated by your email provider (e.g., Google Workspace / Resend).
   - **DMARC (`TXT _dmarc`):** `v=DMARC1; p=quarantine; rua=mailto:security@<yourdomain>; pct=100; adkim=s; aspf=s` (start with `p=none` for 7–14 days if monitoring reports first).
