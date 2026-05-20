(() => {
  /* ═══════════════════════════════════════════════════════════════
     CargaYA — Diagnóstico interno
     (Estado del sistema · Aliado B2B · Adapter Open Charge Map)
     ═══════════════════════════════════════════════════════════════ */

  const configNode = document.getElementById("app-config");
  const config = configNode ? JSON.parse(configNode.textContent) : {};
  const endpoints = config.endpoints || {};
  const messages = config.messages || {};

  const t = (key, fallback = "") => messages[key] || fallback || key;
  const endpoint = (key, fallback) => endpoints[key] || fallback;

  const requestJson = async (url) => {
    const response = await fetch(url, { headers: { Accept: "application/json" } });
    const ct = response.headers.get("content-type") || "";
    const isJson = ct.includes("application/json");
    const body = isJson ? await response.json() : await response.text();
    if (!response.ok) {
      const httpError = t("httpError", "Error HTTP {status}").replace("{status}", response.status);
      const detail = (isJson && (body.message || body.error || body.detail)) || httpError;
      throw new Error(detail);
    }
    return body;
  };

  /* ── Estado del sistema ─────────────────────────────────────── */

  const renderSystemInfo = (payload) => {
    const panel = document.getElementById("system-info-panel");
    if (!panel) return;
    const services = Array.isArray(payload.services) ? payload.services : [];
    if (!services.length) {
      panel.innerHTML = `<p class="historial-empty">${t("systemInfoUnavailable", "No fue posible cargar el estado del sistema.")}</p>`;
      return;
    }
    panel.innerHTML = `
      <div class="insight-list">
        ${services.map((service) => `
          <div class="insight-item">
            <div>
              <strong>${service.name}</strong>
              <div class="insight-item__meta">${service.url || ""}</div>
            </div>
            <span>${service.status}</span>
          </div>
        `).join("")}
      </div>
    `;
  };

  const fetchSystemInfo = async () => {
    try {
      const body = await requestJson(endpoint("systemInfo", "/api/v1/system-info"));
      renderSystemInfo(body);
    } catch {
      renderSystemInfo({ services: [] });
    }
  };

  /* ── Servicio aliado ────────────────────────────────────────── */

  const renderAlly = (payload) => {
    const panel = document.getElementById("ally-panel");
    if (!panel) return;
    panel.innerHTML = `
      <div class="insight-list">
        <div class="insight-item">
          <div>
            <strong>${payload.team || t("allyTeamFallback", "Equipo aliado")}</strong>
            <div class="insight-item__meta">${payload.source || ""}</div>
          </div>
          <span>${payload.available ? t("statusAvailable", "Disponible") : t("statusDegraded", "Degradado")}</span>
        </div>
        <div class="insight-item">
          <div>${typeof payload.summary === "string" ? payload.summary : JSON.stringify(payload.summary || {})}</div>
        </div>
      </div>
    `;
  };

  const fetchAlly = async () => {
    try {
      const body = await requestJson(endpoint("ally", "/api/v1/integraciones/aliado"));
      renderAlly(body);
    } catch {
      renderAlly({
        team: t("allyTeamFallback", "Equipo aliado"),
        source: "ally-service",
        available: false,
        summary: t("allyUnavailable", "La integración aliada no está disponible en este momento."),
      });
    }
  };

  /* ── Adapter Open Charge Map ────────────────────────────────── */

  const renderOpenChargeMap = (payload) => {
    const panel = document.getElementById("ocm-panel");
    if (!panel) return;
    const stations = Array.isArray(payload.stations) ? payload.stations : [];
    panel.innerHTML = `
      <div class="insight-list">
        <div class="insight-item">
          <div>
            <strong>${t("openChargeMapName", "Open Charge Map")}</strong>
            <div class="insight-item__meta">${t("ocmStationsAdapted", "{count} estaciones adaptadas").replace("{count}", payload.count || 0)}</div>
          </div>
          <span>${stations.length ? t("statusOk", "Correcto") : t("statusEmpty", "Sin datos")}</span>
        </div>
        ${stations.slice(0, 4).map((station) => `
          <div class="insight-item">
            <div>
              <strong>${station.name}</strong>
              <div class="insight-item__meta">${station.address || ""}</div>
            </div>
          </div>
        `).join("")}
      </div>
    `;
  };

  const fetchOpenChargeMap = async () => {
    try {
      const body = await requestJson(endpoint("openChargeMap", "/api/v1/integraciones/open-charge-map"));
      renderOpenChargeMap(body);
    } catch {
      renderOpenChargeMap({ count: 0, stations: [] });
    }
  };

  /* ── Init ───────────────────────────────────────────────────── */

  const init = () => {
    fetchSystemInfo();
    fetchAlly();
    fetchOpenChargeMap();
  };

  init();
})();
