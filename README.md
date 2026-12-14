# Power of Now OS v2.2 (`power-of-now-agent1`)

Native Windows + Antigravity workspace for **Agent 1 (`agent-1-collector`)** — a 2-tool Egyptian market intelligence pipeline (`Perplexity Deep Research` ➔ `Antigravity 4-Stage Processor & Brand DNA Synthesizer`) backed by Supabase (`power of now - hermes` / `rgxpoeslvulyhrpztfwv`).

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system design, 2-tool data pipeline, and 5-table Supabase schema.

---

## 2-Tool Workflow (v2.2)

1. **Tool 1 — Perplexity Deep Research:**
   - Copy the Master System Prompt and Raw Intel JSON Schema from [`references/perplexity_prompt_template.md`](references/perplexity_prompt_template.md).
   - Run it for your target Egyptian brand, sector, and governorate to produce a `Perplexity Raw Intel JSON` payload.
2. **Tool 2 — Antigravity Agent 1 (4-Stage Processor + Brand DNA):**
   - Paste the Perplexity JSON into Antigravity. Agent 1 automatically references [`SKILL.md`](SKILL.md), [`references/research_checklist.md`](references/research_checklist.md), and the installed external reference skills in `references/external_skills/` (`anthropic_skill_standard.md`, `agency_brand_researcher_ref.md`) to execute:
     1. **Receive:** Parse JSON, normalize `brand_name`, compute MD5 `delta_hash`.
     2. **Validate & Synthesize Brand DNA:** Enforce Egypt/B2C/zero-placeholder gates, enrich gaps via `scripts/scrapers.py` if needed, synthesize `public.brand_dna` (Visual Identity, Strategy, Customer Voice, Promotion), and compute `data_health_score` (0–100).
     3. **Update Database:** Upsert into `brands`, `google_maps_data`, `social_metrics`, `meta_ads`, and `brand_dna` in Supabase.
     4. **Update Dashboard:** Verify live rows via Supabase read query and confirm sync with [`dashboard/index.html`](dashboard/index.html).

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

### 3. Example Scraper Commands (Used for Gap Enrichment)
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
2. **`github`** — Requires a valid `GITHUB_PERSONAL_ACCESS_TOKEN` (`repo` scope) for `power-of-now-agent1` and `power-of-now-agent2`.

---

## Live Dashboard & Agent 2
- **[`dashboard/index.html`](dashboard/index.html):** Standalone Arabic RTL dark-mode dashboard pre-connected to Supabase (`https://rgxpoeslvulyhrpztfwv.supabase.co`) via public `SELECT` RLS policies.
- **Agent 2 (`power-of-now-agent2`):** Maintained in its independent GitHub repository (`mysarahafez77-cell/power-of-now-agent2`) as a 100% Supabase-bounded Egyptian Arabic strategist.
