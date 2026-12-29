/* Power of Now OS — Isolated Supabase Client for pon-hub Trackers (T29-v2 / D24)
 * Uses modern publishable key (no legacy JWT in client code) + Founder Auth session.
 * Enforces strict isolation:
 *  - reference_items: ALWAYS filtered by project_tag=eq.PON
 *  - agent_improvements: ALWAYS validated and filtered by agent_id=eq.agent_1 | agent_2
 */
(function () {
  "use strict";

  const SUPABASE_URL = "https://rgxpoeslvulyhrpztfwv.supabase.co";
  const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_O3urE8-IG2fm79hWQf0FJQ_wcFRtNob";
  const AUTH_STORAGE_KEY = "pon_hub_auth:v1";
  const AUTH_SCHEMA_VERSION = "v1";
  const ALLOWED_AGENTS = new Set(["agent_1", "agent_2"]);

  function assertAgentId(agentId) {
    if (!ALLOWED_AGENTS.has(agentId)) {
      throw new Error(`Invalid agent_id namespace: ${String(agentId)}`);
    }
    return agentId;
  }

  function readSession() {
    try {
      const raw = localStorage.getItem(AUTH_STORAGE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (!parsed || parsed.schema_version !== AUTH_SCHEMA_VERSION || !parsed.access_token) {
        return null;
      }
      if (parsed.expires_at && Date.now() >= Number(parsed.expires_at) * 1000) {
        return null;
      }
      return parsed;
    } catch (_err) {
      return null;
    }
  }

  function saveSession(data) {
    const payload = {
      schema_version: AUTH_SCHEMA_VERSION,
      access_token: data.access_token,
      refresh_token: data.refresh_token || null,
      user_email: (data.user && data.user.email) || data.user_email || "",
      user_id: (data.user && data.user.id) || data.user_id || "",
      expires_at: data.expires_at || Math.floor(Date.now() / 1000) + Number(data.expires_in || 3600)
    };
    localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(payload));
    return payload;
  }

  function clearSession() {
    try {
      localStorage.removeItem(AUTH_STORAGE_KEY);
    } catch (_err) {
      /* ignore */
    }
  }

  function buildHeaders(accessToken, extra) {
    return Object.assign(
      {
        apikey: SUPABASE_PUBLISHABLE_KEY,
        Authorization: `Bearer ${accessToken || SUPABASE_PUBLISHABLE_KEY}`,
        "Content-Type": "application/json"
      },
      extra || {}
    );
  }

  function buildPonReferencesUrl() {
    return `${SUPABASE_URL}/rest/v1/reference_items?project_tag=eq.PON&order=updated_at.desc`;
  }

  function buildAgentImprovementsUrl(agentId) {
    const valid = assertAgentId(agentId);
    return `${SUPABASE_URL}/rest/v1/agent_improvements?agent_id=eq.${encodeURIComponent(valid)}&order=updated_at.desc`;
  }

  function formatDbError(status, text) {
    let parsed = null;
    try {
      parsed = JSON.parse(text);
    } catch (_err) {
      parsed = null;
    }
    const msg = (parsed && (parsed.message || parsed.error_description || parsed.msg || parsed.details)) || text || `HTTP ${status}`;
    if (String(msg).includes("chk_agent_improvements_promotion_gate")) {
      return "تم الرفض بواسطة قيد قاعدة البيانات: لا يمكن الترقية إلى Team A ما لم يتم اعتماد المؤسس ويكون فحص بوابة Apify غير معلّق/مرفوض.";
    }
    if (status === 401 || status === 403) {
      return "صلاحية مرفوضة: سجّل الدخول بحساب المؤسس المعتمد للوصول إلى قاعدة البيانات.";
    }
    return `خطأ من Supabase (${status}): ${msg}`;
  }

  async function signIn(email, password) {
    const res = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
      method: "POST",
      headers: buildHeaders(null),
      body: JSON.stringify({ email: String(email || "").trim(), password: String(password || "") })
    });
    const text = await res.text();
    if (!res.ok) {
      throw new Error(formatDbError(res.status, text));
    }
    const data = JSON.parse(text);
    return saveSession(data);
  }

  async function signOut() {
    const session = readSession();
    if (session && session.access_token) {
      try {
        await fetch(`${SUPABASE_URL}/auth/v1/logout`, {
          method: "POST",
          headers: buildHeaders(session.access_token)
        });
      } catch (_err) {
        /* ignore network errors on logout */
      }
    }
    clearSession();
  }

  async function fetchPonReferences() {
    const session = readSession();
    if (!session) throw new Error("يجب تسجيل دخول المؤسس أولاً لقراءة مراجع [PON].");
    const res = await fetch(buildPonReferencesUrl(), {
      method: "GET",
      headers: buildHeaders(session.access_token)
    });
    const text = await res.text();
    if (!res.ok) throw new Error(formatDbError(res.status, text));
    const rows = JSON.parse(text || "[]");
    return Array.isArray(rows) ? rows.filter((r) => r && r.project_tag === "PON") : [];
  }

  async function fetchAgentImprovements(agentId) {
    const valid = assertAgentId(agentId);
    const session = readSession();
    if (!session) throw new Error("يجب تسجيل دخول المؤسس أولاً لقراءة قاعدة التحسينات.");
    const res = await fetch(buildAgentImprovementsUrl(valid), {
      method: "GET",
      headers: buildHeaders(session.access_token)
    });
    const text = await res.text();
    if (!res.ok) throw new Error(formatDbError(res.status, text));
    const rows = JSON.parse(text || "[]");
    return Array.isArray(rows) ? rows.filter((r) => r && r.agent_id === valid) : [];
  }

  async function createAgentImprovement(agentId, payload) {
    const valid = assertAgentId(agentId);
    const session = readSession();
    if (!session) throw new Error("يجب تسجيل دخول المؤسس أولاً لإضافة تحسين.");
    const body = Object.assign({}, payload, { agent_id: valid });
    const res = await fetch(`${SUPABASE_URL}/rest/v1/agent_improvements`, {
      method: "POST",
      headers: buildHeaders(session.access_token, { Prefer: "return=representation" }),
      body: JSON.stringify(body)
    });
    const text = await res.text();
    if (!res.ok) throw new Error(formatDbError(res.status, text));
    const rows = JSON.parse(text || "[]");
    return Array.isArray(rows) ? rows[0] : rows;
  }

  async function updateAgentImprovement(agentId, id, patch) {
    const valid = assertAgentId(agentId);
    const session = readSession();
    if (!session) throw new Error("يجب تسجيل دخول المؤسس أولاً لتعديل التحسين.");
    const safePatch = Object.assign({}, patch);
    delete safePatch.agent_id;
    delete safePatch.id;
    const url = `${SUPABASE_URL}/rest/v1/agent_improvements?id=eq.${encodeURIComponent(id)}&agent_id=eq.${encodeURIComponent(valid)}`;
    const res = await fetch(url, {
      method: "PATCH",
      headers: buildHeaders(session.access_token, { Prefer: "return=representation" }),
      body: JSON.stringify(safePatch)
    });
    const text = await res.text();
    if (!res.ok) throw new Error(formatDbError(res.status, text));
    const rows = JSON.parse(text || "[]");
    return Array.isArray(rows) ? rows[0] : rows;
  }

  window.PONHubSupabase = {
    AUTH_STORAGE_KEY,
    AUTH_SCHEMA_VERSION,
    getSession: readSession,
    signIn,
    signOut,
    fetchPonReferences,
    fetchAgentImprovements,
    createAgentImprovement,
    updateAgentImprovement,
    _urls: {
      ponReferences: buildPonReferencesUrl,
      agentImprovements: buildAgentImprovementsUrl
    }
  };
})();
