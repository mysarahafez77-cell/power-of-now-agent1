# Power of Now OS — Control Room (`AGENTS.md`)

## 3-Wing Orchestration Team
| Wing | Source & Core Skills (`.agent/skills/`) | Mandate |
|---|---|---|
| **Wing 1 — Orchestration & QA** | `obra/superpowers` (`using-superpowers`, `brainstorming`, `writing-plans`, `executing-plans`, `systematic-debugging`, `verification-before-completion`, `requesting-code-review`) | Planning, root-cause debugging, Zero-Drift QA, verification proof |
| **Wing 2 — UI / UX & RTL** | `frontend-design`, `web-design-guidelines`, `power-of-now-ui-rules.md` | Isolated Arabic RTL UIs (`dashboard/`, `pon-hub/`, `pon-academy/`), Dashboard 7 rules (`F-Pattern`, `Modular Grid`, Widgets, Charts), Soft Neo-Brutalism (`60-30-10`), data resilience |
| **Wing 3 — Evidence Marketing** | `coreyhaines31/marketingskills` (`product-marketing`, `copywriting`, `ad-creative`, `content-strategy`, `competitor-profiling`, `reverse-engineer-marketing`, `video`) + `power-of-now-marketing-rules.md` | 100% evidence-backed positioning, hooks, ad/organic analysis (zero fabrication) |

## Human Commands
| Command | Alias | Plain-Arabic Action | Example |
|---|---|---|---|
| `HELP` | `الأوامر` | عرض جميع الأوامر المتاحة والخطوة الحالية التالية بلغة مبسطة | `HELP` |
| `STATUS` | `الحالة` | قراءة `docs/AGENT_1_PROGRESS.md` وتلخيص نسبة الإنجاز والمهمة القادمة بالعربية | `STATUS` |
| `RESUME` | `كمّل` | تهيئة أي شات جديد بقراءة `AGENTS.md` و`docs/AGENT_1_PROGRESS.md` وآخر commit ثم استئناف العمل من المهمة النشطة | `RESUME` |
| `UNDO` | `ارجع خطوة` | التراجع الآمن عن آخر commit معتمد مع تحديث التوثيق ومزامنة `pon-hub` | `UNDO` |
| `RUN AGENT 1 <url>` | `—` | تشغيل السحب متعدد المنصات (FB/IG/TikTok + Vision + Ads + Maps) + بطاقة التحقق التشغيلي وتسجيل Telemetry لـ `pon-hub` | `RUN AGENT 1 https://www.facebook.com/lemoos.eg \| Ismailia \| Pizza & Italian` |
| `RUN BATCH <urls>` | `—` | تشغيل سحب متسلسل بفترات راحة بشرية وعزل أخطاء كل براند عن البقية | `RUN BATCH url1, url2, url3` |
| `ADD SCREENSHOTS <brand>` | `—` | استلام سكرين شوتس المالك (منيو، أسعار، تعليقات) وتحليلها بـ Vision ودمجها بدون حذف البيانات الحالية | `ADD SCREENSHOTS Lemo's` |
| `FIX UI <description>` | `—` | تعديل أو تحسين الواجهة وفق مهارات الجناح 2 وهوية Soft Neo-Brutalism وRTL | `FIX UI أضف زر توسيع للتعليقات الطويلة` |
| `QUICK FIX <description>` | `—` | إصلاح عطل محدد وسريع في الكود بدون تشغيل مسارات الثقيلة غير اللازمة | `QUICK FIX أصلح فلتر المحافظة في الجدول` |
| `REFRESH LOGIN` | `—` | فتح Chrome بالجلسة الدائمة `.chrome_profile/` لتجديد تسجيل دخول فيسبوك وإنستجرام | `REFRESH LOGIN` |
| `BACKUP` | `—` | تصدير نسخة احتياطية فورية من جداول Supabase إلى ملف JSON محلي مؤرخ (git-ignored) | `BACKUP` |

## Intake & Routing Mode (`Zero Spoon-Feeding` vs. `Interactive Owner Mode`)
- **Zero Spoon-Feeding (Mandatory for Tasks & Agent Tests):** When the founder provides a clear **goal + available inputs** in natural language — without naming scripts, skills, or internal steps — the Orchestrator **autonomously** selects the route, agents (`Agent 1` / Adapter / `Agent 2` / Dashboard), skills, and execution order.
- **Interactive Owner Mode (Casual / Ambiguous Requests Only):** Only when the founder speaks casually or asks an open question with no clear goal, do **NOT** guess or output heavy technical jargon. Reply in plain Arabic with **2–3 clear numbered options** and ask which one to run.
- **Approval Gates Preserved:** Autonomous routing NEVER bypasses explicit founder approval before ANY `git push` to `main` (Vercel Auto-Deploy), sensitive/destructive DB operations (`TRUNCATE` / `DELETE` / `DDL` / `RLS` / `auth.users`), or any external message/delivery to a client. Routine operational inserts/syncs within a founder-approved mission proceed normally (prefer `--dry-run` where available).

