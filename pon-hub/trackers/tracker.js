/* Power of Now OS — Agent 2 Audit & Evolution Interactive Tracker
 * Pure vanilla JS (zero dependencies, zero cross-coupling to other apps — T29).
 */
(function () {
  "use strict";

  const CFG = Object.assign({
    agentId: "agent_2",
    agentLabel: "Agent 2",
    schemaVersion: "v1",
    storageKey: "pon_hub_tracker:v1:agent_2",
    seedGlobal: "AGENT2_TRACKER_SEED",
    exportFilename: "${CFG.exportFilename}",
    backupPrefix: "agent2-tracker-backup"
  }, window.PON_TRACKER_CONFIG || {});
  const STORAGE_KEY = CFG.storageKey;
  function getSeed() { return deepClone(window[CFG.seedGlobal]); }

  const STATUS_META = {
    pending: { label: "معلّق", cls: "" },
    in_progress: { label: "قيد التنفيذ", cls: "teal" },
    review: { label: "جاهز للمراجعة", cls: "warn" },
    done: { label: "مكتمل", cls: "ok" }
  };

  const PIPELINE_META = {
    awaiting_url: { label: "بانتظار تأكيد الرابط", cls: "coral" },
    agent1_done: { label: "تم سحب Agent 1", cls: "info" },
    round1_done: { label: "تم تثبيت جولة 1", cls: "teal" },
    round2_done: { label: "اكتملت جولة 2", cls: "ok" }
  };

  const CHECK_META = {
    unrated: { label: "لم يُفحص بعد", cls: "" },
    ok: { label: "سليم", cls: "ok" },
    partial: { label: "جزئي", cls: "warn" },
    gap: { label: "فجوة", cls: "bad" }
  };

  const SKILL_STATUS_META = {
    unrated: { label: "لم يُفحص", cls: "" },
    strong: { label: "قوية", cls: "ok" },
    needs_upgrade: { label: "تحتاج تطوير", cls: "warn" },
    critical_gap: { label: "فجوة حرجة", cls: "bad" }
  };

  const APPROVAL_META = {
    pending_review: { label: "بانتظار موافقتك ⛔", cls: "coral" },
    approved: { label: "معتمد", cls: "ok" },
    needs_revision: { label: "يحتاج تعديل", cls: "warn" },
    rejected: { label: "مرفوض", cls: "bad" }
  };

  const VIEW_TITLES = {
    overview: "لوحة القيادة والمسار",
    pillars: "فحص المحاور الثلاثة",
    extractions: "الاستخراج وبوابة الموافقة ⛔",
    scorecard: "بطاقة تقييم البراندات",
    compare: "مقارنة قبل وبعد (Delta)",
    export: "مزامنة وتصدير التقرير",
    db_improvements: "قاعدة التحسينات ومراجع [PON]"
  };

  const ui = {
    view: "overview",
    globalRound: "round1",
    phaseFilter: "all",
    taskStatusFilter: "all",
    pillarTab: "agent",
    extractionFilter: "all",
    selectedBrandId: "",
    scorecardRound: "round1",
    compareSectorFilter: "all",
    compareLayerAFilter: "all",
    dbTeamFilter: "all",
    dbRefCategoryFilter: "all",
    dbLoading: false,
    dbError: "",
    dbLoaded: false,
    dbImprovements: [],
    dbPonRefs: [],
    modalCloseHandler: null
  };

  function deepClone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function todayIso() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function escapeHtml(val) {
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatNum(num, digits) {
    if (num == null || Number.isNaN(num)) return "—";
    return Number(num).toFixed(digits == null ? 1 : digits);
  }

  function formatDelta(val) {
    if (val == null || Number.isNaN(val)) return `<span class="delta-flat">—</span>`;
    const rounded = Math.round(val * 10) / 10;
    if (rounded > 0) return `<span class="delta-pos">+${rounded.toFixed(1)}</span>`;
    if (rounded < 0) return `<span class="delta-neg">${rounded.toFixed(1)}</span>`;
    return `<span class="delta-flat">0.0</span>`;
  }

  function formatDeltaPlain(val) {
    if (val == null || Number.isNaN(val)) return "—";
    const rounded = Math.round(val * 10) / 10;
    if (rounded > 0) return `+${rounded.toFixed(1)}`;
    return rounded.toFixed(1);
  }

  function mergeWithSeed(saved) {
    const seed = getSeed();
    if (!saved || typeof saved !== "object") return seed;
    if (saved.meta) seed.meta = Object.assign(seed.meta, saved.meta);
    if (Array.isArray(saved.tasks) && saved.tasks.length) seed.tasks = saved.tasks;
    if (Array.isArray(saved.brands) && saved.brands.length) seed.brands = saved.brands;
    if (saved.pillars && typeof saved.pillars === "object") {
      if (saved.pillars.agent) seed.pillars.agent = Object.assign(seed.pillars.agent, saved.pillars.agent);
      if (saved.pillars.workflow) seed.pillars.workflow = Object.assign(seed.pillars.workflow, saved.pillars.workflow);
      if (Array.isArray(saved.pillars.milestones) && saved.pillars.milestones.length) {
        seed.pillars.milestones = saved.pillars.milestones;
      }
      if (Array.isArray(saved.pillars.onDemandSkills)) {
        seed.pillars.onDemandSkills = saved.pillars.onDemandSkills;
      }
    }
    if (Array.isArray(saved.extractions)) seed.extractions = saved.extractions;
    return seed;
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return getSeed();
      const parsed = JSON.parse(raw);
      // Enforce strict schema_version + agent_id namespace isolation (T29-v2)
      if (!parsed || typeof parsed !== "object" || parsed.schema_version !== CFG.schemaVersion || parsed.agent_id !== CFG.agentId || !parsed.data || typeof parsed.data !== "object") {
        return getSeed();
      }
      return mergeWithSeed(parsed.data);
    } catch (_err) {
      return getSeed();
    }
  }

  let state = loadState();
  if (!ui.selectedBrandId && state.brands && state.brands.length) ui.selectedBrandId = state.brands[0].id;

  function saveState(msg) {
    state.meta.updatedAt = todayIso();
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ schema_version: CFG.schemaVersion, agent_id: CFG.agentId, updated_at: state.meta.updatedAt, data: state }));
      const pill = document.getElementById("save-status");
      if (pill) pill.textContent = `محفوظ ${state.meta.updatedAt}`;
    } catch (_err) {
      showToast("تعذّر الحفظ في المتصفح (تحقق من مساحة التخزين).");
      return;
    }
    if (msg) showToast(msg);
  }

  function showToast(text) {
    const region = document.getElementById("toast-region");
    if (!region) return;
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = text;
    region.appendChild(el);
    setTimeout(() => {
      el.remove();
    }, 2600);
  }

  /* ---------- Computed Metrics ---------- */
  function computeLayerA(brand, roundKey) {
    const la = (brand[roundKey] && brand[roundKey].layerA) || {};
    const keys = state.layerACriteria.map((c) => c.id);
    let passCount = 0;
    let failCount = 0;
    let ratedCount = 0;
    keys.forEach((k) => {
      if (la[k] === "pass") {
        passCount++;
        ratedCount++;
      } else if (la[k] === "fail") {
        failCount++;
        ratedCount++;
      }
    });
    let verdict = "unrated";
    let label = "لم يُفحص";
    let cls = "";
    if (failCount > 0) {
      verdict = "fail";
      label = `رسوب (${passCount}/${keys.length})`;
      cls = "bad";
    } else if (passCount === keys.length) {
      verdict = "pass";
      label = `نجاح (${passCount}/${keys.length})`;
      cls = "ok";
    } else if (ratedCount > 0) {
      verdict = "partial";
      label = `قيد الفحص (${ratedCount}/${keys.length})`;
      cls = "warn";
    }
    return { verdict, label, cls, passCount, failCount, ratedCount, total: keys.length };
  }

  function computeLayerB(brand, roundKey) {
    const lb = (brand[roundKey] && brand[roundKey].layerB) || {};
    const keys = state.layerBCriteria.map((c) => c.id);
    const scores = [];
    keys.forEach((k) => {
      const s = lb[k] && lb[k].score;
      if (typeof s === "number" && s >= 1 && s <= 5) scores.push(s);
    });
    const sum = scores.reduce((a, b) => a + b, 0);
    const avg = scores.length ? sum / scores.length : null;
    return { sum, max: keys.length * 5, avg, ratedCount: scores.length, total: keys.length };
  }

  function computeCohortStats() {
    const doneTasks = state.tasks.filter((t) => t.status === "done").length;
    const totalTasks = state.tasks.length;
    const progressPct = totalTasks ? Math.round((doneTasks / totalTasks) * 100) : 0;

    const r1Scores = state.brands.map((b) => computeLayerB(b, "round1").avg).filter((v) => v != null);
    const r2Scores = state.brands.map((b) => computeLayerB(b, "round2").avg).filter((v) => v != null);
    const r1Avg = r1Scores.length ? r1Scores.reduce((a, b) => a + b, 0) / r1Scores.length : null;
    const r2Avg = r2Scores.length ? r2Scores.reduce((a, b) => a + b, 0) / r2Scores.length : null;

    const r1AuditedBrands = state.brands.filter(
      (b) => computeLayerA(b, "round1").ratedCount > 0 || computeLayerB(b, "round1").ratedCount > 0
    ).length;
    const r2AuditedBrands = state.brands.filter(
      (b) => computeLayerA(b, "round2").ratedCount > 0 || computeLayerB(b, "round2").ratedCount > 0
    ).length;

    const r1LayerAPass = state.brands.filter((b) => computeLayerA(b, "round1").verdict === "pass").length;
    const r2LayerAPass = state.brands.filter((b) => computeLayerA(b, "round2").verdict === "pass").length;

    const pendingExtractions = state.extractions.filter((e) => e.approvalStatus === "pending_review").length;
    const approvedExtractions = state.extractions.filter((e) => e.approvalStatus === "approved").length;
    const appliedExtractions = state.extractions.filter((e) => e.approvalStatus === "approved" && e.appliedInA208).length;

    const openGapsAgent = (state.pillars.agent.gaps || []).filter((g) => !g.resolved).length;
    const openGapsWf = (state.pillars.workflow.gaps || []).filter((g) => !g.resolved).length;
    let flaggedSkills = 0;
    state.pillars.milestones.forEach((m) => {
      m.skills.forEach((s) => {
        if (s.status === "needs_upgrade" || s.status === "critical_gap") flaggedSkills++;
      });
    });

    const newBrandsAwaiting = state.brands.filter((b) => b.pipelineStage === "awaiting_url").length;

    return {
      doneTasks,
      totalTasks,
      progressPct,
      r1Avg,
      r2Avg,
      r1AuditedBrands,
      r2AuditedBrands,
      r1LayerAPass,
      r2LayerAPass,
      pendingExtractions,
      approvedExtractions,
      appliedExtractions,
      openGapsAgent,
      openGapsWf,
      flaggedSkills,
      totalOpenFindings: openGapsAgent + openGapsWf + flaggedSkills,
      newBrandsAwaiting
    };
  }

  function updateBadges() {
    const s = computeCohortStats();
    document.getElementById("badge-overview").textContent = `${s.doneTasks}/${s.totalTasks}`;
    document.getElementById("badge-pillars").textContent = `${s.totalOpenFindings} فجوة`;
    document.getElementById("badge-pillars").style.direction = "rtl";
    document.getElementById("badge-extractions").textContent = `${s.pendingExtractions}`;
    const auditedCount = ui.globalRound === "round1" ? s.r1AuditedBrands : s.r2AuditedBrands;
    document.getElementById("badge-scorecard").textContent = `${auditedCount}/${state.brands.length}`;
    const dbBadge = document.getElementById("badge-db");
    if (dbBadge) dbBadge.textContent = ui.dbLoaded ? String(ui.dbImprovements.length) : "DB";
    document.getElementById("badge-compare").textContent =
      s.r1Avg != null && s.r2Avg != null ? formatDeltaPlain(s.r2Avg - s.r1Avg) : "R1/R2";

    document.getElementById("breadcrumb-current").textContent = VIEW_TITLES[ui.view] || "";
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === ui.view);
    });
    document.querySelectorAll("[data-global-round]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.globalRound === ui.globalRound);
    });
  }

  function createEmptyBrand(name, sector) {
    const emptyLB = {};
    state.layerBCriteria.forEach((c) => {
      emptyLB[c.id] = { score: null, note: "" };
    });
    const emptyLA = {};
    state.layerACriteria.forEach((c) => {
      emptyLA[c.id] = null;
    });
    const slug =
      name
        .toLowerCase()
        .replace(/[^a-z0-9\u0600-\u06FF]+/g, "-")
        .replace(/^-+|-+$/g, "") || `brand-${Date.now()}`;
    return {
      id: `${slug}-${Math.floor(Math.random() * 1000)}`,
      name,
      sector,
      subSector: "جديد",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "awaiting_url",
      urls: { fb: "", ig: "", tt: "" },
      notes: "",
      round1: { layerA: deepClone(emptyLA), layerB: deepClone(emptyLB), deltaSummary: "" },
      round2: { layerA: deepClone(emptyLA), layerB: deepClone(emptyLB), deltaSummary: "" }
    };
  }

  /* ---------- Pure-SVG Charts ---------- */
  function renderBrandComparisonSvg() {
    const width = 760;
    const height = 270;
    const padL = 44;
    const padR = 20;
    const padT = 22;
    const padB = 58;
    const plotW = width - padL - padR;
    const plotH = height - padT - padB;
    const count = state.brands.length || 1;
    const slotW = plotW / count;
    const barW = Math.min(24, Math.max(12, (slotW - 22) / 2));

    let grid = "";
    for (let v = 0; v <= 5; v++) {
      const y = padT + plotH - (v / 5) * plotH;
      grid += `<line x1="${padL}" y1="${y}" x2="${width - padR}" y2="${y}" stroke="#E2E8F0" stroke-dasharray="${v === 0 ? "none" : "4 4"}" />`;
      grid += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-size="11" fill="#64748B" font-family="IBM Plex Mono, monospace">${v}</text>`;
    }

    let bars = "";
    let hasAnyScore = false;
    state.brands.forEach((b, i) => {
      const r1 = computeLayerB(b, "round1").avg;
      const r2 = computeLayerB(b, "round2").avg;
      if (r1 != null || r2 != null) hasAnyScore = true;
      const cx = padL + i * slotW + slotW / 2;

      const h1 = r1 != null ? (r1 / 5) * plotH : 0;
      const y1 = padT + plotH - h1;
      const h2 = r2 != null ? (r2 / 5) * plotH : 0;
      const y2 = padT + plotH - h2;

      if (r1 != null) {
        bars += `<rect x="${cx - barW - 2}" y="${y1}" width="${barW}" height="${h1}" rx="4" fill="#94A3B8"><title>${escapeHtml(b.name)} — جولة 1: ${r1.toFixed(1)}</title></rect>`;
        bars += `<text x="${cx - barW / 2 - 2}" y="${y1 - 4}" text-anchor="middle" font-size="9.5" fill="#475569" font-family="IBM Plex Mono, monospace">${r1.toFixed(1)}</text>`;
      } else {
        bars += `<rect x="${cx - barW - 2}" y="${padT + plotH - 4}" width="${barW}" height="4" rx="2" fill="#E2E8F0"></rect>`;
      }

      if (r2 != null) {
        bars += `<rect x="${cx + 2}" y="${y2}" width="${barW}" height="${h2}" rx="4" fill="#0F5C6E"><title>${escapeHtml(b.name)} — جولة 2: ${r2.toFixed(1)}</title></rect>`;
        bars += `<text x="${cx + barW / 2 + 2}" y="${y2 - 4}" text-anchor="middle" font-size="9.5" fill="#0F5C6E" font-weight="700" font-family="IBM Plex Mono, monospace">${r2.toFixed(1)}</text>`;
      } else {
        bars += `<rect x="${cx + 2}" y="${padT + plotH - 4}" width="${barW}" height="4" rx="2" fill="#E2E8F0"></rect>`;
      }

      const shortName = b.name.length > 12 ? b.name.split(" ")[0] : b.name;
      bars += `<text x="${cx}" y="${height - 28}" text-anchor="middle" font-size="11" fill="#0F172A" font-weight="600" direction="ltr">${escapeHtml(shortName)}</text>`;
      bars += `<text x="${cx}" y="${height - 12}" text-anchor="middle" font-size="10" fill="#64748B">${escapeHtml(b.sector)}</text>`;
    });

    const emptyNotice = !hasAnyScore
      ? `<text x="${padL + plotW / 2}" y="${padT + plotH / 2}" text-anchor="middle" font-size="13" fill="#64748B" font-weight="600">لم تُسجَّل درجات بعد — ابدأ التقييم من تبويب «بطاقة تقييم البراندات»</text>`
      : "";

    return `
      <div class="chart-wrap">
        <svg viewBox="0 0 ${width} ${height}" width="100%" direction="ltr" style="min-width:460px; display:block;" role="img" aria-label="مقارنة متوسط درجات الوكالة بين جولة 1 وجولة 2 للبراندات">
          ${grid}
          ${bars}
          ${emptyNotice}
        </svg>
      </div>
      <div class="chart-legend">
        <span class="legend-item"><span class="legend-swatch" style="background:#94A3B8"></span> جولة 1 (Baseline)</span>
        <span class="legend-item"><span class="legend-swatch" style="background:#0F5C6E"></span> جولة 2 (Post-Upgrade)</span>
        <span class="legend-item"><span class="legend-swatch" style="background:#E2E8F0"></span> لم يُفحص بعد</span>
      </div>
    `;
  }

  function renderCriteriaComparisonBars() {
    const rows = state.layerBCriteria.map((c) => {
      const r1Vals = state.brands
        .map((b) => b.round1.layerB[c.id] && b.round1.layerB[c.id].score)
        .filter((v) => typeof v === "number");
      const r2Vals = state.brands
        .map((b) => b.round2.layerB[c.id] && b.round2.layerB[c.id].score)
        .filter((v) => typeof v === "number");
      const r1 = r1Vals.length ? r1Vals.reduce((a, b) => a + b, 0) / r1Vals.length : null;
      const r2 = r2Vals.length ? r2Vals.reduce((a, b) => a + b, 0) / r2Vals.length : null;
      const delta = r1 != null && r2 != null ? r2 - r1 : null;
      return { criterion: c, r1, r2, delta };
    });

    return `
      <div class="stack-md">
        ${rows
          .map((r) => {
            const w1 = r.r1 != null ? (r.r1 / 5) * 100 : 0;
            const w2 = r.r2 != null ? (r.r2 / 5) * 100 : 0;
            return `
              <div style="display:flex; flex-direction:column; gap:5px; padding:10px 12px; border-radius:10px; border:1px solid var(--border-subtle); background:var(--bg-surface-muted);">
                <div class="row-between">
                  <strong style="font-size:13px;">${escapeHtml(r.criterion.shortTitle)}</strong>
                  <div class="row-wrap" style="font-size:12px;">
                    <span class="mono" style="color:#475569;">R1: ${formatNum(r.r1)}</span>
                    <span class="mono" style="color:#0F5C6E; font-weight:700;">R2: ${formatNum(r.r2)}</span>
                    <span>Δ ${formatDelta(r.delta)}</span>
                  </div>
                </div>
                <div style="display:flex; flex-direction:column; gap:4px;">
                  <div style="height:8px; background:#E2E8F0; border-radius:999px; overflow:hidden;">
                    <div style="height:100%; width:${w1}%; background:#94A3B8; border-radius:999px;"></div>
                  </div>
                  <div style="height:8px; background:#E2E8F0; border-radius:999px; overflow:hidden;">
                    <div style="height:100%; width:${w2}%; background:#0F5C6E; border-radius:999px;"></div>
                  </div>
                </div>
              </div>
            `;
          })
          .join("")}
      </div>
    `;
  }

  function renderMilestoneHealthBars() {
    const html = state.pillars.milestones
      .map((m) => {
        const vals = Object.values(m.sectorRatings || {}).filter((v) => typeof v === "number");
        const avg = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
        const pct = avg != null ? (avg / 5) * 100 : 0;
        const barColor =
          avg == null ? "#CBD5E1" : avg >= 4 ? "#059669" : avg >= 3 ? "#0F5C6E" : avg >= 2 ? "#D97706" : "#E11D48";
        const critical = m.skills.filter((s) => s.status === "critical_gap").length;
        const upgrade = m.skills.filter((s) => s.status === "needs_upgrade").length;
        return `
          <div style="display:flex; flex-direction:column; gap:5px; padding:10px 12px; border:1px solid var(--border-subtle); border-radius:10px; background:var(--bg-surface-muted);">
            <div class="row-between">
              <span style="font-size:12.5px; font-weight:700;">${escapeHtml(m.id)} — ${escapeHtml(m.name.split("—")[1] || m.name)}</span>
              <span class="mono" style="font-size:12px; font-weight:700; color:${barColor === "#CBD5E1" ? "#64748B" : barColor};">
                ${avg != null ? `${avg.toFixed(1)}/5` : "غير مقيّم"}
              </span>
            </div>
            <div style="height:9px; background:#E2E8F0; border-radius:999px; overflow:hidden;">
              <div style="height:100%; width:${pct}%; background:${barColor}; border-radius:999px;"></div>
            </div>
            <div class="row-wrap" style="font-size:11px; color:var(--ink-muted);">
              <span>${m.skills.length} مهارات</span>
              ${upgrade ? `<span class="badge warn">${upgrade} تحتاج تطوير</span>` : ""}
              ${critical ? `<span class="badge bad">${critical} فجوة حرجة</span>` : ""}
            </div>
          </div>
        `;
      })
      .join("");
    return `<div class="stack-sm">${html}</div>`;
  }

  /* ---------- Views ---------- */
  function renderOverview() {
    const s = computeCohortStats();
    const activePhaseObj = state.phases.find((p) => {
      const pTasks = state.tasks.filter((t) => t.phaseId === p.id);
      return pTasks.some((t) => t.status !== "done");
    }) || state.phases[state.phases.length - 1];

    const filteredTasks = state.tasks.filter((t) => {
      if (ui.phaseFilter !== "all" && t.phaseId !== ui.phaseFilter) return false;
      if (ui.taskStatusFilter !== "all" && t.status !== ui.taskStatusFilter) return false;
      return true;
    });

    const phaseCards = state.phases
      .map((p) => {
        const pTasks = state.tasks.filter((t) => t.phaseId === p.id);
        const done = pTasks.filter((t) => t.status === "done").length;
        const pct = pTasks.length ? Math.round((done / pTasks.length) * 100) : 0;
        const isActive = activePhaseObj && activePhaseObj.id === p.id;
        return `
          <div class="phase-box ${isActive ? "active" : ""}">
            <div class="row-between">
              <span class="phase-code">${escapeHtml(p.code)}</span>
              ${isActive ? `<span class="badge teal">المرحلة النشطة</span>` : `<span class="badge">${done}/${pTasks.length}</span>`}
            </div>
            <div class="phase-title">${escapeHtml(p.name)}</div>
            <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>
            <div class="phase-meta">
              <span>${done} مكتمل من ${pTasks.length}</span>
              <span class="mono">${pct}%</span>
            </div>
          </div>
        `;
      })
      .join("");

    const taskRows = filteredTasks
      .map((t) => {
        const st = STATUS_META[t.status] || STATUS_META.pending;
        const phase = state.phases.find((p) => p.id === t.phaseId);
        return `
          <tr>
            <td><span class="mono" style="font-weight:700; color:var(--teal);">${escapeHtml(t.id)}</span></td>
            <td>
              <div style="font-weight:700; color:var(--ink-primary);">
                ${escapeHtml(t.title)}
                ${t.gate ? `<span class="badge coral" style="margin-inline-start:6px;">⛔ بوابة موافقة</span>` : ""}
              </div>
              <div class="muted">${escapeHtml(t.description)}</div>
              ${t.evidenceNote ? `<div style="font-size:11.5px; color:var(--teal); margin-top:3px;">الدليل: ${escapeHtml(t.evidenceNote)}</div>` : ""}
            </td>
            <td><span class="badge">${escapeHtml(phase ? phase.code : t.phaseId)}</span></td>
            <td>
              <select class="task-status-select" data-task-id="${escapeHtml(t.id)}" style="min-width:130px;" aria-label="حالة المهمة ${escapeHtml(t.id)}">
                <option value="pending" ${t.status === "pending" ? "selected" : ""}>معلّق</option>
                <option value="in_progress" ${t.status === "in_progress" ? "selected" : ""}>قيد التنفيذ</option>
                <option value="review" ${t.status === "review" ? "selected" : ""}>جاهز للمراجعة</option>
                <option value="done" ${t.status === "done" ? "selected" : ""}>مكتمل ✅</option>
              </select>
            </td>
            <td>
              <button type="button" class="btn btn-sm" data-edit-task="${escapeHtml(t.id)}">تعديل</button>
            </td>
          </tr>
        `;
      })
      .join("");

    const brandTiles = state.brands
      .map((b) => {
        const pm = PIPELINE_META[b.pipelineStage] || PIPELINE_META.awaiting_url;
        const r1A = computeLayerA(b, "round1");
        const r1B = computeLayerB(b, "round1");
        const r2B = computeLayerB(b, "round2");
        return `
          <div class="brand-tile">
            <div class="brand-tile-head">
              <div>
                <div class="brand-tile-name">${escapeHtml(b.name)}</div>
                <div class="brand-tile-sub">${escapeHtml(b.sector)} · ${escapeHtml(b.subSector)}</div>
              </div>
              <span class="badge ${pm.cls}">${escapeHtml(pm.label)}</span>
            </div>
            <div class="brand-tile-stats">
              <div>
                <span class="stat-k">جولة 1 (الوكالة)</span>
                <span class="stat-v">${r1B.avg != null ? `${r1B.avg.toFixed(1)}/5` : "—"}</span>
              </div>
              <div>
                <span class="stat-k">جولة 2 (الوكالة)</span>
                <span class="stat-v">${r2B.avg != null ? `${r2B.avg.toFixed(1)}/5` : "—"}</span>
              </div>
              <div>
                <span class="stat-k">حواجز الأمان R1</span>
                <span class="badge ${r1A.cls}" style="font-size:10.5px; margin-top:2px;">${escapeHtml(r1A.label)}</span>
              </div>
              <div>
                <span class="stat-k">التغيير Δ</span>
                <div style="margin-top:2px;">${r1B.avg != null && r2B.avg != null ? formatDelta(r2B.avg - r1B.avg) : `<span class="delta-flat">—</span>`}</div>
              </div>
            </div>
            <div class="row-between">
              <button type="button" class="btn btn-sm btn-teal" data-open-scorecard="${escapeHtml(b.id)}">تقييم</button>
              <button type="button" class="btn btn-sm" data-edit-brand="${escapeHtml(b.id)}">بيانات / روابط</button>
            </div>
          </div>
        `;
      })
      .join("");

    return `
      <section class="hero-bento">
        <div class="hero-text">
          <h2 class="hero-title">${escapeHtml(state.meta.title)}</h2>
          <p class="hero-desc">${escapeHtml(state.meta.subtitle)}</p>
        </div>
        <div class="hero-actions">
          <button type="button" class="btn btn-cta" data-goto-view="extractions">⛔ بوابة الموافقة (${s.pendingExtractions})</button>
          <button type="button" class="btn btn-teal" data-goto-view="scorecard">فتح بطاقة التقييم</button>
          <button type="button" class="btn" id="btn-add-brand-hero">+ إضافة براند</button>
        </div>
      </section>

      <section class="kpi-grid">
        <div class="kpi-card accent-teal">
          <span class="kpi-label">تقدم خطة التنفيذ (A2-01 – A2-10)</span>
          <span class="kpi-value">${s.progressPct}%</span>
          <div class="progress-track"><div class="progress-fill" style="width:${s.progressPct}%"></div></div>
          <span class="kpi-foot">${s.doneTasks} مكتمل من ${s.totalTasks} مهام</span>
        </div>
        <div class="kpi-card accent-teal">
          <span class="kpi-label">البراندات الـ ${state.brands.length} (Ismailia Cohort)</span>
          <span class="kpi-value">${state.brands.length - s.newBrandsAwaiting}/${state.brands.length}</span>
          <span class="kpi-foot">${s.newBrandsAwaiting > 0 ? `${s.newBrandsAwaiting} براندات جديدة بانتظار تأكيد الروابط` : "جميع البراندات مسحوبة وجاهزة"}</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">متوسط قوة الوكالة (Layer B)</span>
          <span class="kpi-value">${s.r2Avg != null ? formatNum(s.r2Avg) : formatNum(s.r1Avg)}</span>
          <span class="kpi-foot">R1: <span class="mono">${formatNum(s.r1Avg)}</span> · R2: <span class="mono">${formatNum(s.r2Avg)}</span> · Δ ${formatDelta(s.r1Avg != null && s.r2Avg != null ? s.r2Avg - s.r1Avg : null)}</span>
        </div>
        <div class="kpi-card accent-coral">
          <span class="kpi-label">⛔ بوابة موافقة النصوص (A2-07)</span>
          <span class="kpi-value">${s.pendingExtractions}</span>
          <span class="kpi-foot">${s.approvedExtractions} معتمد · ${s.appliedExtractions} مطبّق في A2-08</span>
        </div>
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">مراحل التطوير الـ 4</h3>
            <p class="card-sub">المرحلة النشطة الآن: <strong>${escapeHtml(activePhaseObj ? activePhaseObj.name : "")}</strong></p>
          </div>
          <span class="badge teal">20 مهارة · 6 محطات</span>
        </div>
        <div class="phase-strip">${phaseCards}</div>
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">جدول خطة التنفيذ الحي (A2-01 – A2-10)</h3>
            <p class="card-sub">غيّر حالة أي مهمة أو أضف الدليل الفعلي — يُحدَّث ملف <code>${CFG.exportFilename}</code> تلقائياً في تبويب التصدير.</p>
          </div>
          <div class="filter-bar">
            <select id="filter-phase" style="width:auto;" aria-label="تصفية حسب المرحلة">
              <option value="all" ${ui.phaseFilter === "all" ? "selected" : ""}>كل المراحل</option>
              ${state.phases.map((p) => `<option value="${p.id}" ${ui.phaseFilter === p.id ? "selected" : ""}>${escapeHtml(p.code)}</option>`).join("")}
            </select>
            <select id="filter-task-status" style="width:auto;" aria-label="تصفية حسب الحالة">
              <option value="all" ${ui.taskStatusFilter === "all" ? "selected" : ""}>كل الحالات</option>
              <option value="pending" ${ui.taskStatusFilter === "pending" ? "selected" : ""}>معلّق</option>
              <option value="in_progress" ${ui.taskStatusFilter === "in_progress" ? "selected" : ""}>قيد التنفيذ</option>
              <option value="review" ${ui.taskStatusFilter === "review" ? "selected" : ""}>جاهز للمراجعة</option>
              <option value="done" ${ui.taskStatusFilter === "done" ? "selected" : ""}>مكتمل</option>
            </select>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>المهمة والدليل</th>
                <th>المرحلة</th>
                <th>الحالة</th>
                <th>إجراء</th>
              </tr>
            </thead>
            <tbody>${taskRows || `<tr><td colspan="5" style="text-align:center; color:var(--ink-muted);">لا توجد مهام مطابقة للفلتر الحالي.</td></tr>`}</tbody>
          </table>
        </div>
      </section>

      <section class="grid-asymmetric">
        <div class="bento-card">
          <div class="card-header">
            <div>
              <h3 class="card-title">مقارنة سريعة: جولة 1 vs جولة 2 (Layer B)</h3>
              <p class="card-sub">متوسط المعايير الـ 6 لقوة وكالة التسويق لكل براند (من 1 إلى 5).</p>
            </div>
            <button type="button" class="btn btn-sm" data-goto-view="compare">التقرير الكامل</button>
          </div>
          ${renderBrandComparisonSvg()}
        </div>
        <div class="bento-card">
          <div class="card-header">
            <div>
              <h3 class="card-title">صحة المحطات الـ 6 (M1–M6)</h3>
              <p class="card-sub">متوسط تقييم كل محطة عبر القطاعات الثلاثة (مطاعم / كافيهات / ملابس).</p>
            </div>
            <button type="button" class="btn btn-sm" data-goto-view="pillars">فحص المحاور</button>
          </div>
          ${renderMilestoneHealthBars()}
        </div>
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">دفعة الـ ${state.brands.length} براندات (Cohort Board)</h3>
            <p class="card-sub">4 براندات مسحوبة بـ Agent 1 + 3 براندات جديدة بانتظار تأكيد الروابط في <code>A2-02</code>.</p>
          </div>
          <span class="badge">صفر درجات مخترعة</span>
        </div>
        <div class="brands-grid">${brandTiles}</div>
      </section>
    `;
  }

  function renderPillarChecksAndGaps(pillarKey) {
    const pillar = state.pillars[pillarKey];
    const checksHtml = pillar.checks
      .map((c) => {
        const cm = CHECK_META[c.status] || CHECK_META.unrated;
        return `
          <div class="check-item">
            <div class="check-top">
              <div style="flex:1; min-width:220px;">
                <div class="check-title">${escapeHtml(c.label)}</div>
                <p class="check-q">${escapeHtml(c.question)}</p>
              </div>
              <select class="pillar-check-status" data-pillar="${pillarKey}" data-check-id="${escapeHtml(c.id)}" style="width:140px;" aria-label="حالة البند ${escapeHtml(c.label)}">
                <option value="unrated" ${c.status === "unrated" ? "selected" : ""}>لم يُفحص بعد</option>
                <option value="ok" ${c.status === "ok" ? "selected" : ""}>سليم ✅</option>
                <option value="partial" ${c.status === "partial" ? "selected" : ""}>جزئي ⚠️</option>
                <option value="gap" ${c.status === "gap" ? "selected" : ""}>فجوة ❌</option>
              </select>
            </div>
            <div class="field">
              <label for="cnote-${escapeHtml(c.id)}">ملاحظة / دليل الفحص</label>
              <textarea id="cnote-${escapeHtml(c.id)}" class="pillar-check-note" data-pillar="${pillarKey}" data-check-id="${escapeHtml(c.id)}" placeholder="اكتب الدليل المرصود من تجربة الـ 7 براندات...">${escapeHtml(c.note)}</textarea>
            </div>
            <div class="row-wrap"><span class="badge ${cm.cls}">${escapeHtml(cm.label)}</span></div>
          </div>
        `;
      })
      .join("");

    const gaps = pillar.gaps || [];
    const gapsHtml = gaps.length
      ? gaps
          .map(
            (g) => `
          <div class="check-item" style="background:${g.resolved ? "var(--ok-bg)" : "var(--bad-bg)"}; border-color:${g.resolved ? "var(--ok-border)" : "var(--bad-border)"};">
            <div class="row-between">
              <div>
                <strong>${escapeHtml(g.title)}</strong>
                ${g.severity ? `<span class="badge ${g.severity === "high" ? "bad" : g.severity === "medium" ? "warn" : ""}" style="margin-inline-start:6px;">${g.severity === "high" ? "عالية" : g.severity === "medium" ? "متوسطة" : "بسيطة"}</span>` : ""}
              </div>
              <div class="row-wrap">
                <button type="button" class="btn btn-sm" data-toggle-gap="${escapeHtml(g.id)}" data-pillar="${pillarKey}">${g.resolved ? "إعادة فتح" : "تم الحل"}</button>
                <button type="button" class="btn btn-sm btn-danger" data-delete-gap="${escapeHtml(g.id)}" data-pillar="${pillarKey}">حذف</button>
              </div>
            </div>
            ${g.evidence ? `<div style="font-size:12.5px; color:var(--ink-secondary);">الدليل: ${escapeHtml(g.evidence)}</div>` : ""}
            ${g.targetFile ? `<div class="muted">الملف المستهدف: <code>${escapeHtml(g.targetFile)}</code></div>` : ""}
          </div>
        `
          )
          .join("")
      : `<div class="empty-state"><div class="empty-title">لا توجد فجوات مسجّلة في هذا المحور بعد</div><div class="empty-sub">تُضاف الفجوات في الخطوة A2-05 بناءً على دليل فعلي من تجربة الـ 7 براندات.</div></div>`;

    return `
      <div class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">${escapeHtml(pillar.title)}</h3>
            <p class="card-sub">${escapeHtml(pillar.subtitle)}</p>
          </div>
          <button type="button" class="btn btn-teal btn-sm" data-add-gap="${pillarKey}">+ تسجيل فجوة بالدليل</button>
        </div>
        ${
          pillarKey === "workflow"
            ? `<div style="margin-bottom:14px;">
                 <div class="muted" style="margin-bottom:6px; font-weight:700;">مسار تسليم الداتا القياسي (Handoff Chain):</div>
                 <div class="handoff-flow">
                   ${pillar.handoffChain
                     .map(
                       (n, idx) => `
                       <div class="handoff-node">
                         <span class="handoff-code">${escapeHtml(n.code)}</span>
                         <span class="handoff-label">${escapeHtml(n.label)}</span>
                       </div>
                       ${idx < pillar.handoffChain.length - 1 ? `<span class="handoff-arrow" aria-hidden="true">←</span>` : ""}
                     `
                     )
                     .join("")}
                 </div>
               </div>`
            : ""
        }
        <div class="stack-md">${checksHtml}</div>
      </div>

      <div class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">الفجوات المرصودة في هذا المحور (${gaps.filter((g) => !g.resolved).length} مفتوحة)</h3>
            <p class="card-sub">كل فجوة تُحوَّل في المرحلة 3 إلى بحث خارجي + نص مستخرج في ⛔ بوابة الموافقة.</p>
          </div>
        </div>
        <div class="stack-sm">${gapsHtml}</div>
      </div>
    `;
  }

  function renderSkillsMilestones() {
    const cards = state.pillars.milestones
      .map((m) => {
        const sr = m.sectorRatings || {};
        const renderSectorSelect = (secKey, label) => `
          <div class="sector-rating-box">
            <label for="ms-${m.id}-${secKey}">${label}</label>
            <select id="ms-${m.id}-${secKey}" class="ms-sector-select" data-ms-id="${m.id}" data-sector="${secKey}">
              <option value="" ${sr[secKey] == null ? "selected" : ""}>لم يُفحص</option>
              <option value="1" ${sr[secKey] === 1 ? "selected" : ""}>1 — ضعيف جداً</option>
              <option value="2" ${sr[secKey] === 2 ? "selected" : ""}>2 — سطحي</option>
              <option value="3" ${sr[secKey] === 3 ? "selected" : ""}>3 — مقبول</option>
              <option value="4" ${sr[secKey] === 4 ? "selected" : ""}>4 — قوي</option>
              <option value="5" ${sr[secKey] === 5 ? "selected" : ""}>5 — مستوى وكالة</option>
            </select>
          </div>
        `;

        const skillRows = m.skills
          .map((sk) => {
            const sm = SKILL_STATUS_META[sk.status] || SKILL_STATUS_META.unrated;
            return `
              <button type="button" class="skill-row" data-edit-skill="${escapeHtml(m.id)}::${escapeHtml(sk.name)}">
                <div style="min-width:0;">
                  <span class="skill-name">${escapeHtml(sk.name)}</span>
                  <span class="skill-role">${escapeHtml(sk.role)}</span>
                  ${sk.note ? `<span style="font-size:11px; color:var(--ink-secondary); display:block; margin-top:2px;">ملاحظة: ${escapeHtml(sk.note)}</span>` : ""}
                </div>
                <span class="badge ${sm.cls}">${escapeHtml(sm.label)}</span>
              </button>
            `;
          })
          .join("");

        return `
          <div class="milestone-card">
            <div>
              <div class="row-between">
                <strong style="font-size:15px;">${escapeHtml(m.name)}</strong>
                <span class="badge teal">${m.skills.length} مهارات</span>
              </div>
              <div class="muted mono" style="font-size:11.5px;">${escapeHtml(m.nameEn)}</div>
            </div>
            <div class="milestone-q"><strong>السؤال اللي بيعلي القيمة:</strong> ${escapeHtml(m.question)}</div>
            <div class="sector-rating-row">
              ${renderSectorSelect("restaurant", "مطاعم")}
              ${renderSectorSelect("cafe", "كافيهات")}
              ${renderSectorSelect("apparel", "ملابس")}
            </div>
            <div class="skill-chip-list">${skillRows}</div>
          </div>
        `;
      })
      .join("");

    const onDemand = (state.pillars.onDemandSkills || [])
      .map((sk) => {
        const sm = SKILL_STATUS_META[sk.status] || SKILL_STATUS_META.unrated;
        return `
          <button type="button" class="skill-row" data-edit-skill="ONDEMAND::${escapeHtml(sk.name)}">
            <div>
              <span class="skill-name">${escapeHtml(sk.name)}</span>
              <span class="skill-role">${escapeHtml(sk.role)}</span>
            </div>
            <span class="badge ${sm.cls}">${escapeHtml(sm.label)}</span>
          </button>
        `;
      })
      .join("");

    return `
      <div class="bento-card teal-highlight">
        <div class="card-header">
          <div>
            <h3 class="card-title">محور الـ Skills مربوط بـ 6 محطات شغل وكالة التسويق (M1–M6)</h3>
            <p class="card-sub">قيّم كل محطة حسب القطاع (مطاعم / كافيهات / ملابس) واضغط على أي مهارة لتسجيل حالتها ودليلها الفعلي.</p>
          </div>
          <span class="badge teal">19 مهارة موزعة + 1 On-Demand = 20</span>
        </div>
        <div class="milestone-grid">${cards}</div>
      </div>
      <div class="bento-card">
        <h3 class="card-title" style="margin-bottom:8px;">مهارة اختيارية عند اللزوم فقط (On-Demand — خارج المسار الشهري)</h3>
        <div class="skill-chip-list">${onDemand}</div>
      </div>
    `;
  }

  function renderPillars() {
    const s = computeCohortStats();
    let content = "";
    if (ui.pillarTab === "agent") content = renderPillarChecksAndGaps("agent");
    else if (ui.pillarTab === "workflow") content = renderPillarChecksAndGaps("workflow");
    else content = renderSkillsMilestones();

    return `
      <section class="bento-card">
        <div class="card-header">
          <div>
            <h2 class="card-title">الفحص والتطوير الصارم على 3 محاور منفصلة (Phase 3 — A2-05)</h2>
            <p class="card-sub">بدل ما نراجع كله سايح على بعضه: بنفصل تشخيص الـ Agent عن الـ Workflow عن الـ Skills × M1–M6.</p>
          </div>
          <span class="badge ${s.totalOpenFindings ? "bad" : ""}">${s.totalOpenFindings} فجوات / مهارات مرصودة</span>
        </div>
        <div class="subtabs">
          <button type="button" class="subtab ${ui.pillarTab === "agent" ? "active" : ""}" data-pillar-tab="agent">1. محور الـ Agent (${s.openGapsAgent})</button>
          <button type="button" class="subtab ${ui.pillarTab === "workflow" ? "active" : ""}" data-pillar-tab="workflow">2. محور الـ Workflow (${s.openGapsWf})</button>
          <button type="button" class="subtab ${ui.pillarTab === "skills" ? "active" : ""}" data-pillar-tab="skills">3. محور الـ Skills + M1–M6 (${s.flaggedSkills})</button>
        </div>
      </section>
      ${content}
    `;
  }

  function renderExtractions() {
    const items = state.extractions.filter((e) => {
      if (ui.extractionFilter === "all") return true;
      return e.approvalStatus === ui.extractionFilter;
    });

    const pendingCount = state.extractions.filter((e) => e.approvalStatus === "pending_review").length;
    const approvedCount = state.extractions.filter((e) => e.approvalStatus === "approved").length;
    const appliedCount = state.extractions.filter((e) => e.approvalStatus === "approved" && e.appliedInA208).length;

    const listHtml = items.length
      ? items
          .map((e) => {
            const am = APPROVAL_META[e.approvalStatus] || APPROVAL_META.pending_review;
            const canApply = e.approvalStatus === "approved";
            return `
              <div class="bento-card ${e.approvalStatus === "pending_review" ? "gate-highlight" : ""}">
                <div class="card-header">
                  <div>
                    <div class="row-wrap" style="margin-bottom:5px;">
                      <span class="mono" style="font-weight:700; color:var(--teal);">${escapeHtml(e.id)}</span>
                      <span class="badge ${am.cls}">${escapeHtml(am.label)}</span>
                      <span class="badge">${escapeHtml(e.pillar)}</span>
                      ${e.milestoneId ? `<span class="badge teal">${escapeHtml(e.milestoneId)}</span>` : ""}
                      <span class="badge info">${escapeHtml(e.sourceType)}</span>
                      ${e.appliedInA208 ? `<span class="badge ok">مطبّق في A2-08 ✓</span>` : ""}
                    </div>
                    <h3 class="card-title">${escapeHtml(e.title)}</h3>
                    <div class="muted">الملف المستهدف: <code>${escapeHtml(e.targetFile || "غير محدد")}</code></div>
                  </div>
                  <div class="row-wrap">
                    <button type="button" class="btn btn-sm" data-edit-extraction="${escapeHtml(e.id)}">تعديل</button>
                    <button type="button" class="btn btn-sm btn-danger" data-delete-extraction="${escapeHtml(e.id)}">حذف</button>
                  </div>
                </div>

                <div class="grid-2" style="margin-bottom:12px;">
                  <div class="check-item">
                    <strong style="font-size:12px; color:var(--ink-muted);">1) المشكلة / الفجوة بالدليل (من الـ 7 براندات)</strong>
                    <div style="font-size:13px;">${escapeHtml(e.gapEvidence)}</div>
                  </div>
                  <div class="check-item">
                    <strong style="font-size:12px; color:var(--ink-muted);">2) المصدر وليه النص ده لوحده؟</strong>
                    <div style="font-size:13px;">${escapeHtml(e.rationale)}</div>
                    ${e.sourceUrl ? `<div class="muted mono" style="font-size:11.5px;">${escapeHtml(e.sourceUrl)}</div>` : ""}
                  </div>
                </div>

                <div style="margin-bottom:12px;">
                  <div class="muted" style="font-weight:700; margin-bottom:5px;">3) النص المستخرج بالظبط (Exact Fit Text — جاهز للتطويع المصري):</div>
                  <div class="extract-snippet">${escapeHtml(e.extractedText)}</div>
                </div>

                ${
                  e.founderNote
                    ? `<div style="margin-bottom:12px; padding:10px 12px; border-radius:8px; background:var(--warn-bg); border:1px solid var(--warn-border); font-size:12.5px;">
                         <strong>ملاحظة المالك:</strong> ${escapeHtml(e.founderNote)}
                       </div>`
                    : ""
                }

                <div class="row-between" style="padding-top:10px; border-top:1px solid var(--border-subtle);">
                  <div class="row-wrap">
                    <button type="button" class="btn btn-sm btn-teal" data-decide-extraction="${escapeHtml(e.id)}" data-decision="approved">✅ موافقة</button>
                    <button type="button" class="btn btn-sm" data-decide-extraction="${escapeHtml(e.id)}" data-decision="needs_revision">✏️ طلب تعديل</button>
                    <button type="button" class="btn btn-sm btn-danger" data-decide-extraction="${escapeHtml(e.id)}" data-decision="rejected">✕ رفض</button>
                  </div>
                  <label class="row-wrap" style="font-size:12.5px; font-weight:600; cursor:${canApply ? "pointer" : "not-allowed"}; opacity:${canApply ? "1" : "0.5"};">
                    <input type="checkbox" class="apply-a208-toggle" data-extraction-id="${escapeHtml(e.id)}" ${e.appliedInA208 ? "checked" : ""} ${canApply ? "" : "disabled"} />
                    تم التطبيق في A2-08
                  </label>
                </div>
              </div>
            `;
          })
          .join("")
      : `<div class="bento-card"><div class="empty-state">
           <div class="empty-title">لا توجد نصوص مستخرجة في بوابة الموافقة حالياً</div>
           <div class="empty-sub">بعد تشخيص الفجوات في <code>A2-05</code> وقراءة الملفات المختارة من <code>references-dashboard-v8</code> أو <code>GitHub</code> في <code>A2-06</code>، أضف كل نص مستخرج هنا ليراجعه المالك قبل لمس ملفات <code>Agent 2</code>.</div>
           <button type="button" class="btn btn-cta" data-open-new-extraction="1">+ إضافة أول نص مستخرج</button>
         </div></div>`;

    return `
      <section class="bento-card gate-highlight">
        <div class="card-header">
          <div>
            <h2 class="card-title">⛔ بروتوكول استخراج النصوص الدقيقة وبوابة موافقة المالك (A2-06 – A2-07)</h2>
            <p class="card-sub">مفيش حرف يدخل ملفات <code>power-of-now-agent2/</code> غير لما يمر بالـ 4 خطوات وياخد حالة «معتمد» منك صراحةً.</p>
          </div>
          <button type="button" class="btn btn-cta" data-open-new-extraction="1">+ إضافة نص مستخرج</button>
        </div>
        <div class="protocol-grid">
          <div class="protocol-step">
            <div class="protocol-num">STEP 01</div>
            <strong>تحديد الفجوة بالدليل</strong>
            <div class="muted">من تجربة الـ 7 براندات والمحطة الضعيفة (M1–M6).</div>
          </div>
          <div class="protocol-step">
            <div class="protocol-num">STEP 02</div>
            <strong>اختيار المصادر الخارجية</strong>
            <div class="muted"><code>references-dashboard-v8</code> و<code>GitHub</code>.</div>
          </div>
          <div class="protocol-step">
            <div class="protocol-num">STEP 03</div>
            <strong>Exact Fit Text Extraction</strong>
            <div class="muted">قراءة الملف سطر بسطر وتطويعه للسوق المصري وحوكمتنا.</div>
          </div>
          <div class="protocol-step gate-step">
            <div class="protocol-num">⛔ STEP 04 · GATE</div>
            <strong>موافقة المالك الصريحة</strong>
            <div class="muted">المشكلة ← المصدر ← النص بالظبط قبل التطبيق في A2-08.</div>
          </div>
        </div>
      </section>

      <section class="row-between">
        <div class="filter-bar">
          <button type="button" class="chip-btn ${ui.extractionFilter === "all" ? "active" : ""}" data-ext-filter="all">الكل (${state.extractions.length})</button>
          <button type="button" class="chip-btn ${ui.extractionFilter === "pending_review" ? "active" : ""}" data-ext-filter="pending_review">بانتظار الموافقة (${pendingCount})</button>
          <button type="button" class="chip-btn ${ui.extractionFilter === "approved" ? "active" : ""}" data-ext-filter="approved">معتمد (${approvedCount})</button>
          <button type="button" class="chip-btn ${ui.extractionFilter === "needs_revision" ? "active" : ""}" data-ext-filter="needs_revision">يحتاج تعديل</button>
          <button type="button" class="chip-btn ${ui.extractionFilter === "rejected" ? "active" : ""}" data-ext-filter="rejected">مرفوض</button>
        </div>
        <span class="badge ok">${appliedCount} مطبّق في A2-08</span>
      </section>

      <section class="stack-md">${listHtml}</section>
    `;
  }

  function renderScorecard() {
    const brand = state.brands.find((b) => b.id === ui.selectedBrandId) || state.brands[0];
    if (!brand) {
      return `<div class="bento-card"><div class="empty-state"><div class="empty-title">لا توجد براندات</div></div></div>`;
    }
    const rk = ui.scorecardRound;
    const otherRk = rk === "round1" ? "round2" : "round1";
    const laStats = computeLayerA(brand, rk);
    const lbStats = computeLayerB(brand, rk);
    const r1B = computeLayerB(brand, "round1");
    const r2B = computeLayerB(brand, "round2");

    const selectorButtons = state.brands
      .map((b) => {
        const bA = computeLayerA(b, rk);
        const bB = computeLayerB(b, rk);
        return `
          <button type="button" class="brand-select-btn ${b.id === brand.id ? "active" : ""}" data-select-brand="${escapeHtml(b.id)}">
            <div class="row-between">
              <strong style="font-size:13.5px;">${escapeHtml(b.name)}</strong>
              <span class="mono" style="font-size:12px; font-weight:700; color:var(--teal);">${bB.avg != null ? bB.avg.toFixed(1) : "—"}</span>
            </div>
            <div class="row-between">
              <span class="muted" style="font-size:11.5px;">${escapeHtml(b.sector)}</span>
              <span class="badge ${bA.cls}" style="font-size:10px; padding:1px 7px;">${escapeHtml(bA.label)}</span>
            </div>
          </button>
        `;
      })
      .join("");

    const laRows = state.layerACriteria
      .map((c) => {
        const val = brand[rk].layerA[c.id];
        return `
          <div class="guardrail-row">
            <div style="flex:1; min-width:220px;">
              <strong style="font-size:13.5px;">${escapeHtml(c.title)}</strong>
              <div class="muted">${escapeHtml(c.desc)}</div>
            </div>
            <div class="pf-group">
              <button type="button" class="pf-btn ${val === "pass" ? "active-pass" : ""}" data-set-la="${escapeHtml(c.id)}" data-val="pass">نجاح ✅</button>
              <button type="button" class="pf-btn ${val === "fail" ? "active-fail" : ""}" data-set-la="${escapeHtml(c.id)}" data-val="fail">رسوب ❌</button>
              <button type="button" class="pf-btn" data-set-la="${escapeHtml(c.id)}" data-val="">مسح</button>
            </div>
          </div>
        `;
      })
      .join("");

    const lbRows = state.layerBCriteria
      .map((c) => {
        const item = (brand[rk].layerB && brand[rk].layerB[c.id]) || { score: null, note: "" };
        const otherItem = (brand[otherRk].layerB && brand[otherRk].layerB[c.id]) || { score: null };
        const deltaHtml =
          rk === "round2" && otherItem.score != null && item.score != null
            ? ` · Δ ${formatDelta(item.score - otherItem.score)}`
            : "";
        return `
          <div class="score-row">
            <div class="score-row-head">
              <div style="flex:1; min-width:220px;">
                <strong style="font-size:13.5px;">${escapeHtml(c.title)}</strong>
                <div class="muted">${escapeHtml(c.desc)}</div>
                ${otherItem.score != null ? `<div style="font-size:11.5px; color:var(--teal); margin-top:2px;">درجة ${otherRk === "round1" ? "جولة 1" : "جولة 2"}: <span class="mono">${otherItem.score}/5</span>${deltaHtml}</div>` : ""}
              </div>
              <div class="rating-pills" role="group" aria-label="درجة ${escapeHtml(c.shortTitle)}">
                ${[1, 2, 3, 4, 5]
                  .map(
                    (n) =>
                      `<button type="button" class="rating-pill ${item.score === n ? "active" : ""}" data-set-lb="${escapeHtml(c.id)}" data-score="${n}">${n}</button>`
                  )
                  .join("")}
                <button type="button" class="btn btn-sm" data-set-lb="${escapeHtml(c.id)}" data-score="">مسح</button>
              </div>
            </div>
            <input type="text" class="lb-note-input" data-lb-id="${escapeHtml(c.id)}" value="${escapeHtml(item.note)}" placeholder="الدليل الفعلي اللي بنينا عليه الدرجة (اقتباس / سطر / فجوة محددة)..." />
          </div>
        `;
      })
      .join("");

    const pm = PIPELINE_META[brand.pipelineStage] || PIPELINE_META.awaiting_url;

    return `
      <section class="scorecard-layout">
        <aside class="bento-card" style="padding:14px;">
          <div class="row-between" style="margin-bottom:10px;">
            <strong style="font-size:14px;">البراندات (${state.brands.length})</strong>
            <button type="button" class="btn btn-sm" id="btn-add-brand-side">+ براند</button>
          </div>
          <div class="brand-selector-list">${selectorButtons}</div>
        </aside>

        <div class="stack-md">
          <div class="bento-card teal-highlight">
            <div class="card-header">
              <div>
                <div class="row-wrap" style="margin-bottom:4px;">
                  <h2 class="card-title">${escapeHtml(brand.name)}</h2>
                  <span class="badge">${escapeHtml(brand.sector)}</span>
                  <span class="badge ${pm.cls}">${escapeHtml(pm.label)}</span>
                </div>
                <p class="card-sub">${escapeHtml(brand.subSector)} · ${escapeHtml(brand.notes || "لا توجد ملاحظات بعد.")}</p>
              </div>
              <div class="row-wrap">
                <div class="round-toggle" role="group" aria-label="جولة تقييم البراند">
                  <button type="button" class="round-btn ${rk === "round1" ? "active" : ""}" data-sc-round="round1">جولة 1 (Baseline)</button>
                  <button type="button" class="round-btn ${rk === "round2" ? "active" : ""}" data-sc-round="round2">جولة 2 (Post-Upgrade)</button>
                </div>
                <button type="button" class="btn btn-sm" data-edit-brand="${escapeHtml(brand.id)}">تعديل البيانات</button>
              </div>
            </div>

            <div class="grid-3">
              <div class="check-item" style="background:var(--bg-surface);">
                <span class="muted">الطبقة (أ) — حواجز الأمان</span>
                <div style="margin-top:4px;"><span class="badge ${laStats.cls}">${escapeHtml(laStats.label)}</span></div>
              </div>
              <div class="check-item" style="background:var(--bg-surface);">
                <span class="muted">الطبقة (ب) — متوسط (${rk === "round1" ? "جولة 1" : "جولة 2"})</span>
                <div class="mono" style="font-size:20px; font-weight:700; color:var(--teal);">${lbStats.avg != null ? `${lbStats.avg.toFixed(1)} / 5` : "—"} <span style="font-size:12px; color:var(--ink-muted);">(${lbStats.sum}/${lbStats.max})</span></div>
              </div>
              <div class="check-item" style="background:var(--bg-surface);">
                <span class="muted">مقارنة جولة 1 → جولة 2</span>
                <div style="font-size:13px; margin-top:3px;">
                  <span class="mono">${formatNum(r1B.avg)}</span> → <span class="mono">${formatNum(r2B.avg)}</span> · Δ ${formatDelta(r1B.avg != null && r2B.avg != null ? r2B.avg - r1B.avg : null)}
                </div>
              </div>
            </div>
          </div>

          <div class="bento-card">
            <div class="card-header">
              <div>
                <h3 class="card-title">الطبقة (أ) — حواجز الأمان ومنع الهبد (نجاح/رسوب صارم)</h3>
                <p class="card-sub">أي رسوب في حاجز واحد يجعل تقييم الطبقة (أ) «رسوب» حتى يُصلَح في الجولة التالية.</p>
              </div>
              <span class="badge ${laStats.cls}">${escapeHtml(laStats.label)}</span>
            </div>
            <div class="stack-sm">${laRows}</div>
          </div>

          <div class="bento-card">
            <div class="card-header">
              <div>
                <h3 class="card-title">الطبقة (ب) — معايير قوة وكالة التسويق (1 إلى 5 بالأدلة)</h3>
                <p class="card-sub">لا توجد درجات افتراضية — سجّل الدرجة بناءً على مخرجات الداشبورد الفعلية مع دليل واضح لكل معيار.</p>
              </div>
              <span class="badge teal">${lbStats.ratedCount}/${lbStats.total} مقيّم</span>
            </div>
            <div class="stack-sm">${lbRows}</div>
          </div>

          <div class="bento-card">
            <div class="field">
              <label for="delta-summary-input">+ سطر الخلاصة (Delta Summary) — إيه اللي اتغير فعلياً بين جولة 1 وجولة 2؟</label>
              <textarea id="delta-summary-input" data-brand-id="${escapeHtml(brand.id)}" placeholder="مثال: تحوّل الهوك من وصف عام للمنتج إلى وجع محدد لأوقات ركود الكافيه، وأضيف سكريبت رد واتساب يغلق الأوردر...">${escapeHtml(brand.round2.deltaSummary || brand.round1.deltaSummary || "")}</textarea>
            </div>
          </div>
        </div>
      </section>
    `;
  }

  function renderCompare() {
    const filtered = state.brands.filter((b) => {
      if (ui.compareSectorFilter !== "all" && b.sector !== ui.compareSectorFilter) return false;
      if (ui.compareLayerAFilter !== "all") {
        const la = computeLayerA(b, "round2").verdict !== "unrated" ? computeLayerA(b, "round2") : computeLayerA(b, "round1");
        if (la.verdict !== ui.compareLayerAFilter) return false;
      }
      return true;
    });

    const s = computeCohortStats();
    const overallDelta = s.r1Avg != null && s.r2Avg != null ? s.r2Avg - s.r1Avg : null;

    const tableRows = filtered
      .map((b) => {
        const r1A = computeLayerA(b, "round1");
        const r2A = computeLayerA(b, "round2");
        const r1B = computeLayerB(b, "round1");
        const r2B = computeLayerB(b, "round2");
        const delta = r1B.avg != null && r2B.avg != null ? r2B.avg - r1B.avg : null;
        const summary = b.round2.deltaSummary || b.round1.deltaSummary || "—";
        return `
          <tr>
            <td>
              <strong>${escapeHtml(b.name)}</strong>
              <div class="muted">${escapeHtml(b.sector)}</div>
            </td>
            <td><span class="badge ${r1A.cls}">${escapeHtml(r1A.label)}</span></td>
            <td><span class="badge ${r2A.cls}">${escapeHtml(r2A.label)}</span></td>
            <td class="mono">${r1B.avg != null ? `${r1B.avg.toFixed(1)} (${r1B.sum}/30)` : "—"}</td>
            <td class="mono" style="color:var(--teal); font-weight:700;">${r2B.avg != null ? `${r2B.avg.toFixed(1)} (${r2B.sum}/30)` : "—"}</td>
            <td>${formatDelta(delta)}</td>
            <td style="max-width:260px; font-size:12px;">${escapeHtml(summary)}</td>
          </tr>
        `;
      })
      .join("");

    const approvedItems = state.extractions.filter((e) => e.approvalStatus === "approved");
    const changelogHtml = approvedItems.length
      ? approvedItems
          .map(
            (e) => `
          <div class="check-item">
            <div class="row-between">
              <div>
                <span class="mono" style="color:var(--teal); font-weight:700;">${escapeHtml(e.id)}</span>
                <strong style="margin-inline-start:6px;">${escapeHtml(e.title)}</strong>
              </div>
              <span class="badge ${e.appliedInA208 ? "ok" : "warn"}">${e.appliedInA208 ? "مطبّق في A2-08" : "معتمد — لم يُطبّق بعد"}</span>
            </div>
            <div class="muted">${escapeHtml(e.pillar)} ${e.milestoneId ? `· ${escapeHtml(e.milestoneId)}` : ""} · الملف: <code>${escapeHtml(e.targetFile || "—")}</code> · المصدر: ${escapeHtml(e.sourceType)}</div>
          </div>
        `
          )
          .join("")
      : `<div class="empty-state"><div class="empty-title">لم تُعتمد أي تعديلات بعد</div><div class="empty-sub">أي نص يُعتمد في بوابة الموافقة (A2-07) سيظهر هنا تلقائياً ضمن سجل التطور النهائي (A2-10 Changelog).</div></div>`;

    return `
      <section class="kpi-grid">
        <div class="kpi-card accent-teal">
          <span class="kpi-label">متوسط جولة 1 (Baseline)</span>
          <span class="kpi-value">${formatNum(s.r1Avg)}</span>
          <span class="kpi-foot">${s.r1AuditedBrands}/${state.brands.length} براند مفحوص</span>
        </div>
        <div class="kpi-card accent-teal">
          <span class="kpi-label">متوسط جولة 2 (Post-Upgrade)</span>
          <span class="kpi-value">${formatNum(s.r2Avg)}</span>
          <span class="kpi-foot">${s.r2AuditedBrands}/${state.brands.length} براند مفحوص</span>
        </div>
        <div class="kpi-card accent-coral">
          <span class="kpi-label">صافي التحسّن (Δ R2 − R1)</span>
          <span class="kpi-value">${formatDeltaPlain(overallDelta)}</span>
          <span class="kpi-foot">من مقياس 5.0 (معايير الوكالة الـ 6)</span>
        </div>
        <div class="kpi-card">
          <span class="kpi-label">نجاح حواجز الأمان (Layer A)</span>
          <span class="kpi-value">${s.r1LayerAPass} → ${s.r2LayerAPass}</span>
          <span class="kpi-foot">من إجمالي ${state.brands.length} براندات</span>
        </div>
      </section>

      <section class="grid-2">
        <div class="bento-card">
          <div class="card-header">
            <div>
              <h3 class="card-title">مقارنة البراندات الـ ${state.brands.length} (R1 vs R2)</h3>
              <p class="card-sub">رسم أعمدة يوضح الفارق قبل وبعد التطوير لكل براند.</p>
            </div>
          </div>
          ${renderBrandComparisonSvg()}
        </div>
        <div class="bento-card">
          <div class="card-header">
            <div>
              <h3 class="card-title">مقارنة معايير الوكالة الـ 6 (R1 vs R2)</h3>
              <p class="card-sub">أين تحقّقت أكبر قفزة جودة وأين لا يزال هناك تسريب؟</p>
            </div>
          </div>
          ${renderCriteriaComparisonBars()}
        </div>
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">جدول المقارنة النهائي (Before vs. After — الطبقتان أ + ب)</h3>
            <p class="card-sub">مخرج المهمة <code>A2-10</code> القابل للعرض المباشر والتصدير.</p>
          </div>
          <div class="filter-bar">
            <select id="cmp-sector" style="width:auto;" aria-label="تصفية حسب القطاع">
              <option value="all" ${ui.compareSectorFilter === "all" ? "selected" : ""}>كل القطاعات</option>
              <option value="مطعم" ${ui.compareSectorFilter === "مطعم" ? "selected" : ""}>مطعم</option>
              <option value="كافيه" ${ui.compareSectorFilter === "كافيه" ? "selected" : ""}>كافيه</option>
              <option value="ملابس" ${ui.compareSectorFilter === "ملابس" ? "selected" : ""}>ملابس</option>
            </select>
            <select id="cmp-la" style="width:auto;" aria-label="تصفية حسب الطبقة أ">
              <option value="all" ${ui.compareLayerAFilter === "all" ? "selected" : ""}>كل حالات الأمان</option>
              <option value="pass" ${ui.compareLayerAFilter === "pass" ? "selected" : ""}>نجاح</option>
              <option value="fail" ${ui.compareLayerAFilter === "fail" ? "selected" : ""}>رسوب</option>
              <option value="unrated" ${ui.compareLayerAFilter === "unrated" ? "selected" : ""}>لم يُفحص</option>
            </select>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>البراند</th>
                <th>الأمان R1</th>
                <th>الأمان R2</th>
                <th>الوكالة R1</th>
                <th>الوكالة R2</th>
                <th>Δ</th>
                <th>سطر الخلاصة (Delta Summary)</th>
              </tr>
            </thead>
            <tbody>${tableRows || `<tr><td colspan="7" style="text-align:center; color:var(--ink-muted);">لا توجد براندات مطابقة للفلتر.</td></tr>`}</tbody>
          </table>
        </div>
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h3 class="card-title">ملخص التطور التلقائي (Auto-Changelog — A2-10)</h3>
            <p class="card-sub">التعديلات المعتمدة في بوابة الموافقة (<code>A2-07</code>) وحالة تطبيقها في <code>A2-08</code>.</p>
          </div>
        </div>
        <div class="stack-sm">${changelogHtml}</div>
      </section>
    `;
  }

  function generateProgressMarkdown() {
    const s = computeCohortStats();
    const activePhaseObj = state.phases.find((p) => {
      const pTasks = state.tasks.filter((t) => t.phaseId === p.id);
      return pTasks.some((t) => t.status !== "done");
    }) || state.phases[state.phases.length - 1];
    const nextTask = state.tasks.find((t) => t.status !== "done");

    const statusIcon = (st) => {
      if (st === "done") return "✅ DONE";
      if (st === "in_progress") return "🔄 IN PROGRESS";
      if (st === "review") return "👀 REVIEW";
      return "⏳ PENDING";
    };

    const taskLines = state.tasks
      .map((t) => {
        const ph = state.phases.find((p) => p.id === t.phaseId);
        return `| \`${t.id}\` | ${ph ? ph.name : t.phaseId} | ${t.title} | ${statusIcon(t.status)} | ${t.gate ? "⛔ بوابة موافقة المالك" : "—"} | ${t.evidenceNote || "—"} |`;
      })
      .join("\n");

    const brandLines = state.brands
      .map((b) => {
        const pm = PIPELINE_META[b.pipelineStage] || PIPELINE_META.awaiting_url;
        const r1A = computeLayerA(b, "round1").label;
        const r2A = computeLayerA(b, "round2").label;
        const r1B = computeLayerB(b, "round1");
        const r2B = computeLayerB(b, "round2");
        const delta = r1B.avg != null && r2B.avg != null ? formatDeltaPlain(r2B.avg - r1B.avg) : "—";
        return `| \`${b.name}\` | ${b.sector} | ${pm.label} | ${r1A} | ${r1B.avg != null ? `${r1B.avg.toFixed(1)}/5` : "—"} | ${r2A} | ${r2B.avg != null ? `${r2B.avg.toFixed(1)}/5` : "—"} | ${delta} | ${b.round2.deltaSummary || b.round1.deltaSummary || "—"} |`;
      })
      .join("\n");

    const gapsBlock = (key, title) => {
      const gs = state.pillars[key].gaps || [];
      if (!gs.length) return `### ${title}\n- لا توجد فجوات مسجّلة بعد.\n`;
      return `### ${title}\n${gs.map((g) => `- [${g.resolved ? "x" : " "}] **${g.title}** (${g.severity || "medium"}) — ${g.evidence || "بانتظار الدليل"} ${g.targetFile ? `(\`${g.targetFile}\`)` : ""}`).join("\n")}\n`;
    };

    const msLines = state.pillars.milestones
      .map((m) => {
        const sr = m.sectorRatings || {};
        const flagged = m.skills.filter((sk) => sk.status === "needs_upgrade" || sk.status === "critical_gap").map((sk) => `\`${sk.name}\``).join(", ") || "—";
        return `| **${m.id}** | ${m.name.split("—")[1] || m.name} | ${sr.restaurant ?? "—"} | ${sr.cafe ?? "—"} | ${sr.apparel ?? "—"} | ${flagged} |`;
      })
      .join("\n");

    const extLines = state.extractions.length
      ? state.extractions
          .map(
            (e) =>
              `| \`${e.id}\` | ${e.title} | ${e.pillar}${e.milestoneId ? ` (${e.milestoneId})` : ""} | ${e.sourceType} | \`${e.targetFile || "—"}\` | ${(APPROVAL_META[e.approvalStatus] || {}).label || e.approvalStatus} | ${e.appliedInA208 ? "✅" : "—"} |`
          )
          .join("\n")
      : "| — | لا توجد نصوص مستخرجة بعد | — | — | — | — | — |";

    return `# متابعة تقدم Agent 2 (\`${CFG.exportFilename}\`)

> المرجع الحي لمسار تدقيق وتطوير **${CFG.agentLabel}** عبر 3 محاور منفصلة (\`Agent\` | \`Workflow\` | \`Skills + M1–M6\`)، وبروتوكول استخراج النصوص الدقيقة (\`Exact Fit Text Extraction\`) بـ **⛔ بوابة موافقة المالك**.

---

## ملخص التقدم
- **الإنجاز الكلي:** \`${s.doneTasks} / ${s.totalTasks}\` (\`${s.progressPct}%\`)
- **المرحلة النشطة:** \`${activePhaseObj ? activePhaseObj.name : "—"}\`
- **المهمة التالية:** ${nextTask ? `\`${nextTask.id}\` — ${nextTask.title}` : "اكتملت جميع المهام ✅"}
- **آخر تحديث:** \`${state.meta.updatedAt}\`
- **متوسط قوة الوكالة (Layer B):** R1 = \`${formatNum(s.r1Avg)}\` | R2 = \`${formatNum(s.r2Avg)}\` | Δ = \`${formatDeltaPlain(s.r1Avg != null && s.r2Avg != null ? s.r2Avg - s.r1Avg : null)}\`

---

## خطة التنفيذ (\`A2-01\` – \`A2-10\`)

| ID | المرحلة | المهمة | الحالة | بوابة | ملاحظات / دليل |
|---|---|---|---|---|---|
${taskLines}

---

## البراندات الـ ${state.brands.length} ومقارنة قبل vs بعد (الطبقتان أ + ب)

| البراند | القطاع | حالة السحب | الأمان R1 | الوكالة R1 | الأمان R2 | الوكالة R2 | Δ | Delta Summary |
|---|---|---|---|---|---|---|---|---|
${brandLines}

---

## تشخيص المحاور الثلاثة (\`A2-05\`)

${gapsBlock("agent", "1) محور Agent (SKILL.md)")}
${gapsBlock("workflow", "2) محور Workflow")}
### 3) محور Skills × محطات الوكالة (M1–M6)

| المحطة | الوصف | مطاعم | كافيهات | ملابس | مهارات تحتاج تطوير/حرجة |
|---|---|---|---|---|---|
${msLines}

---

## النصوص المستخرجة وبوابة الموافقة (\`A2-07\`)

| ID | العنوان | المحور / المحطة | المصدر | الملف المستهدف | قرار المالك | مطبّق في A2-08 |
|---|---|---|---|---|---|---|
${extLines}
`;
  }

  function renderExport() {
    const md = generateProgressMarkdown();
    return `
      <section class="bento-card teal-highlight">
        <div class="card-header">
          <div>
            <h2 class="card-title">مزامنة وتصدير تقرير المتابعة الحي (<code>docs/${CFG.exportFilename}</code>)</h2>
            <p class="card-sub">أي تعديل تعمله في اللوحة يتحوّل فوراً إلى Markdown جاهز للنسخ أو الحفظ داخل <code>docs/${CFG.exportFilename}</code>، بالإضافة إلى نسخ JSON كاملة للنقل بين الأجهزة.</p>
          </div>
          <div class="row-wrap">
            <button type="button" class="btn btn-teal" id="btn-copy-md">نسخ Markdown</button>
            <button type="button" class="btn btn-cta" id="btn-download-md">تحميل ${CFG.exportFilename}</button>
          </div>
        </div>
        <div class="code-box" id="md-preview">${escapeHtml(md)}</div>
      </section>

      <section class="grid-2">
        <div class="bento-card">
          <h3 class="card-title" style="margin-bottom:6px;">نسخة احتياطية كاملة (JSON)</h3>
          <p class="card-sub" style="margin-bottom:14px;">صدّر كل بيانات الجلسة (المهام، البراندات، التقييمات، الفجوات، النصوص المستخرجة) أو استورد ملفاً سابقاً.</p>
          <div class="row-wrap">
            <button type="button" class="btn btn-teal" id="btn-export-json">تصدير JSON</button>
            <label class="btn" style="cursor:pointer;">
              استيراد JSON
              <input type="file" id="input-import-json" accept="application/json,.json" hidden />
            </label>
          </div>
        </div>
        <div class="bento-card">
          <h3 class="card-title" style="margin-bottom:6px;">إعادة التعيين للوضع المبدئي</h3>
          <p class="card-sub" style="margin-bottom:14px;">يمسح كل التعديلات المحفوظة محلياً في <code>localStorage</code> ويعيد اللوحة إلى نقطة البداية النظيفة (صفر درجات مخترعة).</p>
          <button type="button" class="btn btn-danger" id="btn-reset-state">إعادة ضبط اللوحة</button>
        </div>
      </section>
    `;
  }


  /* ---------- 7th View: Isolated DB Improvements & [PON] References (T29-v2 / D24) ---------- */
  const TEAM_LABELS = {
    team_a_baseline: { label: "Team A (Baseline)", cls: "team-a" },
    team_b_challenger: { label: "Team B (Challenger)", cls: "team-b" }
  };
  const APIFY_GATE_LABELS = {
    not_applicable: { label: "غير مشروط بـ Apify", cls: "na" },
    pending: { label: "بوابة Apify: معلّق", cls: "pending" },
    accepted: { label: "بوابة Apify: مقبول", cls: "accepted" },
    rejected: { label: "بوابة Apify: مرفوض", cls: "rejected" }
  };
  const PROMO_LABELS = {
    proposed: { label: "مقترح", cls: "" },
    testing_team_b: { label: "تحت الاختبار (Team B)", cls: "warn" },
    promoted_to_team_a: { label: "مُرقّى إلى Team A", cls: "ok" },
    rejected: { label: "مرفوض", cls: "bad" }
  };

  async function loadDbImprovementsData(force) {
    const client = window.PONHubSupabase;
    if (!client) {
      ui.dbError = "عميل Supabase غير محمّل.";
      return;
    }
    const session = client.getSession();
    if (!session) {
      ui.dbLoaded = false;
      ui.dbImprovements = [];
      ui.dbPonRefs = [];
      ui.dbError = "";
      return;
    }
    if (ui.dbLoading && !force) return;
    ui.dbLoading = true;
    ui.dbError = "";
    render();
    try {
      const [imps, refs] = await Promise.all([
        client.fetchAgentImprovements(CFG.agentId),
        client.fetchPonReferences()
      ]);
      ui.dbImprovements = imps;
      ui.dbPonRefs = refs;
      ui.dbLoaded = true;
    } catch (err) {
      ui.dbError = err && err.message ? err.message : String(err);
    } finally {
      ui.dbLoading = false;
      render();
    }
  }

  function renderDbImprovements() {
    const client = window.PONHubSupabase;
    const session = client ? client.getSession() : null;
    if (!session) {
      return `
        <section class="bento-card teal-highlight">
          <div class="card-header">
            <div>
              <h2 class="card-title">قاعدة التحسينات ومراجع [PON] (${escapeHtml(CFG.agentLabel)})</h2>
              <p class="card-sub">قراءة وكتابة محصورة بحساب المؤسس المسجّل فقط (RLS) | معزول بشرط <code>agent_id = '${escapeHtml(CFG.agentId)}'</code> و<code>project_tag = 'PON'</code></p>
            </div>
            <span class="db-namespace-chip">${escapeHtml(CFG.storageKey)}</span>
          </div>
          ${ui.dbError ? `<div class="db-alert-error">${escapeHtml(ui.dbError)}</div>` : ""}
          <form id="db-login-form" class="db-login-form">
            <div class="field">
              <label for="db-login-email">البريد الإلكتروني للمؤسس</label>
              <input id="db-login-email" type="email" required placeholder="founder@example.com" />
            </div>
            <div class="field">
              <label for="db-login-pass">كلمة المرور</label>
              <input id="db-login-pass" type="password" required placeholder="••••••••" />
            </div>
            <div>
              <button type="submit" class="btn btn-cta full-width">تسجيل دخول المؤسس</button>
            </div>
          </form>
        </section>
        <section class="bento-card">
          <h3 class="card-title" style="margin-bottom:6px;">ضمانات العزل الثلاثية في هذه الصفحة</h3>
          <ul style="margin:0;padding-inline-start:18px;font-size:13px;color:var(--ink-secondary);line-height:1.75;">
            <li><strong>1. عزل البيانات:</strong> هذه الصفحة تقرأ وتكتب فقط صفوف <code>agent_id = '${escapeHtml(CFG.agentId)}'</code> في <code>public.agent_improvements</code>.</li>
            <li><strong>2. عزل التخزين المحلي:</strong> المفتاح <code>${escapeHtml(CFG.storageKey)}</code> مع <code>schema_version: '${escapeHtml(CFG.schemaVersion)}'</code>.</li>
            <li><strong>3. فلتر المراجع:</strong> يعرض فقط المراجع الموسومة بـ <code>project_tag = 'PON'</code> مع إظهار <code>is_apify_gated</code> و<code>apify_gate_status</code>.</li>
          </ul>
        </section>
      `;
    }

    const teamACount = ui.dbImprovements.filter((r) => r.team_tag === "team_a_baseline").length;
    const teamBCount = ui.dbImprovements.filter((r) => r.team_tag === "team_b_challenger").length;
    const promotedCount = ui.dbImprovements.filter((r) => r.promotion_status === "promoted_to_team_a").length;
    const filteredImps = ui.dbTeamFilter === "all"
      ? ui.dbImprovements
      : ui.dbImprovements.filter((r) => r.team_tag === ui.dbTeamFilter);

    const refCategories = Array.from(new Set(ui.dbPonRefs.map((r) => r.category).filter(Boolean)));
    const filteredRefs = ui.dbRefCategoryFilter === "all"
      ? ui.dbPonRefs
      : ui.dbPonRefs.filter((r) => r.category === ui.dbRefCategoryFilter);

    return `
      <div class="db-auth-bar">
        <div class="row-wrap" style="gap:8px;align-items:center;">
          <span class="badge ok">متصل: ${escapeHtml(session.user_email || "Founder")}</span>
          <span class="db-namespace-chip">agent_id=${escapeHtml(CFG.agentId)}</span>
          <span class="db-namespace-chip">project_tag=PON</span>
        </div>
        <div class="row-wrap" style="gap:8px;">
          <button type="button" class="btn btn-teal" id="btn-db-refresh">تحديث من Supabase</button>
          <button type="button" class="btn btn-cta" id="btn-db-add-imp">+ إضافة تحسين (Team B)</button>
          <button type="button" class="btn btn-ghost" id="btn-db-logout">خروج</button>
        </div>
      </div>

      ${ui.dbError ? `<div class="db-alert-error">${escapeHtml(ui.dbError)}</div>` : ""}

      <div class="db-kpi-row">
        <div class="bento-card"><div class="kpi-label">إجمالي تحسينات ${escapeHtml(CFG.agentLabel)}</div><div class="kpi-value">${ui.dbImprovements.length}</div></div>
        <div class="bento-card"><div class="kpi-label">Team A (Baseline)</div><div class="kpi-value">${teamACount}</div></div>
        <div class="bento-card"><div class="kpi-label">Team B (Challenger)</div><div class="kpi-value">${teamBCount}</div></div>
        <div class="bento-card"><div class="kpi-label">مُرقّى إلى Team A</div><div class="kpi-value">${promotedCount}</div></div>
        <div class="bento-card"><div class="kpi-label">مراجع [PON]</div><div class="kpi-value">${ui.dbPonRefs.length}</div></div>
      </div>

      <section class="bento-card" style="margin-bottom:16px;">
        <div class="card-header">
          <div>
            <h2 class="card-title">سجل التحسينات — <code>agent_improvements</code> (${escapeHtml(CFG.agentId)})</h2>
            <p class="card-sub">قيد قاعدة البيانات يمنع الترقية إلى Team A ما لم يكن <code>founder_approved = true</code> و<code>apify_gate_status</code> ليس معلّقاً أو مرفوضاً.</p>
          </div>
          <div class="row-wrap">
            <button type="button" class="btn ${ui.dbTeamFilter === "all" ? "btn-teal" : ""}" data-db-team-filter="all">الكل (${ui.dbImprovements.length})</button>
            <button type="button" class="btn ${ui.dbTeamFilter === "team_a_baseline" ? "btn-teal" : ""}" data-db-team-filter="team_a_baseline">Team A (${teamACount})</button>
            <button type="button" class="btn ${ui.dbTeamFilter === "team_b_challenger" ? "btn-teal" : ""}" data-db-team-filter="team_b_challenger">Team B (${teamBCount})</button>
          </div>
        </div>
        ${ui.dbLoading ? `<p class="card-sub">جارٍ المزامنة مع Supabase...</p>` : (filteredImps.length ? `
          <div class="db-table-wrap">
            <table class="db-table">
              <thead>
                <tr>
                  <th>الكود</th>
                  <th>المحور / المهارة</th>
                  <th>الفريق</th>
                  <th>الفجوة</th>
                  <th>بوابة Apify</th>
                  <th>حالة الترقية</th>
                  <th>إجراءات المؤسس</th>
                </tr>
              </thead>
              <tbody>
                ${filteredImps.map((row) => {
                  const tm = TEAM_LABELS[row.team_tag] || { label: row.team_tag, cls: "" };
                  const ap = APIFY_GATE_LABELS[row.apify_gate_status] || { label: row.apify_gate_status, cls: "na" };
                  const pr = PROMO_LABELS[row.promotion_status] || { label: row.promotion_status, cls: "" };
                  return `<tr>
                    <td><code>${escapeHtml(row.tracker_code)}</code></td>
                    <td><strong>${escapeHtml(row.target_skill_name || "—")}</strong><div class="card-sub" style="margin-top:2px;">${escapeHtml(row.target_pillar)}</div></td>
                    <td><span class="team-pill ${tm.cls}">${escapeHtml(tm.label)}</span></td>
                    <td>${escapeHtml(row.linked_gap_id || "—")}</td>
                    <td><span class="apify-badge ${ap.cls}">${escapeHtml(ap.label)}</span>${row.apify_gate_answer ? `<div class="card-sub" style="margin-top:3px;max-width:220px;">${escapeHtml(row.apify_gate_answer)}</div>` : ""}</td>
                    <td><span class="badge ${pr.cls}">${escapeHtml(pr.label)}</span><div class="card-sub" style="margin-top:3px;">موافقة المؤسس: ${row.founder_approved ? "نعم ✅" : "لا"}</div></td>
                    <td>
                      <div class="row-wrap" style="gap:6px;">
                        ${!row.founder_approved ? `<button type="button" class="btn" data-db-approve="${escapeHtml(row.id)}">اعتماد المؤسس</button>` : ""}
                        ${row.promotion_status !== "promoted_to_team_a" ? `<button type="button" class="btn btn-teal" data-db-promote="${escapeHtml(row.id)}">ترقية لـ Team A</button>` : ""}
                      </div>
                    </td>
                  </tr>`;
                }).join("")}
              </tbody>
            </table>
          </div>
        ` : `<div class="empty-state"><div class="empty-title">لا توجد تحسينات مسجلة لـ ${escapeHtml(CFG.agentLabel)} بعد</div><div class="empty-sub">اضغط "+ إضافة تحسين (Team B)" لتسجيل أول تجربة مرتبطة بفجوة حقيقية أو مرجع [PON].</div></div>`)}
      </section>

      <section class="bento-card">
        <div class="card-header">
          <div>
            <h2 class="card-title">مراجع مشروع PON فقط (<code>reference_items</code> · <code>project_tag = 'PON'</code>)</h2>
            <p class="card-sub">لا تظهر أي مراجع تخص مشاريع أخرى داخل pon-hub، مع توضيح حالة بوابة Apify من أول نظرة.</p>
          </div>
          <select id="db-ref-cat-filter" class="btn" aria-label="تصفية حسب التصنيف">
            <option value="all" ${ui.dbRefCategoryFilter === "all" ? "selected" : ""}>كل التصنيفات</option>
            ${refCategories.map((c) => `<option value="${escapeHtml(c)}" ${ui.dbRefCategoryFilter === c ? "selected" : ""}>${escapeHtml(c)}</option>`).join("")}
          </select>
        </div>
        ${filteredRefs.length ? `
          <div class="db-ref-grid">
            ${filteredRefs.map((ref) => {
              const ap = APIFY_GATE_LABELS[ref.apify_gate_status] || { label: ref.apify_gate_status, cls: "na" };
              return `<div class="db-ref-card">
                <div class="row-wrap" style="justify-content:space-between;gap:6px;">
                  <span class="badge info">${escapeHtml(ref.category)}</span>
                  <span class="apify-badge ${ap.cls}">${ref.is_apify_gated ? "🔒 " : ""}${escapeHtml(ap.label)}</span>
                </div>
                <strong style="font-size:13.5px;">${escapeHtml(ref.title)}</strong>
                <div class="card-sub" style="margin:0;">${escapeHtml(ref.summary_ar || "—")}</div>
                <div class="row-wrap" style="gap:6px;margin-top:auto;">
                  <span class="db-namespace-chip">${escapeHtml(ref.source_type)}</span>
                  <span class="db-namespace-chip">PON</span>
                  <button type="button" class="btn" data-db-ref-to-imp="${escapeHtml(ref.id)}">تحويل لتحسين (Team B)</button>
                </div>
              </div>`;
            }).join("")}
          </div>
        ` : `<div class="empty-state"><div class="empty-title">لا توجد مراجع موسومة بـ [PON] بعد</div><div class="empty-sub">عند إضافة أي مرجع في Reference Dashboard بوسم <code>project_tag = 'PON'</code> سيظهر هنا تلقائياً.</div></div>`}
      </section>
    `;
  }

  function openDbImprovementModal(prefillRefId) {
    const prefillRef = prefillRefId ? ui.dbPonRefs.find((r) => r.id === prefillRefId) : null;
    const isGated = Boolean(prefillRef && (prefillRef.is_apify_gated || prefillRef.source_type === "apify_concept"));
    const nextNum = ui.dbImprovements.length + 1;
    const prefix = CFG.agentId === "agent_1" ? "A1-IMP" : "A2-IMP";
    openModal(
      `إضافة تحسين جديد (${CFG.agentLabel} — Team B)`,
      `<div class="form-stack">
        <div class="form-row-2">
          <div class="field"><label>كود التتبع</label><input id="m-imp-code" value="${prefix}-${String(nextNum).padStart(2, "0")}" /></div>
          <div class="field"><label>المحور</label>
            <select id="m-imp-pillar">
              <option value="skill">skill (مهارة)</option>
              <option value="workflow">workflow (مسار)</option>
              <option value="agent">agent (مخ الأيجنت)</option>
              <option value="scraper_input">scraper_input (قناة إدخال مثل Instant Data Scraper)</option>
            </select>
          </div>
        </div>
        <div class="field"><label>اسم المهارة / الأداة المستهدفة</label><input id="m-imp-skill" value="${escapeHtml(prefillRef ? prefillRef.title : "")}" placeholder="مثال: Instant Data Scraper أو positioning" /></div>
        <div class="form-row-2">
          <div class="field"><label>رقم الفجوة المسجّلة</label><input id="m-imp-gap" placeholder="مثال: G20 أو A2-GAP-03" /></div>
          <div class="field"><label>حالة بوابة Apify</label>
            <select id="m-imp-apify-status">
              <option value="not_applicable" ${!isGated ? "selected" : ""}>غير مشروط بـ Apify</option>
              <option value="pending" ${isGated ? "selected" : ""}>معلّق (بانتظار التقييم)</option>
              <option value="accepted">مقبول</option>
              <option value="rejected">مرفوض</option>
            </select>
          </div>
        </div>
        <div class="field"><label>إجابة بوابة Apify: هل يحل فجوة مسجّلة فعلاً في ${escapeHtml(CFG.agentLabel)} ويضيف قيمة في السوق المصري؟</label><textarea id="m-imp-apify-ans" placeholder="اكتب الإجابة بالدليل..."></textarea></div>
        <div class="field"><label>ربط بمرجع [PON] (اختياري)</label>
          <select id="m-imp-ref">
            <option value="">بدون ربط</option>
            ${ui.dbPonRefs.map((r) => `<option value="${escapeHtml(r.id)}" ${prefillRefId === r.id ? "selected" : ""}>${escapeHtml(r.title)} (${escapeHtml(r.category)})</option>`).join("")}
          </select>
        </div>
      </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-cta" id="m-imp-save">حفظ في Supabase</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-imp-save").onclick = async () => {
      const code = document.getElementById("m-imp-code").value.trim();
      if (!code) { showToast("اكتب كود التتبع أولاً"); return; }
      try {
        await window.PONHubSupabase.createAgentImprovement(CFG.agentId, {
          tracker_code: code,
          target_pillar: document.getElementById("m-imp-pillar").value,
          target_skill_name: document.getElementById("m-imp-skill").value.trim(),
          team_tag: "team_b_challenger",
          linked_gap_id: document.getElementById("m-imp-gap").value.trim() || null,
          apify_gate_status: document.getElementById("m-imp-apify-status").value,
          apify_gate_answer: document.getElementById("m-imp-apify-ans").value.trim() || null,
          reference_id: document.getElementById("m-imp-ref").value || null,
          promotion_status: "proposed",
          founder_approved: false
        });
        closeModal();
        showToast("تم حفظ التحسين بنجاح");
        await loadDbImprovementsData(true);
      } catch (err) {
        ui.dbError = err && err.message ? err.message : String(err);
        closeModal();
        render();
      }
    };
  }

  function bindDbEvents() {
    const loginForm = document.getElementById("db-login-form");
    if (loginForm) {
      loginForm.onsubmit = async (ev) => {
        ev.preventDefault();
        const email = document.getElementById("db-login-email").value.trim();
        const pass = document.getElementById("db-login-pass").value;
        try {
          await window.PONHubSupabase.signIn(email, pass);
          showToast("تم تسجيل دخول المؤسس بنجاح");
          await loadDbImprovementsData(true);
        } catch (err) {
          ui.dbError = err && err.message ? err.message : String(err);
          render();
        }
      };
    }
    const refreshBtn = document.getElementById("btn-db-refresh");
    if (refreshBtn) refreshBtn.onclick = () => loadDbImprovementsData(true);
    const logoutBtn = document.getElementById("btn-db-logout");
    if (logoutBtn) logoutBtn.onclick = async () => {
      await window.PONHubSupabase.signOut();
      ui.dbLoaded = false;
      ui.dbImprovements = [];
      ui.dbPonRefs = [];
      showToast("تم تسجيل الخروج");
      render();
    };
    const addBtn = document.getElementById("btn-db-add-imp");
    if (addBtn) addBtn.onclick = () => openDbImprovementModal(null);
    document.querySelectorAll("[data-db-team-filter]").forEach((btn) => {
      btn.onclick = () => { ui.dbTeamFilter = btn.dataset.dbTeamFilter; render(); };
    });
    const refSel = document.getElementById("db-ref-cat-filter");
    if (refSel) refSel.onchange = () => { ui.dbRefCategoryFilter = refSel.value; render(); };
    document.querySelectorAll("[data-db-ref-to-imp]").forEach((btn) => {
      btn.onclick = () => openDbImprovementModal(btn.dataset.dbRefToImp);
    });
    document.querySelectorAll("[data-db-approve]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          await window.PONHubSupabase.updateAgentImprovement(CFG.agentId, btn.dataset.dbApprove, { founder_approved: true });
          showToast("تم تسجيل اعتماد المؤسس");
          await loadDbImprovementsData(true);
        } catch (err) {
          ui.dbError = err && err.message ? err.message : String(err);
          render();
        }
      };
    });
    document.querySelectorAll("[data-db-promote]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          await window.PONHubSupabase.updateAgentImprovement(CFG.agentId, btn.dataset.dbPromote, {
            promotion_status: "promoted_to_team_a",
            team_tag: "team_a_baseline"
          });
          showToast("تمت الترقية إلى Team A بنجاح");
          await loadDbImprovementsData(true);
        } catch (err) {
          ui.dbError = err && err.message ? err.message : String(err);
          render();
        }
      };
    });
  }

  /* ---------- Render Orchestrator ---------- */
  function render() {
    updateBadges();
    const container = document.getElementById("app-content");
    if (!container) return;
    if (ui.view === "overview") container.innerHTML = renderOverview();
    else if (ui.view === "pillars") container.innerHTML = renderPillars();
    else if (ui.view === "extractions") container.innerHTML = renderExtractions();
    else if (ui.view === "scorecard") container.innerHTML = renderScorecard();
    else if (ui.view === "compare") container.innerHTML = renderCompare();
    else if (ui.view === "export") container.innerHTML = renderExport();
    else if (ui.view === "db_improvements") {
      container.innerHTML = renderDbImprovements();
      if (window.PONHubSupabase && window.PONHubSupabase.getSession() && !ui.dbLoaded && !ui.dbLoading && !ui.dbError) {
        loadDbImprovementsData(false);
      }
    }
    bindViewEvents();
    bindDbEvents();
  }

  /* ---------- Modal Helpers ---------- */
  function openModal(title, bodyHtml, footerHtml) {
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-body").innerHTML = bodyHtml;
    document.getElementById("modal-footer").innerHTML = footerHtml;
    document.getElementById("modal-overlay").hidden = false;
  }

  function closeModal() {
    document.getElementById("modal-overlay").hidden = true;
    document.getElementById("modal-body").innerHTML = "";
    document.getElementById("modal-footer").innerHTML = "";
  }

  function openTaskModal(taskId) {
    const task = state.tasks.find((t) => t.id === taskId);
    if (!task) return;
    openModal(
      `تعديل المهمة ${task.id}`,
      `<div class="form-stack">
         <div class="field">
           <label>عنوان المهمة</label>
           <input type="text" id="m-task-title" value="${escapeHtml(task.title)}" />
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>الحالة</label>
             <select id="m-task-status">
               <option value="pending" ${task.status === "pending" ? "selected" : ""}>معلّق</option>
               <option value="in_progress" ${task.status === "in_progress" ? "selected" : ""}>قيد التنفيذ</option>
               <option value="review" ${task.status === "review" ? "selected" : ""}>جاهز للمراجعة</option>
               <option value="done" ${task.status === "done" ? "selected" : ""}>مكتمل ✅</option>
             </select>
           </div>
           <div class="field">
             <label>المسؤول</label>
             <input type="text" id="m-task-owner" value="${escapeHtml(task.owner || "")}" />
           </div>
         </div>
         <div class="field">
           <label>الدليل / الملاحظة التنفيذية</label>
           <textarea id="m-task-evidence" placeholder="اكتب الدليل الفعلي أو ما ينتظر قرار المالك...">${escapeHtml(task.evidenceNote || "")}</textarea>
         </div>
       </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-teal" id="m-save">حفظ التغييرات</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-save").onclick = () => {
      task.title = document.getElementById("m-task-title").value.trim() || task.title;
      task.status = document.getElementById("m-task-status").value;
      task.owner = document.getElementById("m-task-owner").value.trim();
      task.evidenceNote = document.getElementById("m-task-evidence").value.trim();
      task.updatedAt = todayIso();
      saveState(`تم تحديث المهمة ${task.id}`);
      closeModal();
      render();
    };
  }

  function openBrandModal(brandId) {
    const isNew = !brandId;
    const brand = isNew ? createEmptyBrand("", "مطعم") : state.brands.find((b) => b.id === brandId);
    if (!brand) return;
    openModal(
      isNew ? "إضافة براند جديد للدفعة" : `بيانات وروابط: ${brand.name}`,
      `<div class="form-stack">
         <div class="form-row-2">
           <div class="field">
             <label>اسم البراند</label>
             <input type="text" id="m-br-name" value="${escapeHtml(brand.name)}" placeholder="مثال: Roots" />
           </div>
           <div class="field">
             <label>القطاع</label>
             <select id="m-br-sector">
               <option value="مطعم" ${brand.sector === "مطعم" ? "selected" : ""}>مطعم</option>
               <option value="كافيه" ${brand.sector === "كافيه" ? "selected" : ""}>كافيه</option>
               <option value="ملابس" ${brand.sector === "ملابس" ? "selected" : ""}>ملابس</option>
             </select>
           </div>
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>التصنيف الفرعي</label>
             <input type="text" id="m-br-sub" value="${escapeHtml(brand.subSector || "")}" />
           </div>
           <div class="field">
             <label>حالة المسار (Pipeline Stage)</label>
             <select id="m-br-stage">
               <option value="awaiting_url" ${brand.pipelineStage === "awaiting_url" ? "selected" : ""}>بانتظار تأكيد الرابط</option>
               <option value="agent1_done" ${brand.pipelineStage === "agent1_done" ? "selected" : ""}>تم سحب Agent 1</option>
               <option value="round1_done" ${brand.pipelineStage === "round1_done" ? "selected" : ""}>تم تثبيت جولة 1</option>
               <option value="round2_done" ${brand.pipelineStage === "round2_done" ? "selected" : ""}>اكتملت جولة 2</option>
             </select>
           </div>
         </div>
         <div class="field">
           <label>رابط Facebook</label>
           <input type="url" id="m-br-fb" value="${escapeHtml((brand.urls && brand.urls.fb) || "")}" placeholder="https://www.facebook.com/..." />
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>رابط Instagram</label>
             <input type="url" id="m-br-ig" value="${escapeHtml((brand.urls && brand.urls.ig) || "")}" placeholder="https://www.instagram.com/..." />
           </div>
           <div class="field">
             <label>رابط TikTok</label>
             <input type="url" id="m-br-tt" value="${escapeHtml((brand.urls && brand.urls.tt) || "")}" placeholder="https://www.tiktok.com/..." />
           </div>
         </div>
         <div class="field">
           <label>ملاحظات</label>
           <textarea id="m-br-notes">${escapeHtml(brand.notes || "")}</textarea>
         </div>
       </div>`,
      `${!isNew && state.brands.length > 1 ? `<button type="button" class="btn btn-danger" id="m-br-del" style="margin-inline-end:auto;">حذف البراند</button>` : ""}
       <button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-teal" id="m-save">${isNew ? "إضافة" : "حفظ"}</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    const delBtn = document.getElementById("m-br-del");
    if (delBtn) {
      delBtn.onclick = () => {
        state.brands = state.brands.filter((b) => b.id !== brand.id);
        if (ui.selectedBrandId === brand.id && state.brands[0]) ui.selectedBrandId = state.brands[0].id;
        saveState(`تم حذف ${brand.name}`);
        closeModal();
        render();
      };
    }
    document.getElementById("m-save").onclick = () => {
      const name = document.getElementById("m-br-name").value.trim();
      if (!name) {
        showToast("اكتب اسم البراند أولاً.");
        return;
      }
      brand.name = name;
      brand.sector = document.getElementById("m-br-sector").value;
      brand.subSector = document.getElementById("m-br-sub").value.trim() || "—";
      brand.pipelineStage = document.getElementById("m-br-stage").value;
      brand.urls = {
        fb: document.getElementById("m-br-fb").value.trim(),
        ig: document.getElementById("m-br-ig").value.trim(),
        tt: document.getElementById("m-br-tt").value.trim()
      };
      brand.notes = document.getElementById("m-br-notes").value.trim();
      if (isNew) {
        state.brands.push(brand);
        ui.selectedBrandId = brand.id;
      }
      saveState(isNew ? `تمت إضافة ${brand.name}` : `تم حفظ بيانات ${brand.name}`);
      closeModal();
      render();
    };
  }

  function openGapModal(pillarKey) {
    const label = pillarKey === "agent" ? "محور الـ Agent" : "محور الـ Workflow";
    openModal(
      `تسجيل فجوة جديدة في ${label}`,
      `<div class="form-stack">
         <div class="field">
           <label>عنوان الفجوة</label>
           <input type="text" id="m-gap-title" placeholder="مثال: ضعف الربط بين العرض والرد في الواتساب" />
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>الخطورة</label>
             <select id="m-gap-sev">
               <option value="high">عالية</option>
               <option value="medium" selected>متوسطة</option>
               <option value="low">بسيطة</option>
             </select>
           </div>
           <div class="field">
             <label>الملف المستهدف</label>
             <input type="text" id="m-gap-file" placeholder="power-of-now-agent2/SKILL.md" />
           </div>
         </div>
         <div class="field">
           <label>الدليل من تجربة الـ 7 براندات</label>
           <textarea id="m-gap-ev" placeholder="اذكر البراند والسطر أو المخرج الذي كشف الفجوة..."></textarea>
         </div>
       </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-teal" id="m-save">تسجيل الفجوة</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-save").onclick = () => {
      const title = document.getElementById("m-gap-title").value.trim();
      if (!title) {
        showToast("اكتب عنوان الفجوة أولاً.");
        return;
      }
      if (!Array.isArray(state.pillars[pillarKey].gaps)) state.pillars[pillarKey].gaps = [];
      state.pillars[pillarKey].gaps.push({
        id: `G-${Date.now().toString(36)}`,
        title,
        severity: document.getElementById("m-gap-sev").value,
        targetFile: document.getElementById("m-gap-file").value.trim(),
        evidence: document.getElementById("m-gap-ev").value.trim(),
        resolved: false
      });
      saveState("تم تسجيل الفجوة بالدليل");
      closeModal();
      render();
    };
  }

  function openSkillModal(msId, skillName) {
    let skill = null;
    if (msId === "ONDEMAND") {
      skill = (state.pillars.onDemandSkills || []).find((s) => s.name === skillName);
    } else {
      const ms = state.pillars.milestones.find((m) => m.id === msId);
      if (ms) skill = ms.skills.find((s) => s.name === skillName);
    }
    if (!skill) return;

    openModal(
      `فحص مهارة: ${skill.name}`,
      `<div class="form-stack">
         <div class="check-item">
           <div class="muted">${msId === "ONDEMAND" ? "On-Demand Skill" : `المحطة: ${escapeHtml(msId)}`}</div>
           <div style="font-size:13px;">${escapeHtml(skill.role)}</div>
         </div>
         <div class="field">
           <label>حالة المهارة</label>
           <select id="m-sk-status">
             <option value="unrated" ${skill.status === "unrated" ? "selected" : ""}>لم يُفحص بعد</option>
             <option value="strong" ${skill.status === "strong" ? "selected" : ""}>قوية (مستوى وكالة) ✅</option>
             <option value="needs_upgrade" ${skill.status === "needs_upgrade" ? "selected" : ""}>تحتاج تطوير ⚠️</option>
             <option value="critical_gap" ${skill.status === "critical_gap" ? "selected" : ""}>فجوة حرجة ❌</option>
           </select>
         </div>
         <div class="field">
           <label>الدليل من الـ 7 براندات</label>
           <textarea id="m-sk-note" placeholder="أين نجحت أو قصّرت هذه المهارة تحديداً؟">${escapeHtml(skill.note || "")}</textarea>
         </div>
       </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-teal" id="m-save">حفظ التقييم</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-save").onclick = () => {
      skill.status = document.getElementById("m-sk-status").value;
      skill.note = document.getElementById("m-sk-note").value.trim();
      saveState(`تم تحديث مهارة ${skill.name}`);
      closeModal();
      render();
    };
  }

  function openExtractionModal(extId) {
    const isNew = !extId;
    const item = isNew
      ? {
          id: `EX-${String(state.extractions.length + 1).padStart(2, "0")}`,
          title: "",
          pillar: "Skills",
          milestoneId: "M3",
          targetFile: "",
          gapEvidence: "",
          sourceType: "references-dashboard-v8",
          sourceUrl: "",
          extractedText: "",
          rationale: "",
          approvalStatus: "pending_review",
          appliedInA208: false,
          founderNote: "",
          createdAt: todayIso(),
          decidedAt: ""
        }
      : state.extractions.find((e) => e.id === extId);
    if (!item) return;

    openModal(
      isNew ? "إضافة نص مستخرج جديد (Exact Fit Text)" : `تعديل البند ${item.id}`,
      `<div class="form-stack">
         <div class="field">
           <label>عنوان النص / القالب المقترح</label>
           <input type="text" id="m-ex-title" value="${escapeHtml(item.title)}" placeholder="مثال: إطار تسعير العروض للكافيهات في أوقات الركود" />
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>المحور</label>
             <select id="m-ex-pillar">
               <option value="Agent" ${item.pillar === "Agent" ? "selected" : ""}>Agent</option>
               <option value="Workflow" ${item.pillar === "Workflow" ? "selected" : ""}>Workflow</option>
               <option value="Skills" ${item.pillar === "Skills" ? "selected" : ""}>Skills</option>
             </select>
           </div>
           <div class="field">
             <label>المحطة (إن وُجدت)</label>
             <select id="m-ex-ms">
               <option value="" ${!item.milestoneId ? "selected" : ""}>عام</option>
               ${["M1", "M2", "M3", "M4", "M5", "M6"].map((m) => `<option value="${m}" ${item.milestoneId === m ? "selected" : ""}>${m}</option>`).join("")}
             </select>
           </div>
         </div>
         <div class="form-row-2">
           <div class="field">
             <label>المصدر</label>
             <select id="m-ex-src-type">
               <option value="references-dashboard-v8" ${item.sourceType === "references-dashboard-v8" ? "selected" : ""}>references-dashboard-v8</option>
               <option value="GitHub" ${item.sourceType === "GitHub" ? "selected" : ""}>GitHub</option>
               <option value="Other" ${item.sourceType === "Other" ? "selected" : ""}>مصدر آخر</option>
             </select>
           </div>
           <div class="field">
             <label>الملف المستهدف داخل Agent 2</label>
             <input type="text" id="m-ex-target" value="${escapeHtml(item.targetFile || "")}" placeholder="power-of-now-agent2/.agent/skills/..." />
           </div>
         </div>
         <div class="field">
           <label>رابط المصدر أو اسم الملف الخارجي</label>
           <input type="text" id="m-ex-url" value="${escapeHtml(item.sourceUrl || "")}" placeholder="https://github.com/... أو مسار الملف" />
         </div>
         <div class="field">
           <label>1) الفجوة بالدليل من الـ 7 براندات</label>
           <textarea id="m-ex-gap" placeholder="ما هي المشكلة الفعلية التي رصدناها؟">${escapeHtml(item.gapEvidence || "")}</textarea>
         </div>
         <div class="field">
           <label>2) النص المستخرج بالظبط (Exact Fit Text — بعد التطويع المصري)</label>
           <textarea id="m-ex-text" style="min-height:110px;" placeholder="الصق النص/الـ Framework/Checklist المراد إضافته بالظبط...">${escapeHtml(item.extractedText || "")}</textarea>
         </div>
         <div class="field">
           <label>3) ليه النص ده لوحده؟</label>
           <textarea id="m-ex-why" placeholder="كيف يحل هذا النص الفجوة بدون تضخيم السياق؟">${escapeHtml(item.rationale || "")}</textarea>
         </div>
       </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn btn-cta" id="m-save">${isNew ? "إرسال لبوابة الموافقة ⛔" : "حفظ التعديلات"}</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-save").onclick = () => {
      const title = document.getElementById("m-ex-title").value.trim();
      const extractedText = document.getElementById("m-ex-text").value.trim();
      if (!title || !extractedText) {
        showToast("العنوان والنص المستخرج مطلوبان.");
        return;
      }
      item.title = title;
      item.pillar = document.getElementById("m-ex-pillar").value;
      item.milestoneId = document.getElementById("m-ex-ms").value || null;
      item.sourceType = document.getElementById("m-ex-src-type").value;
      item.targetFile = document.getElementById("m-ex-target").value.trim();
      item.sourceUrl = document.getElementById("m-ex-url").value.trim();
      item.gapEvidence = document.getElementById("m-ex-gap").value.trim();
      item.extractedText = extractedText;
      item.rationale = document.getElementById("m-ex-why").value.trim();
      if (isNew) state.extractions.unshift(item);
      saveState(isNew ? "تم إرسال النص لبوابة الموافقة ⛔" : `تم تحديث ${item.id}`);
      closeModal();
      ui.view = "extractions";
      render();
    };
  }

  function openDecisionModal(extId, decision) {
    const item = state.extractions.find((e) => e.id === extId);
    if (!item) return;
    const label = decision === "approved" ? "موافقة" : decision === "rejected" ? "رفض" : "طلب تعديل";
    openModal(
      `قرار المالك — ${label} (${item.id})`,
      `<div class="form-stack">
         <div class="check-item"><strong>${escapeHtml(item.title)}</strong></div>
         <div class="field">
           <label>ملاحظة المالك (اختيارية للموافقة، مُستحسنة للتعديل/الرفض)</label>
           <textarea id="m-dec-note" placeholder="اكتب سبب القرار أو التعديل المطلوب...">${escapeHtml(item.founderNote || "")}</textarea>
         </div>
       </div>`,
      `<button type="button" class="btn" id="m-cancel">إلغاء</button>
       <button type="button" class="btn ${decision === "rejected" ? "btn-danger" : "btn-teal"}" id="m-confirm">تأكيد: ${label}</button>`
    );
    document.getElementById("m-cancel").onclick = closeModal;
    document.getElementById("m-confirm").onclick = () => {
      item.approvalStatus = decision;
      item.founderNote = document.getElementById("m-dec-note").value.trim();
      item.decidedAt = todayIso();
      if (decision !== "approved") item.appliedInA208 = false;
      saveState(`تم تسجيل القرار: ${label}`);
      closeModal();
      render();
    };
  }

  /* ---------- Event Binding ---------- */
  function bindViewEvents() {
    document.querySelectorAll("[data-goto-view]").forEach((btn) => {
      btn.onclick = () => {
        ui.view = btn.dataset.gotoView;
        render();
      };
    });

    const addBrandHero = document.getElementById("btn-add-brand-hero");
    if (addBrandHero) addBrandHero.onclick = () => openBrandModal(null);
    const addBrandSide = document.getElementById("btn-add-brand-side");
    if (addBrandSide) addBrandSide.onclick = () => openBrandModal(null);

    const fPhase = document.getElementById("filter-phase");
    if (fPhase) {
      fPhase.onchange = () => {
        ui.phaseFilter = fPhase.value;
        render();
      };
    }
    const fStatus = document.getElementById("filter-task-status");
    if (fStatus) {
      fStatus.onchange = () => {
        ui.taskStatusFilter = fStatus.value;
        render();
      };
    }

    document.querySelectorAll(".task-status-select").forEach((sel) => {
      sel.onchange = () => {
        const task = state.tasks.find((t) => t.id === sel.dataset.taskId);
        if (!task) return;
        task.status = sel.value;
        task.updatedAt = todayIso();
        saveState(`تم تحديث ${task.id}`);
        render();
      };
    });

    document.querySelectorAll("[data-edit-task]").forEach((btn) => {
      btn.onclick = () => openTaskModal(btn.dataset.editTask);
    });

    document.querySelectorAll("[data-edit-brand]").forEach((btn) => {
      btn.onclick = () => openBrandModal(btn.dataset.editBrand);
    });

    document.querySelectorAll("[data-open-scorecard]").forEach((btn) => {
      btn.onclick = () => {
        ui.selectedBrandId = btn.dataset.openScorecard;
        ui.scorecardRound = ui.globalRound;
        ui.view = "scorecard";
        render();
      };
    });

    /* Pillars */
    document.querySelectorAll("[data-pillar-tab]").forEach((btn) => {
      btn.onclick = () => {
        ui.pillarTab = btn.dataset.pillarTab;
        render();
      };
    });

    document.querySelectorAll(".pillar-check-status").forEach((sel) => {
      sel.onchange = () => {
        const c = state.pillars[sel.dataset.pillar].checks.find((x) => x.id === sel.dataset.checkId);
        if (!c) return;
        c.status = sel.value;
        saveState("تم حفظ حالة البند");
        render();
      };
    });

    document.querySelectorAll(".pillar-check-note").forEach((ta) => {
      ta.onblur = () => {
        const c = state.pillars[ta.dataset.pillar].checks.find((x) => x.id === ta.dataset.checkId);
        if (!c) return;
        c.note = ta.value.trim();
        saveState();
      };
    });

    document.querySelectorAll("[data-add-gap]").forEach((btn) => {
      btn.onclick = () => openGapModal(btn.dataset.addGap);
    });

    document.querySelectorAll("[data-toggle-gap]").forEach((btn) => {
      btn.onclick = () => {
        const g = (state.pillars[btn.dataset.pillar].gaps || []).find((x) => x.id === btn.dataset.toggleGap);
        if (!g) return;
        g.resolved = !g.resolved;
        saveState(g.resolved ? "تم إغلاق الفجوة" : "تمت إعادة فتح الفجوة");
        render();
      };
    });

    document.querySelectorAll("[data-delete-gap]").forEach((btn) => {
      btn.onclick = () => {
        state.pillars[btn.dataset.pillar].gaps = (state.pillars[btn.dataset.pillar].gaps || []).filter(
          (x) => x.id !== btn.dataset.deleteGap
        );
        saveState("تم حذف الفجوة");
        render();
      };
    });

    document.querySelectorAll(".ms-sector-select").forEach((sel) => {
      sel.onchange = () => {
        const ms = state.pillars.milestones.find((m) => m.id === sel.dataset.msId);
        if (!ms) return;
        ms.sectorRatings[sel.dataset.sector] = sel.value ? Number(sel.value) : null;
        saveState(`تم تحديث تقييم ${ms.id}`);
        updateBadges();
      };
    });

    document.querySelectorAll("[data-edit-skill]").forEach((btn) => {
      btn.onclick = () => {
        const parts = btn.dataset.editSkill.split("::");
        openSkillModal(parts[0], parts[1]);
      };
    });

    /* Extractions */
    document.querySelectorAll("[data-open-new-extraction]").forEach((btn) => {
      btn.onclick = () => openExtractionModal(null);
    });
    document.querySelectorAll("[data-edit-extraction]").forEach((btn) => {
      btn.onclick = () => openExtractionModal(btn.dataset.editExtraction);
    });
    document.querySelectorAll("[data-delete-extraction]").forEach((btn) => {
      btn.onclick = () => {
        state.extractions = state.extractions.filter((e) => e.id !== btn.dataset.deleteExtraction);
        saveState("تم حذف البند");
        render();
      };
    });
    document.querySelectorAll("[data-decide-extraction]").forEach((btn) => {
      btn.onclick = () => openDecisionModal(btn.dataset.decideExtraction, btn.dataset.decision);
    });
    document.querySelectorAll("[data-ext-filter]").forEach((btn) => {
      btn.onclick = () => {
        ui.extractionFilter = btn.dataset.extFilter;
        render();
      };
    });
    document.querySelectorAll(".apply-a208-toggle").forEach((chk) => {
      chk.onchange = () => {
        const item = state.extractions.find((e) => e.id === chk.dataset.extractionId);
        if (!item || item.approvalStatus !== "approved") return;
        item.appliedInA208 = chk.checked;
        saveState(chk.checked ? "تم تعليم البند كمطبّق في A2-08" : "تم إلغاء علامة التطبيق");
        render();
      };
    });

    /* Scorecard */
    document.querySelectorAll("[data-select-brand]").forEach((btn) => {
      btn.onclick = () => {
        ui.selectedBrandId = btn.dataset.selectBrand;
        render();
      };
    });
    document.querySelectorAll("[data-sc-round]").forEach((btn) => {
      btn.onclick = () => {
        ui.scorecardRound = btn.dataset.scRound;
        ui.globalRound = btn.dataset.scRound;
        render();
      };
    });
    document.querySelectorAll("[data-set-la]").forEach((btn) => {
      btn.onclick = () => {
        const brand = state.brands.find((b) => b.id === ui.selectedBrandId);
        if (!brand) return;
        brand[ui.scorecardRound].layerA[btn.dataset.setLa] = btn.dataset.val || null;
        if (brand[ui.scorecardRound].layerA[btn.dataset.setLa] && brand.pipelineStage === "agent1_done") {
          brand.pipelineStage = ui.scorecardRound === "round2" ? "round2_done" : "round1_done";
        }
        saveState();
        render();
      };
    });
    document.querySelectorAll("[data-set-lb]").forEach((btn) => {
      btn.onclick = () => {
        const brand = state.brands.find((b) => b.id === ui.selectedBrandId);
        if (!brand) return;
        const cid = btn.dataset.setLb;
        if (!brand[ui.scorecardRound].layerB[cid]) brand[ui.scorecardRound].layerB[cid] = { score: null, note: "" };
        brand[ui.scorecardRound].layerB[cid].score = btn.dataset.score ? Number(btn.dataset.score) : null;
        if (brand[ui.scorecardRound].layerB[cid].score != null && brand.pipelineStage === "agent1_done") {
          brand.pipelineStage = ui.scorecardRound === "round2" ? "round2_done" : "round1_done";
        }
        saveState();
        render();
      };
    });
    document.querySelectorAll(".lb-note-input").forEach((inp) => {
      inp.onblur = () => {
        const brand = state.brands.find((b) => b.id === ui.selectedBrandId);
        if (!brand) return;
        const cid = inp.dataset.lbId;
        if (!brand[ui.scorecardRound].layerB[cid]) brand[ui.scorecardRound].layerB[cid] = { score: null, note: "" };
        brand[ui.scorecardRound].layerB[cid].note = inp.value.trim();
        saveState();
      };
    });
    const dsInput = document.getElementById("delta-summary-input");
    if (dsInput) {
      dsInput.onblur = () => {
        const brand = state.brands.find((b) => b.id === dsInput.dataset.brandId);
        if (!brand) return;
        brand.round2.deltaSummary = dsInput.value.trim();
        saveState();
      };
    }

    /* Compare Filters */
    const cmpSec = document.getElementById("cmp-sector");
    if (cmpSec) {
      cmpSec.onchange = () => {
        ui.compareSectorFilter = cmpSec.value;
        render();
      };
    }
    const cmpLa = document.getElementById("cmp-la");
    if (cmpLa) {
      cmpLa.onchange = () => {
        ui.compareLayerAFilter = cmpLa.value;
        render();
      };
    }

    /* Export Actions */
    const copyMdBtn = document.getElementById("btn-copy-md");
    if (copyMdBtn) {
      copyMdBtn.onclick = async () => {
        const md = generateProgressMarkdown();
        try {
          await navigator.clipboard.writeText(md);
          showToast("تم نسخ Markdown للحافظة.");
        } catch (_err) {
          showToast("تعذّر النسخ التلقائي — استخدم زر التحميل.");
        }
      };
    }

    const dlMdBtn = document.getElementById("btn-download-md");
    if (dlMdBtn) {
      dlMdBtn.onclick = () => {
        downloadFile(`${CFG.exportFilename}`, generateProgressMarkdown(), "text/markdown;charset=utf-8");
        showToast(`تم تحميل ${CFG.exportFilename}`);
      };
    }

    const exJsonBtn = document.getElementById("btn-export-json");
    if (exJsonBtn) {
      exJsonBtn.onclick = () => {
        downloadFile(`${CFG.backupPrefix}-${todayIso()}.json`, JSON.stringify(state, null, 2), "application/json;charset=utf-8");
        showToast("تم تصدير النسخة الاحتياطية JSON");
      };
    }

    const impInput = document.getElementById("input-import-json");
    if (impInput) {
      impInput.onchange = (ev) => {
        const file = ev.target.files && ev.target.files[0];
        if (!file) return;
        const reader = new FileReader();
        reader.onload = () => {
          try {
            const parsed = JSON.parse(String(reader.result || "{}"));
            if (!Array.isArray(parsed.tasks) || !Array.isArray(parsed.brands)) {
              showToast("ملف JSON غير صالح (يجب أن يحتوي tasks و brands).");
              return;
            }
            state = mergeWithSeed(parsed);
            saveState("تم استيراد البيانات بنجاح");
            render();
          } catch (_err) {
            showToast("تعذّر قراءة ملف JSON.");
          }
        };
        reader.readAsText(file, "utf-8");
      };
    }

    const resetBtn = document.getElementById("btn-reset-state");
    if (resetBtn) {
      resetBtn.onclick = () => {
        openModal(
          "تأكيد إعادة ضبط اللوحة",
          `<p style="margin:0;">هل أنت متأكد من مسح جميع التعديلات والتقييمات المحفوظة في المتصفح والرجوع لبيانات البداية النظيفة؟ يمكنك تصدير نسخة JSON أولاً من نفس الصفحة.</p>`,
          `<button type="button" class="btn" id="m-cancel">إلغاء</button>
           <button type="button" class="btn btn-danger" id="m-reset-confirm">نعم، أعد الضبط</button>`
        );
        document.getElementById("m-cancel").onclick = closeModal;
        document.getElementById("m-reset-confirm").onclick = () => {
          localStorage.removeItem(STORAGE_KEY);
          state = getSeed();
          ui.selectedBrandId = state.brands[0] ? state.brands[0].id : "";
          closeModal();
          showToast("تمت إعادة ضبط اللوحة بنجاح");
          render();
        };
      };
    }
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  /* ---------- Global Chrome Wiring ---------- */
  function init() {
    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        ui.view = btn.dataset.view;
        closeMobileSidebar();
        render();
      });
    });

    document.querySelectorAll("[data-global-round]").forEach((btn) => {
      btn.addEventListener("click", () => {
        ui.globalRound = btn.dataset.globalRound;
        ui.scorecardRound = btn.dataset.globalRound;
        render();
      });
    });

    document.getElementById("btn-quick-add-extraction").addEventListener("click", () => {
      closeMobileSidebar();
      openExtractionModal(null);
    });

    document.getElementById("btn-quick-export").addEventListener("click", () => {
      closeMobileSidebar();
      ui.view = "export";
      render();
    });

    document.getElementById("modal-close-btn").addEventListener("click", closeModal);
    document.getElementById("modal-overlay").addEventListener("click", (e) => {
      if (e.target.id === "modal-overlay") closeModal();
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !document.getElementById("modal-overlay").hidden) {
        closeModal();
      }
    });

    const menuBtn = document.getElementById("mobile-menu-btn");
    const backdrop = document.getElementById("sidebar-backdrop");
    menuBtn.addEventListener("click", () => {
      document.getElementById("sidebar").classList.add("open");
      backdrop.classList.add("open");
    });
    backdrop.addEventListener("click", closeMobileSidebar);

    render();
  }

  function closeMobileSidebar() {
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sidebar-backdrop").classList.remove("open");
  }

  document.addEventListener("DOMContentLoaded", init);
})();
