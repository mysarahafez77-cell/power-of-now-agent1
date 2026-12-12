# Power of Now OS (`power-of-now-agent1`)

Native Windows + Antigravity workspace for **Agent 1 (`agent-1-collector`)** — zero-hallucination Egyptian market intelligence, web/Maps scraping, and Supabase ingestion.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system design, data pipeline, and Supabase schema.

---

## Windows Setup (Self-Contained)

### 1. Create & Activate the Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install playwright beautifulsoup4 requests crawl4ai yt-dlp markitdown supabase
playwright install chromium
```

> **Note:** If PowerShell blocks `Activate.ps1` due to script execution policy, either run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once or invoke `.\.venv\Scripts\python.exe` and `.\.venv\Scripts\pip.exe` directly.

### 2. Verify the Scraper Suite
Run the built-in UTF-8 / Egyptian extraction self-check:
```powershell
.\.venv\Scripts\python.exe scripts\scrapers.py --check
```

### 3. Example Scraper Commands
```powershell
# Bilingual Google Maps search (up to 8 places, UTF-8 encoded)
.\.venv\Scripts\python.exe scripts\scrapers.py --maps "فريو كافيه الإسماعيلية" --max-places 8

# Extract Egyptian phone numbers (+20 / 010 / 011 / 012 / 015) and B2C social links from a brand site
.\.venv\Scripts\python.exe scripts\scrapers.py --web "https://example.com"

# Crawl full page content with Crawl4AI
.\.venv\Scripts\python.exe scripts\scrapers.py --crawl "https://example.com"

# Extract TikTok / YouTube channel metadata with yt-dlp
.\.venv\Scripts\python.exe scripts\scrapers.py --social "https://www.tiktok.com/@example"

# Parse a local PDF/DOCX menu with MarkItDown
.\.venv\Scripts\python.exe scripts\scrapers.py --doc "path\to\menu.pdf"
```

---

## Antigravity MCP Configuration
Ensure `C:\Users\gaad\.gemini\config\mcp_config.json` includes working credentials for:
1. **`supabase`** — Linked to project `power of now - hermes` (`rgxpoeslvulyhrpztfwv`).
2. **`github`** — Requires a valid `GITHUB_PERSONAL_ACCESS_TOKEN` (`repo` scope) for `power-of-now-agent1`.

---

## Agent 1 Quality Rules Summary
- **Zero Hallucination:** Only insert verified data returned by `scripts/scrapers.py` or official brand sources.
- **Bilingual + Egypt Verification:** Search both Arabic and English brand names and verify Egyptian identity (`+20` / `010` / `011` / `012` / `015` or explicit governorate/city match).
- **No Unreliable Directories:** Avoid `Qintar` and `Evendo`.
- **No Placeholder Social Rows:** Never insert `followers_count = 0` or `"No discoverable page"` into `social_metrics`; log missing accounts in `Data Gaps`. Exclude `LinkedIn` for local B2C retail/food/accessories.
- **Strict Ad vs. Menu Separation:** `meta_ads` holds verified active Meta Ad Library ads only; menu pricing and deals go in `google_maps_data.recent_reviews`.
- **Database UUIDs:** Let PostgreSQL generate `brands.id` via `DEFAULT gen_random_uuid()`.

---

## Live Dashboard & Agent 2
- **`dashboard/index.html`:** Standalone Arabic RTL dark-mode dashboard pre-connected to Supabase (`https://rgxpoeslvulyhrpztfwv.supabase.co`) — open locally or deploy on Vercel from `power-of-now-dashboard`.
- **`agent-2-strategist/SKILL.md`:** Dashboard-bounded Egyptian Arabic strategist protocol that synthesizes insights strictly from the 4 Supabase tables.