## Conditional Routing
| Scope / Command | Active Wing & Skills | Scripts / Checks | Skipped Overhead |
|---|---|---|---|
| `HELP` / `STATUS` / `RESUME` / Casual Q&A | Orchestrator only | Read `docs/AGENT_1_PROGRESS.md` / `git log -n 5` | Full QA, scraper runs, `sync_pon_hub.py` |
| `RUN AGENT 1` / `RUN BATCH` | Wing 3 (`power-of-now-marketing-rules.md`) | `scripts/scrapers.py`, `scripts/deep_scraper_v5.py`, `scripts/ops_validator.py`, `scripts/agent_evaluator.py`, `scripts/sync_pon_hub.py` | UI skills, `docs/01-inventory/` edits |
| `ADD SCREENSHOTS` | Wing 3 + Vision | `scripts/ingest_screenshots.py`, Supabase non-destructive check, `scripts/sync_pon_hub.py` | Full scraper re-run, UI edits |
| `FIX UI` | Wing 2 (`frontend-design`, `web-design-guidelines`, `power-of-now-ui-rules.md`) | UI render/syntax check, Doc-Sync, `scripts/sync_pon_hub.py` | Python scrapers, Marketing skills |
| `QUICK FIX` | Wing 1 (`systematic-debugging`, `verification-before-completion`) | Targeted test on changed module + Doc-Sync if behavior changed | Brainstorming, unrelated wings |
| `BACKUP` / `REFRESH LOGIN` / `UNDO` | Wing 1 (`verification-before-completion`) | `backup_supabase.py` / `--login-session` / `git revert` + `sync_pon_hub.py` (for `UNDO`) | Full code review, Marketing/UI wings |
| Major Feature / Architecture | Wing 1 + assigned Wing (2 or 3) | Full Closed-Loop QA Gate + Doc-Sync + `scripts/sync_pon_hub.py` | None |

## Doc-Sync Map
| Change Type | Required Docs to Update (beyond `docs/AGENT_1_PROGRESS.md`) |
|---|---|
| Scraper / packages / `.env` keys | `docs/01-inventory/REPO_AND_ENV_INVENTORY.md` + `docs/02-architecture/SYSTEM_AND_DB_SCHEMA.md` |
| Supabase schema / `brand_dna` keys | `docs/02-architecture/SYSTEM_AND_DB_SCHEMA.md` |
| UI / design rules | `.agent/skills/power-of-now-ui-rules.md` + `docs/03-outputs-and-usage/DASHBOARD_AND_COMMANDS.md` |
| Commands / Skills / Routing | `AGENTS.md` + `README.md` |
| Architectural decisions, bugs/gaps & fixes | `docs/DECISIONS_AND_SOLUTIONS.md` |
| Any shipped feature or fix | `CHANGELOG.md` |
| **Every completed task / commit** | Run `.\.venv\Scripts\python.exe scripts\sync_pon_hub.py` only when docs or hub files change, verify `git status --short`, and require explicit founder approval before `git commit` / `git push origin main` |

## Closed-Loop QA Gate (`Zero-Drift Audit`)
0. **Single Point of Intake & Delivery (Cross-Agent Ownership):**
   - The Orchestrator is the **sole owner** across the full system (`Agent 1` / `evidence_package_adapter.py` / `Agent 2` / `Dashboard`): receives the task from the founder, dispatches and tracks execution across agents/wings, verifies outputs independently against task KPIs, and delivers the **single final report** to the founder.
   - Specialist wings and agents (`Agent 1`, `Agent 2`) execute scoped work and return execution facts, skills actually invoked, and observed gaps only — they are **FORBIDDEN** from self-marking `Done` or delivering directly.
1. **Development Loop:**
   - Orchestrator dispatches task with explicit acceptance criteria and `Docs to Update` list.
   - Specialist wing executes and marks **`Ready for Review`**.
   - Orchestrator independently verifies zero drift, zero regression, 100% evidence, inspects `git diff` to confirm **every** file in `Docs to Update` was updated, and runs `scripts/sync_pon_hub.py`.
   - **ONLY Orchestrator** marks official `✅ DONE` with commit SHA in `docs/AGENT_1_PROGRESS.md`, gets explicit founder approval before any `git push` to `main`, and delivers the **Mandatory Final Delivery Report** (Section 4 below).
2. **Operations Loop (`RUN AGENT 1` / `RUN BATCH`):**
   - Every live run finishes with a local Python **Operational Validation Card** (zero extra LLM tokens) logged to `data/ops_telemetry.json` for `pon-hub`, reporting:
     1. **Duration:** Total & per-platform run time.
     2. **API Token Usage:** Exact Gemini `usageMetadata` tokens + estimated cost.
     3. **Evidence Completeness %:** Field coverage + exact diagnosis for empty fields (`No Account` vs `Session Expired / Needs REFRESH LOGIN` vs `Scrape Error`).
     4. **Skills & Modules Invoked (`Skills Used`):** Exact `.agent/skills/` and pipeline modules executed vs. skipped by Conditional Routing.
     5. **Verdict:** `✅ PASS` / `⚠️ PARTIAL` / `❌ FAIL`.
   - These metrics feed directly into the **KPIs Review** table inside the unified Final Delivery Report (Section 4).
