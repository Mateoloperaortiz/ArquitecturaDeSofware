(() => {
  const locale = (navigator.languages && navigator.languages[0]) || navigator.language || "es-CO";
  const timestampFormatter = new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
  });

  const liveStatus = document.getElementById("live-status");
  const toastElement = document.getElementById("toast");
  const forms = Array.from(document.querySelectorAll("[data-api-form]"));
  const requestHistory = document.getElementById("request-history");
  const clearHistoryButton = document.getElementById("clear-history");
  const maxHistoryEntries = 25;

  let toastTimer = null;

  /* ── Toast Notifications ─────────────────────────────── */

  const showToast = (message, tone = "success") => {
    if (!toastElement) {
      return;
    }
    clearTimeout(toastTimer);
    toastElement.textContent = message;
    toastElement.dataset.tone = tone;
    toastElement.classList.add("visible");
    toastTimer = setTimeout(() => {
      toastElement.classList.remove("visible");
    }, 3500);
  };

  /* ── Utility ─────────────────────────────────────────── */

  const toIsoDateTime = (value) => {
    if (!value) {
      return "";
    }
    const parsed = new Date(value);
    if (Number.isNaN(parsed.getTime())) {
      return "";
    }
    return parsed.toISOString();
  };

  const toDateTimeLocal = (date) => {
    const pad = (value) => String(value).padStart(2, "0");
    const year = date.getFullYear();
    const month = pad(date.getMonth() + 1);
    const day = pad(date.getDate());
    const hour = pad(date.getHours());
    const minutes = pad(date.getMinutes());
    return `${year}-${month}-${day}T${hour}:${minutes}`;
  };

  /* ── Status ──────────────────────────────────────────── */

  const setLiveStatus = (message, tone = "neutral") => {
    if (!liveStatus) {
      return;
    }
    liveStatus.textContent = message;
    if (tone === "neutral") {
      delete liveStatus.dataset.tone;
      return;
    }
    liveStatus.dataset.tone = tone;
  };

  /* ── Formatting ──────────────────────────────────────── */

  const formatPayload = (payload) => {
    if (typeof payload === "string") {
      return payload;
    }
    return JSON.stringify(payload, null, 2);
  };

  /* ── Request History ─────────────────────────────────── */

  const appendHistoryEntry = ({ method, url, status, payload, ok }) => {
    if (!requestHistory) {
      return;
    }

    const emptyState = requestHistory.querySelector(".history-empty");
    if (emptyState) {
      emptyState.remove();
    }

    const item = document.createElement("li");
    const line = document.createElement("p");
    line.className = "history-line";

    const statusBadge = document.createElement("span");
    statusBadge.className = "status-badge";
    statusBadge.dataset.tone = ok ? "success" : "error";
    statusBadge.textContent = status ? `HTTP ${status}` : "HTTP ?";

    const methodTag = document.createElement("strong");
    methodTag.textContent = method;

    const routeTag = document.createElement("code");
    routeTag.textContent = url;

    const timestamp = document.createElement("span");
    timestamp.textContent = timestampFormatter.format(new Date());

    line.append(statusBadge, methodTag, routeTag, timestamp);
    item.appendChild(line);

    const body = document.createElement("pre");
    body.className = "history-body";
    body.textContent = formatPayload(payload);
    item.appendChild(body);

    requestHistory.prepend(item);

    while (requestHistory.children.length > maxHistoryEntries) {
      requestHistory.removeChild(requestHistory.lastElementChild);
    }
  };

  const clearHistory = () => {
    if (!requestHistory) {
      return;
    }
    requestHistory.innerHTML = '<li class="history-empty">Sin solicitudes registradas.</li>';
    setLiveStatus("Historial limpiado.", "neutral");
    showToast("Historial limpiado", "success");
  };

  /* ── Accessibility ───────────────────────────────────── */

  const wireErrorAccessibility = () => {
    const fields = Array.from(document.querySelectorAll("input[id], select[id], textarea[id]"));
    fields.forEach((field) => {
      const errorId = `${field.id}-error`;
      const errorElement = document.getElementById(errorId);
      if (!errorElement) {
        return;
      }
      errorElement.setAttribute("aria-live", "polite");
      errorElement.setAttribute("aria-atomic", "true");
      field.setAttribute("aria-describedby", errorId);
    });
  };

  /* ── Field Validation ────────────────────────────────── */

  const findErrorElement = (input) => document.getElementById(`${input.id}-error`);

  const resetFieldError = (input) => {
    input.removeAttribute("aria-invalid");
    const errorElement = findErrorElement(input);
    if (errorElement) {
      errorElement.textContent = "";
    }
  };

  const setFieldError = (input, message) => {
    input.setAttribute("aria-invalid", "true");
    const errorElement = findErrorElement(input);
    if (errorElement) {
      errorElement.textContent = message;
    }
  };

  const validateForm = (form) => {
    const fields = Array.from(form.querySelectorAll("input, select, textarea"));
    let firstInvalid = null;

    for (const field of fields) {
      resetFieldError(field);
      const rawValue = field.value.trim();

      if (field.required && !rawValue) {
        setFieldError(field, "Completa este campo.");
        if (!firstInvalid) {
          firstInvalid = field;
        }
        continue;
      }

      if (!rawValue) {
        continue;
      }

      if (field.type === "number" && Number.isNaN(Number(rawValue))) {
        setFieldError(field, "Ingresa un n\u00FAmero v\u00E1lido.");
        if (!firstInvalid) {
          firstInvalid = field;
        }
      }

      if (field.type === "datetime-local" && !toIsoDateTime(rawValue)) {
        setFieldError(field, "Ingresa fecha y hora v\u00E1lidas.");
        if (!firstInvalid) {
          firstInvalid = field;
        }
      }
    }

    const startField = form.querySelector('[data-validate="inicio"]');
    const endField = form.querySelector('[data-validate="fin"]');
    if (startField && endField && startField.value && endField.value) {
      const start = new Date(startField.value);
      const end = new Date(endField.value);
      if (start >= end) {
        setFieldError(endField, "La fecha de fin debe ser posterior al inicio.");
        if (!firstInvalid) {
          firstInvalid = endField;
        }
      }
    }

    if (firstInvalid) {
      firstInvalid.focus();
      setLiveStatus("Corrige los campos marcados y vuelve a enviar.", "error");
      return false;
    }

    return true;
  };

  /* ── Payload Construction ────────────────────────────── */

  const parseFieldValue = (field) => {
    const rawValue = field.value.trim();
    if (!rawValue) {
      return null;
    }

    const cast = field.dataset.cast || "text";
    if (cast === "int") {
      const parsed = Number.parseInt(rawValue, 10);
      return Number.isNaN(parsed) ? null : parsed;
    }

    if (cast === "decimal") {
      return rawValue;
    }

    if (cast === "datetime") {
      return toIsoDateTime(rawValue);
    }

    return rawValue;
  };

  const createPayload = (form) => {
    const payload = {};
    const fields = Array.from(form.querySelectorAll("[name]"));

    for (const field of fields) {
      const value = parseFieldValue(field);
      if (value === null || value === "") {
        continue;
      }
      payload[field.name] = value;
    }

    return payload;
  };

  const buildEndpoint = (template, payload) =>
    template.replace(/\{(\w+)\}/g, (_, key) => {
      const value = payload[key];
      if (value === undefined || value === null || value === "") {
        throw new Error(`Falta el campo "${key}" para construir la ruta.`);
      }
      delete payload[key];
      return encodeURIComponent(String(value));
    });

  /* ── UI States ───────────────────────────────────────── */

  const setPendingState = (form, pending) => {
    const button = form.querySelector('button[type="submit"]');
    if (!button) {
      return;
    }

    if (pending) {
      button.dataset.originalLabel = button.textContent;
      button.disabled = true;
      const loadingLabel = button.dataset.loadingLabel || "Procesando…";
      button.textContent = loadingLabel;
      return;
    }

    button.disabled = false;
    button.textContent = button.dataset.originalLabel || button.textContent;
  };

  const renderOutput = (form, payload, context = {}) => {
    const outputId = form.dataset.output;
    const metaId = form.dataset.meta;
    const outputElement = outputId ? document.getElementById(outputId) : null;
    const metaElement = metaId ? document.getElementById(metaId) : null;

    if (metaElement) {
      const statusText = context.status ? `HTTP ${context.status}` : "HTTP -";
      metaElement.textContent = `${statusText} | Actualizado ${timestampFormatter.format(new Date())}`;
    }

    if (outputElement) {
      outputElement.textContent = formatPayload(payload);
    }
  };

  /* ── Flow Sync ───────────────────────────────────────── */

  const setFieldValue = (fieldId, value) => {
    if (value === undefined || value === null || value === "") {
      return;
    }
    const field = document.getElementById(fieldId);
    if (field) {
      field.value = String(value);
    }
  };

  const syncFlowFields = (form, responsePayload) => {
    if (!responsePayload || typeof responsePayload !== "object" || Array.isArray(responsePayload)) {
      return;
    }

    if (form.id === "form-reserva") {
      setFieldValue("confirmar-reserva-id", responsePayload.id);
      setFieldValue("checkin-reserva-id", responsePayload.id);
      setFieldValue("cancelar-reserva-id", responsePayload.id);
      setFieldValue("iniciar-reserva-id", responsePayload.id);
      setFieldValue("checkin-token", responsePayload.token_check_in);
    }

    if (form.id === "form-iniciar-sesion") {
      setFieldValue("finalizar-sesion-id", responsePayload.id);
    }
  };

  /* ── API Client ──────────────────────────────────────── */

  const requestJson = async (method, endpoint, payload) => {
    const requestOptions = {
      method,
      headers: {
        Accept: "application/json",
      },
    };

    let requestUrl = `/api/v1${endpoint}`;
    if (method === "GET") {
      const queryParams = new URLSearchParams();
      Object.entries(payload).forEach(([key, value]) => {
        queryParams.append(key, String(value));
      });
      const queryString = queryParams.toString();
      if (queryString) {
        requestUrl = `${requestUrl}?${queryString}`;
      }
    } else {
      requestOptions.headers["Content-Type"] = "application/json";
      requestOptions.body = JSON.stringify(payload);
    }

    const response = await fetch(requestUrl, requestOptions);
    const contentType = response.headers.get("content-type") || "";
    const isJson = contentType.includes("application/json");
    const responsePayload = isJson ? await response.json() : await response.text();

    if (!response.ok) {
      const detail =
        (isJson && (responsePayload.error || responsePayload.detail)) ||
        (typeof responsePayload === "string" ? responsePayload : `Error HTTP ${response.status}`);
      const error = new Error(detail || `Error HTTP ${response.status}`);
      error.status = response.status;
      error.payload = responsePayload;
      error.requestUrl = requestUrl;
      error.method = method;
      throw error;
    }

    return {
      status: response.status,
      payload: responsePayload,
      requestUrl,
      method,
    };
  };

  /* ── Initialization ──────────────────────────────────── */

  const initializeDateTimeDefaults = () => {
    const now = new Date();
    const start = new Date(now.getTime() + 4 * 60 * 60 * 1000);
    const end = new Date(start.getTime() + 60 * 60 * 1000);
    const release = new Date(now.getTime() + 20 * 60 * 1000);
    const defaults = [
      ["disp-inicio", start],
      ["disp-fin", end],
      ["reserva-inicio", start],
      ["reserva-fin", end],
      ["finalizar-liberado", release],
    ];

    defaults.forEach(([fieldId, value]) => {
      const field = document.getElementById(fieldId);
      if (field && !field.value) {
        field.value = toDateTimeLocal(value);
      }
    });
  };

  const confirmIfNeeded = (form) => {
    const confirmMessage = form.dataset.confirm;
    if (!confirmMessage) {
      return true;
    }
    return window.confirm(confirmMessage);
  };

  const registerDirtyTracking = () => {
    forms.forEach((form) => {
      form.dataset.dirty = "false";
      form.addEventListener("input", () => {
        form.dataset.dirty = "true";
      });
    });

    window.addEventListener("beforeunload", (event) => {
      const hasDirtyForm = forms.some((form) => form.dataset.dirty === "true");
      if (!hasDirtyForm) {
        return;
      }
      event.preventDefault();
      event.returnValue = "";
    });
  };

  const bindHistoryActions = () => {
    if (!clearHistoryButton) {
      return;
    }
    clearHistoryButton.addEventListener("click", clearHistory);
  };

  const bindFormSubmissions = () => {
    forms.forEach((form) => {
      form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (!validateForm(form)) {
          return;
        }

        if (!confirmIfNeeded(form)) {
          return;
        }

        const method = (form.dataset.method || "GET").toUpperCase();
        const endpointTemplate = form.dataset.endpoint || "";
        const payload = createPayload(form);

        let endpoint = endpointTemplate;
        try {
          endpoint = buildEndpoint(endpointTemplate, payload);
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : "No se pudo construir la ruta.";
          renderOutput(form, { error: errorMessage }, { status: null });
          setLiveStatus(errorMessage, "error");
          showToast(errorMessage, "error");
          return;
        }

        setPendingState(form, true);
        setLiveStatus("Enviando solicitud…");

        try {
          const result = await requestJson(method, endpoint, payload);
          renderOutput(form, result.payload, { status: result.status });
          appendHistoryEntry({
            method: result.method,
            url: result.requestUrl,
            status: result.status,
            payload: result.payload,
            ok: true,
          });
          syncFlowFields(form, result.payload);
          form.dataset.dirty = "false";
          setLiveStatus(`Solicitud completada correctamente (HTTP ${result.status}).`, "success");
          showToast(`HTTP ${result.status} — Solicitud exitosa`, "success");
        } catch (error) {
          const status = error instanceof Error ? error.status : null;
          const errorMessage = error instanceof Error ? error.message : "No fue posible completar la solicitud.";
          const errorPayload =
            error instanceof Error && error.payload !== undefined
              ? error.payload
              : { error: errorMessage };
          renderOutput(form, errorPayload, { status });
          appendHistoryEntry({
            method,
            url: error instanceof Error && error.requestUrl ? error.requestUrl : `/api/v1${endpoint}`,
            status,
            payload: errorPayload,
            ok: false,
          });
          if (status) {
            setLiveStatus(`${errorMessage} (HTTP ${status}).`, "error");
            showToast(`HTTP ${status} — ${errorMessage}`, "error");
          } else {
            setLiveStatus(errorMessage, "error");
            showToast(errorMessage, "error");
          }
        } finally {
          setPendingState(form, false);
        }
      });
    });
  };

  /* ── Boot ────────────────────────────────────────────── */

  initializeDateTimeDefaults();
  wireErrorAccessibility();
  registerDirtyTracking();
  bindHistoryActions();
  bindFormSubmissions();
})();
