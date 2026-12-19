# سجل التغييرات (`CHANGELOG.md`)

All notable changes to **Power of Now OS (`Agent 1` & `pon-hub`)** are documented here.

## [Unreleased] — v1.1.0-agent-1

### Added
- **Mandatory GitHub Auto-Sync & Push Governance (`T23`):** Added a permanent rule + safety valve in `AGENTS.md` requiring verified `sync_pon_hub.py` -> `git commit` -> `git push origin main` after every completed task/update while blocking `.env`, `.chrome_profile/`, and local runtime artifacts.
- **Unified Dashboard UI/UX & RTL Skill Upgrade (`T25`):** Upgraded `.agent/skills/power-of-now-ui-rules.md` (no duplicate skill) with the 7 core dashboard engineering principles (KPI-first goal, Common Structure, Modular Grid, 4-part Widget anatomy, RTL-mirrored F-Pattern, purpose-driven chart selection, and `60-30-10` color discipline with `Soft Agency Neo-Brutalism` adopted + 3 reference palettes) governing isolated `dashboard/`, `pon-hub/`, and `pon-academy/`.
- **Official Facebook Page Verification (`T16`):** Added `score_official_page_candidate()`, `select_stronger_official_page()`, and `verify_official_facebook_page()` in `scripts/deep_scraper_v5.py` to detect unavailable or undersized pages before scraping and safely switch only to a strictly larger, same-governorate matching official page (exposed in `business_profile.official_page_check`).
- **Whisper Anti-Hallucination & Egyptian Arabic Upgrade (`T17`):** Added `sanitize_transcript()` in `scripts/video_analyzer.py` (blocks foreign scripts like Chinese, low-confidence/music-only segments, and repetition loops), upgraded default Whisper model to `small` (with `base`/`tiny` fallback), enabled `vad_filter=True` + `condition_on_previous_text=False` + Egyptian Arabic `initial_prompt`, and shared the same guard in `scripts/scrapers.py` (`--video-intel`).
- **Instagram Views & Content-Grounded Reel Analysis (`T18`):** Expanded IG GraphQL view extraction (`video_play_count`, `play_count`, `ig_play_count`, `clips_metadata.play_count`), added `/reels/` DOM play-count sweep + `_parse_compact_count()`, normalized `0` views to `None`, captured FB `shares` count, raised `max_analyze=3`, and replaced boilerplate `why_it_worked` fallback with `build_evidence_based_why_it_worked()` (returns `None` when no content evidence exists).
- **Offer & Price Tracker (`T21`):** Created `scripts/offer_tracker.py` and wired it into `scripts/deep_scraper_v5.py` to extract real offers, components, exact EGP prices (Arabic-Indic digit safe), discount percentages, publish dates, deterministic `OFF-XXXXXXXX` IDs, and engagement (`likes`, `comments`, `shares`, `views`) into `brand_dna.marketing_engine.offers_log` with non-destructive engagement merging.
- **Dashboard Arabic Value Normalization (`T19`):** Added `formatArabicValue()` and `formatReelViews()` in `dashboard/index.html` to replace raw English tokens (`unknown` -> `غير مرصود`, `public`/`mixed`/`hidden`, `human_screenshot`/`auto_scraped`, `reply_behavior`) and replace standalone `0 مشاهدة` with `المشاهدات غير متاحة`.

## [v1.0.0-agent-1] - 2026-12-18

