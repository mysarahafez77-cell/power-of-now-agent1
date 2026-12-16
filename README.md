# Power of Now OS v3.0 (`power-of-now-agent1`)

Native Windows + Antigravity workspace for **Agent 1 (`agent-1-collector`)** — a unified, Antigravity-only Egyptian market intelligence engine with a mandatory **Human Evidence Drop Gate**, normalized taxonomy, and Brand DNA synthesis backed by Supabase (`power of now - hermes` / `rgxpoeslvulyhrpztfwv`).

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full system design, 4-stage interactive pipeline, and 5-table Supabase schema, and [**MASTER_INVENTORY.md**](MASTER_INVENTORY.md) for the complete bilingual catalog of all skills, scripts, CLI flags, MCP servers, and ready-to-use prompts.

---

## Unified 4-Stage Interactive Workflow (v3.0)

Trigger Agent 1 directly inside Antigravity for any Egyptian sector & governorate:

1. **Stage 1 — Auto-Discovery & Base Scrape:** Discovers top 8 verified local competitors, runs `scripts/scrapers.py` (Google Maps, websites, social metadata), and presents a structured findings + evidence gaps table.
2. **Stage 2 — Human Evidence Drop (Mandatory Pause Gate):** Antigravity pauses and prompts you to drop **screenshots** (social posts, comments, menus/prices, Meta ads) and **field insights** (or type `"skip"`). Multimodal Vision extracts exact hex colors, prices, quotes, and ad copy.
3. **Stage 3 — Taxonomy Classification & Deep Brand DNA Synthesis:** Applies standardized parent `category`, granular `sub_category`, `brand_scale` (`Local Independent` / `Regional Chain` / `National Franchise`), `human_verified`, and `evidence_source`, then synthesizes the 4-part `public.brand_dna` dossier per [`references/external_skills/agency_brand_researcher_ref.md`](references/external_skills/agency_brand_researcher_ref.md).
4. **Stage 4 — Persist to Supabase & Sync Live Dashboard:** Upserts all 5 Supabase tables and verifies live sync on [`dashboard/index.html`](dashboard/index.html).
5. **Stage 5 — Watchlist & Google Calendar Reminders:** Runs `.\.venv\Scripts\python.exe scripts\watchlist_reminders.py` to generate Google Calendar event payloads (or `--ics` export) for `is_watched = true` brands and schedule follow-up reviews.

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

### 2. Verify the Scraper Suite
```powershell
.\.venv\Scripts\python.exe scripts\scrapers.py --check
```

---

## Local-Only Dashboard & Agent 2
- **1-Click Local Launcher:** Double-click [`start_dashboard.bat`](start_dashboard.bat) (or run `.\.venv\Scripts\python.exe scripts\serve_dashboard.py`) to open [`dashboard/index.html`](dashboard/index.html) locally at `http://127.0.0.1:8080` with zero public web exposure, connected directly to cloud Supabase (`https://rgxpoeslvulyhrpztfwv.supabase.co`).
- **Agent 2 (`power-of-now-agent2`):** Maintained in its independent GitHub repository (`mysarahafez77-cell/power-of-now-agent2`).
