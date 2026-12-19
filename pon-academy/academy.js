/* Power of Now OS — Isolated Interactive Core Academy (pon-academy)
 * Dynamically powered by ../pon-hub/hub-data.js (window.PON_HUB_DATA).
 * Zero hardcoded inventories: any new skill, command, script, routing rule,
 * agent, telemetry run, or gap logged in pon-hub reflects here automatically.
 */

(function () {
  "use strict";

  const D = window.PON_HUB_DATA || null;
  const SCORE_KEY = "pon_academy_score_v1";

  function loadScore() {
    try {
      const raw = localStorage.getItem(SCORE_KEY);
      if (!raw) return { orchRight: 0, orchTotal: 0, dbgRight: 0, dbgTotal: 0, streak: 0 };
      const parsed = JSON.parse(raw);
      return {
        orchRight: Number(parsed.orchRight || 0),
        orchTotal: Number(parsed.orchTotal || 0),
        dbgRight: Number(parsed.dbgRight || 0),
        dbgTotal: Number(parsed.dbgTotal || 0),
        streak: Number(parsed.streak || 0),
      };
    } catch {
      return { orchRight: 0, orchTotal: 0, dbgRight: 0, dbgTotal: 0, streak: 0 };
    }
  }

  function saveScore() {
    try {
      localStorage.setItem(SCORE_KEY, JSON.stringify(state.score));
    } catch {
      // ignore storage quota errors
    }
  }

  const state = {
    activeMode: "map",
    selectedWingIndex: 0,
    selectedRoutingIndex: 0,
    mapSearch: "",
    // Mode 2: Orchestrator game
    orchScenarios: [],
    orchIdx: 0,
    orchPickedCmd: "",
    orchPickedRoute: "",
    orchSubmitted: false,
    // Mode 3: Debugger game
    dbgCases: [],
    dbgIdx: 0,
    dbgPickedIdx: -1,
    dbgSubmitted: false,
    score: loadScore(),
  };

  function esc(v) {
    return String(v ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatInlineText(v) {
    return esc(v)
      .replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>')
      .replace(/`/g, "");
  }

  function showToast(msg) {
    const wrap = document.getElementById("toast-wrap");
    if (!wrap) return;
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    wrap.appendChild(el);
    setTimeout(() => el.remove(), 2600);
  }

  function formatShortDate(iso) {
    if (!iso) return "—";
    const dt = new Date(iso);
    if (isNaN(dt.getTime())) return String(iso);
    return dt.toLocaleString("ar-EG", { dateStyle: "medium", timeStyle: "short" });
  }

  function unique(arr) {
    return Array.from(new Set(arr.filter(Boolean)));
  }

  function findWingIndexForSkill(skillWingLabel) {
    const wLabel = String(skillWingLabel || "");
    if (wLabel.includes("1")) return 0;
    if (wLabel.includes("2")) return 1;
    if (wLabel.includes("3")) return 2;
    return -1;
  }

  function renderHeader() {
    if (!D) return;
    const badge = document.getElementById("academy-sync-badge");
    const agent1Link = document.getElementById("open-agent1-link");
    if (badge) badge.textContent = "مزامنة حية: " + formatShortDate(D.generated_at);
    if (agent1Link) agent1Link.href = D.project?.agent1_dashboard_url || "http://127.0.0.1:8080/";

    const wings = D.wings || [];
    const skills = D.skills || [];
    const cmds = D.commands || [];
    const routing = D.routing || [];
    const scripts = D.scripts || [];
    const opsRuns = D.ops_telemetry?.runs || [];
    const totalAnswered = state.score.orchTotal + state.score.dbgTotal;
    const totalRight = state.score.orchRight + state.score.dbgRight;
    const accPct = totalAnswered ? Math.round((totalRight / totalAnswered) * 100) : 0;

    document.getElementById("academy-kpis").innerHTML = `
      <div class="kpi-box mint">
        <div class="kpi-label">الأجنحة والمهارات المتصلة</div>
        <div class="kpi-val">${wings.length} أجنحة • ${skills.length}</div>
        <div class="kpi-foot">مقروءة مباشرة من hub-data.js</div>
      </div>
      <div class="kpi-box yellow">
        <div class="kpi-label">الأوامر وقواعد التوجيه</div>
        <div class="kpi-val">${cmds.length} أمر • ${routing.length}</div>
        <div class="kpi-foot">مطابقة تلقائياً مع AGENTS.md</div>
      </div>
      <div class="kpi-box lavender">
        <div class="kpi-label">السكربتات والتشغيلات الحقيقية</div>
        <div class="kpi-val">${scripts.length} • ${opsRuns.length}</div>
        <div class="kpi-foot">حالات حقيقية للعبة اقفش الغلطة</div>
      </div>
      <div class="kpi-box ${totalAnswered && accPct >= 70 ? "mint" : ""}">
        <div class="kpi-label">نتيجتك في الأكاديمية</div>
        <div class="kpi-val">${totalRight} / ${totalAnswered}</div>
        <div class="kpi-foot">الدقة: ${accPct}% • السلسلة: ${state.score.streak}🔥</div>
      </div>
    `;
  }

  function switchMode(mode) {
    state.activeMode = mode;
    document.querySelectorAll(".tab-pill").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.mode === mode);
    });
    document.querySelectorAll(".mode-view").forEach(sec => {
      sec.classList.toggle("active", sec.id === "mode-" + mode);
    });
  }

  /* =========================================================================
   * MODE 1: Live Dynamic Workflow Map
   * ========================================================================= */
  function renderModeMap() {
    const box = document.getElementById("mode-map");
    if (!box || !D) return;

    const steps = D.project?.blueprint_steps || [];
    const agents = D.project?.agents || [];
    const wings = D.wings || [];
    const skills = D.skills || [];
    const routing = D.routing || [];
    const scripts = D.scripts || [];
    const docSync = D.doc_sync_map || [];

    const activeWing = wings[state.selectedWingIndex] || wings[0] || null;
    const wingSkills = skills.filter(sk => findWingIndexForSkill(sk.wing) === state.selectedWingIndex);
    const activeRoute = routing[state.selectedRoutingIndex] || routing[0] || null;

    const q = state.mapSearch.trim().toLowerCase();
    const filteredScripts = scripts.filter(s => !q || [s.name, s.title_ar, s.purpose_ar, s.path].join(" ").toLowerCase().includes(q));

    box.innerHTML = `
      <div class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">مسار النظام الكامل (من طلب المالك حتى التسليم إلى Agent 2)</h2>
            <p class="panel-note">مبني ديناميكياً من <span class="inline-code">window.PON_HUB_DATA.project</span> — أي تعديل في المعمارية يظهر هنا فوراً.</p>
          </div>
          <span class="badge mint">${steps.length} مراحل • ${agents.length} وكلاء</span>
        </div>
        <div class="flow-chain" style="margin-bottom:14px">
          ${steps.map(st => `
            <div class="flow-node">
              <span class="flow-num">${esc(st.step)}</span>
              <strong style="font-size:13.5px">${formatInlineText(st.title)}</strong>
              <p class="panel-note">${formatInlineText(st.desc)}</p>
            </div>
          `).join("")}
        </div>
        <div class="handoff-lane">
          <span class="badge yellow">1. المالك يرسل أمراً</span>
          <span class="handoff-arrow">⬅️</span>
          <span class="badge lavender">2. المنسّق (Orchestrator) يختار المسار</span>
          <span class="handoff-arrow">⬅️</span>
          <span class="badge">3. الجناح المختص ينفّذ فقط (Ready for Review)</span>
          <span class="handoff-arrow">⬅️</span>
          <span class="badge mint">4. Zero-Drift Audit + sync_pon_hub.py</span>
          <span class="handoff-arrow">⬅️</span>
          <span class="badge mint">5. Git Commit &amp; Auto-Push</span>
        </div>
      </div>

      <div class="grid-2">
        <div class="panel">
          <div class="panel-head">
            <div>
              <h2 class="panel-title">الأجنحة الثلاثة (اضغط على أي جناح لاستكشاف مهاراته)</h2>
              <p class="panel-note">مين مسؤول عن إيه؟ كل جناح يملك مهاراته فقط بدون تداخل.</p>
            </div>
            <span class="badge lavender">${skills.length} مهارة</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:10px;margin-bottom:14px">
            ${wings.map((w, idx) => {
              const cnt = skills.filter(sk => findWingIndexForSkill(sk.wing) === idx).length;
              return `
                <button class="card interactive ${idx === state.selectedWingIndex ? "selected" : ""}" data-select-wing="${idx}" type="button">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                    <strong style="font-size:14px">${formatInlineText(w.wing)}</strong>
                    <span class="badge yellow">${cnt} مهارات</span>
                  </div>
                  <p class="panel-note" style="color:var(--text-primary)">${formatInlineText(w.mandate)}</p>
                </button>
              `;
            }).join("")}
          </div>
          ${activeWing ? `
            <div class="card soft">
              <strong style="font-size:13.5px">مهارات ${formatInlineText(activeWing.wing)} (${wingSkills.length})</strong>
              <div style="display:flex;flex-direction:column;gap:8px;margin-top:4px">
                ${wingSkills.map(sk => `
                  <div style="background:var(--bg-surface);border:1.5px solid var(--border);border-radius:var(--radius-sm);padding:8px 10px">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
                      <strong style="font-size:12.5px">${formatInlineText(sk.title_ar)}</strong>
                      <span class="badge mono" style="font-size:10.5px">${esc(sk.name)}</span>
                    </div>
                    <p class="panel-note">${formatInlineText(sk.summary_ar)}</p>
                    <p class="panel-note" style="color:var(--mint-ink)"><strong>متى تشتغل:</strong> ${formatInlineText(sk.when_ar)}</p>
                  </div>
                `).join("") || `<div class="empty-state">لا توجد مهارات مرتبطة بهذا الجناح.</div>`}
              </div>
            </div>
          ` : ""}
        </div>

        <div class="panel">
          <div class="panel-head">
            <div>
              <h2 class="panel-title">الوكلاء وجدول التوجيه الذكي (Conditional Routing)</h2>
              <p class="panel-note">اضغط على أي صف لترى ما يشتغل بالضبط وما يتم تخطيه لتجنب الهدر.</p>
            </div>
            <span class="badge mint">${routing.length} مسارات</span>
          </div>

          <div class="grid-2" style="margin-bottom:14px">
            ${agents.map(ag => `
              <div class="card soft">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
                  <strong style="font-size:13px">${formatInlineText(ag.name)}</strong>
                  <span class="badge ${esc(ag.status_tone || "mint")}">${esc(ag.status)}</span>
                </div>
                <p class="panel-note">${formatInlineText(ag.business_role)}</p>
              </div>
            `).join("")}
          </div>

          <div class="table-wrap" style="margin-bottom:12px">
            <table class="pon-table">
              <thead>
                <tr>
                  <th>الأمر / النطاق</th>
                  <th>الجناح النشط</th>
                  <th>ما يتم تخطيه (Zero Overhead)</th>
                </tr>
              </thead>
              <tbody>
                ${routing.map((r, idx) => `
                  <tr class="clickable-row ${idx === state.selectedRoutingIndex ? "selected" : ""}" data-select-route="${idx}">
                    <td><strong>${formatInlineText(r.scope)}</strong></td>
                    <td>${formatInlineText(r.active_wing)}</td>
                    <td>${formatInlineText(r.skipped)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>

          ${activeRoute ? `
            <div class="card soft" id="route-detail-box">
              <strong style="font-size:13.5px">تفاصيل المسار المختار: ${formatInlineText(activeRoute.scope)}</strong>
              <p class="panel-note"><strong>الجناح والمهارات النشطة:</strong> ${formatInlineText(activeRoute.active_wing)}</p>
              <p class="panel-note"><strong>السكربتات والفحوصات التي تعمل:</strong> ${formatInlineText(activeRoute.scripts)}</p>
              <p class="panel-note" style="color:var(--coral-ink)"><strong>يتم تخطيه (لا يُشغَّل):</strong> ${formatInlineText(activeRoute.skipped)}</p>
            </div>
          ` : ""}
        </div>
      </div>

      <div class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">السكربتات والمحركات الفعلية وخريطة تحديث التوثيق (Doc-Sync Map)</h2>
            <p class="panel-note">${scripts.length} سكربت نشط داخل المشروع</p>
          </div>
          <input class="search-box" id="academy-script-search" type="search" placeholder="ابحث عن سكربت أو وظيفة..." value="${esc(state.mapSearch)}" />
        </div>
        <div class="grid-auto" style="margin-bottom:14px">
          ${filteredScripts.map(sc => `
            <div class="card soft">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap">
                <strong style="font-size:13px">${formatInlineText(sc.title_ar)}</strong>
                <span class="badge mint">${esc(sc.status)}</span>
              </div>
              <p class="panel-note">${formatInlineText(sc.purpose_ar)}</p>
              <span class="badge mono" style="font-size:10.5px;align-self:flex-start">${esc(sc.path)}</span>
            </div>
          `).join("") || `<div class="empty-state">لا توجد سكربتات مطابقة.</div>`}
        </div>
        <div class="table-wrap">
          <table class="pon-table">
            <thead>
              <tr>
                <th>نوع التغيير</th>
                <th>الملفات الإلزامية للتحديث قبل الإغلاق</th>
              </tr>
            </thead>
            <tbody>
              ${docSync.map(ds => `
                <tr>
                  <td><strong>${formatInlineText(ds.change_type)}</strong></td>
                  <td>${formatInlineText(ds.required_docs)}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    box.querySelectorAll("[data-select-wing]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.selectedWingIndex = Number(btn.dataset.selectWing);
        renderModeMap();
      });
    });
    box.querySelectorAll("[data-select-route]").forEach(tr => {
      tr.addEventListener("click", () => {
        state.selectedRoutingIndex = Number(tr.dataset.selectRoute);
        renderModeMap();
      });
    });
    const srch = box.querySelector("#academy-script-search");
    if (srch) {
      srch.addEventListener("input", e => {
        state.mapSearch = e.target.value;
        renderModeMap();
        const nextInp = document.getElementById("academy-script-search");
        if (nextInp) {
          nextInp.focus();
          nextInp.setSelectionRange(nextInp.value.length, nextInp.value.length);
        }
      });
    }
  }

  /* =========================================================================
   * MODE 2: "أنت الـ Orchestrator" Game (built dynamically from commands/routing)
   * ========================================================================= */
  function buildOrchestratorScenarios() {
    if (!D) return [];
    const routing = D.routing || [];
    const findRoute = keyword => routing.find(r => String(r.scope || "").toUpperCase().includes(keyword)) || routing[0] || { scope: keyword, active_wing: "Wing 1", skipped: "—" };

    const templates = [
      {
        title: "المالك يريد معرفة نسبة الإنجاز والمهمة القادمة فقط",
        situation: "في بداية جلسة جديدة قال المالك: وصلنا فين النهارده وإيه اللي جاي؟ بدون طلب أي تعديل أو سحب.",
        expectedCmd: "STATUS",
        routeKey: "STATUS",
        tip: "الأسئلة السريعة ومتابعة التقدم لا تشغّل السكربتات أو المراجعة الكاملة (Zero Overhead).",
      },
      {
        title: "سحب منافس جديد في الإسماعيلية مع بطاقة التحقق والتكلفة",
        situation: "أرسل المالك رابط فيسبوك لمطعم في الإسماعيلية وطلب سحب كل المنصات والإعلانات والتعليقات وحساب التوكنز.",
        expectedCmd: "RUN AGENT 1 <url>",
        routeKey: "RUN AGENT 1",
        tip: "السحب الحي يشغّل الجناح 3 وخط السحب وOps Validator — ويتخطى مهارات الواجهة وتعديل جرد المستودع.",
      },
      {
        title: "سحب 6 براندات متتالية بدون أن يوقف خطأ براند واحد الباقي",
        situation: "المالك اعتمد قائمة من 6 منافسين وطلب سحبهم بفترات راحة بشرية وعزل أخطاء كل براند مع حفظ المهمة في pon-hub.",
        expectedCmd: "RUN BATCH <urls>",
        routeKey: "RUN BATCH",
        tip: "RUN BATCH يشغّل السحب المتسلسل المعزول ويسجل التقرير في ops_telemetry.json وbatch_missions.json.",
      },
      {
        title: "المالك أرسل 4 صور منيو وأسعار لبراند من تليفونه",
        situation: "لدينا سكرين شوتس واضحة لمنيو وأسعار مخفية في الجروبات وطلب المالك دمجها بدون مسح البيانات السابقة.",
        expectedCmd: "ADD SCREENSHOTS <brand>",
        routeKey: "ADD SCREENSHOTS",
        tip: "يتم تحليل الصور بـ Vision ودمجها عبر Non-Destructive Upsert بدون إعادة تشغيل السكرابر الكامل.",
      },
      {
        title: "تعديل شكل بطاقات التعليقات وتوزيع الألوان في الداشبورد",
        situation: "طلب المالك تحسين عرض التعليقات الطويلة وتطبيق قاعدة 60-30-10 وRTL F-Pattern داخل dashboard/index.html.",
        expectedCmd: "FIX UI <description>",
        routeKey: "FIX UI",
        tip: "تعديلات الواجهة تتجه مباشرة إلى الجناح 2 ومهارات UI/RTL بدون لمس سكرابر بايثون.",
      },
      {
        title: "عطل صغير محدد في فلتر جدول بدون بناء ميزة جديدة",
        situation: "فلتر المحافظة في الجدول لا يعيد النتائج المطلوبة، والعطل واضح ومحصور في دالة واحدة.",
        expectedCmd: "QUICK FIX <description>",
        routeKey: "QUICK FIX",
        tip: "الإصلاح السريع يفعّل systematic-debugging وverification-before-completion ويتخطى brainstorming والأجنحة الأخرى.",
      },
      {
        title: "جلسة فيسبوك وإنستجرام انتهت وظهرت شاشة تسجيل الدخول",
        situation: "أبلغ Ops Validator أن سبب فراغ إنستجرام هو Session Expired ويحتاج تجديد الجلسة الدائمة في .chrome_profile.",
        expectedCmd: "REFRESH LOGIN",
        routeKey: "REFRESH LOGIN",
        tip: "تُجدَّد الجلسة يدوياً مرة واحدة في المتصفح الدائم دون تشغيل مراجعة كود كاملة.",
      },
      {
        title: "أخذ نسخة احتياطية كاملة من جداول Supabase قبل تجربة جديدة",
        situation: "يريد المالك حفظ ملف JSON مؤرخ محلياً بكل بيانات قاعدة البيانات قبل تشغيل تعديل حساس.",
        expectedCmd: "BACKUP",
        routeKey: "BACKUP",
        tip: "يشغّل backup_supabase.py فقط ويُحفظ الملف محلياً في backups/ المحجوب من Git.",
      },
      {
        title: "التراجع الآمن عن آخر تعديل بعد اكتشاف مشكلة",
        situation: "طلب المالك الرجوع خطوة للوراء بأمان مع تحديث التوثيق ومزامنة pon-hub تلقائياً.",
        expectedCmd: "UNDO",
        routeKey: "UNDO",
        tip: "UNDO ينفّذ git revert نظيفاً ويعيد مزامنة pon-hub بدون الحاجة لمراجعة الأجنحة غير المرتبطة.",
      },
    ];

    const availableCmds = (D.commands || []).map(c => c.command);
    return templates
      .filter(t => availableCmds.some(c => c.toUpperCase() === t.expectedCmd.toUpperCase()))
      .map((t, i) => {
        const route = findRoute(t.routeKey);
        const cmdObj = (D.commands || []).find(c => c.command.toUpperCase() === t.expectedCmd.toUpperCase());
        return {
          id: "orch-" + (i + 1),
          title: t.title,
          situation: t.situation,
          expectedCmd: cmdObj ? cmdObj.command : t.expectedCmd,
          expectedWing: route.active_wing,
          expectedSkipped: route.skipped,
          expectedScripts: route.scripts,
          tip: t.tip,
        };
      });
  }

  function getCmdOptions(expectedCmd) {
    const all = (D.commands || []).map(c => c.command);
    const pool = all.filter(c => c !== expectedCmd);
    // Deterministic spread per expectedCmd so UI stays stable on re-render
    const seed = expectedCmd.length + expectedCmd.charCodeAt(0);
    const distractors = [];
    for (let i = 0; i < pool.length && distractors.length < 3; i++) {
      distractors.push(pool[(seed + i * 2) % pool.length]);
    }
    const opts = unique([expectedCmd, ...distractors]);
    return opts.sort((a, b) => (a.localeCompare(b)));
  }

  function getRouteOptions(sc) {
    const allRoutes = unique((D.routing || []).map(r => `${r.active_wing}  ||  تخطّي: ${r.skipped}`));
    const correct = `${sc.expectedWing}  ||  تخطّي: ${sc.expectedSkipped}`;
    const others = allRoutes.filter(x => x !== correct);
    const seed = sc.id.charCodeAt(sc.id.length - 1);
    const distractors = [];
    for (let i = 0; i < others.length && distractors.length < 3; i++) {
      distractors.push(others[(seed + i) % others.length]);
    }
    return unique([correct, ...distractors]).sort((a, b) => a.localeCompare(b));
  }

  function renderModeOrchestrator() {
    const box = document.getElementById("mode-orchestrator");
    if (!box || !D) return;

    if (!state.orchScenarios.length) {
      state.orchScenarios = buildOrchestratorScenarios();
    }
    const list = state.orchScenarios;
    if (!list.length) {
      box.innerHTML = `<div class="panel"><div class="empty-state">لم يتم العثور على سيناريوهات كافية داخل hub-data.js.</div></div>`;
      return;
    }

    const sc = list[state.orchIdx % list.length];
    const cmdOpts = getCmdOptions(sc.expectedCmd);
    const routeOpts = getRouteOptions(sc);
    const correctRouteStr = `${sc.expectedWing}  ||  تخطّي: ${sc.expectedSkipped}`;
    const cmdRight = state.orchPickedCmd === sc.expectedCmd;
    const routeRight = state.orchPickedRoute === correctRouteStr;
    const pct = Math.round(((state.orchIdx + (state.orchSubmitted ? 1 : 0)) / list.length) * 100);

    box.innerHTML = `
      <div class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">🧠 لعبة "أنت الـ Orchestrator" — تحدّي توجيه الأوامر والأجنحة</h2>
            <p class="panel-note">اختار الأمر الصحيح + الجناح وما يتم تخطيه (Zero Overhead) لتتعلم كيف يدير النظام كل طلب.</p>
          </div>
          <div class="pill-row">
            <span class="badge lavender">السيناريو ${state.orchIdx + 1} من ${list.length}</span>
            <span class="badge mint">نقاطك: ${state.score.orchRight} / ${state.score.orchTotal}</span>
            <button class="btn" id="orch-reset-btn" type="button">↺ تصفير النقاط</button>
          </div>
        </div>
        <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>

        <div class="scenario-box">
          <div class="pill-row"><span class="badge yellow">موقف حقيقي</span><strong>${formatInlineText(sc.title)}</strong></div>
          <p style="font-size:14px">${formatInlineText(sc.situation)}</p>
        </div>

        <strong style="display:block;margin-bottom:8px;font-size:13.5px">1) ما هو الأمر الأنسب من غرفة التحكم؟</strong>
        <div class="choice-grid" id="orch-cmd-choices">
          ${cmdOpts.map(opt => {
            let cls = "choice-btn";
            if (state.orchSubmitted) {
              if (opt === sc.expectedCmd) cls += " correct";
              else if (opt === state.orchPickedCmd) cls += " wrong";
            } else if (opt === state.orchPickedCmd) {
              cls += " picked";
            }
            return `<button class="${cls}" data-orch-cmd="${esc(opt)}" type="button" ${state.orchSubmitted ? "disabled" : ""}><span class="mono" style="direction:ltr;text-align:right">${esc(opt)}</span></button>`;
          }).join("")}
        </div>

        <strong style="display:block;margin-bottom:8px;font-size:13.5px">2) أي جناح يعمل وما الذي يتم تخطيه؟</strong>
        <div class="choice-grid" id="orch-route-choices">
          ${routeOpts.map(opt => {
            const parts = opt.split("  ||  تخطّي: ");
            let cls = "choice-btn";
            if (state.orchSubmitted) {
              if (opt === correctRouteStr) cls += " correct";
              else if (opt === state.orchPickedRoute) cls += " wrong";
            } else if (opt === state.orchPickedRoute) {
              cls += " picked";
            }
            return `
              <button class="${cls}" data-orch-route="${esc(opt)}" type="button" ${state.orchSubmitted ? "disabled" : ""}>
                <span><strong>النشط:</strong> ${formatInlineText(parts[0])}</span>
                <span class="panel-note" style="font-size:11.5px"><strong>تخطّي:</strong> ${formatInlineText(parts[1] || "—")}</span>
              </button>
            `;
          }).join("")}
        </div>

        <div class="pill-row">
          ${!state.orchSubmitted ? `
            <button class="btn mint" id="orch-submit-btn" type="button" ${(!state.orchPickedCmd || !state.orchPickedRoute) ? "disabled" : ""}>✅ تحقّق من الإجابة</button>
          ` : `
            <button class="btn yellow" id="orch-next-btn" type="button">السيناريو التالي ⬅️</button>
          `}
        </div>

        ${state.orchSubmitted ? `
          <div class="feedback-card ${cmdRight && routeRight ? "ok" : "bad"}" id="orch-feedback">
            <strong>${cmdRight && routeRight ? "🎯 ممتاز! إجابة كاملة ومضبوطة 100%" : (cmdRight || routeRight ? "⚠️ إجابة جزئية — راجع الجزء الناقص" : "❌ راجع التوجيه الصحيح أدناه")}</strong>
            <p style="font-size:13px"><strong>الأمر الصحيح:</strong> <span class="inline-code">${esc(sc.expectedCmd)}</span></p>
            <p style="font-size:13px"><strong>الجناح النشط:</strong> ${formatInlineText(sc.expectedWing)}</p>
            <p style="font-size:13px"><strong>السكربتات/الفحوصات:</strong> ${formatInlineText(sc.expectedScripts)}</p>
            <p style="font-size:13px"><strong>ما يتم تخطيه:</strong> ${formatInlineText(sc.expectedSkipped)}</p>
            <p class="panel-note" style="color:#111111"><strong>القاعدة:</strong> ${formatInlineText(sc.tip)}</p>
          </div>
        ` : ""}
      </div>
    `;

    box.querySelectorAll("[data-orch-cmd]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.orchPickedCmd = btn.dataset.orchCmd;
        renderModeOrchestrator();
      });
    });
    box.querySelectorAll("[data-orch-route]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.orchPickedRoute = btn.dataset.orchRoute;
        renderModeOrchestrator();
      });
    });
    const submitBtn = box.querySelector("#orch-submit-btn");
    if (submitBtn) {
      submitBtn.addEventListener("click", () => {
        if (!state.orchPickedCmd || !state.orchPickedRoute) return;
        state.orchSubmitted = true;
        state.score.orchTotal += 1;
        if (state.orchPickedCmd === sc.expectedCmd && state.orchPickedRoute === correctRouteStr) {
          state.score.orchRight += 1;
          state.score.streak += 1;
          showToast("إجابة صحيحة! أحسنت يا Orchestrator");
        } else {
          state.score.streak = 0;
        }
        saveScore();
        renderHeader();
        renderModeOrchestrator();
      });
    }
    const nextBtn = box.querySelector("#orch-next-btn");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        state.orchIdx = (state.orchIdx + 1) % list.length;
        state.orchPickedCmd = "";
        state.orchPickedRoute = "";
        state.orchSubmitted = false;
        renderModeOrchestrator();
      });
    }
    const resetBtn = box.querySelector("#orch-reset-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        state.score = { orchRight: 0, orchTotal: 0, dbgRight: 0, dbgTotal: 0, streak: 0 };
        state.orchIdx = 0;
        state.orchPickedCmd = "";
        state.orchPickedRoute = "";
        state.orchSubmitted = false;
        saveScore();
        renderHeader();
        renderModeOrchestrator();
        showToast("تم تصفير نقاط الأكاديمية");
      });
    }
  }

  /* =========================================================================
   * MODE 3: "اقفش الغلطة" Game (dynamically grounded in ops_telemetry + gaps)
   * ========================================================================= */
  function classifyTelemetryFix(run) {
    const diagText = Object.entries(run.empty_field_diagnoses || {}).map(([k, v]) => `${k}: ${v}`).join(" | ");
    const lower = diagText.toLowerCase();
    if (lower.includes("session expired") || lower.includes("refresh login")) {
      return {
        label: "تجديد جلسة الدخول (REFRESH LOGIN) في .chrome_profile/",
        detail: "تشخيص ops_telemetry أظهر انتهاء جلسة المنصة، والحل الصحيح هو تجديد الدخول يدوياً وليس تعديل الكود.",
      };
    }
    if (lower.includes("no account")) {
      return {
        label: "التحقق من وجود حساب رسمي حقيقي أو إضافة بيانات يدوياً (ADD SCREENSHOTS)",
        detail: "المنصة غير متوفرة أو غير مربوطة على الصفحة (No Account)، لذا يمنع اختراع بيانات ونلجأ للتحقق أو صور المالك.",
      };
    }
    if (lower.includes("scrape error") || run.verdict === "PARTIAL" || run.verdict === "FAIL") {
      return {
        label: "فحص خط السحب والتوقيت في scripts/deep_scraper_v5.py + ops_validator.py",
        detail: "رُصد Scrape Error أو نقص جزئي أثناء السحب الآلي، فيجب مراجعة معالجات الاستخراج والمحاولة مرة أخرى.",
      };
    }
    return {
      label: "النتيجة سليمة — حفظ الأدلة ومراجعة العروض والريلز",
      detail: "التشغيل اكتمل بدون أعطال حرجة.",
    };
  }

  function buildDebuggerCases() {
    if (!D) return [];
    const cases = [];
    const runs = D.ops_telemetry?.runs || [];

    // 1) Real telemetry incidents (prioritize PARTIAL/FAIL or runs with empty diagnoses)
    const notableRuns = runs.filter(r => r.verdict !== "PASS" || Object.keys(r.empty_field_diagnoses || {}).length > 0);
    notableRuns.slice(0, 4).forEach((r, idx) => {
      const fix = classifyTelemetryFix(r);
      const diagEntries = Object.entries(r.empty_field_diagnoses || {}).map(([k, v]) => `${k}: ${v}`).join(" • ") || "نقص غير مصنف";
      const allOpts = unique([
        fix.label,
        "فحص خط السحب والتوقيت في scripts/deep_scraper_v5.py + ops_validator.py",
        "إصلاح تفريغ الصوت في scripts/video_analyzer.py (Whisper VAD)",
        "تجديد جلسة الدخول (REFRESH LOGIN) في .chrome_profile/",
        "إضافة تعريب في dashboard/index.html (formatArabicValue)",
      ]).slice(0, 4);
      if (!allOpts.includes(fix.label)) allOpts[0] = fix.label;
      cases.push({
        id: "tel-" + (idx + 1),
        sourceBadge: "بيانات ops_telemetry.json حقيقية",
        title: `حالة تشغيل حقيقية: ${r.brand_name} (${r.governorate})`,
        evidence: [
          { label: "الحكم", val: r.verdict },
          { label: "اكتمال الأدلة", val: `${r.completeness_pct ?? 0}%` },
          { label: "المدة", val: `${r.duration?.total_s ?? 0}s` },
          { label: "التكلفة", val: `$${Number(r.api_tokens?.est_cost_usd || 0).toFixed(5)}` },
        ],
        symptom: `تشخيص النواقص المرصود: ${diagEntries}`,
        question: "أين المشكلة الحقيقية وما الإجراء الصحيح لحلها؟",
        options: allOpts.sort((a, b) => a.localeCompare(b)),
        correctOption: fix.label,
        explanation: fix.detail,
        rootCause: diagEntries,
      });
    });

    // 2) Real solved gaps from docs/DECISIONS_AND_SOLUTIONS.md
    const gaps = (D.gaps_solutions || []).slice(-5);
    const gapFileHint = g => {
      const txt = `${g.problem} ${g.root_cause} ${g.solution}`.toLowerCase();
      if (txt.includes("whisper") || txt.includes("صيني") || txt.includes("تفريغ صوت")) return "scripts/video_analyzer.py (Whisper VAD + sanitize_transcript)";
      if (txt.includes("burger house") || txt.includes("صفحة رسمية")) return "scripts/deep_scraper_v5.py (verify_official_facebook_page)";
      if (txt.includes("0 مشاهدة") || txt.includes("لماذا نجح")) return "scripts/deep_scraper_v5.py + scripts/video_analyzer.py (IG views + why_it_worked)";
      if (txt.includes("unknown") || txt.includes("تعريب")) return "dashboard/index.html (formatArabicValue + formatReelViews)";
      if (txt.includes("reset db") || txt.includes("نسخ احتياطي")) return "scripts/backup_supabase.py + dashboard/index.html (DELETE guard)";
      return "scripts/deep_scraper_v5.py";
    };

    gaps.forEach((g, idx) => {
      const answer = gapFileHint(g);
      const pool = unique([
        answer,
        "scripts/video_analyzer.py (Whisper VAD + sanitize_transcript)",
        "scripts/deep_scraper_v5.py (verify_official_facebook_page)",
        "dashboard/index.html (formatArabicValue + formatReelViews)",
        "scripts/sync_pon_hub.py (load_batch_missions)",
        "scripts/backup_supabase.py + dashboard/index.html (DELETE guard)",
      ]).filter(x => x !== answer).slice(0, 3);
      cases.push({
        id: "gap-" + (idx + 1),
        sourceBadge: `سجل الأعطال الفعلي (${g.id} • ${g.task_id})`,
        title: g.problem,
        evidence: [
          { label: "معرّف الفجوة", val: g.id },
          { label: "المهمة المرتبطة", val: g.task_id },
          { label: "الحالة", val: g.fixed ? "✅ تم الحل" : "⏳ قيد المعالجة" },
        ],
        symptom: g.problem,
        question: "أي ملف / خطوة في النظام هي المسؤولة عن هذا العطل؟",
        options: unique([answer, ...pool]).sort((a, b) => a.localeCompare(b)),
        correctOption: answer,
        explanation: g.solution,
        rootCause: g.root_cause,
      });
    });

    return cases;
  }

  function renderModeDebugger() {
    const box = document.getElementById("mode-debugger");
    if (!box || !D) return;

    if (!state.dbgCases.length) {
      state.dbgCases = buildDebuggerCases();
    }
    const list = state.dbgCases;
    if (!list.length) {
      box.innerHTML = `<div class="panel"><div class="empty-state">لا توجد تشغيلات أو فجوات مسجلة بعد في hub-data.js.</div></div>`;
      return;
    }

    const c = list[state.dbgIdx % list.length];
    const pickedOpt = state.dbgPickedIdx >= 0 ? c.options[state.dbgPickedIdx] : "";
    const isRight = pickedOpt === c.correctOption;
    const pct = Math.round(((state.dbgIdx + (state.dbgSubmitted ? 1 : 0)) / list.length) * 100);

    box.innerHTML = `
      <div class="panel">
        <div class="panel-head">
          <div>
            <h2 class="panel-title">🕵️ لعبة "اقفش الغلطة" — تشخيص مشاكل التشغيل الحقيقية</h2>
            <p class="panel-note">كل حالة مسحوبة مباشرة من <span class="inline-code">ops_telemetry.json</span> وسجل الأعطال <span class="inline-code">DECISIONS_AND_SOLUTIONS.md</span>.</p>
          </div>
          <div class="pill-row">
            <span class="badge coral">الحالة ${state.dbgIdx + 1} من ${list.length}</span>
            <span class="badge mint">نقاط التشخيص: ${state.score.dbgRight} / ${state.score.dbgTotal}</span>
          </div>
        </div>
        <div class="progress-track"><div class="progress-fill" style="width:${pct}%"></div></div>

        <div class="scenario-box">
          <div class="pill-row">
            <span class="badge lavender">${formatInlineText(c.sourceBadge)}</span>
            <strong>${formatInlineText(c.title)}</strong>
          </div>
          <div class="evidence-grid">
            ${c.evidence.map(ev => `
              <div class="evidence-cell">
                <div class="panel-note" style="font-size:11px">${esc(ev.label)}</div>
                <strong class="mono" style="font-size:13px">${esc(ev.val)}</strong>
              </div>
            `).join("")}
          </div>
          <p style="font-size:13.5px"><strong>الأعراض المرصودة:</strong> ${formatInlineText(c.symptom)}</p>
        </div>

        <strong style="display:block;margin-bottom:8px;font-size:13.5px">${formatInlineText(c.question)}</strong>
        <div class="choice-grid">
          ${c.options.map((opt, idx) => {
            let cls = "choice-btn";
            if (state.dbgSubmitted) {
              if (opt === c.correctOption) cls += " correct";
              else if (idx === state.dbgPickedIdx) cls += " wrong";
            } else if (idx === state.dbgPickedIdx) {
              cls += " picked";
            }
            return `<button class="${cls}" data-dbg-opt="${idx}" type="button" ${state.dbgSubmitted ? "disabled" : ""}>${formatInlineText(opt)}</button>`;
          }).join("")}
        </div>

        <div class="pill-row">
          ${!state.dbgSubmitted ? `
            <button class="btn mint" id="dbg-submit-btn" type="button" ${state.dbgPickedIdx < 0 ? "disabled" : ""}>🔍 افحص التشخيص</button>
          ` : `
            <button class="btn yellow" id="dbg-next-btn" type="button">الحالة التالية ⬅️</button>
          `}
        </div>

        ${state.dbgSubmitted ? `
          <div class="feedback-card ${isRight ? "ok" : "bad"}" id="dbg-feedback">
            <strong>${isRight ? "🎯 قفشتها صح! تشخيص دقيق 100%" : "❌ ليست هذه الخطوة — راجع السبب الجذري"}</strong>
            <p style="font-size:13px"><strong>المصدر / الإجراء الصحيح:</strong> ${formatInlineText(c.correctOption)}</p>
            <p style="font-size:13px"><strong>السبب الجذري:</strong> ${formatInlineText(c.rootCause)}</p>
            <p class="panel-note" style="color:#111111"><strong>الحل المعتمد:</strong> ${formatInlineText(c.explanation)}</p>
          </div>
        ` : ""}
      </div>
    `;

    box.querySelectorAll("[data-dbg-opt]").forEach(btn => {
      btn.addEventListener("click", () => {
        state.dbgPickedIdx = Number(btn.dataset.dbgOpt);
        renderModeDebugger();
      });
    });
    const submitBtn = box.querySelector("#dbg-submit-btn");
    if (submitBtn) {
      submitBtn.addEventListener("click", () => {
        if (state.dbgPickedIdx < 0) return;
        state.dbgSubmitted = true;
        state.score.dbgTotal += 1;
        if (c.options[state.dbgPickedIdx] === c.correctOption) {
          state.score.dbgRight += 1;
          state.score.streak += 1;
          showToast("تشخيص صحيح! +1 نقطة");
        } else {
          state.score.streak = 0;
        }
        saveScore();
        renderHeader();
        renderModeDebugger();
      });
    }
    const nextBtn = box.querySelector("#dbg-next-btn");
    if (nextBtn) {
      nextBtn.addEventListener("click", () => {
        state.dbgIdx = (state.dbgIdx + 1) % list.length;
        state.dbgPickedIdx = -1;
        state.dbgSubmitted = false;
        renderModeDebugger();
      });
    }
  }

  function init() {
    if (!D) {
      document.getElementById("academy-shell").innerHTML = `
        <div class="panel">
          <h2>تعذر تحميل بيانات الأكاديمية</h2>
          <p class="panel-note">تأكد من وجود ملف <span class="inline-code">pon-hub/hub-data.js</span> بتشغيل <span class="inline-code">scripts/sync_pon_hub.py</span>.</p>
        </div>
      `;
      return;
    }
    document.querySelectorAll(".tab-pill").forEach(btn => {
      btn.addEventListener("click", () => switchMode(btn.dataset.mode));
    });
    renderHeader();
    renderModeMap();
    renderModeOrchestrator();
    renderModeDebugger();
  }

  init();
})();