### Added
- **Final Live Smoke Test & Release Freeze (`T14`):** Executed end-to-end `RUN AGENT 1` smoke test on `Lemo's` (`Ismailia`, verdict `PARTIAL`, 17 brands deduplicated, `local_battlefield` preserved, telemetry logged to `data/ops_telemetry.json`), verified `dashboard/index.html` & `pon-hub/index.html` (`100%`, `14 / 14`) in Playwright with zero JS errors, and tagged `v1.0.0-agent-1`.
- **Control Room & 3-Wing Orchestration (`AGENTS.md`):** Installed Wing 1 (`obra/superpowers`), Wing 2 (`frontend-design`, `web-design-guidelines`, `power-of-now-ui-rules.md`), and Wing 3 (`coreyhaines31/marketingskills`, `power-of-now-marketing-rules.md`); removed duplicate `.agents/` and `skills-lock.json`.
- **Unified Documentation Tree (`T01`):** Created structured `docs/` (`01-inventory/`, `02-architecture/`, `03-outputs-and-usage/`, `AGENT_1_PROGRESS.md`, `DECISIONS_AND_SOLUTIONS.md`, `BACKLOG_IDEAS.md`), `requirements.txt`, and `CHANGELOG.md`.
- **Security & Local Backup (`T02`):** Hardened `.gitignore` (`backups/`, `tests/`, cookies, temp media), added `scripts/backup_supabase.py` (`BACKUP` command exporting all 7 Supabase tables), and upgraded `Reset DB` in `dashboard/index.html` with a double-confirmation `DELETE` guard across all 7 tables.
- **Data Integrity & Deduplication (`T03`):** Added `merge_non_destructive()`, `find_existing_brand_id()` (exact name, `page_id`, social slug, normalized name+governorate), `business_profile.page_id`, and `followers_count > 0` guard in `scripts/deep_scraper_v5.py`.
- **Comments, Bio Chrome & Reel Cleanup (`T04`):** Merged DOM + GraphQL + IG comments into `raw_comments_sample`, stripped Facebook UI chrome from `bio_cta_audit` in both scraper and `dashboard/index.html`, and filtered phantom `/reel/` URLs without video IDs.
- **Visual DNA & Post Screenshot Quality (`T05`):** Hardened `capture_post_screenshots()` against comment cards and tiny `<12KB` crops, added local `Pillow` brand color extraction (`extract_brand_colors_local`) filtering `#FFFFFF`/UI grays/Facebook `#1877F2`, and populated `brand_dna.primary_colors`.
- **Owner Screenshot Ingestion (`T06`):** Created `scripts/ingest_screenshots.py` and wired `--add-screenshots` into `scripts/scrapers.py` with JPEG/JFIF normalization, Pillow colors, strict 100%-evidence Gemini Vision (capturing `usageMetadata`), and non-destructive upsert (`human_verified=true`, `evidence_source='human_screenshot'`).
- **Deep Video/Reel Content Analysis (`T07`):** Created `scripts/video_analyzer.py` and wired it into `scripts/deep_scraper_v5.py` to extract key frames + subtitles/Whisper audio context, compute `view_to_follower_pct`, classify `angle_tag`, and generate 100%-evidence Arabic `why_it_worked` with safe metadata fallback.
- **Instagram Reliability Upgrade (`T08`):** Unwrapped `l.facebook.com/l.php` outbound links, parsed `@handle` bio mentions, isolated IG Playwright page & `GraphQLInterceptor.detach()`, added `og:description` + embedded JSON + guarded `instaloader` fallbacks, and added explicit `session_expired_needs_refresh_login` status.
- **Operational Validator & Fault-Tolerant Batch (`T09`):** Captured Gemini `usageMetadata` + per-platform timings in `scripts/deep_scraper_v5.py`, added `scripts/ops_validator.py` (Duration, Tokens/Cost, Completeness % + Diagnosis, `Skills Used`, `PASS/PARTIAL/FAIL`, `data/ops_telemetry.json`), and added `scripts/run_batch.py` (`--batch` in `scripts/scrapers.py`).
- **Evidence-Based Organic Marketing Layer (`T10`):** Added `Organic Content Engine` card in Tab 2 for `0`-ad brands, surfaced all governorates (Ismailia first) + organic hooks + Reel deep insights (`view_to_follower_pct`, `angle_tag`, `why_it_worked`) in `Hooks Bank` and Dossier, and removed legacy hardcoded UUID.
- **Soft Agency Neo-Brutalism UI (`T11`):** Redesigned `dashboard/index.html` with warm cream canvas (`#FAF7F2`), crisp white data cards (`#FFFFFF`), `2px solid #111111` borders, `4px 4px 0 #111111` shadows, Mint/Yellow/Lavender/Coral badges & CTAs, pure-CSS press transitions, expandable drawers (`عرض المزيد`), and 100% overflow/empty-state resilience.
- **Auto-Sync Tracker Engine (`T12`):** Created `scripts/sync_pon_hub.py` generating `pon-hub/hub-data.js` dynamically from `AGENTS.md`, `.agent/skills/` (with plain-Arabic business summaries and triggers per skill), `scripts/`, `docs/`, `CHANGELOG.md`, `git log`, `requirements.txt`, `.env` key names only, and `data/ops_telemetry.json`.
- **Founder Dashboard `pon-hub` (`T13`):** Built `pon-hub/index.html`, `scripts/serve_pon_hub.py`, and `start_pon_hub.bat` (`127.0.0.1:8090`) with 5 plain-Arabic business tabs in Soft Agency Neo-Brutalism, collapsed technical `<details>` section, auto-synced Skills cards (Arabic function + trigger), 1-click Command Copy buttons, Ops & Cost Radar, and Docs Viewer.

### Changed
- **`README.md` (`T01`):** Replaced outdated v3.0/5-table/Vercel references with accurate local-first Windows architecture and direct links to `AGENTS.md` and `docs/`.

### Removed
- **Legacy v3.0 Docs (`T01`):** Retired `ARCHITECTURE.md`, `SKILL.md`, `MASTER_INVENTORY.md`, and `references/` in favor of the unified `docs/` hierarchy.

---

## [v7.0 / v5.0] — Historical Milestones (Pre-Freeze)
- Multi-platform Deep Scraper v5.0 (`scripts/deep_scraper_v5.py`): Facebook GraphQL/DOM, Instagram, TikTok, Gemini Vision/OCR, Meta Ad Library (`view_all_page_id`), Google Maps, Snapshot Diff & `market_events`.
- Local Dashboard v7.0 (`dashboard/index.html` via `scripts/serve_dashboard.py`): Hunter Mode, Active Radar, 3-Tab Brand DNA Dossier, Agent 2 Lossless Bridge, and Client Pitch Mode.
- Local Video Intelligence (`yt-dlp` + `faster-whisper`) and Watchlist Google Calendar / `.ics` reminders (`scripts/watchlist_reminders.py`).