3. **Dual-Track Agent Evaluation ([`docs/AGENT_EVAL_MATRIX.md`](docs/AGENT_EVAL_MATRIX.md) & `data/agent_eval_log.json`):**
   - Separate grades per `agent_id` (`agent_1`, future `agent_2`) — **never one blended average**: **`Track A`** (Operational KPIs: completeness, time/cost, error/retry rate, output cleanliness) and **`Track B`** (6 Capabilities: `Disambiguation`, `Comprehension`, `Structured Extraction`, `Evidence Reasoning`, `Calibration & Honesty`, `Synthesis & Handoff`).
   - **Post-`Run`:** lightweight operational telemetry + behavioral alert check in `run_events`.
   - **Post-`Batch`:** full Dual-Track Evaluation Card assigning `L1` / `L2` / `L3` per track & per capability plus supervision mode (`L1`: Full Review, `L2`: Spot-check, `L3`: Exception-only). Feeds batch KPIs into Section 4.
   - **Hard Gates:** Failure in secret safety, brand data isolation, or preserving confirmed `client_briefs` edits immediately freezes promotion regardless of score.
   - **Ratchet Rule:** Promotion requires passing across **2 consecutive comparable-difficulty batches** (tightening thresholds + harder scenarios); any regression resets the streak and opens a `Gap` in `docs/DECISIONS_AND_SOLUTIONS.md` without loosening criteria.
4. **Mandatory Final Delivery Report (Unified 6-Section Format):**
   Every final task delivery from the Orchestrator MUST be concise, honest, evidence-backed, and follow these **6 mandatory sections**:
   1. **نتيجة المهمة (`Task Goal %`):** One-line goal + actual achievement `%` + exact reason for any gap `< 100%`.
   2. **موقف الخطة (`Plan Progress`):** *(When part of a larger plan)* Plan goal + plan KPIs + **Completed / Total / Remaining** (`X` of `Y`, `Z` remaining).
   3. **مراجعة الـ KPIs:** Compact table (`KPI` | `المستهدف` | `الفعلي` | `الحالة: اتحقق ✅ / جزئي ⚠️ / متحققش ❌`) backed by fresh verification proof (including `Operational Validation Card` / `Dual-Track Eval` outputs when applicable).
   4. **ملخص التنفيذ والـ Workflow:** Brief summary of what the team did + actual step order from intake to delivery, honestly noting any errors, retries, or extra steps.
   5. **المهارات المستخدمة (`Skills`):** Every skill actually invoked + **why chosen** + fit rating (`مناسبة` / `ناقصة` / `زائدة`).
   6. **المفيد مقابل غير المفيد (`Signal vs Noise`):** What delivered real value vs. fluff, repetition, low-value instructions, or gaps needing improvement.
   - *(Optional closing line: **`القرار المطلوب`** — include ONLY when an explicit approval gate or founder decision is needed.)*

## Permanent Core Rules
- **Strict Market Role:** `market_role = 'local_battlefield'` **ONLY** when `governorate == 'Ismailia'`; all other governorates = `'inspiration_lab'`.
- **Non-Destructive Upsert:** Never overwrite non-empty comments, colors, reels, or `human_screenshot` data with `[]` or nulls.
- **100% Evidence Rule:** Every insight must trace to scraped data or owner input — zero fabricated assumptions.
- **Auto-Documentation & `pon-hub` Sync:** No task is complete until its `Doc-Sync Map` files are updated and `scripts/sync_pon_hub.py` runs.
- **Approval-Gated GitHub Push (Safety Valve):** NEVER execute `git push` to `main` (Vercel Auto-Deploy), sensitive/destructive DB operations (`TRUNCATE` / `DELETE` / `DDL` / `RLS` / `auth.users`), or any external client message without **explicit founder approval**. Routine operational inserts/syncs inside an approved mission may run normally (prefer `--dry-run` where available). Run `scripts/sync_pon_hub.py` only when docs or hub files are modified. **Safety Valve:** Never push unverified/broken changes, and always verify `git status --short` excludes secrets and local runtime state (`.env`, `.chrome_profile/`, `backups/`, cookies).
- **Smart Model Routing & Quota Protection (`T31`):** Before any task, recommend the cheapest capable model tier: **`Flash/Lite`** for routine OCR, docs, small fixes, and status checks; **`Pro/High`** only for complex architecture, multi-file debugging, or strategy synthesis. Inside Python scripts, `scripts/gemini_client.py` automatically routes by `task_type` (`light` / `vision` / `synthesis`), tracks session tokens/fallbacks, and puts any `429`/overloaded model on a `120s` cooldown circuit breaker.
- **Secret Safety:** Never print, log, or commit `.env` secret values, API keys, or browser cookies; keep heavy reference details in `docs/`.
