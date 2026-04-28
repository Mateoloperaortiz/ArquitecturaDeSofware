(() => {
  /* ═══════════════════════════════════════════════════════════════
     CargaYA — Step Wizard
     ═══════════════════════════════════════════════════════════════ */

  const configNode = document.getElementById("app-config");
  const config = configNode ? JSON.parse(configNode.textContent) : {};
  const endpoints = config.endpoints || {};
  const messages = config.messages || {};
  const tariffs = config.tariffs || {};
  const mapConfig = config.map || {};

  const t = (key, fallback = "") => messages[key] || fallback || key;
  const endpoint = (key, fallback) => endpoints[key] || fallback;

  const locale = (navigator.languages && navigator.languages[0]) || navigator.language || "es-CO";
  const dateFormatter = new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" });

  const STORAGE_KEY = "cargaya_v1";

  /* ── App State ──────────────────────────────────────────────── */

  const AppState = {
    searchParams: null,
    stations: [],
    thirdPartyStations: [],
    cargadoresDisponibles: [],
    selectedCargadorId: null,
    selectedConnector: "",
    reservaId: null,
    tokenCheckIn: null,
    reservaEstado: null,
    sesionId: null,
    sesionStartTime: null,
    timerInterval: null,
    selectedChargerPower: null,
    cobros: [],
    currentStep: 1,
  };

  /* ── Utilities ──────────────────────────────────────────────── */

  const toIsoDateTime = (value) => {
    if (!value) return "";
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) return "";
    return parsed.toISOString();
  };

  const toDateTimeLocal = (date) => {
    const pad = (v) => String(v).padStart(2, "0");
    return `${date.getFullYear()}-${pad(date.getMonth()+1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
  };

  const parseFieldValue = (field) => {
    const raw = field.value.trim();
    if (!raw) return null;
    const cast = field.dataset.cast || "text";
    if (cast === "int") { const n = Number.parseInt(raw, 10); return Number.isNaN(n) ? null : n; }
    if (cast === "decimal") return raw;
    if (cast === "datetime") return toIsoDateTime(raw);
    return raw;
  };

  const createPayload = (form) => {
    const payload = {};
    Array.from(form.querySelectorAll("[name]")).forEach((field) => {
      const value = parseFieldValue(field);
      if (value !== null && value !== "") payload[field.name] = value;
    });
    return payload;
  };

  const buildEndpoint = (template, payload) =>
    template.replace(/\{(\w+)\}/g, (_, key) => {
      const value = payload[key];
      if (value === undefined || value === null || value === "")
        throw new Error((t("missingFieldRoute", 'Falta el campo "{field}" para construir la ruta.')).replace("{field}", key));
      delete payload[key];
      return encodeURIComponent(String(value));
    });

  const formatDateTime = (iso) => {
    if (!iso) return t("dash", "—");
    try { return dateFormatter.format(new Date(iso)); } catch { return iso; }
  };

  const estadoLabel = (estado) => {
    const map = {
      PENDIENTE: t("estadoPendiente", "Pendiente de confirmación"),
      CONFIRMADA: t("estadoConfirmada", "Confirmada"),
      CHECKED_IN: t("estadoCheckedIn", "Llegada registrada"),
      CANCELADA: t("estadoCancelada", "Cancelada"),
      EXPIRADA: t("estadoExpirada", "Expirada"),
      ACTIVA: t("estadoActiva", "Activa"),
      FINALIZADA: t("estadoFinalizada", "Finalizada"),
    };
    return map[estado] || estado;
  };

  /* ── Toast ──────────────────────────────────────────────────── */

  const toastEl = document.getElementById("toast");
  let toastTimer = null;

  const showToast = (message, tone = "success") => {
    if (!toastEl) return;
    clearTimeout(toastTimer);
    const icon = tone === "error"
      ? '<i class="ph-fill ph-warning-circle"></i>'
      : '<i class="ph-fill ph-check-circle"></i>';
    toastEl.innerHTML = `${icon} <span>${message}</span>`;
    toastEl.dataset.tone = tone;
    toastEl.classList.add("visible");
    toastTimer = setTimeout(() => toastEl.classList.remove("visible"), 3500);
  };

  /* ── API Client ─────────────────────────────────────────────── */

  const requestJson = async (method, endpoint, payload) => {
    const options = { method, headers: { Accept: "application/json" } };
    let url = endpoint;

    if (method === "GET") {
      const params = new URLSearchParams();
      Object.entries(payload).forEach(([k, v]) => params.append(k, String(v)));
      const qs = params.toString();
      if (qs) url = `${url}?${qs}`;
    } else {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(payload);
    }

    const response = await fetch(url, options);
    const ct = response.headers.get("content-type") || "";
    const isJson = ct.includes("application/json");
    const body = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const httpError = t("httpError", "Error HTTP {status}").replace("{status}", response.status);
      const detail = (isJson && (body.message || body.error || body.detail))
        || (typeof body === "string" ? body : httpError);
      const err = new Error(detail || httpError);
      err.status = response.status;
      err.payload = body;
      throw err;
    }

    return { status: response.status, payload: body };
  };

  /* ── Validation ─────────────────────────────────────────────── */

  const findError = (input) => document.getElementById(`${input.id}-error`);

  const clearError = (input) => {
    input.removeAttribute("aria-invalid");
    const el = findError(input);
    if (el) el.innerHTML = "";
  };

  const setError = (input, msg) => {
    input.setAttribute("aria-invalid", "true");
    const el = findError(input);
    if (el) el.innerHTML = `<i class="ph-fill ph-warning-circle"></i> ${msg}`;
  };

  const validateDateRange = (form) => {
    const start = form.querySelector('[data-validate="inicio"]');
    const end = form.querySelector('[data-validate="fin"]');
    if (start && end && start.value && end.value) {
      if (new Date(start.value) >= new Date(end.value)) {
        setError(end, t("validationDateRange", "La fecha de salida debe ser posterior a la llegada."));
        return false;
      }
    }
    return true;
  };

  const validateForm = (form) => {
    const fields = Array.from(form.querySelectorAll("input:not([type=hidden]), select, textarea"));
    let first = null;

    for (const f of fields) {
      clearError(f);
      const raw = f.value.trim();
      if (f.required && !raw) {
        setError(f, t("validationRequired", "Completa este campo."));
        if (!first) first = f;
        continue;
      }
      if (!raw) continue;
      if (f.type === "number" && Number.isNaN(Number(raw))) {
        setError(f, t("validationNumber", "Ingresa un número válido."));
        if (!first) first = f;
      }
      if (f.type === "datetime-local" && !toIsoDateTime(raw)) {
        setError(f, t("validationDateTime", "Ingresa fecha y hora válidas."));
        if (!first) first = f;
      }
    }

    if (!validateDateRange(form) && !first) {
      first = form.querySelector('[data-validate="fin"]');
    }

    if (first) { first.focus(); return false; }
    return true;
  };

  /* ── Button Loading State ───────────────────────────────────── */

  const setButtonLoading = (id, loading) => {
    const btn = document.getElementById(id);
    if (!btn) return;
    if (loading) {
      btn.dataset.orig = btn.innerHTML;
      btn.disabled = true;
      const label = btn.dataset.loadingLabel || t("processing", "Procesando…");
      btn.innerHTML = `<i class="ph ph-circle-notch ph-spin"></i> ${label}`;
    } else {
      btn.disabled = false;
      if (btn.dataset.orig) { btn.innerHTML = btn.dataset.orig; delete btn.dataset.orig; }
    }
  };

  /* ── Step Navigator ─────────────────────────────────────────── */

  const navigateTo = (step) => {
    document.querySelectorAll(".wizard-step").forEach((s) => s.classList.remove("active"));
    const target = document.getElementById(`step-${step}`);
    if (target) {
      target.classList.add("active");
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    document.querySelectorAll(".progress-step").forEach((node) => {
      const n = parseInt(node.dataset.progress, 10);
      node.classList.remove("active", "done");
      if (n < step) node.classList.add("done");
      else if (n === step) node.classList.add("active");
    });

    document.querySelectorAll(".progress-connector").forEach((c) => {
      const [from] = c.dataset.connector.split("-").map(Number);
      if (from < step) c.style.background = "rgba(74,222,128,0.3)";
      else c.style.background = "";
    });

    AppState.currentStep = step;
  };

  /* ── DateTime Defaults ──────────────────────────────────────── */

  const initDateDefaults = () => {
    const now = new Date();
    const start = new Date(now.getTime() + 4 * 60 * 60 * 1000);
    const end = new Date(start.getTime() + 60 * 60 * 1000);
    [["disp-inicio", start], ["disp-fin", end]].forEach(([id, val]) => {
      const el = document.getElementById(id);
      if (el && !el.value) el.value = toDateTimeLocal(val);
    });
  };

  /* ── Connector Picker ───────────────────────────────────────── */

  const initConnectorPicker = () => {
    const picker = document.getElementById("connector-picker");
    const hidden = document.getElementById("disp-conector");
    if (!picker || !hidden) return;
    picker.querySelectorAll(".connector-option").forEach((btn) => {
      btn.addEventListener("click", () => {
        picker.querySelectorAll(".connector-option").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const val = btn.dataset.connector;
        hidden.value = val;
        AppState.selectedConnector = val;
      });
    });
  };

  /* ── Charger Card Renderer ──────────────────────────────────── */

  const buildChargerCard = (cargador, idx) => {
    const card = document.createElement("div");
    card.className = "charger-card";
    card.setAttribute("role", "radio");
    card.setAttribute("aria-checked", "false");
    card.setAttribute("tabindex", "0");
    card.style.animationDelay = `${idx * 0.07}s`;

    const potencia = cargador.potencia_kw ? `${parseFloat(cargador.potencia_kw)} kW` : "";
    const speed = parseFloat(cargador.potencia_kw) >= 100 ? t("speedUltra", "Ultra Rápido")
                : parseFloat(cargador.potencia_kw) >= 50  ? t("speedFast", "Rápido")
                : parseFloat(cargador.potencia_kw) >= 22  ? t("speedMid", "Semi-rápido")
                : t("speedStandard", "Estándar");
    const connectors = Array.isArray(cargador.tipos_conector) ? cargador.tipos_conector : [];
    const stationName = cargador.estacion_nombre || `${t("stationFallback", "Estación")} ${cargador.estacion_id}`;

    const connectorsHtml = connectors
      .map((c) => `<span class="connector-chip">${c}</span>`)
      .join("");

    card.innerHTML = `
      <div class="charger-card__power">${potencia} <span class="charger-card__speed">${speed}</span></div>
      <div class="charger-card__station"><i class="ph ph-map-pin"></i> ${stationName}</div>
      ${connectorsHtml ? `<div class="charger-card__connectors">${connectorsHtml}</div>` : ""}
      <div class="charger-card__status">${estadoLabel(cargador.estado || "DISPONIBLE")}</div>
    `;

    const select = () => selectCharger(cargador.id, card, parseFloat(cargador.potencia_kw) || null);
    card.addEventListener("click", select);
    card.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(); } });

    return card;
  };

  const renderChargerGrid = (cargadores) => {
    const grid = document.getElementById("charger-grid");
    if (!grid) return;
    grid.innerHTML = "";

    if (!Array.isArray(cargadores) || cargadores.length === 0) {
      grid.innerHTML = `
        <div class="charger-card charger-card--empty">
          <i class="ph ph-plug-charging"></i>
          ${t("noChargersTitle", "No encontramos cargadores disponibles en ese horario.")}<br>${t("noChargersHint", "Intenta con otro rango de tiempo.")}
        </div>`;
      return;
    }

    cargadores.forEach((c, i) => grid.appendChild(buildChargerCard(c, i)));
  };

  /* ── Cost Estimate ──────────────────────────────────────────── */

  const renderCostEstimate = (potenciaKw) => {
    const card = document.getElementById("cost-estimate");
    if (!card) return;
    if (!potenciaKw || !AppState.searchParams) { card.hidden = true; return; }
    const { inicio, fin } = AppState.searchParams;
    if (!inicio || !fin) { card.hidden = true; return; }
    const durationH = (new Date(fin) - new Date(inicio)) / 3_600_000;
    if (durationH <= 0) { card.hidden = true; return; }
    const estimatedKwh = (potenciaKw * durationH).toFixed(1);
    const tarifaKwh = Number(tariffs.kwh || 1200);
    const estimatedCop = Math.round(potenciaKw * durationH * tarifaKwh).toLocaleString(locale);
    card.innerHTML = `
      <div class="cost-estimate-inner">
        <i class="ph-fill ph-lightning"></i>
        <span class="cost-estimate-main">~${estimatedKwh} kWh &nbsp;•&nbsp; ~$${estimatedCop} COP</span>
        <span class="cost-estimate-sub">${t("estimateLabel", "Tarifa: 1,200 COP/kWh | Idle: 250 COP/min (5 min gratis)")}</span>
      </div>
    `;
    card.hidden = false;
  };

  const selectCharger = (id, card, potenciaKw = null) => {
    document.querySelectorAll(".charger-card").forEach((c) => {
      c.classList.remove("selected");
      c.setAttribute("aria-checked", "false");
    });
    card.classList.add("selected");
    card.setAttribute("aria-checked", "true");
    AppState.selectedCargadorId = id;
    AppState.selectedChargerPower = potenciaKw;

    const setCargador = document.getElementById("reserva-cargador-id");
    if (setCargador) setCargador.value = id;

    if (AppState.searchParams) {
      const inicio = document.getElementById("reserva-inicio");
      const fin = document.getElementById("reserva-fin");
      if (inicio && AppState.searchParams.inicio) inicio.value = AppState.searchParams.inicio;
      if (fin && AppState.searchParams.fin) fin.value = AppState.searchParams.fin;
    }

    const btn = document.getElementById("btn-reservar");
    if (btn) btn.disabled = false;

    renderCostEstimate(potenciaKw);
  };

  /* ── Result Card Builder ────────────────────────────────────── */

  const buildResultCard = ({ title, subtitle, fields, tone = "success" }) => {
    const toneIcon = {
      success: '<i class="ph-fill ph-check-circle"></i>',
      error: '<i class="ph-fill ph-warning-circle"></i>',
      info: '<i class="ph-fill ph-info"></i>',
      neutral: '<i class="ph-fill ph-lightning"></i>',
    };

    const card = document.createElement("div");
    card.className = `result-card result-card--${tone}`;

    const fieldsHtml = (fields || []).map((f) => {
      let valueHtml;
      if (f.type === "token") {
        valueHtml = `<div class="result-field__token">${f.value}</div>`;
      } else if (f.type === "amount") {
        valueHtml = `<div class="result-field__amount">${f.value}</div>`;
      } else {
        valueHtml = `<div class="result-field__value">${f.value ?? t("dash", "—")}</div>`;
      }
      return `<div class="result-field${f.full ? " result-field--full" : ""}">
        <div class="result-field__label">${f.label}</div>
        ${valueHtml}
      </div>`;
    }).join("");

    card.innerHTML = `
      <div class="result-card__header">
        <div class="result-card__icon">${toneIcon[tone] || toneIcon.success}</div>
        <div>
          <div class="result-card__title">${title}</div>
          ${subtitle ? `<div class="result-card__subtitle">${subtitle}</div>` : ""}
        </div>
      </div>
      ${fields && fields.length ? `<div class="result-card__fields">${fieldsHtml}</div>` : ""}
    `;
    return card;
  };

  const buildReservaCard = (reserva) => buildResultCard({
    title: t("reservationCreated", "Reserva creada"),
    subtitle: `${t("referenceLabel", "Referencia")} #${reserva.id}`,
    tone: "success",
    fields: [
      { label: t("fieldStatus", "Estado"), value: estadoLabel(reserva.estado) },
      { label: t("fieldArrival", "Llegada"), value: formatDateTime(reserva.ventana_inicio) },
      { label: t("fieldDeparture", "Salida"), value: formatDateTime(reserva.ventana_fin) },
      { label: t("fieldCharger", "Cargador"), value: `#${reserva.cargador_id}` },
      { label: t("fieldCheckinToken", "Token de check-in"), value: reserva.token_check_in, type: "token", full: true },
    ],
  });

  const buildSesionCard = (sesion) => {
    const card = document.createElement("div");
    card.className = "result-card result-card--neutral";
    card.innerHTML = `
      <div class="result-card__header">
        <div class="result-card__icon"><i class="ph-fill ph-lightning"></i></div>
        <div>
          <div class="result-card__title">${t("sessionRunning", "Sesión en curso")}</div>
          <div class="result-card__subtitle">${t("referenceLabel", "Referencia")} #${sesion.id}</div>
        </div>
      </div>
      <div class="session-timer-block">
        <div class="session-timer-label">${t("sessionChargingTime", "Tiempo cargando")}</div>
        <div class="session-timer" id="session-timer">00:00:00</div>
      </div>
    `;
    return card;
  };

  /* ── Session Timer ──────────────────────────────────────────── */

  const startSessionTimer = () => {
    if (AppState.timerInterval) clearInterval(AppState.timerInterval);
    // Only set start time if not already restored from persistence
    if (!AppState.sesionStartTime) {
      AppState.sesionStartTime = new Date();
    }
    AppState.timerInterval = setInterval(() => {
      const elapsed = Math.floor((Date.now() - AppState.sesionStartTime.getTime()) / 1000);

      const timerEl = document.getElementById("session-timer");
      if (timerEl) {
        const h = String(Math.floor(elapsed / 3600)).padStart(2, "0");
        const m = String(Math.floor((elapsed % 3600) / 60)).padStart(2, "0");
        const s = String(elapsed % 60).padStart(2, "0");
        timerEl.textContent = `${h}:${m}:${s}`;
      }

      if (AppState.selectedChargerPower) {
        const kwhEl = document.getElementById("finalizar-kwh");
        if (kwhEl && !kwhEl.dataset.userEdited) {
          const kWh = (AppState.selectedChargerPower * elapsed) / 3600;
          kwhEl.value = kWh.toFixed(2);
        }
      }
    }, 1000);
  };

  const stopSessionTimer = () => {
    if (AppState.timerInterval) { clearInterval(AppState.timerInterval); AppState.timerInterval = null; }
  };

  const buildBillingCard = (finData) => {
    const cobros = finData.cobros || [];
    const card = document.createElement("div");
    card.className = "result-card result-card--success";

    const chipClass = (tipo) => {
      const t = (tipo || "").toLowerCase();
      if (t.includes("energ")) return "cobro-chip--energia";
      if (t.includes("reserva")) return "cobro-chip--reserva";
      if (t.includes("idle")) return "cobro-chip--idle";
      if (t.includes("no_show") || t.includes("no show")) return "cobro-chip--no_show";
      return "";
    };

    const itemsHtml = cobros.map((c) => `
      <div class="cobro-item">
        <span class="cobro-chip ${chipClass(c.tipo || c.concepto)}">${c.tipo || c.concepto || t("fieldCharge", "Cobro")}</span>
        <span class="cobro-item__desc">${c.descripcion || ""}</span>
        <span class="cobro-item__amount">${c.monto != null ? `$${Number(c.monto).toFixed(2)}` : t("dash", "—")}</span>
      </div>
    `).join("");

    const total = cobros.reduce((sum, c) => sum + (Number(c.monto) || 0), 0);

    card.innerHTML = `
      <div class="result-card__header">
        <div class="result-card__icon"><i class="ph-fill ph-receipt"></i></div>
        <div>
          <div class="result-card__title">${t("billingFinished", "Sesión finalizada")}</div>
          <div class="result-card__subtitle">${t("billingSummary", "Resumen de cobros")}</div>
        </div>
      </div>
      ${cobros.length ? `
        <div class="billing-list">${itemsHtml}</div>
        <div class="billing-total">
          <span>${t("billingTotal", "Total")}</span>
          <span class="billing-total-amount">$${total.toFixed(2)}</span>
        </div>` : `<p style="color:var(--text-muted);font-size:14px;margin-top:12px;">${t("billingEmpty", "Sin cobros registrados.")}</p>`}
    `;
    return card;
  };

  /* ── Session Persistence ────────────────────────────────────── */

  const saveState = () => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        currentStep: AppState.currentStep,
        reservaId: AppState.reservaId,
        tokenCheckIn: AppState.tokenCheckIn,
        reservaEstado: AppState.reservaEstado,
        sesionId: AppState.sesionId,
        selectedCargadorId: AppState.selectedCargadorId,
        selectedChargerPower: AppState.selectedChargerPower,
        sesionStartTimeMs: AppState.sesionStartTime ? AppState.sesionStartTime.getTime() : null,
        searchParams: AppState.searchParams,
      }));
    } catch {}
  };

  const loadState = () => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const data = JSON.parse(raw);
      Object.assign(AppState, {
        currentStep: data.currentStep || 1,
        reservaId: data.reservaId || null,
        tokenCheckIn: data.tokenCheckIn || null,
        reservaEstado: data.reservaEstado || null,
        sesionId: data.sesionId || null,
        selectedCargadorId: data.selectedCargadorId || null,
        selectedChargerPower: data.selectedChargerPower || null,
        searchParams: data.searchParams || null,
      });

      if (data.sesionId) {
        AppState.sesionStartTime = new Date(data.sesionStartTimeMs || Date.now());
        const slot = document.getElementById("sesion-active-card");
        if (slot) {
          const card = buildSesionCard({ id: data.sesionId });
          card.id = "sesion-active-card";
          slot.replaceWith(card);
        }
        const field = document.getElementById("finalizar-sesion-id");
        if (field) field.value = data.sesionId;
        startSessionTimer();
        navigateTo(5);
        showToast(t("sessionResumed", "Sesión retomada"), "success");
      } else if (data.reservaId) {
        ["btn-confirmar", "btn-checkin", "btn-cancelar"].forEach((id) => {
          const b = document.getElementById(id);
          if (b) b.disabled = false;
        });
        navigateTo(3);
        showToast(t("reservationRestored", "Reserva activa restaurada"), "success");
      }
    } catch {}
  };

  /* ── Step 3 Feedback ────────────────────────────────────────── */

  const renderStep3Feedback = (msg, tone) => {
    const el = document.getElementById("step3-feedback");
    if (!el) return;
    const icon = tone === "success"
      ? '<i class="ph-fill ph-check-circle"></i>'
      : '<i class="ph-fill ph-warning-circle"></i>';
    el.className = `step-feedback step-feedback--${tone}`;
    el.innerHTML = `${icon} ${msg}`;
    el.hidden = false;
  };

  /* ── Historial + Cuenta ─────────────────────────────────────── */

  const fetchCuenta = async () => {
    try {
      const result = await requestJson("GET", endpoint("cuenta", "/api/v1/cuenta"), {});
      const badge = document.getElementById("cuenta-badge");
      if (!badge) return;
      const { estado_cuenta, strikes_no_show } = result.payload;
      const toneClass = estado_cuenta === "ACTIVA"
        ? (strikes_no_show >= 2 ? "cuenta-badge--warn" : "cuenta-badge--ok")
        : "cuenta-badge--bad";
      badge.className = `cuenta-badge ${toneClass}`;
      const strikes = t("accountStrikes", "{count} strikes").replace("{count}", strikes_no_show);
      badge.innerHTML = `<i class="ph-fill ph-lightning"></i> ${estado_cuenta} &nbsp;•&nbsp; ${strikes}`;
      badge.hidden = false;
    } catch {}
  };

  const fetchHistorial = async () => {
    const list = document.getElementById("historial-list");
    if (!list) return;
    const chipClass = (tipo) => {
      const t = (tipo || "").toLowerCase();
      if (t.includes("energ")) return "cobro-chip--energia";
      if (t.includes("reserva")) return "cobro-chip--reserva";
      if (t.includes("idle")) return "cobro-chip--idle";
      if (t.includes("no_show") || t.includes("no show")) return "cobro-chip--no_show";
      return "";
    };
    try {
      const result = await requestJson("GET", endpoint("cobros", "/api/v1/cobros"), {});
      const cobros = result.payload;
      if (!Array.isArray(cobros) || cobros.length === 0) {
        list.innerHTML = `<p class="historial-empty">${t("billingEmpty", "Sin cobros registrados.")}</p>`;
        return;
      }
      list.innerHTML = cobros.map((c) => `
        <div class="cobro-item">
          <span class="cobro-chip ${chipClass(c.tipo || c.concepto)}">${c.tipo || c.concepto || t("fieldCharge", "Cobro")}</span>
          <span class="cobro-item__desc">${c.descripcion || ""}</span>
          <span class="cobro-item__amount">${c.monto != null ? `$${Number(c.monto).toFixed(2)}` : t("dash", "—")}</span>
        </div>
      `).join("");
    } catch {
      list.innerHTML = `<p class="historial-empty">${t("historyLoadError", "Error al cargar el historial.")}</p>`;
    }
  };

  const populateStationSelect = (stations) => {
    const stationSelect = document.getElementById("disp-estacion");
    if (!stationSelect) return;
    stationSelect.innerHTML = "";
    const anyOption = document.createElement("option");
    anyOption.value = "";
    anyOption.textContent = t("stationAny", "Cualquier estación");
    stationSelect.appendChild(anyOption);

    stations.forEach((station) => {
      const option = document.createElement("option");
      option.value = station.id;
      option.textContent = `${station.nombre} — ${station.ubicacion}`;
      stationSelect.appendChild(option);
    });
  };

  const fetchStations = async () => {
    try {
      const result = await requestJson("GET", endpoint("estaciones", "/api/v1/estaciones"), {});
      AppState.stations = Array.isArray(result.payload) ? result.payload : [];
      populateStationSelect(AppState.stations);
    } catch {
      populateStationSelect([]);
    }
  };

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
      const result = await requestJson("GET", endpoint("systemInfo", "/api/v1/system-info"), {});
      renderSystemInfo(result.payload);
    } catch {
      renderSystemInfo({ services: [] });
    }
  };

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
      const result = await requestJson("GET", endpoint("ally", "/api/v1/integraciones/aliado"), {});
      renderAlly(result.payload);
    } catch {
      renderAlly({ team: t("allyTeamFallback", "Equipo aliado"), source: "ally-service", available: false, summary: t("allyUnavailable", "La integración aliada no está disponible en este momento.") });
    }
  };

  const renderOpenChargeMap = (payload) => {
    const panel = document.getElementById("ocm-panel");
    if (!panel) return;
    const stations = Array.isArray(payload.stations) ? payload.stations : [];
    AppState.thirdPartyStations = stations;
    panel.innerHTML = `
      <div class="insight-list">
        <div class="insight-item">
          <div>
            <strong>${t("openChargeMapName", "Open Charge Map")}</strong>
            <div class="insight-item__meta">${t("ocmStationsAdapted", "{count} estaciones adaptadas").replace("{count}", payload.count || 0)}</div>
          </div>
          <span>${stations.length ? t("statusOk", "Correcto") : t("statusEmpty", "Sin datos")}</span>
        </div>
        ${stations.slice(0, 2).map((station) => `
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
      const result = await requestJson("GET", endpoint("openChargeMap", "/api/v1/integraciones/open-charge-map"), {});
      renderOpenChargeMap(result.payload);
    } catch {
      renderOpenChargeMap({ count: 0, stations: [] });
    }
  };

  /* ── Map ────────────────────────────────────────────────────── */

  let mapInstance = null;

  const initMap = () => {
    if (mapInstance) return;
    const mapEl = document.getElementById("station-map");
    if (!mapEl || typeof L === "undefined") return;

    mapInstance = L.map(mapEl).setView([mapConfig.lat || 6.2442, mapConfig.lng || -75.5812], mapConfig.zoom || 12);
    L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/">OpenStreetMap</a> &copy; <a href="https://carto.com/">CARTO</a>',
      subdomains: "abcd",
      maxZoom: 19,
    }).addTo(mapInstance);

    const stationSelect = document.getElementById("disp-estacion");

    window.__selectMapStation = (val) => {
      if (stationSelect) stationSelect.value = val;
      const el = document.getElementById("station-map");
      if (el) el.hidden = true;
      const btn = document.getElementById("btn-toggle-map");
      if (btn) btn.innerHTML = `<i class="ph ph-map-trifold"></i> ${t("showStationMap", "Ver mapa de estaciones")}`;
    };

    AppState.stations
      .filter((station) => station.latitud != null && station.longitud != null)
      .forEach((station) => {
      const marker = L.circleMarker([station.latitud, station.longitud], {
        radius: 10,
        color: "#22D3EE",
        fillColor: "#22D3EE",
        fillOpacity: 0.8,
        weight: 2,
      }).addTo(mapInstance);

      let optionValue = "";
      if (stationSelect) {
        Array.from(stationSelect.options).forEach((opt) => {
          const shortName = station.nombre.replace("CargaYA ", "");
          if (opt.text.includes(shortName)) optionValue = opt.value;
        });
      }

      const selectBtn = optionValue
        ? `<button onclick="window.__selectMapStation('${optionValue}')" style="margin-top:6px;padding:4px 10px;background:#22D3EE;color:#000;border:none;border-radius:6px;cursor:pointer;font-weight:600;font-size:12px;">${t("selectButton", "Seleccionar")}</button>`
        : "";
      marker.bindPopup(`<b>${station.nombre}</b><br>${selectBtn}`);
    });

    AppState.thirdPartyStations
      .filter((station) => station.latitud != null && station.longitud != null)
      .forEach((station) => {
        const marker = L.circleMarker([station.latitud, station.longitud], {
          radius: 8,
          color: "#4ADE80",
          fillColor: "#4ADE80",
          fillOpacity: 0.65,
          weight: 2,
        }).addTo(mapInstance);
        marker.bindPopup(`<b>${station.name}</b><br>${station.address || ""}`);
      });
  };

  const toggleMap = () => {
    const mapEl = document.getElementById("station-map");
    const btn = document.getElementById("btn-toggle-map");
    if (!mapEl) return;
    const isHidden = mapEl.hidden;
    mapEl.hidden = !isHidden;
    if (!isHidden) {
      if (btn) btn.innerHTML = `<i class="ph ph-map-trifold"></i> ${t("showStationMap", "Ver mapa de estaciones")}`;
    } else {
      if (btn) btn.innerHTML = `<i class="ph ph-x"></i> ${t("hideStationMap", "Cerrar mapa")}`;
      initMap();
      if (mapInstance) setTimeout(() => mapInstance.invalidateSize(), 50);
    }
  };

  /* ── Step Handlers ──────────────────────────────────────────── */

  // Step 1 → search chargers
  const handleBuscarCargadores = async (e) => {
    e.preventDefault();
    const form = document.getElementById("form-disponibilidad");
    if (!validateForm(form)) return;

    const payload = createPayload(form);
    AppState.searchParams = payload;

    setButtonLoading("btn-buscar", true);
    document.getElementById("charger-grid").innerHTML = `
      <div class="charger-card charger-card--loading">
        <i class="ph ph-circle-notch ph-spin"></i> ${t("searchingChargers", "Buscando cargadores…")}
      </div>`;

    try {
      const result = await requestJson("GET", endpoint("disponibilidad", "/api/v1/disponibilidad"), payload);
      AppState.cargadoresDisponibles = result.payload;
      navigateTo(2);
      renderChargerGrid(result.payload);
      const count = Array.isArray(result.payload) ? result.payload.length : 0;
      const availabilityKey = count === 1 ? "chargerAvailable" : "chargersAvailable";
      const availabilityFallback = count === 1 ? "{count} cargador disponible" : "{count} cargadores disponibles";
      showToast(t(availabilityKey, availabilityFallback).replace("{count}", count), "success");
    } catch (err) {
      showToast(err.message || t("chargerLoadError", "No se pudieron cargar los cargadores."), "error");
    } finally {
      setButtonLoading("btn-buscar", false);
    }
  };

  // Step 2 → create reservation
  const handleCrearReserva = async () => {
    if (!AppState.selectedCargadorId) return;

    setButtonLoading("btn-reservar", true);
    const payload = {
      usuario_id: 1,
      vehiculo_id: 1,
      cargador_id: AppState.selectedCargadorId,
      ventana_inicio: AppState.searchParams ? toIsoDateTime(AppState.searchParams.inicio) : "",
      ventana_fin: AppState.searchParams ? toIsoDateTime(AppState.searchParams.fin) : "",
      gracia_minutos: 15,
    };

    try {
      const result = await requestJson("POST", endpoint("reservas", "/api/v1/reservas"), payload);
      const reserva = result.payload;
      AppState.reservaId = reserva.id;
      AppState.tokenCheckIn = reserva.token_check_in;
      AppState.reservaEstado = reserva.estado;

      const slot = document.getElementById("reserva-result-card");
      const card = buildReservaCard(reserva);
      card.id = "reserva-result-card";
      slot.replaceWith(card);

      ["btn-confirmar", "btn-checkin", "btn-cancelar"].forEach((id) => {
        const b = document.getElementById(id);
        if (b) b.disabled = false;
      });

      saveState();
      navigateTo(3);
      showToast(t("reservationCreatedToast", "Reserva creada exitosamente"), "success");
    } catch (err) {
      showToast(err.message || t("reservationCreateError", "No se pudo crear la reserva."), "error");
    } finally {
      setButtonLoading("btn-reservar", false);
    }
  };

  // Step 3a → confirm reservation
  const handleConfirmar = async () => {
    setButtonLoading("btn-confirmar", true);
    try {
      const result = await requestJson("POST", `${endpoint("reservas", "/api/v1/reservas")}/${AppState.reservaId}/confirmar`, {});
      AppState.reservaEstado = result.payload.estado;
      saveState();
      renderStep3Feedback(t("reservationConfirmedFeedback", "Reserva confirmada. Dirígete al punto de carga."), "success");
      const sesionBtn = document.getElementById("btn-ir-sesion");
      if (sesionBtn) sesionBtn.disabled = false;
      showToast(t("reservationConfirmedToast", "Reserva confirmada"), "success");
    } catch (err) {
      renderStep3Feedback(err.message || t("reservationConfirmError", "No se pudo confirmar la reserva."), "error");
      showToast(err.message || t("reservationConfirmToastError", "Error al confirmar"), "error");
    } finally {
      setButtonLoading("btn-confirmar", false);
    }
  };

  // Step 3b → check-in
  const handleCheckIn = async () => {
    setButtonLoading("btn-checkin", true);
    try {
      const result = await requestJson("POST", `${endpoint("reservas", "/api/v1/reservas")}/${AppState.reservaId}/check-in`, {
        token_check_in: AppState.tokenCheckIn,
      });
      AppState.reservaEstado = result.payload.estado;
      saveState();
      renderStep3Feedback(t("checkinFeedback", "Check-in registrado. Ya puedes conectar el cable."), "success");
      const sesionBtn = document.getElementById("btn-ir-sesion");
      if (sesionBtn) sesionBtn.disabled = false;
      showToast(t("checkinToast", "Check-in exitoso"), "success");
    } catch (err) {
      renderStep3Feedback(err.message || t("checkinError", "No se pudo registrar el check-in."), "error");
      showToast(err.message || t("checkinToastError", "Error en check-in"), "error");
    } finally {
      setButtonLoading("btn-checkin", false);
    }
  };

  // Step 3c → cancel
  const handleCancelar = async () => {
    if (!window.confirm(t("confirmCancel", "¿Seguro que quieres cancelar esta reserva?"))) return;
    setButtonLoading("btn-cancelar", true);
    try {
      await requestJson("POST", `${endpoint("reservas", "/api/v1/reservas")}/${AppState.reservaId}/cancelar`, {});
      AppState.reservaId = null;
      AppState.tokenCheckIn = null;
      AppState.reservaEstado = null;
      localStorage.removeItem(STORAGE_KEY);
      showToast(t("reservationCancelledToast", "Reserva cancelada"), "success");
      navigateTo(1);
    } catch (err) {
      showToast(err.message || t("reservationCancelError", "No se pudo cancelar la reserva."), "error");
    } finally {
      setButtonLoading("btn-cancelar", false);
    }
  };

  // Step 4 → start session
  const handleIniciarSesion = async () => {
    const visual = document.getElementById("charge-visual");
    if (visual) visual.dataset.state = "loading";
    if (visual) visual.querySelector(".charge-label").textContent = t("startingSession", "Iniciando sesión…");

    setButtonLoading("btn-iniciar-sesion", true);
    try {
      const result = await requestJson("POST", endpoint("sesionesIniciar", "/api/v1/sesiones/iniciar"), { reserva_id: AppState.reservaId });
      const sesion = result.payload;
      AppState.sesionId = sesion.id;

      const field = document.getElementById("finalizar-sesion-id");
      if (field) field.value = AppState.sesionId;

      const slot = document.getElementById("sesion-active-card");
      const card = buildSesionCard(sesion);
      card.id = "sesion-active-card";
      slot.replaceWith(card);

      if (visual) visual.dataset.state = "charging";
      if (visual) visual.querySelector(".charge-label").textContent = t("charging", "¡Cargando!");

      startSessionTimer();
      saveState();
      showToast(t("sessionStartedToast", "Sesión de carga iniciada"), "success");
      setTimeout(() => navigateTo(5), 1600);
    } catch (err) {
      if (visual) visual.dataset.state = "idle";
      if (visual) visual.querySelector(".charge-label").textContent = t("readyToCharge", "Listo para cargar");
      showToast(err.message || t("sessionStartError", "No se pudo iniciar la sesión."), "error");
    } finally {
      setButtonLoading("btn-iniciar-sesion", false);
    }
  };

  // Step 5 → finalize session
  const handleFinalizarSesion = async (e) => {
    e.preventDefault();
    const form = document.getElementById("form-finalizar");
    if (!validateForm(form)) return;

    const payload = createPayload(form);
    setButtonLoading("btn-finalizar", true);

    try {
      const result = await requestJson("POST", `${endpoint("sesionesBase", "/api/v1/sesiones")}/${AppState.sesionId}/finalizar`, payload);
      AppState.cobros = result.payload.cobros || [];

      const slot = document.getElementById("billing-result");
      const card = buildBillingCard(result.payload);
      card.id = "billing-result";
      slot.replaceWith(card);

      stopSessionTimer();
      localStorage.removeItem(STORAGE_KEY);
      fetchHistorial();

      const restartCta = document.getElementById("restart-cta");
      if (restartCta) restartCta.hidden = false;

      form.hidden = true;

      showToast(t("sessionFinishedToast", "Sesión finalizada"), "success");
    } catch (err) {
      showToast(err.message || t("sessionFinishError", "No se pudo finalizar la sesión."), "error");
    } finally {
      setButtonLoading("btn-finalizar", false);
    }
  };

  // Restart
  const handleRestart = () => {
    stopSessionTimer();
    localStorage.removeItem(STORAGE_KEY);

    Object.assign(AppState, {
      searchParams: null, cargadoresDisponibles: [],
      selectedCargadorId: null, selectedConnector: "",
      reservaId: null, tokenCheckIn: null,
      reservaEstado: null, sesionId: null, sesionStartTime: null,
      cobros: [], currentStep: 1,
    });

    // Reset connector picker
    const picker = document.getElementById("connector-picker");
    if (picker) {
      picker.querySelectorAll(".connector-option").forEach((b) => b.classList.remove("active"));
      const first = picker.querySelector(".connector-option");
      if (first) first.classList.add("active");
    }
    const hiddenConnector = document.getElementById("disp-conector");
    if (hiddenConnector) hiddenConnector.value = "";

    // Reset cost estimate
    const costCard = document.getElementById("cost-estimate");
    if (costCard) costCard.hidden = true;

    // Reset forms
    ["form-disponibilidad", "form-finalizar"].forEach((id) => {
      const f = document.getElementById(id);
      if (f) { f.reset(); f.hidden = false; }
    });
    const kwhInput = document.getElementById("finalizar-kwh");
    if (kwhInput) delete kwhInput.dataset.userEdited;

    initDateDefaults();

    // Reset charger grid
    const grid = document.getElementById("charger-grid");
    if (grid) grid.innerHTML = `<div class="charger-card charger-card--loading"><i class="ph ph-circle-notch ph-spin"></i> ${t("searchingChargers", "Buscando cargadores…")}</div>`;

    // Reset step 3 slots
    const reservaSlot = document.getElementById("reserva-result-card");
    if (reservaSlot) { reservaSlot.hidden = true; reservaSlot.innerHTML = ""; }
    const step3feedback = document.getElementById("step3-feedback");
    if (step3feedback) { step3feedback.hidden = true; step3feedback.innerHTML = ""; }
    ["btn-confirmar", "btn-checkin", "btn-cancelar", "btn-ir-sesion"].forEach((id) => {
      const b = document.getElementById(id);
      if (b) b.disabled = true;
    });

    // Reset step 4 visual
    const visual = document.getElementById("charge-visual");
    if (visual) { visual.dataset.state = "idle"; visual.querySelector(".charge-label").textContent = t("readyToCharge", "Listo para cargar"); }

    // Reset step 5 slots
    const sesionSlot = document.getElementById("sesion-active-card");
    if (sesionSlot) { sesionSlot.hidden = true; sesionSlot.innerHTML = ""; }
    const billingSlot = document.getElementById("billing-result");
    if (billingSlot) { billingSlot.hidden = true; billingSlot.innerHTML = ""; }
    const restart = document.getElementById("restart-cta");
    if (restart) restart.hidden = true;

    navigateTo(1);
    showToast(t("newSessionReady", "¡Listo para una nueva carga!"), "success");
  };

  /* ── Initialization ─────────────────────────────────────────── */

  const init = () => {
    loadState();       // restore persisted session first
    initDateDefaults();
    initConnectorPicker();

    fetchStations();
    fetchSystemInfo();
    fetchAlly();
    fetchOpenChargeMap();
    fetchCuenta();
    fetchHistorial();

    // Step 1
    const formDisp = document.getElementById("form-disponibilidad");
    if (formDisp) formDisp.addEventListener("submit", handleBuscarCargadores);

    const btnToggleMap = document.getElementById("btn-toggle-map");
    if (btnToggleMap) btnToggleMap.addEventListener("click", toggleMap);

    // Step 2
    const btnReservar = document.getElementById("btn-reservar");
    if (btnReservar) btnReservar.addEventListener("click", handleCrearReserva);

    // Step 3
    const btnConfirmar = document.getElementById("btn-confirmar");
    if (btnConfirmar) btnConfirmar.addEventListener("click", handleConfirmar);

    const btnCheckin = document.getElementById("btn-checkin");
    if (btnCheckin) btnCheckin.addEventListener("click", handleCheckIn);

    const btnCancelar = document.getElementById("btn-cancelar");
    if (btnCancelar) btnCancelar.addEventListener("click", handleCancelar);

    const btnIrSesion = document.getElementById("btn-ir-sesion");
    if (btnIrSesion) btnIrSesion.addEventListener("click", () => navigateTo(4));

    // Step 4
    const btnIniciar = document.getElementById("btn-iniciar-sesion");
    if (btnIniciar) btnIniciar.addEventListener("click", handleIniciarSesion);

    // Step 5
    const formFinalizar = document.getElementById("form-finalizar");
    if (formFinalizar) formFinalizar.addEventListener("submit", handleFinalizarSesion);

    const kwhInput = document.getElementById("finalizar-kwh");
    if (kwhInput) kwhInput.addEventListener("input", () => { kwhInput.dataset.userEdited = "1"; });

    // Restart
    const btnRestart = document.getElementById("btn-restart");
    if (btnRestart) btnRestart.addEventListener("click", handleRestart);

    // Historial refresh
    const btnRefreshHistorial = document.getElementById("btn-refresh-historial");
    if (btnRefreshHistorial) btnRefreshHistorial.addEventListener("click", fetchHistorial);

    // Back buttons via data-go-step
    document.querySelectorAll("[data-go-step]").forEach((btn) => {
      btn.addEventListener("click", () => navigateTo(parseInt(btn.dataset.goStep, 10)));
    });

    // Accessibility: wire error regions
    document.querySelectorAll("input[id], select[id]").forEach((field) => {
      const errEl = document.getElementById(`${field.id}-error`);
      if (!errEl) return;
      errEl.setAttribute("aria-live", "polite");
      errEl.setAttribute("aria-atomic", "true");
      field.setAttribute("aria-describedby", `${field.id}-error`);
    });
  };

  init();
})();
